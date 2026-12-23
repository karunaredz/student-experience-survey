"""Simulate The University: its student population, a stratified survey and its comments.

The simulation is a data-generating model with every assumption written down here, so
the true population values are known. That is what lets the repository measure how
well each weighting step recovers them, which no real survey can do.

Structure
---------
1. A population frame of students with the auxiliary variables a university holds:
   faculty, level, residency, study load, age group and first-year status.
2. Four latent experience constructs (teaching, support, belonging, workload), which
   differ by group and are correlated with each other.
3. Sixteen five-point Likert items, four per construct, from an ordinal factor model.
   One workload item is negatively worded.
4. An overall satisfaction item driven by the four constructs.
5. A stratified invitation sample (faculty by level, equal allocation, so small
   strata are oversampled) and a response process that depends on the auxiliaries
   and, partly, on belonging itself. The last part is deliberate: weighting on
   auxiliaries cannot fully remove it, and the analysis shows how much remains.
6. Free-text comments from respondents, whose topic and tone follow their own
   construct scores.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from . import comments as comment_text

CONSTRUCTS = ("teaching", "support", "belonging", "workload")
ITEMS = {
    "teaching": ("T1", "T2", "T3", "T4"),
    "support": ("S1", "S2", "S3", "S4"),
    "belonging": ("B1", "B2", "B3", "B4"),
    "workload": ("W1", "W2", "W3", "W4"),
}
REVERSED = ("W3",)
ITEM_TEXT = {
    "T1": "Staff explain things clearly.",
    "T2": "Staff make the subject interesting.",
    "T3": "I receive helpful feedback on my work.",
    "T4": "Assessment tasks are clearly explained.",
    "S1": "I can get help from staff when I need it.",
    "S2": "Student support services meet my needs.",
    "S3": "I know where to go for help with my studies.",
    "S4": "Library and online resources support my learning.",
    "B1": "I feel part of a community of students.",
    "B2": "I have other students I can study with.",
    "B3": "I feel welcome at The University.",
    "B4": "I feel I belong here.",
    "W1": "I can keep up with the workload.",
    "W2": "Deadlines are spread out reasonably.",
    "W3": "The workload is unmanageable.",
    "W4": "I have enough time to study well.",
    "overall": "Overall, I am satisfied with my experience at The University.",
}
SCALE = ("Strongly disagree", "Disagree", "Neutral", "Agree", "Strongly agree")

FACULTIES = {
    "Arts": 0.19,
    "Business": 0.18,
    "Education": 0.08,
    "Engineering": 0.15,
    "Health": 0.17,
    "Science": 0.23,
}
PG_SHARE = {
    "Arts": 0.18, "Business": 0.28, "Education": 0.35,
    "Engineering": 0.20, "Health": 0.22, "Science": 0.17,
}


@dataclass(frozen=True)
class SimConfig:
    seed: int = 20261223
    population: int = 32_000
    invite_per_stratum: int = 800
    target_response_rate: float = 0.30
    # Strength of the dependence of response on belonging (log-odds per SD).
    response_on_belonging: float = 0.15
    loadings: dict = field(
        default_factory=lambda: {
            "teaching": (0.82, 0.76, 0.68, 0.72),
            "support": (0.78, 0.70, 0.66, 0.60),
            "belonging": (0.80, 0.70, 0.78, 0.86),
            "workload": (0.80, 0.66, 0.72, 0.78),
        }
    )
    # Thresholds on the standardised item scale; more mass above zero, as in real
    # student surveys where most responses agree.
    thresholds: tuple = (-1.75, -0.95, -0.15, 1.05)


CORRELATION = np.array(
    [
        [1.00, 0.55, 0.40, 0.35],
        [0.55, 1.00, 0.45, 0.30],
        [0.40, 0.45, 1.00, 0.30],
        [0.35, 0.30, 0.30, 1.00],
    ]
)


def _frame(rng: np.random.Generator, n: int) -> pd.DataFrame:
    fac = rng.choice(list(FACULTIES), size=n, p=list(FACULTIES.values()))
    pg = rng.random(n) < np.vectorize(PG_SHARE.get)(fac)
    level = np.where(pg, "PG", "UG")

    intl_p = np.where(pg, 0.26, 0.13) + np.where(np.isin(fac, ["Business", "Engineering"]), 0.08, 0)
    residency = np.where(rng.random(n) < intl_p, "International", "Domestic")

    pt_p = np.where(pg, 0.42, 0.18) + np.where(fac == "Education", 0.15, 0)
    pt_p = np.where(residency == "International", pt_p * 0.3, pt_p)  # visa study rules
    load = np.where(rng.random(n) < pt_p, "Part-time", "Full-time")

    age = np.empty(n, dtype=object)
    for i in range(n):
        if level[i] == "UG" and load[i] == "Full-time":
            p = (0.45, 0.45, 0.07, 0.03)
        elif level[i] == "UG":
            p = (0.08, 0.32, 0.35, 0.25)
        elif load[i] == "Full-time":
            p = (0.0, 0.48, 0.40, 0.12)
        else:
            p = (0.0, 0.15, 0.45, 0.40)
        age[i] = rng.choice(["Under 20", "20-24", "25-34", "35+"], p=p)

    first_year = (level == "UG") & (rng.random(n) < np.where(age == "Under 20", 0.70, 0.18))
    df = pd.DataFrame(
        {
            "student_id": np.arange(1, n + 1),
            "faculty": fac,
            "level": level,
            "residency": residency,
            "load": load,
            "age_group": age.astype(str),
            "first_year": first_year,
        }
    )
    df["stratum"] = df["faculty"] + " " + df["level"]
    return df


def _latent(rng, df: pd.DataFrame) -> pd.DataFrame:
    n = len(df)
    z = rng.multivariate_normal(np.zeros(4), CORRELATION, size=n)
    intl = (df.residency == "International").to_numpy()
    pt = (df.load == "Part-time").to_numpy()
    pg = (df.level == "PG").to_numpy()
    fy = df.first_year.to_numpy()
    older = (df.age_group == "35+").to_numpy()
    fac = df.faculty.to_numpy()

    teach_fac = {"Arts": 0.15, "Business": -0.10, "Education": 0.20,
                 "Engineering": -0.15, "Health": 0.10, "Science": 0.0}
    work_fac = {"Arts": 0.10, "Business": 0.05, "Education": 0.0,
                "Engineering": -0.30, "Health": -0.25, "Science": -0.05}
    mu = np.column_stack(
        [
            np.vectorize(teach_fac.get)(fac) + 0.10 * pg + 0.15 * older,
            -0.25 * intl - 0.20 * fy - 0.15 * pt,
            -0.35 * intl - 0.45 * pt - 0.20 * older - 0.10 * fy - 0.15 * pg,
            np.vectorize(work_fac.get)(fac) - 0.20 * pt - 0.10 * pg,
        ]
    )
    lat = mu + z
    return pd.DataFrame(lat, columns=[f"lat_{c}" for c in CONSTRUCTS], index=df.index)


def _ordinal(z: np.ndarray, thresholds) -> np.ndarray:
    return np.searchsorted(np.asarray(thresholds), z) + 1


def _items(rng, lat: pd.DataFrame, cfg: SimConfig) -> pd.DataFrame:
    out = {}
    for c in CONSTRUCTS:
        for item, lam in zip(ITEMS[c], cfg.loadings[c], strict=True):
            star = lam * lat[f"lat_{c}"].to_numpy() + np.sqrt(1 - lam**2) * rng.normal(
                size=len(lat)
            )
            cat = _ordinal(star, cfg.thresholds)
            # A negatively worded item is answered on the flipped scale: students with a
            # manageable workload disagree that it is unmanageable.
            out[item] = 6 - cat if item in REVERSED else cat
    w = np.array([0.35, 0.25, 0.25, 0.20])
    signal = lat.to_numpy() @ w
    star = signal / signal.std() * 0.80 + 0.60 * rng.normal(size=len(lat))
    out["overall"] = _ordinal(star, (-1.85, -1.05, -0.30, 0.90))
    return pd.DataFrame(out, index=lat.index)


def _response_propensity(df: pd.DataFrame, lat: pd.DataFrame, cfg: SimConfig) -> np.ndarray:
    eta = (
        0.45 * (df.age_group == "35+")
        + 0.20 * (df.age_group == "25-34")
        - 0.75 * (df.residency == "International")
        - 0.85 * (df.load == "Part-time")
        - 0.35 * df.first_year
        + 0.15 * (df.level == "PG")
        + 0.20 * (df.faculty == "Health")
        - 0.20 * (df.faculty == "Engineering")
        + cfg.response_on_belonging * lat["lat_belonging"]
    ).to_numpy(dtype=float)
    # Solve for the intercept that gives the target average response rate.
    lo, hi = -6.0, 6.0
    for _ in range(60):
        mid = (lo + hi) / 2
        rate = np.mean(1 / (1 + np.exp(-(mid + eta))))
        lo, hi = (mid, hi) if rate < cfg.target_response_rate else (lo, mid)
    return 1 / (1 + np.exp(-((lo + hi) / 2 + eta)))


def construct_scores(items: pd.DataFrame) -> pd.DataFrame:
    """Mean of each construct's four items on the 1 to 5 scale, reversed items flipped."""
    out = {}
    for c in CONSTRUCTS:
        cols = []
        for i in ITEMS[c]:
            cols.append(6 - items[i] if i in REVERSED else items[i])
        out[c] = pd.concat(cols, axis=1).mean(axis=1)
    return pd.DataFrame(out, index=items.index)


def stratified_sample(rng, frame: pd.DataFrame, per_stratum: int) -> pd.DataFrame:
    """Simple random sample without replacement of per_stratum students in each stratum."""
    parts = []
    for _, g in frame.groupby("stratum", sort=True):
        k = min(per_stratum, len(g))
        parts.append(g.iloc[rng.choice(len(g), size=k, replace=False)])
    return pd.concat(parts).sort_values("student_id")


def simulate(out_dir: Path, cfg: SimConfig = SimConfig()) -> dict:
    rng = np.random.default_rng(cfg.seed)
    frame = _frame(rng, cfg.population)
    lat = _latent(rng, frame)
    items = _items(rng, lat, cfg)
    scores = construct_scores(items)
    p_resp = _response_propensity(frame, lat, cfg)

    population = pd.concat([frame, lat, items, scores.add_prefix("score_")], axis=1)
    population["p_respond"] = p_resp

    invited = stratified_sample(rng, frame, cfg.invite_per_stratum)
    responded = rng.random(len(invited)) < population.loc[invited.index, "p_respond"].to_numpy()
    sample = invited.copy()
    sample["responded"] = responded
    answers = items.loc[invited.index].where(np.repeat(responded[:, None], items.shape[1], axis=1))
    sample = pd.concat([sample, answers.astype("Int64")], axis=1)

    resp_idx = invited.index[responded]
    com, com_truth = comment_text.generate(rng, population.loc[resp_idx])

    totals = {
        "N": int(len(frame)),
        "stratum": frame.stratum.value_counts().sort_index().to_dict(),
        "residency": frame.residency.value_counts().sort_index().to_dict(),
        "load": frame.load.value_counts().sort_index().to_dict(),
        "age_group": frame.age_group.value_counts().sort_index().to_dict(),
    }

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    frame.to_csv(out_dir / "frame.csv", index=False)
    population.to_csv(out_dir / "population_truth.csv", index=False)
    sample.to_csv(out_dir / "sample.csv", index=False)
    com.to_csv(out_dir / "comments.csv", index=False)
    com_truth.to_csv(out_dir / "comments_truth.csv", index=False)
    (out_dir / "totals.json").write_text(json.dumps(totals, indent=2))
    meta = {
        "seed": cfg.seed,
        "population": int(len(frame)),
        "invited": int(len(invited)),
        "respondents": int(responded.sum()),
        "response_rate": float(responded.mean()),
        "comments": int(len(com)),
        "response_on_belonging": cfg.response_on_belonging,
    }
    (out_dir / "simulation.json").write_text(json.dumps(meta, indent=2))
    return meta
