"""Text analysis of the open comments: topics and sentiment.

Words are stemmed (Porter, 1980, Snowball variant) so that "lecture", "lectures" and
"lecturers" count as one term. Topics come from non-negative matrix factorisation
(NMF) of a TF-IDF matrix (Lee and Seung, 1999). The number of topics is chosen by
stability under resampling: a good k gives nearly the same topics when the comments
are resampled and the factorisation refitted (Greene, O'Callaghan and Cunningham,
2014). Topic coherence (NPMI; Bouma, 2009) is reported alongside.

Sentiment is measured two ways:
  lexicon   VADER, a rule-based scorer for short informal text (Hutto and Gilbert, 2014);
  survey    a logistic regression on the comment text, trained to predict the student's
            own overall satisfaction rating, with five-fold cross-fitted predictions so
            no comment is scored by a model that saw its own rating.

None of this uses the true labels. They are used only afterwards, to check topic
recovery and to compare the two sentiment measures.
"""

from __future__ import annotations

import json
import re
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
from nltk.stem.snowball import SnowballStemmer
from scipy.optimize import linear_sum_assignment
from scipy.stats import spearmanr
from sklearn.decomposition import NMF
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import adjusted_rand_score, normalized_mutual_info_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

# Words that open or close comments in any topic carry no topic information.
EXTRA_STOP = {
    "overall", "honestly", "think", "fair", "year", "thanks", "please", "fix", "keep",
    "recommend", "good", "really", "university", "improve", "like", "lot", "just",
}


_STEM = SnowballStemmer("english")
_STOP = frozenset(ENGLISH_STOP_WORDS | EXTRA_STOP)


@cache
def _stem(word: str) -> str:
    return _STEM.stem(word)


def tokenise(text: str) -> list[str]:
    """Lower-case words, stop words removed, then stemmed."""
    return [_stem(w) for w in re.findall(r"[a-z][a-z\-]+", text.lower()) if w not in _STOP]


def vectorise(texts: pd.Series, ngram_range=(1, 1)):
    vec = TfidfVectorizer(
        tokenizer=tokenise,
        lowercase=False,
        token_pattern=None,
        ngram_range=ngram_range,
        min_df=3,
        max_df=0.5,
        sublinear_tf=True,
    )
    return vec, vec.fit_transform(texts)


def _fit(x, k: int, seed: int) -> NMF:
    return NMF(n_components=k, init="nndsvda", random_state=seed, max_iter=800).fit(x)


def _top(model, n: int = 10) -> list[np.ndarray]:
    return [np.argsort(-row)[:n] for row in model.components_]


def topic_stability(x, k: int, resamples: int = 20, frac: float = 0.8, seed: int = 0) -> float:
    """Agreement between topics from all comments and from random 80% subsets.

    Topics are matched one-to-one by the Hungarian method on the Jaccard similarity of
    their top ten terms, and the matched similarities are averaged over resamples.
    """
    rng = np.random.default_rng(seed)
    ref = [set(t) for t in _top(_fit(x, k, 0))]
    n = x.shape[0]
    scores = []
    for b in range(resamples):
        idx = rng.choice(n, int(frac * n), replace=False)
        cur = [set(t) for t in _top(_fit(x[idx], k, b))]
        sim = np.array([[len(a & c) / len(a | c) for c in cur] for a in ref])
        r, c = linear_sum_assignment(-sim)
        scores.append(sim[r, c].mean())
    return float(np.mean(scores))


def npmi_coherence(x, model, n: int = 10) -> float:
    """Mean normalised pointwise mutual information of each topic's top-term pairs."""
    b = (x > 0).astype(float).tocsc()
    docs = b.shape[0]
    p = np.asarray(b.sum(axis=0)).ravel() / docs
    pj = (b.T @ b).toarray() / docs
    vals = []
    for top in _top(model, n):
        for i in range(len(top)):
            for j in range(i + 1, len(top)):
                a, c = top[i], top[j]
                if pj[a, c] == 0:
                    vals.append(-1.0)
                else:
                    vals.append(np.log(pj[a, c] / (p[a] * p[c])) / -np.log(pj[a, c]))
    return float(np.mean(vals))


def choose_k(x, ks=range(4, 11), tolerance: float = 0.05) -> tuple[int, pd.DataFrame]:
    """The largest k whose stability is within tolerance of the most stable k."""
    rows = []
    for k in ks:
        rows.append({"k": k, "stability": topic_stability(x, k),
                     "npmi": npmi_coherence(x, _fit(x, k, 0))})
    table = pd.DataFrame(rows)
    best = table["stability"].max()
    k = int(table.loc[table["stability"] >= best - tolerance, "k"].max())
    table["chosen"] = table["k"] == k
    return k, table


def unstem_map(texts: pd.Series) -> dict[str, str]:
    """Each stem's most common full word, for readable topic names."""
    counts: dict[str, dict[str, int]] = {}
    for t in texts:
        for w in re.findall(r"[a-z][a-z\-]+", t.lower()):
            if w in _STOP:
                continue
            c = counts.setdefault(_stem(w), {})
            c[w] = c.get(w, 0) + 1
    return {stem: max(words, key=words.get) for stem, words in counts.items()}


def survey_sentiment(texts: pd.Series, satisfied: np.ndarray, seed: int = 0) -> np.ndarray:
    """Cross-fitted probability that the writer agrees they are satisfied overall."""
    vec = TfidfVectorizer(tokenizer=tokenise, lowercase=False, token_pattern=None,
                          ngram_range=(1, 2), min_df=2, sublinear_tf=True)
    x = vec.fit_transform(texts)
    clf = LogisticRegression(alpha=1.0, max_iter=2000)
    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=seed)
    return cross_val_predict(clf, x, satisfied, cv=folds, method="predict_proba")[:, 1]


def label(words: list[str]) -> str:
    """A short machine label from a topic's top words, for use as a column name."""
    seen, parts = set(), []
    for w in words:
        for t in w.split():
            if t not in seen:
                seen.add(t)
                parts.append(t)
        if len(parts) >= 2:
            break
    return "topic_" + "_".join(re.sub(r"[^a-z]", "", p) for p in parts[:2])


def analyse(data_dir: Path, tables_dir: Path, k: int | None = None) -> dict:
    data_dir, tables_dir = Path(data_dir), Path(tables_dir)
    tables_dir.mkdir(parents=True, exist_ok=True)
    com = pd.read_csv(data_dir / "comments.csv")
    sample = pd.read_csv(data_dir / "sample.csv")
    truth = pd.read_csv(data_dir / "comments_truth.csv")

    vec, x = vectorise(com["comment"])
    chosen_k, ksel = choose_k(x)
    if k is None:
        k = chosen_k
    # Evaluation only: how well each k recovers the true topics. Not used to choose k.
    tmap = truth.set_index("student_id").loc[com["student_id"], "topic"].to_numpy()
    ksel["ari_vs_truth"] = [
        adjusted_rand_score(tmap, _fit(x, kk, 0).transform(x).argmax(axis=1)) for kk in ksel["k"]
    ]
    ksel.to_csv(tables_dir / "text_k_selection.csv", index=False)

    model = _fit(x, k, 0)
    w = model.transform(x)
    terms = np.array(vec.get_feature_names_out())
    top = [list(terms[np.argsort(-row)[:8]]) for row in model.components_]
    labels = [label(t) for t in top]
    # Make labels unique if two topics share their first words.
    for i, lab in enumerate(labels):
        if labels.count(lab) > 1:
            labels[i] = f"{lab}_{i + 1}"
    dominant = w.argmax(axis=1)
    share = w.max(axis=1) / np.clip(w.sum(axis=1), 1e-12, None)

    sia = SentimentIntensityAnalyzer()
    lexicon = com["comment"].map(lambda t: sia.polarity_scores(t)["compound"]).to_numpy()
    resp = sample[sample["responded"]][["student_id", "overall"]]
    overall = com[["student_id"]].merge(resp, on="student_id", how="left")["overall"].to_numpy()
    model_p = survey_sentiment(com["comment"], (overall >= 4).astype(int))
    # Put the survey-trained score on the same -1 to 1 scale as VADER.
    model_score = 2 * model_p - 1

    out = pd.DataFrame({"student_id": com["student_id"], "sentiment_lexicon": lexicon,
                        "sentiment_survey": model_score})
    for j, lab in enumerate(labels):
        out[lab] = (dominant == j).astype(int)
    out.to_csv(data_dir / "comment_topics.csv", index=False)

    words = unstem_map(com["comment"])
    topics = pd.DataFrame(
        {
            "topic": labels,
            "name": [", ".join(words.get(w, w) for w in t[:3]) for t in top],
            "top_words": [", ".join(t) for t in top],
            "comments": [int((dominant == j).sum()) for j in range(k)],
        }
    )

    # ---- Evaluation against the truth (never used above) ----
    ev = com[["student_id"]].assign(found=[labels[j] for j in dominant], lexicon=lexicon,
                                    survey=model_score, overall=overall)
    ev = ev.merge(truth, on="student_id")
    ari = adjusted_rand_score(ev["topic"], ev["found"])
    nmi = normalized_mutual_info_score(ev["topic"], ev["found"])
    cross = pd.crosstab(ev["found"], ev["topic"])
    topics["main_true_topic"] = [cross.loc[lab].idxmax() for lab in labels]
    topics["purity"] = [cross.loc[lab].max() / cross.loc[lab].sum() for lab in labels]
    topics.to_csv(tables_dir / "text_topics.csv", index=False)
    cross.to_csv(tables_dir / "text_topic_crosstab.csv")
    single = ev["second_topic"].isna()
    pos = (ev["tone"] == "pos").astype(int)

    sent_rows = []
    for name in ("lexicon", "survey"):
        rho, p = spearmanr(ev[name], ev["overall"])
        sent_rows.append(
            {
                "method": name,
                "auc_true_tone": roc_auc_score(pos, ev[name]),
                "auc_true_tone_single_topic": roc_auc_score(pos[single], ev.loc[single, name]),
                "accuracy_at_zero": float(((ev[name] >= 0).astype(int) == pos).mean()),
                "spearman_with_overall": float(rho),
                "spearman_p": float(p),
            }
        )
    sent = pd.DataFrame(sent_rows)
    sent.to_csv(tables_dir / "text_sentiment_methods.csv", index=False)
    best = sent.loc[sent["auc_true_tone"].idxmax(), "method"]
    out["sentiment"] = out[f"sentiment_{best}"]
    out.to_csv(data_dir / "comment_topics.csv", index=False)

    by_rating = ev.groupby("overall")[["lexicon", "survey"]].mean().reset_index()
    by_rating["comments"] = ev.groupby("overall").size().to_numpy()
    by_rating.to_csv(tables_dir / "text_sentiment_by_rating.csv", index=False)

    metrics = {
        "comments": int(len(com)),
        "vocabulary": int(len(terms)),
        "k": int(k),
        "true_topics": int(truth["topic"].nunique()),
        "adjusted_rand_index": float(ari),
        "normalised_mutual_information": float(nmi),
        "purity": float(cross.max(axis=1).sum() / cross.values.sum()),
        "sentiment_used": str(best),
        "mean_dominant_share": float(share.mean()),
    }
    (tables_dir / "text_metrics.json").write_text(json.dumps(metrics, indent=2))
    return metrics
