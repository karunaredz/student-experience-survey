"""Figures for the reports. Plain, labelled and readable in greyscale."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

BLUE, ORANGE, GREY = "#2b6cb0", "#c05621", "#718096"
ESTIMATORS = ["unweighted", "design", "nonresponse", "raked"]
EST_LABEL = {
    "unweighted": "Unweighted",
    "design": "Design weights",
    "nonresponse": "+ non-response",
    "raked": "+ raking",
}
OUT_LABEL = {
    "overall_agree": "Satisfied overall (share)",
    "teaching": "Teaching",
    "support": "Support",
    "belonging": "Belonging",
    "workload": "Workload",
}


def _style(ax, title):
    ax.set_title(title, loc="left", fontsize=11)
    ax.spines[["top", "right"]].set_visible(False)


def response_rates(rates: pd.DataFrame, path: Path):
    d = rates[rates.variable.isin(["residency", "load", "age_group", "first_year"])].copy()
    d["label"] = d.variable.str.replace("_", " ") + ": " + d.level.astype(str)
    fig, ax = plt.subplots(figsize=(7, 4.2))
    ax.barh(d.label, 100 * d.response_rate, color=BLUE)
    ax.axvline(100 * rates.response_rate.mean(), color=GREY, ls="--", lw=1)
    ax.invert_yaxis()
    ax.set_xlabel("Response rate (%)")
    _style(ax, "Who responded")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def montecarlo_bias(mc: pd.DataFrame, path: Path):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), sharey=True)
    outcomes = [o for o in OUT_LABEL if o != "overall_agree"]
    for ax, sc in zip(axes, ["MAR", "MNAR"], strict=True):
        d = mc[(mc.scenario == sc) & mc.outcome.isin(outcomes)]
        for j, est in enumerate(ESTIMATORS):
            g = d[d.estimator == est].set_index("outcome").loc[outcomes]
            y = np.arange(len(outcomes)) + (j - 1.5) * 0.18
            ax.errorbar(g.bias, y, xerr=2 * g.bias_mcse, fmt="o", ms=5, capsize=2,
                        label=EST_LABEL[est])
        ax.axvline(0, color="black", lw=1)
        ax.set_yticks(range(len(outcomes)))
        ax.set_yticklabels([OUT_LABEL[o] for o in outcomes])
        ax.set_xlabel("Bias of the mean score (1 to 5 scale)")
        title = ("Response depends on known characteristics (MAR)" if sc == "MAR"
                 else "Response also depends on belonging (MNAR)")
        _style(ax, title)
    axes[0].invert_yaxis()
    axes[1].legend(frameon=False, fontsize=8, loc="lower right")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def montecarlo_coverage(mc: pd.DataFrame, path: Path):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
    outcomes = list(OUT_LABEL)
    width = 0.2
    for ax, sc in zip(axes, ["MAR", "MNAR"], strict=True):
        d = mc[mc.scenario == sc]
        for j, est in enumerate(ESTIMATORS):
            g = d[d.estimator == est].set_index("outcome").loc[outcomes]
            ax.bar(np.arange(len(outcomes)) + (j - 1.5) * width, 100 * g.coverage, width,
                   label=EST_LABEL[est])
        ax.axhline(95, color="black", lw=1, ls="--")
        ax.set_xticks(range(len(outcomes)))
        ax.set_xticklabels([OUT_LABEL[o].replace(" (share)", "") for o in outcomes],
                           rotation=20, ha="right")
        ax.set_ylim(0, 100)
        ax.set_ylabel("Coverage of 95% intervals (%)")
        _style(ax, sc)
    axes[0].legend(frameon=False, fontsize=8, loc="lower left")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def domains(dom: pd.DataFrame, path: Path):
    d = dom[(dom.outcome == "belonging") & dom.group.isin(["residency", "load", "level"])]
    d = d.assign(label=d.group + ": " + d.level)
    fig, ax = plt.subplots(figsize=(7, 3.6))
    y = np.arange(len(d))
    ax.errorbar(d.estimate, y, xerr=[d.estimate - d.lower, d.upper - d.estimate], fmt="o",
                color=BLUE, capsize=3, label="Weighted estimate, 95% CI")
    ax.plot(d.truth, y, "x", color=ORANGE, ms=8, label="True population value")
    ax.set_yticks(y)
    ax.set_yticklabels(d.label)
    ax.invert_yaxis()
    ax.set_xlabel("Mean belonging score (1 to 5)")
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    _style(ax, "Belonging by group, final weights")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def topics(tp: pd.DataFrame, names: dict, path: Path):
    d = tp[tp.group == "all"].copy()
    d["name"] = d.outcome.map(names)
    d = d.sort_values("estimate")
    fig, ax = plt.subplots(figsize=(7, 3.8))
    y = np.arange(len(d))
    err = [100 * (d.estimate - d.lower), 100 * (d.upper - d.estimate)]
    ax.errorbar(100 * d.estimate, y, xerr=err, fmt="o", color=BLUE, capsize=3)
    ax.set_yticks(y)
    ax.set_yticklabels(d.name)
    ax.set_xlabel("Share of comments (%), weighted, 95% CI")
    _style(ax, "What students wrote about")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def sentiment_by_rating(sr: pd.DataFrame, path: Path):
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    ax.plot(sr.overall, sr.survey, "o-", color=BLUE, lw=2, label="Trained on survey ratings")
    ax.plot(sr.overall, sr.lexicon, "s--", color=ORANGE, lw=2, label="VADER lexicon")
    ax.set_xticks([1, 2, 3, 4, 5])
    ax.set_xticklabels(["Strongly\ndisagree", "Disagree", "Neutral", "Agree", "Strongly\nagree"])
    ax.set_xlabel("Overall satisfaction rating")
    ax.set_ylabel("Mean comment sentiment (-1 to 1)")
    ax.legend(frameon=False, fontsize=9)
    _style(ax, "Comment sentiment by the student's own rating")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
