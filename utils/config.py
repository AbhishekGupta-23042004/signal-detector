"""
utils/config.py — Central configuration for the Signal Detector.

This is the single source of truth for all keywords, competitors,
scoring weights, and settings.
"""

import os

# ─────────────────────────────────────────────────────────────────────────────
# COMPETITORS
# Tool names we're monitoring. All lowercase for normalized matching.
# ─────────────────────────────────────────────────────────────────────────────
COMPETITORS = [
    "hackerrank",
    "hirevue",
    "codility",
    "greenhouse",
    "lever",
    "workday",
    "taleo",
    "icims",
    "pymetrics",
    "karat",
    "codesignal",
    "testgorilla",
    "moka"
]

# ─────────────────────────────────────────────────────────────────────────────
# NEGATIVE PHRASES
# Indicators of dissatisfaction matched against the full text.
# ─────────────────────────────────────────────────────────────────────────────
NEGATIVE_PHRASES = [
    # Cost
    "expensive", "overpriced", "too costly", "not worth", "waste of money",
    # Process
    "recruiter bottleneck", "slow process", "takes forever", "delayed",
    # Bias
    "bias", "biased", "discriminatory", "unfair", "black box", "opaque",
    # Technical
    "buggy", "crashes", "glitchy", "broken", "doesn't work",
    # UX
    "bad ui", "poor interface", "hard to use", "confusing", "outdated",
    # Support
    "no support", "bad support", "unresponsive", "ghosted", "no feedback",
    # Relevance
    "fake questions", "not realistic", "irrelevant", "missing features", "limited",
    # Churn signals (High value)
    "switching away", "leaving", "cancelled", "dropped", "replaced", "alternative"
]

# ─────────────────────────────────────────────────────────────────────────────
# PAIN POINT MAP
# Groups negative phrases into named categories for structured output.
# ─────────────────────────────────────────────────────────────────────────────
PAIN_POINT_MAP = {
    "cost": [
        "expensive", "overpriced", "too costly", "not worth", "waste of money"
    ],
    "recruiter_bottleneck": [
        "recruiter bottleneck", "slow process", "takes forever", "delayed", 
        "no feedback", "ghosted"
    ],
    "bias": [
        "bias", "biased", "discriminatory", "unfair", "opaque", "black box"
    ],
    "technical_issues": [
        "buggy", "crashes", "glitchy", "broken", "doesn't work"
    ],
    "poor_ux": [
        "bad ui", "poor interface", "hard to use", "confusing", "outdated"
    ],
    "poor_support": [
        "no support", "bad support", "unresponsive"
    ],
    "relevance": [
        "fake questions", "not realistic", "irrelevant", "missing features", "limited"
    ],
    "churn_signal": [
        "switching away", "leaving", "cancelled", "dropped", "replaced", "alternative"
    ],
}

# ─────────────────────────────────────────────────────────────────────────────
# RSS FEEDS
# ─────────────────────────────────────────────────────────────────────────────
RSS_FEEDS = [
    "https://hnrss.org/newest?q=hackerrank+OR+hirevue+OR+codility",
    "https://hnrss.org/newest?q=technical+interview+tool",
    "https://www.reddit.com/r/recruitinghell/.rss",
    "https://www.reddit.com/r/cscareerquestions/.rss",
    "https://www.reddit.com/r/ExperiencedDevs/.rss",
]

# ─────────────────────────────────────────────────────────────────────────────
# SCORING WEIGHTS
# ─────────────────────────────────────────────────────────────────────────────
SCORING = {
    "base_competitor": 30,       # Pointing to 'base_competitor' to match scorer.py
    "per_negative_phrase": 8,    # +8 per phrase (max 5)
    "per_pain_point": 10,        # +10 per category (max 3)
    "churn_bonus": 15,           # bonus for switching/leaving
    "max_score": 100
}

# ─────────────────────────────────────────────────────────────────────────────
# OUTPUT SETTINGS
# ─────────────────────────────────────────────────────────────────────────────
OUTPUT_DIR = "outputs"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "signals.json")