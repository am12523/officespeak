"""Deterministic text metrics.

Two of the three scores shown in the UI are computed here rather than asked of
the LLM, so they are reproducible, unit-testable, and free:

- readability       Flesch Reading Ease (0-100, higher = easier)
- buzzword_density  share of words belonging to corporate-jargon phrases

Professionalism stays an LLM judgment: register, tone and workplace
appropriateness have no accepted closed-form formula, and a wordlist would be a
worse estimator than a language model.
"""
import math
import re

# --- Corporate jargon lexicon ------------------------------------------------
# Multi-word phrases are matched before single words so "circle back" counts as
# two buzzwords rather than missing entirely. Lowercase, no punctuation.
BUZZWORDS = {
    # phrases
    "circle back", "touch base", "take this offline", "take it offline",
    "low hanging fruit", "low-hanging fruit", "move the needle", "loop in",
    "deep dive", "drill down", "boil the ocean", "run it up the flagpole",
    "put a pin in it", "reinvent the wheel", "think outside the box",
    "out of the box", "on the same page", "at the end of the day",
    "per my last email", "going forward", "moving forward", "next steps",
    "best practice", "best practices", "value add", "value-add",
    "core competency", "mission critical", "mission-critical",
    "thought leadership", "north star", "table stakes", "secret sauce",
    "game changer", "game-changer", "heavy lifting", "hard stop",
    "quick win", "in the weeds", "elephant in the room", "swim lane",
    "tiger team", "level set", "close of business", "end of day",
    "cross functional", "cross-functional", "open the kimono",
    "drink the kool-aid", "walk the talk", "sea change", "new normal",
    "no brainer", "no-brainer", "pain point", "pain points", "touch point",
    "touch points", "white space", "wiggle room", "organic growth",
    "run point", "boots on the ground", "paradigm shift", "win win", "win-win",
    # single words
    "synergy", "synergies", "synergize", "leverage", "leveraging", "leveraged",
    "bandwidth", "alignment", "aligned", "actionable", "deliverable",
    "deliverables", "stakeholder", "stakeholders", "touchpoint", "touchpoints",
    "ecosystem", "granular", "holistic", "streamline", "streamlining",
    "optimize", "optimizing", "robust", "scalable", "ideate", "socialize",
    "cadence", "paradigm", "pivot", "disrupt", "disruptive", "unpack",
    "operationalize", "incentivize", "monetize", "productize", "iterate",
    "empower", "empowering", "proactive", "proactively", "seamless",
    "seamlessly", "utilize", "utilizing", "wheelhouse", "workstream",
    "workstreams", "roadmap", "pipeline", "visibility", "transparency",
    "learnings", "mindshare", "rightsize", "right-size", "sunset", "siloed",
    "silos", "cascade", "ping", "resonate", "impactful", "bleeding-edge",
    "kpi", "kpis", "roi", "eod", "cob", "asap", "synergistic",
}

def _round1(x: float) -> float:
    """One decimal, halves up. Python's round() sends 6.25 to 6.2 and JavaScript's
    Math.round sends it to 6.3, which made the two versions disagree."""
    return math.floor(x * 10 + 0.5) / 10


_WORD_RE = re.compile(r"[a-z0-9']+")
_SENTENCE_RE = re.compile(r"[.!?]+(?:\s|$)")
_VOWEL_GROUP_RE = re.compile(r"[aeiouy]+")


def _words(text: str) -> list[str]:
    return _WORD_RE.findall(text.lower())


def count_sentences(text: str) -> int:
    """At least one sentence for any non-empty text (chat messages often
    omit terminal punctuation entirely)."""
    n = len(_SENTENCE_RE.findall(text.strip()))
    return max(1, n)


def count_syllables(word: str) -> int:
    """Heuristic English syllable count: vowel groups, minus silent trailing
    'e', minimum 1. Standard approach for Flesch-family metrics."""
    w = word.lower().strip("'")
    if not w:
        return 0
    groups = _VOWEL_GROUP_RE.findall(w)
    n = len(groups)
    if w.endswith("e") and not w.endswith(("le", "ee", "ye")) and n > 1:
        n -= 1
    return max(1, n)


def flesch_reading_ease(text: str) -> float:
    """Flesch Reading Ease, clamped to 0-100.

    206.835 - 1.015 * (words/sentences) - 84.6 * (syllables/word)
    ~90+ very easy, 60-70 plain English, <30 very difficult.
    """
    words = _words(text)
    if not words:
        return 0.0
    sentences = count_sentences(text)
    syllables = sum(count_syllables(w) for w in words)
    score = (
        206.835
        - 1.015 * (len(words) / sentences)
        - 84.6 * (syllables / len(words))
    )
    return _round1(max(0.0, min(100.0, score)))


def buzzword_density(text: str) -> float:
    """Percentage of words that belong to a corporate-jargon phrase.

    Longer phrases are matched first and their word positions consumed, so
    "circle back" is counted once as two buzzword words rather than double
    counting an overlapping single-word entry.
    """
    words = _words(text)
    if not words:
        return 0.0

    flagged = [False] * len(words)
    phrases = sorted(BUZZWORDS, key=lambda p: -len(p.split()))
    for phrase in phrases:
        tokens = _words(phrase)
        n = len(tokens)
        if n == 0 or n > len(words):
            continue
        for i in range(len(words) - n + 1):
            if any(flagged[i : i + n]):
                continue
            if words[i : i + n] == tokens:
                for j in range(i, i + n):
                    flagged[j] = True
    return _round1(100.0 * sum(flagged) / len(words))


def score_text(text: str) -> dict:
    """Deterministic subset of the score card for one piece of text."""
    return {
        "readability": flesch_reading_ease(text),
        "buzzword_density": buzzword_density(text),
    }
