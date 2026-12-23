import json

import numpy as np
import pandas as pd
import pytest

from sesurvey.simulate import (
    CONSTRUCTS,
    ITEMS,
    REVERSED,
    SimConfig,
    construct_scores,
    simulate,
)

SMALL = SimConfig(population=4000, invite_per_stratum=120)


@pytest.fixture(scope="module")
def sim(tmp_path_factory):
    out = tmp_path_factory.mktemp("data")
    meta = simulate(out, SMALL)
    return out, meta


def test_files_and_counts(sim):
    out, meta = sim
    for f in ("frame.csv", "population_truth.csv", "sample.csv", "comments.csv",
              "comments_truth.csv", "totals.json", "simulation.json"):
        assert (out / f).exists()
    s = pd.read_csv(out / "sample.csv")
    assert meta["invited"] == len(s)
    assert meta["respondents"] == int(s["responded"].sum())
    assert 0.2 < meta["response_rate"] < 0.42


def test_stratified_sample_sizes(sim):
    out, _ = sim
    s = pd.read_csv(out / "sample.csv")
    totals = json.loads((out / "totals.json").read_text())
    for stratum, n in s.groupby("stratum").size().items():
        assert n == min(SMALL.invite_per_stratum, totals["stratum"][stratum])
    assert sum(totals["stratum"].values()) == SMALL.population


def test_answers_only_for_respondents(sim):
    out, _ = sim
    s = pd.read_csv(out / "sample.csv")
    assert s.loc[~s["responded"], "T1"].isna().all()
    assert s.loc[s["responded"], "T1"].between(1, 5).all()


def test_reversed_item_runs_against_its_construct(sim):
    out, _ = sim
    p = pd.read_csv(out / "population_truth.csv")
    assert np.corrcoef(p["W3"], p["lat_workload"])[0, 1] < -0.3
    assert np.corrcoef(p["W1"], p["lat_workload"])[0, 1] > 0.3


def test_response_depends_on_belonging(sim):
    out, _ = sim
    p = pd.read_csv(out / "population_truth.csv")
    assert np.corrcoef(p["p_respond"], p["lat_belonging"])[0, 1] > 0


def test_comments_belong_to_respondents(sim):
    out, _ = sim
    s = pd.read_csv(out / "sample.csv")
    c = pd.read_csv(out / "comments.csv")
    t = pd.read_csv(out / "comments_truth.csv")
    assert set(c["student_id"]) <= set(s.loc[s["responded"], "student_id"])
    assert list(c["student_id"]) == list(t["student_id"])
    assert set(t["tone"]) <= {"pos", "neg"}


def test_same_seed_same_data(tmp_path):
    a = simulate(tmp_path / "a", SMALL)
    b = simulate(tmp_path / "b", SMALL)
    assert a == b
    pd.testing.assert_frame_equal(pd.read_csv(tmp_path / "a" / "comments.csv"),
                                  pd.read_csv(tmp_path / "b" / "comments.csv"))


def test_construct_scores_flip_reversed_item():
    row = {i: 5 for c in CONSTRUCTS for i in ITEMS[c]}
    row.update({r: 1 for r in REVERSED})
    sc = construct_scores(pd.DataFrame([row]))
    assert (sc.iloc[0] == 5).all()
