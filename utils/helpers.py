"""
utils/helpers.py — Shared utility functions used across all modules.

Every function here is small, focused, and does ONE thing.
No business logic lives here — only reusable tools.
"""

import re
import json
import os
from datetime import datetime, timezone
from utils.config import OUTPUT_FILE  # Import the default path from config

# ─────────────────────────────────────────────────────────────────────────────
# TEXT UTILITIES
# ─────────────────────────────────────────────────────────────────────────────

def normalize_text(text: str) -> str:
    """
    Clean raw text before any keyword matching.
    """
    if not text:
        return ""

    # Step 1 — remove HTML tags
    text = re.sub(r"<[^>]+>", " ", text)

    # Step 2 — collapse all whitespace (spaces, tabs, newlines)
    text = re.sub(r"\s+", " ", text).strip()

    # Step 3 — lowercase everything
    return text.lower()


def extract_snippet(text: str, keyword: str, window: int = 80) -> str:
    """
    Pull a short extract of text surrounding a matched keyword.
    """
    text_lower = text.lower()
    idx = text_lower.find(keyword.lower())

    if idx == -1:
        return ""

    start = max(0, idx - window)
    end   = min(len(text), idx + len(keyword) + window)

    snippet = text[start:end].strip()
    return f"...{snippet}..."


def truncate(text: str, max_len: int = 200) -> str:
    """
    Shorten long text for display purposes.
    """
    if len(text) <= max_len:
        return text
    return text[:max_len].rstrip() + "…"


# ─────────────────────────────────────────────────────────────────────────────
# TIME UTILITIES
# ─────────────────────────────────────────────────────────────────────────────

def current_timestamp() -> str:
    """
    Return the current UTC time as an ISO-8601 string.
    """
    return datetime.now(timezone.utc).isoformat()


# ─────────────────────────────────────────────────────────────────────────────
# FILE / OUTPUT UTILITIES
# ─────────────────────────────────────────────────────────────────────────────

def ensure_output_dir(path: str) -> None:
    """
    Create the output directory if it doesn't already exist.
    """
    if path: # Ensure path isn't empty string
        os.makedirs(path, exist_ok=True)


def save_signals(signals: list, filepath: str = OUTPUT_FILE) -> None:
    """
    Save a list of signal records to a JSON file.
    
    FIX: filepath now has a default value (OUTPUT_FILE) to prevent 
    positional argument errors in main.py.
    """
    # Make sure the folder exists before writing
    dir_name = os.path.dirname(filepath)
    if dir_name:
        ensure_output_dir(dir_name)

    # Load existing records if the file already exists
    existing = []
    if os.path.exists(filepath):
        with open(filepath, "r", encoding="utf-8") as f:
            try:
                existing = json.load(f)
            except json.JSONDecodeError:
                existing = []

    # Build a lookup: source_url → index in existing list
    # Note: Using 'source_url' to match our standardized parser output
    url_index = {s["source_url"]: i for i, s in enumerate(existing) if "source_url" in s}

    # Merge new signals in
    for signal in signals:
        url = signal.get("source_url")
        if not url:
            continue
            
        if url in url_index:
            # Overwrite the old record with the latest detection
            existing[url_index[url]] = signal
        else:
            # Brand new signal — append it
            existing.append(signal)

    # Write everything back to disk
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(existing, f, indent=2, ensure_ascii=False)

    print(f"[helpers] Saved {len(signals)} signal(s) → {filepath} "
          f"(total on disk: {len(existing)})")