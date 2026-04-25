"""
signals/fetcher.py — Data ingestion module.

Handles RSS feeds, live URL scraping, and local sample data.
Updated with Session-based fetching to bypass Reddit's 403 Forbidden blocks.
"""

import time
import requests
import feedparser
import json
from bs4 import BeautifulSoup
from utils.helpers import normalize_text
from utils.config import RSS_FEEDS

# ─────────────────────────────────────────────────────────────────────────────
# SETTINGS
# ─────────────────────────────────────────────────────────────────────────────

# Standard Browser Headers to bypass anti-bot filters
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
    "Accept-Encoding": "gzip, deflate, br",
    "DNT": "1",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
    "Cache-Control": "max-age=0",
}

REQUEST_TIMEOUT  = 15   
RATE_LIMIT_DELAY = 3  # Higher delay for Reddit to avoid IP flagging

# Create a global session to reuse cookies/handshakes
session = requests.Session()
session.headers.update(HEADERS)

# ─────────────────────────────────────────────────────────────────────────────
# CORE FUNCTIONS
# ─────────────────────────────────────────────────────────────────────────────

def fetch_rss_feed(feed_url: str) -> list:
    """
    Fetch and parse a single RSS or Atom feed using a persistent session.
    """
    print(f"[fetcher] Fetching → {feed_url}")

    try:
        # Use session to download content
        response = session.get(feed_url, timeout=REQUEST_TIMEOUT)
        
        # If we get a 403, we report it specifically
        if response.status_code == 403:
            print(f"  ✗ Blocked (403): Reddit detected a bot.")
            return []
            
        response.raise_for_status()
        
        # Pass raw XML content to feedparser
        feed = feedparser.parse(response.content)

        entries = []
        for entry in feed.entries:
            title = entry.get("title", "") or ""
            
            # Extract body from various potential RSS keys
            body = entry.get("summary", "") or ""
            if not body and "content" in entry:
                body = entry.content[0].get("value", "") if entry.content else ""
            if not body and "description" in entry:
                body = entry.get("description", "")

            url = entry.get("link", "") or ""

            entries.append({
                "title":  normalize_text(title),
                "body":   normalize_text(body),
                "url":    url.strip(),
                "source": feed_url,
            })

        print(f"  ✓ Got {len(entries)} entries")
        return entries

    except Exception as e:
        print(f"  ✗ Failed to fetch: {e}")
        return []


def fetch_all_feeds(feed_urls: list = RSS_FEEDS) -> list:
    """
    Fetch multiple RSS feeds one by one and de-duplicate results.
    """
    all_entries = []
    seen_urls = set()

    for feed_url in feed_urls:
        entries = fetch_rss_feed(feed_url)

        for entry in entries:
            url = entry["url"]
            if not url or url in seen_urls:
                continue

            seen_urls.add(url)
            all_entries.append(entry)

        # Be polite—especially to Reddit
        time.sleep(RATE_LIMIT_DELAY)

    print(f"\n[fetcher] Total unique entries collected: {len(all_entries)}")
    return all_entries


def fetch_url_text(url: str) -> str:
    """
    Fetch a full webpage and return its visible text content.
    """
    try:
        resp = session.get(url, timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()

        soup = BeautifulSoup(resp.content, "lxml")

        for tag in soup(["script", "style", "nav", "footer", "aside", "header"]):
            tag.decompose()

        text = soup.get_text(separator=" ")
        return normalize_text(text)

    except Exception as e:
        print(f"  ✗ Could not fetch URL {url}: {e}")
        return ""


def load_sample_data(filepath: str) -> list:
    """
    Load pre-saved sample entries from a local JSON file.
    """
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)

        processed_data = []
        for entry in data:
            body_content = entry.get("body") or entry.get("description") or ""
            
            processed_data.append({
                "title": normalize_text(entry.get("title", "")),
                "body":  normalize_text(body_content),
                "url":   entry.get("link") or entry.get("url") or "no-url",
                "source": entry.get("source", "local_sample")
            })

        print(f"[fetcher] Loaded {len(processed_data)} sample entries.")
        return processed_data

    except Exception as e:
        print(f"  ✗ Error loading sample data: {e}")
        return []