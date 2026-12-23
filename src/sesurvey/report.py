"""Write the markdown reports and figures from the result tables."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from . import plots
from .simulate import ITEM_TEXT

EST_LABEL = plots.EST_LABEL
OUT_LABEL = plots.OUT_LABEL


def md_table(df: pd.DataFrame, fmt: dict | None = None) -> str:
    fmt = fmt or {}
    cols = list(df.columns)
    lines = ["| " + " | ".join(str(c) for c in cols) + " |"]
    lines.append("| " + " | ".join(
        "---:" if pd.api.types.is_numeric_dtype(df[c]) else ":---" for c in cols) + " |")
    for row in df.to_dict("records"):
        cells = []
        for c in cols:
            v = row[c]
            if pd.isna(v):
                cells.append("")
            elif c in fmt:
                cells.append(fmt[c].format(v))
            elif isinstance(v, float):
                cells.append(f"{v:,.3f}")
            else:
                cells.append(str(v))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


NOTE = (
    "*All data in this repository are simulated. \"The University\" is a simulated "
    "institution; see [docs/simulation.md](../docs/simulation.md).*"
)


def _load(root: Path) -> dict:
    t = root / "reports" / "tables"
    out = {p.stem: pd.read_csv(p) for p in t.glob("*.csv")}
    out["results"] = json.loads((root / "reports" / "results.json").read_text())
    out["text_metrics"] = json.loads((t / "text_metrics.json").read_text())
    return out


def gap_table(dom: pd.DataFrame) -> str:
    rows = []
    for g in ("residency", "load", "level"):
        for o in ("overall_agree", "belonging"):
            x = dom[(dom.group == g) & (dom.outcome == o)].set_index("level").sort_index()
            a, b = x.index[0], x.index[1]
            est = x.estimate[a] - x.estimate[b]
            tru = x.truth[a] - x.truth[b]
            rows.append({"outcome": OUT_LABEL[o], "gap": f"{a} minus {b}",
                         "estimated": est, "true": tru, "error": est - tru})
    return md_table(pd.DataFrame(rows), {"estimated": "{:+.3f}", "true": "{:+.3f}",
                                         "error": "{:+.3f}"})


def gap_text(dom: pd.DataFrame) -> str:
    x = dom[(dom.group == "load") & (dom.outcome == "belonging")].set_index("level")
    est = x.estimate["Full-time"] - x.estimate["Part-time"]
    tru = x.truth["Full-time"] - x.truth["Part-time"]
    return (
        "Hidden non-response does not shift every group by the same amount, so gaps between "
        f"groups can be biased too. Here the full-time versus part-time gap in belonging is "
        f"estimated at {est:.2f} against a true {tru:.2f}. Comparisons between groups are not "
        "automatically safer than levels."
    )


def weighting_report(r: dict) -> str:
    res = r["results"]
    est = r["estimates_vs_truth"].copy()
    wd = r["weight_diagnostics"]
    mg = r["margins"]
    raked = wd[wd.weights == "raked"].iloc[0]
    sat = est[est.outcome == "overall_agree"].set_index("estimator")
    out = ["# Weighting and estimation", "", NOTE, ""]
    out += [
        "## Design",
        "",
        f"The University has {res['simulation']['population']:,} students in 12 strata "
        f"(six faculties by undergraduate or postgraduate). An equal number were invited "
        f"from each stratum, {res['invited']:,} in all, so small strata are oversampled. "
        f"{res['respondents']:,} responded ({res['response_rate']:.1%}).",
        "",
        "Weights are built in three steps:",
        "",
        "1. **Design weights**, N_h / n_h, undo the unequal chances of selection.",
        f"2. **Non-response adjustment**: a design-weighted logistic model of response on "
        f"faculty, level, residency, load, age group and first-year status gives each invitee "
        f"a response propensity. Invitees are grouped into {res['propensity_classes']} classes "
        "by propensity, and respondents' weights are divided by their class's weighted "
        "response rate (Little, 1986).",
        "3. **Raking** to the population counts of stratum, residency, study load and age "
        "group, with the adjustment bounded between 0.4 and 2.5 (Deville and Sarndal, 1992).",
        "",
        "![Response rates](figures/response_rates.png)",
        "",
        "## Weights",
        "",
        md_table(wd, {c: "{:,.2f}" for c in wd.columns if c not in ("weights", "n")}
                 | {"n": "{:,.0f}", "n_effective": "{:,.0f}", "sum": "{:,.0f}"}),
        "",
        f"The final weights have a Kish design effect of {raked.kish_deff:.2f}: unequal "
        f"weighting costs the equivalent of {raked.n - raked.n_effective:,.0f} respondents, "
        f"leaving an effective sample of {raked.n_effective:,.0f}. That is the price of "
        "removing bias, and it is built into every standard error below. (Design weights "
        "sum to less than the population because they apply to respondents only, before "
        "the non-response adjustment.)",
        "",
        "## Margins before and after raking",
        "",
        md_table(mg, {c: "{:,.0f}" for c in ("population", "unweighted", "nonresponse", "raked")}),
        "",
        "Unweighted, the respondents over-represent older students and under-represent "
        "international students and those under 20. The non-response adjustment removes most "
        "of the gap; raking removes the rest exactly.",
        "",
        "## One survey: estimates against the truth",
        "",
        "Because the population is simulated, the true values are known.",
        "",
    ]
    est["outcome"] = est.outcome.map(OUT_LABEL)
    est["estimator"] = est.estimator.map(EST_LABEL)
    show = est[["outcome", "estimator", "estimate", "lower", "upper", "truth", "error", "deff",
                "covered"]]
    out += [md_table(show, {"estimate": "{:.3f}", "lower": "{:.3f}", "upper": "{:.3f}",
                            "truth": "{:.3f}", "error": "{:+.3f}", "deff": "{:.2f}"}), ""]
    out += [
        f"For overall satisfaction, the unweighted estimate is "
        f"{100 * sat.loc['unweighted', 'estimate']:.1f}% against a true "
        f"{100 * sat.loc['unweighted', 'truth']:.1f}%. Weighting brings it to "
        f"{100 * sat.loc['raked', 'estimate']:.1f}%, but not all the way. One survey cannot "
        "show whether the remaining gap is chance or bias; the "
        "[Monte Carlo study](montecarlo.md) answers that.",
        "",
        "## Groups",
        "",
        "![Belonging by group](figures/domains.png)",
        "",
    ]
    dom = r["domain_estimates"]
    d = dom[dom.outcome.isin(["overall_agree", "belonging"]) &
            dom.group.isin(["residency", "load", "level"])].copy()
    d["outcome"] = d.outcome.map(OUT_LABEL)
    out += [md_table(d[["outcome", "group", "level", "estimate", "lower", "upper", "truth",
                        "deff"]],
                     {"estimate": "{:.3f}", "lower": "{:.3f}", "upper": "{:.3f}",
                      "truth": "{:.3f}", "deff": "{:.2f}"}), ""]
    out += ["**Gaps between groups**, estimated against true:", "", gap_table(dom), "",
            gap_text(dom), ""]
    out += [
        "## Items",
        "",
        "Share agreeing (agree or strongly agree), final weights.",
        "",
    ]
    it = r["item_agreement"].copy()
    it["text"] = it.outcome.map(ITEM_TEXT)
    out += [md_table(it[["outcome", "text", "estimate", "lower", "upper", "truth"]],
                     {c: "{:.1%}" for c in ("estimate", "lower", "upper", "truth")}), ""]
    return "\n".join(out)


def montecarlo_report(r: dict) -> str:
    mc = r["montecarlo"].copy()
    res = r["results"]
    reps = res["mc_reps"]

    def get(sc, est, out, col):
        x = mc[(mc.scenario == sc) & (mc.estimator == est) & (mc.outcome == out)]
        return float(x[col].iloc[0])

    mar = mc[(mc.scenario == "MAR") & (mc.estimator == "raked")]
    n_out = len(mar)
    n_ok = int(((mar.bias.abs() / mar.bias_mcse) <= 2.0 + 1e-9).sum())
    cov_lo, cov_hi = mar.coverage.min(), mar.coverage.max()
    nr_sup = get("MAR", "nonresponse", "support", "bias")
    b_un = get("MNAR", "unweighted", "belonging", "bias")
    b_rk = get("MNAR", "raked", "belonging", "bias")
    out = ["# Monte Carlo evaluation of the weights", "", NOTE, ""]
    out += [
        "## Why",
        "",
        "A single survey cannot tell chance from bias. Here the population is fixed and "
        f"known, so the whole survey can be repeated: {reps} times, each with a new "
        "stratified sample and new responses, applying every weighting step each time. That "
        "gives each estimator's bias, its true standard error, and how often its 95% "
        "interval contains the truth.",
        "",
        "Two worlds are compared:",
        "",
        "- **MAR** (missing at random): response depends only on characteristics in the "
        "frame (residency, load, age, first year, level, faculty).",
        "- **MNAR** (missing not at random): response also depends on belonging itself, "
        f"at {res['simulation']['response_on_belonging']} on the log-odds scale per standard "
        "deviation. This is the world the simulated survey comes from.",
        "",
        "The average response rate is the same in both.",
        "",
        "## Bias",
        "",
        "![Bias by estimator](figures/montecarlo_bias.png)",
        "",
        "Bars show two Monte Carlo standard errors either side.",
        "",
        "## Interval coverage",
        "",
        "![Coverage](figures/montecarlo_coverage.png)",
        "",
        "## Full results",
        "",
    ]
    mc["estimator"] = mc.estimator.map(EST_LABEL)
    mc["outcome"] = mc.outcome.map(OUT_LABEL)
    out += [md_table(mc[["scenario", "outcome", "estimator", "bias", "bias_mcse", "empirical_se",
                         "mean_se", "rmse", "coverage"]],
                     {"bias": "{:+.4f}", "bias_mcse": "{:.4f}", "empirical_se": "{:.4f}",
                      "mean_se": "{:.4f}", "rmse": "{:.4f}", "coverage": "{:.0%}"}), ""]
    out += [
        "`empirical_se` is the spread of the estimates over replicates; `mean_se` is the "
        "average standard error the survey package reported. They agree closely for the "
        "weighted estimators, so the variance estimation is sound.",
        "",
        "## What this shows",
        "",
        f"1. **Under MAR, the weights work.** After raking, bias is within two Monte Carlo "
        f"standard errors of zero for {n_ok} of {n_out} outcomes and 95% intervals cover the "
        f"truth {cov_lo:.0%} to {cov_hi:.0%} of the time. The non-response step alone leaves "
        f"a small bias in support ({nr_sup:+.4f}, a fraction of one standard error).",
        "2. **Design weights alone can make things worse.** They correct for oversampling but "
        "not for who responds, and the two errors partly cancelled in the unweighted mean.",
        "3. **Raking adds little to bias here** because the propensity model already uses the "
        "same variables. Its value is that the published totals match the population exactly, "
        "and it is robust if the propensity model is misspecified.",
        f"4. **Under MNAR, weighting cannot finish the job.** For belonging, bias falls from "
        f"{b_un:+.3f} unweighted to {b_rk:+.3f} after raking (design weights alone make it "
        f"larger), and intervals almost never cover the truth. No frame variable carries the "
        "missing information. The honest response is to say so: report the result with a "
        "sensitivity analysis, and use follow-up of non-respondents or linked administrative "
        "outcomes to bound the bias.",
        "",
    ]
    return "\n".join(out)


def measurement_report(r: dict) -> str:
    rel = r["reliability"]
    load = r["cfa_loadings"]
    fit = r["results"]["cfa_fit"]
    inv = r["invariance"]
    fc = r["factor_correlations"]
    within = ((load.true >= load.lower) & (load.true <= load.upper)).sum()
    out = ["# Measurement", "", NOTE, ""]
    out += [
        "The questionnaire measures four constructs with four items each, on a five-point "
        "agreement scale. One workload item (W3) is negatively worded.",
        "",
        "## Reliability",
        "",
        md_table(rel, {c: "{:.3f}" for c in rel.columns if c != "construct"}),
        "",
        "Cronbach's alpha with Feldt 95% limits, and ordinal omega from the factor loadings "
        "below (McDonald, 1999). Omega is the better measure when loadings differ, as here.",
        "",
        "## Confirmatory factor analysis",
        "",
        "Four correlated factors, items treated as ordinal, estimated by WLSMV in lavaan "
        "(Rosseel, 2012).",
        "",
        f"Fit: scaled chi-square {fit['chisq.scaled']:.1f} on {fit['df']:.0f} df "
        f"(p = {fit['pvalue.scaled']:.2f}), CFI {fit['cfi.scaled']:.3f}, TLI "
        f"{fit['tli.scaled']:.3f}, RMSEA {fit['rmsea.scaled']:.3f} "
        f"(90% CI {fit['rmsea.ci.lower.scaled']:.3f} to {fit['rmsea.ci.upper.scaled']:.3f}), "
        f"SRMR {fit['srmr']:.3f}.",
        "",
        md_table(load, {c: "{:+.3f}" for c in ("loading", "lower", "upper", "true")}),
        "",
        f"The true loading lies inside the 95% interval for {within} of {len(load)} items, "
        "and the negatively worded item loads negatively, as it should.",
        "",
        "**Read this fit with care.** The data were generated from exactly this model, so a "
        "near-perfect fit is expected. It shows the estimation code recovers known values, "
        "not that the questionnaire is valid. With real responses, the fit indices, the "
        "loadings and any cross-loadings are the evidence for or against the instrument.",
        "",
        "## Factor correlations",
        "",
        md_table(fc, {"est.std": "{:.3f}", "ci.lower": "{:.3f}", "ci.upper": "{:.3f}"}),
        "",
        "## Measurement invariance across residency",
        "",
        "Before comparing domestic and international students, the items must work the same "
        "way in both groups. Three nested models are fitted: free parameters, equal loadings, "
        "then equal loadings and thresholds. A drop in CFI under 0.01 at each step supports "
        "comparison (Cheung and Rensvold, 2002).",
        "",
        md_table(inv, {c: "{:.3f}" for c in inv.columns if c != "model"}),
        "",
        "Invariance holds, again by construction. In a real survey this step can fail, for "
        "example when an item means something different to students from other education "
        "systems, and then group comparisons on that construct are not safe.",
        "",
    ]
    return "\n".join(out)


def comments_report(r: dict) -> str:
    m = r["text_metrics"]
    ks = r["text_k_selection"]
    tp = r["text_topics"]
    sm = r["text_sentiment_methods"].set_index("method")
    prev = r["topic_prevalence"]
    sent = r["results"].get("sentiment", {})
    names = dict(zip(tp.topic, tp.name, strict=True))
    out = ["# Comments", "", NOTE, ""]
    out += [
        f"{m['comments']:,} respondents left a comment. Two questions: what do they write "
        "about, and how do they feel?",
        "",
        "## Topics",
        "",
        "Comments are lower-cased, stop words removed and words stemmed, so that "
        "\"lecture\", \"lectures\" and \"lecturers\" count as one term. Topics come from "
        "non-negative matrix factorisation of the TF-IDF matrix (Lee and Seung, 1999).",
        "",
        "**Choosing the number of topics.** Each k from 4 to 10 is refitted on 20 random "
        "80% subsets of the comments; stability is the average overlap of matched topics' top "
        "terms (Greene et al., 2014). Topic coherence (NPMI) is shown too. The rule: the "
        "largest k whose stability is within 0.05 of the best, since a topic split in two can "
        "be merged by a reader but two topics merged into one cannot be separated.",
        "",
        md_table(ks.rename(columns={"ari_vs_truth": "agreement with truth (ARI)"}),
                 {"stability": "{:.3f}", "npmi": "{:.3f}",
                  "agreement with truth (ARI)": "{:.3f}"}),
        "",
        f"The rule chose k = {m['k']}. The last column uses the true labels, which played no "
        "part in the choice. It shows that no criterion would have found the true number of "
        f"topics ({m['true_topics']}) for certain, and that nearby choices recover the topics "
        "about equally well. Choosing k is a judgement, and the table makes it a visible one.",
        "",
        md_table(tp[["name", "top_words", "comments", "main_true_topic", "purity"]],
                 {"purity": "{:.0%}"}),
        "",
        f"Overall purity is {m['purity']:.0%}: that share of comments sit in a topic whose "
        "majority true topic is their own. Belonging splits into two topics, one about "
        "community and welcome and one about friends. Most errors are comments that mix two "
        "topics.",
        "",
        "## Weighted topic prevalence",
        "",
        "Commenters are not a random subset of respondents, so topic shares are estimated "
        "with the survey weights, among those who commented.",
        "",
        "![Topics](figures/topics.png)",
        "",
    ]
    pv = prev[prev.group != "all"].copy()
    pv["topic"] = pv.outcome.map(names)
    pv = pv.pivot_table(index="topic", columns="level", values="estimate").reset_index()
    out += [md_table(pv, {c: "{:.1%}" for c in pv.columns if c != "topic"}), ""]
    out += [
        "## Sentiment",
        "",
        "Two measures are compared:",
        "",
        "- **Lexicon**: VADER, a rule-based scorer for short informal text (Hutto and Gilbert, "
        "2014).",
        "- **Survey-trained**: a logistic regression on the comment text, trained to predict "
        "whether the student agreed they were satisfied overall. Predictions are cross-fitted "
        "over five folds, so no comment is scored by a model that saw its own rating.",
        "",
        md_table(sm.reset_index(),
                 {c: "{:.3f}" for c in sm.columns if c != "spearman_p"} | {"spearman_p": "{:.1e}"}),
        "",
        f"Against the true tone of each comment, the survey-trained score reaches an AUC of "
        f"{sm.loc['survey', 'auc_true_tone']:.2f}, against "
        f"{sm.loc['lexicon', 'auc_true_tone']:.2f} for the lexicon. A general lexicon "
        "misses how students express problems (\"the workload all falls due in the same "
        "week\" has no negative word in it). The survey's own ratings are a free source of "
        "labels, and using them is the better default for survey comments.",
        "",
        "![Sentiment by rating](figures/sentiment_by_rating.png)",
        "",
    ]
    if sent:
        out += [
            f"The weighted mean sentiment among commenters, on the measure used, is "
            f"{sent['estimate']:+.3f} (95% CI {sent['lower']:+.3f} to {sent['upper']:+.3f}).",
            "",
        ]
    out += [
        "## Limits",
        "",
        "Simulated comments are cleaner than real ones: no spelling errors, sarcasm, other "
        "languages or very long answers. On real comments, expect lower purity and use the "
        "same checks, with a hand-coded sample of a few hundred comments standing in for the "
        "true labels.",
        "",
    ]
    return "\n".join(out)


def write_all(root: Path) -> list[Path]:
    r = _load(root)
    rep = root / "reports"
    fig = rep / "figures"
    fig.mkdir(parents=True, exist_ok=True)
    names = dict(zip(r["text_topics"].topic, r["text_topics"].name, strict=True))
    plots.response_rates(r["response_rates"], fig / "response_rates.png")
    plots.montecarlo_bias(r["montecarlo"], fig / "montecarlo_bias.png")
    plots.montecarlo_coverage(r["montecarlo"], fig / "montecarlo_coverage.png")
    plots.domains(r["domain_estimates"], fig / "domains.png")
    plots.topics(r["topic_prevalence"], names, fig / "topics.png")
    plots.sentiment_by_rating(r["text_sentiment_by_rating"], fig / "sentiment_by_rating.png")
    texts = {
        "weighting.md": weighting_report(r),
        "montecarlo.md": montecarlo_report(r),
        "measurement.md": measurement_report(r),
        "comments.md": comments_report(r),
    }
    paths = []
    for name, text in texts.items():
        p = rep / name
        p.write_text(text + "\n")
        paths.append(p)
    return paths + sorted(fig.glob("*.png"))
