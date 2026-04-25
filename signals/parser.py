"""
signals/parser.py — Signal extraction and pain-point mapping.

This module's ONLY job is to read a fetched entry and extract
structured information from it. It does NOT score or save anything.
"""

import re
from utils.config import COMPETITORS, NEGATIVE_PHRASES, PAIN_POINT_MAP
from utils.helpers import extract_snippet


# ─────────────────────────────────────────────────────────────────────────────
# DETECTION FUNCTIONS
# ─────────────────────────────────────────────────────────────────────────────

def detect_competitors(text: str) -> list:
    """
    Find all competitor names present in the text using whole-word regex.
    """
    found = []
    for competitor in COMPETITORS:
        # \b ensures we match 'lever' but not 'clever'
        pattern = r'\b' + re.escape(competitor.lower()) + r'\b'
        if re.search(pattern, text.lower()):
            found.append(competitor)
    return found


def detect_negative_phrases(text: str) -> list:
    """
    Find all negative complaint phrases present in the text.
    """
    found = []
    text_lower = text.lower()
    for phrase in NEGATIVE_PHRASES:
        if phrase.lower() in text_lower:
            found.append(phrase)
    return found


def map_pain_points(matched_phrases: list) -> list:
    """
    Map matched phrases to their unique pain-point categories.
    """
    categories = set()
    for phrase in matched_phrases:
        for category, keywords in PAIN_POINT_MAP.items():
            if phrase.lower() in [k.lower() for k in keywords]:
                categories.add(category)
    return sorted(categories)


# ─────────────────────────────────────────────────────────────────────────────
# MAIN PARSE FUNCTIONS
# ─────────────────────────────────────────────────────────────────────────────

def parse_entry(entry: dict):
    """
    Parse a single fetched entry and extract all signal information.
    Includes safety checks for dictionary keys (link vs url, body vs description).
    """
    
    # 1. Key Safety: Get title and content regardless of source naming
    title = entry.get('title', '')
    # Check for 'body' (RSS style) or 'description' (JSON/Sample style)
    body = entry.get('body') or entry.get('description') or ""
    
    combined = f"{title} {body}".lower()

    # 2. Check for competitors
    competitors = detect_competitors(combined)
    if not competitors:
        return None 

    # 3. Check for negative phrases
    negative_phrases = detect_negative_phrases(combined)
    if not negative_phrases:
        return None 

    # 4. Map phrases to pain-point categories
    pain_points = map_pain_points(negative_phrases)

    # 5. Build context snippets
    snippets = {}
    for phrase in negative_phrases[:5]:
        snippet = extract_snippet(combined, phrase, window=80)
        if snippet:
            snippets[phrase] = snippet

    # 6. Key Safety: Handle the URL source
    # This prevents the Fatal Error: 'url' crash
    source_url = entry.get('url') or entry.get('link') or "No URL provided"
    source_name = entry.get('source', 'unknown_source')

    # 7. Return structured parse result
    # Note: We use 'competitor' (singular) for the scorer's primary logic
    return {
        "competitor":       competitors[0],   # Primary competitor detected
        "competitors":      competitors,      # List of all mentioned
        "matched_keywords": negative_phrases,
        "pain_points":      pain_points,
        "snippets":         snippets,
        "url":              source_url,       # Scorer looks for 'url'
        "source_url":       source_url,       # For JSON output consistency
        "source_feed":      source_name,
        "title":            title,
    }


def parse_entries(entries: list) -> list:
    """
    Parse a full batch of fetched entries and filter relevant signals.
    """
    results = []
    skipped = 0

    for entry in entries:
        try:
            parsed = parse_entry(entry)
            if parsed:
                results.append(parsed)
            else:
                skipped += 1
        except Exception as e:
            print(f"[parser] Error parsing entry: {e}")
            skipped += 1

    print(f"[parser] {len(results)} signal(s) found, {skipped} entries skipped.")
    return results