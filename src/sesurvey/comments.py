"""Free-text comments for respondents.

Each comment is built from phrase banks for seven topics, in a positive or a negative
tone. A student's topic is drawn with more weight on the construct where their own
experience is most extreme, and the tone follows the sign of that experience, so
comments carry real signal about the Likert answers. About a quarter of comments mix
two topics, and openers, hedges and fillers shared across topics add noise, as in real
open-ended responses.

The true topic and tone are written to a separate file. The text analysis never reads
it; it is used only afterwards to check how well the topics were recovered.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

TOPICS = ("teaching", "assessment", "support", "belonging", "workload", "facilities", "online")

# Each topic has subjects and positive or negative predicates. A sentence joins one
# subject to one predicate, so a topic's comments vary in wording but share its
# vocabulary. {be} becomes "is" or "are" to agree with the subject.
SUBJECTS = {
    "teaching": [("the lecturers", 1), ("most lecturers", 1), ("my tutors", 1),
                 ("the teaching staff", 1), ("the lecturer in my main course", 0),
                 ("the lectures", 1), ("teaching in my programme", 0)],
    "assessment": [("feedback on assignments", 0), ("the marking", 0),
                   ("assignment instructions", 1), ("the marking rubric", 0),
                   ("feedback on my essays", 0), ("exam information", 0)],
    "support": [("student support services", 1), ("the learning advisers", 1),
                ("the student centre staff", 1), ("the counselling service", 0),
                ("course advisers", 1), ("help with enrolment", 0)],
    "belonging": [("I", 2), ("most days I", 2), ("as a new student I", 2),
                  ("outside class I", 2), ("on campus I", 2)],
    "workload": [("the workload", 0), ("the course load", 0), ("assessment deadlines", 1),
                 ("the number of assignments", 0), ("the weekly readings", 1)],
    "facilities": [("the library", 0), ("study spaces on campus", 1), ("the labs", 1),
                   ("the campus wifi", 0), ("the computers in the labs", 1),
                   ("parking", 0)],
    "online": [("recorded lectures", 1), ("the online learning system", 0),
               ("course pages online", 1), ("online classes", 1),
               ("the learning platform", 0)],
}

PREDICATES = {
    ("teaching", "pos"): ["{be} great at explaining the lecture content",
                          "{be} clear and engaging in class", "{be} passionate about teaching",
                          "made the lectures easy to follow", "{be} excellent teachers"],
    ("teaching", "neg"): ["{be} hard to follow in lectures",
                          "{be} rushed and the lectures are disorganised",
                          "{be} just reading the lecture slides",
                          "did not explain the content in class", "{be} poor at teaching"],
    ("assessment", "pos"): ["{be} detailed and the feedback helps me improve",
                            "{be} clear and the marking is fair",
                            "came back quickly with useful feedback",
                            "{be} clear about what each assignment needs"],
    ("assessment", "neg"): ["{be} vague and the marking is inconsistent",
                            "came back too late for the next assignment",
                            "{be} unclear and the assignment kept changing",
                            "gave a grade with almost no feedback",
                            "{be} confusing about how assignments are marked"],
    ("support", "pos"): ["{be} quick to help when I needed support",
                         "{be} friendly and the advisers are helpful",
                         "replied fast when I asked for help",
                         "made a real difference with support for my study"],
    ("support", "neg"): ["never replied when I asked for help",
                         "kept sending me to another support service",
                         "{be} hard to reach and support waiting lists are long",
                         "{be} not much help or support"],
    ("belonging", "pos"): ["feel part of a real community", "have good friends to study with",
                           "feel welcome and that I belong here",
                           "meet people and friends through clubs"],
    ("belonging", "neg"): ["feel isolated and lonely", "find it hard to make friends",
                           "do not feel I belong here", "feel like an outsider in the community",
                           "have no friends to study with"],
    ("workload", "pos"): ["{be} manageable and the deadlines are spread out",
                          "{be} well spaced so the workload is fine",
                          "leaves enough time for the workload",
                          "{be} a fair workload for the credits"],
    ("workload", "neg"): ["{be} far too heavy and the deadlines clash",
                          "all fall due in the same week", "{be} an overwhelming workload",
                          "leaves no time with this workload",
                          "{be} impossible to keep up with alongside work"],
    ("facilities", "pos"): ["{be} modern and the campus spaces are comfortable",
                            "{be} excellent campus facilities", "{be} well equipped on campus"],
    ("facilities", "neg"): ["{be} always full on campus", "keeps dropping out across campus",
                            "{be} old and the campus facilities are often broken",
                            "{be} expensive and hard to find on campus"],
    ("online", "pos"): ["{be} easy to use online", "let me study online around my job",
                        "{be} well set out online"],
    ("online", "neg"): ["{be} confusing and slow online", "{be} often missing online",
                        "{be} a mess online", "feel disconnected online and nobody talks"],
}


def _be(plural: int) -> str:
    return {0: "is", 1: "are", 2: "am"}[plural]


OPENERS = ["", "", "", "Overall ", "Honestly ", "To be fair ", "This year ", "I think "]
CLOSERS = {
    "pos": ["", "", "", " Thanks.", " Keep it up.", " Would recommend."],
    "neg": ["", "", "", " Thanks.", " Please fix this.",
            " It would be good to see this improve."],
}
JOINERS = {
    "same": [". Also ", " and ", ". "],
    "contrast": [". But ", ". On the other hand ", ", but "],
}


def _sentence(rng, topic: str, tone: str) -> str:
    subject, plural = SUBJECTS[topic][rng.integers(len(SUBJECTS[topic]))]
    preds = PREDICATES[(topic, tone)]
    pred = preds[rng.integers(len(preds))].replace("{be}", _be(plural))
    return f"{subject} {pred}"


def _tidy(text: str, rng) -> str:
    text = text.strip()
    if rng.random() < 0.15:  # some respondents write in lower case with no full stop
        return text.lower()
    text = text[0].upper() + text[1:]
    return text if text.endswith((".", "!")) else text + "."


def generate(rng: np.random.Generator, resp: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Comments for a subset of respondents, plus their true topic and tone."""
    lat = resp[[f"lat_{c}" for c in ("teaching", "support", "belonging", "workload")]].to_numpy()
    extremity = np.abs(lat).max(axis=1)
    p_comment = np.clip(0.40 + 0.12 * extremity, 0, 0.9)
    writes = rng.random(len(resp)) < p_comment

    rows, truth = [], []
    for i, sid in enumerate(resp["student_id"].to_numpy()):
        if not writes[i]:
            continue
        x = lat[i]
        if rng.random() < 0.18:
            topic = ("facilities", "online")[rng.integers(2)]
            value = rng.normal(-0.2, 1)
        else:
            w = np.abs(x) ** 2 + 0.3
            k = rng.choice(4, p=w / w.sum())
            value = x[k]
            topic = ("teaching", "support", "belonging", "workload")[k]
            if topic == "teaching" and rng.random() < 0.45:
                topic = "assessment"
        tone = "pos" if rng.random() < 1 / (1 + np.exp(-(1.6 * value + 0.2))) else "neg"
        text = OPENERS[rng.integers(len(OPENERS))] + _sentence(rng, topic, tone)
        second = None
        if rng.random() < 0.25:
            other = TOPICS[rng.integers(len(TOPICS))]
            if other != topic:
                tone2 = tone if rng.random() < 0.6 else ("neg" if tone == "pos" else "pos")
                joiners = JOINERS["same" if tone2 == tone else "contrast"]
                text += joiners[rng.integers(len(joiners))] + _sentence(rng, other, tone2)
                second = other
        closer = CLOSERS[tone][rng.integers(len(CLOSERS[tone]))]
        if closer:
            text = text.rstrip(".") + "." + closer
        text = _tidy(text, rng)
        rows.append({"student_id": int(sid), "comment": text})
        truth.append({"student_id": int(sid), "topic": topic, "tone": tone,
                      "second_topic": second})
    return pd.DataFrame(rows), pd.DataFrame(truth)
