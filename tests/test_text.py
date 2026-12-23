import numpy as np
import pandas as pd
import pytest

from sesurvey.report import md_table
from sesurvey.simulate import SimConfig, simulate
from sesurvey.text import (
    analyse,
    choose_k,
    label,
    survey_sentiment,
    tokenise,
    unstem_map,
    vectorise,
)


def test_tokenise_stems_and_drops_stop_words():
    toks = tokenise("The lecturers explained the lectures, and the lecture was great!")
    assert "the" not in toks
    assert len({t for t in toks if t.startswith("lectur")}) == 1


def test_unstem_map_picks_common_word():
    m = unstem_map(pd.Series(["lectures lectures lecture", "lectures"]))
    assert m[tokenise("lectures")[0]] == "lectures"


def test_label_is_a_safe_column_name():
    assert label(["help", "support", "advis"]) == "topic_help_support"


@pytest.fixture(scope="module")
def corpus():
    topics = {
        "workload": "the workload deadlines assignments heavy week",
        "library": "the library study spaces campus quiet wifi",
        "friends": "friends community belong welcome clubs people",
    }
    rng = np.random.default_rng(0)
    rows = []
    for name, words in topics.items():
        w = words.split()
        for _ in range(60):
            rows.append((name, " ".join(rng.choice(w, size=6))))
    return pd.DataFrame(rows, columns=["topic", "text"])


def test_choose_k_finds_clear_topics(corpus):
    _, x = vectorise(corpus["text"])
    k, table = choose_k(x, ks=range(2, 6))
    assert table["chosen"].sum() == 1
    assert k >= 3


def test_survey_sentiment_is_cross_fitted(corpus):
    y = (corpus["topic"] == "friends").astype(int).to_numpy()
    p = survey_sentiment(corpus["text"], y)
    assert p.shape == (len(corpus),)
    assert p[y == 1].mean() > p[y == 0].mean()


def test_analyse_end_to_end(tmp_path):
    simulate(tmp_path / "data", SimConfig(population=6000, invite_per_stratum=250))
    m = analyse(tmp_path / "data", tmp_path / "tables")
    out = pd.read_csv(tmp_path / "data" / "comment_topics.csv")
    topic_cols = [c for c in out if c.startswith("topic_")]
    assert len(topic_cols) == m["k"]
    assert (out[topic_cols].sum(axis=1) == 1).all()
    assert out["sentiment"].between(-1, 1).all()
    assert 0 <= m["purity"] <= 1


def test_md_table_formats():
    t = md_table(pd.DataFrame({"a": ["x"], "b": [0.12345]}), {"b": "{:.1%}"})
    assert "12.3%" in t and t.startswith("| a | b |")
