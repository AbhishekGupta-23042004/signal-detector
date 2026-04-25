# Design Explanation — Competitor Grievance Signal Detector

## Overview

This system detects negative feedback about competitor hiring tools from public sources (RSS feeds, Reddit, blogs) and outputs structured signal records. The design emphasizes **modularity**, **robustness**, and **rule-based simplicity** — no LLMs, no external APIs.

---

## 1. Architecture

### Modular Design

The system is split into **4 independent concerns**:

```
Fetcher (data ingestion)
    ↓ raw entries {title, body, url, source}
Parser (signal extraction)
    ↓ parsed signals {competitors, phrases, pain_points, snippets}
Scorer (scoring & output)
    ↓ final records {company, signal_score, reason, detected_at, ...}
Output (save to JSON)
    ↓ signals.json
```

Each module:
- Has a single responsibility
- Can be tested independently
- Can be replaced or extended without affecting others
- Never crashes the whole pipeline if it fails

### Why Modular?

1. **Testability** — Each module can be unit tested in isolation
2. **Maintainability** — Changes to one module don't affect others
3. **Extensibility** — Easy to add new data sources, detection rules, or scoring factors
4. **Scalability** — Modules can be deployed as separate Lambda functions

---

## 2. Data Ingestion

### Fetcher Module (`signals/fetcher.py`)

**Responsibility:** Collect raw post data from public sources.

#### Sources

1. **Hacker News RSS** (keyword-filtered)
   - URL: `https://hnrss.org/newest?q=hackerrank+OR+hirevue+OR+codility`
   - Free, no authentication required
   - Updated frequently

2. **Reddit RSS** (3 recruitment-related subreddits)
   - `r/recruitinghell` — recruiting horror stories
   - `r/cscareerquestions` — software engineering career questions
   - `r/ExperiencedDevs` — experienced developer discussion
   - Free public RSS, no API key needed

#### Processing

Each fetched entry is normalized:

```python
entry = {
    "title": normalize_text(raw_title),        # HTML stripped, lowercased
    "body": normalize_text(raw_body),          # Combined, cleaned
    "url": raw_url.strip(),                    # Deduplicated key
    "source": feed_url                         # Provenance
}
```

#### Robustness Features

- **Rate limiting** — 1-second delay between feeds (respectful to servers)
- **De-duplication** — Same URL never processed twice
- **Error handling** — Bad feed → empty list, pipeline continues
- **No authentication** — All sources are public

#### Assumptions

- RSS feeds remain public and accessible
- Feed URLs don't change frequently
- Entries have title and body (or summary) fields

#### Limitations

- Rate-limited by server — can't fetch more than ~100 new posts per run
- RSS feeds often truncate long articles — we could fetch full content if needed
- No way to search historical data — only latest posts available

---

## 3. Signal Detection

### Parser Module (`signals/parser.py`)

**Responsibility:** Extract structured information from each entry.

For each entry, answer 3 questions:
1. **Which competitors are mentioned?**
2. **Which negative phrases appear?**
3. **What pain-point categories do those phrases belong to?**

### Detection Strategy

#### Competitor Detection

```python
# Whole-word regex matching
pattern = r'\b' + re.escape("hackerrank") + r'\b'
```

**Why whole-word?**
- `lever` won't match inside `clever` or `whatever`
- `hirevue` won't match `hire` or `view` separately
- Eliminates false positives from word boundaries

**Examples:**
- ✅ "we use hackerrank for hiring" → detected
- ✅ "hackerrank and hirevue both suck" → both detected
- ❌ "whatever tool we use" → lever not detected (correct!)

#### Negative Phrase Detection

```python
# Simple substring matching
if "expensive" in normalized_text:
    found_phrases.append("expensive")
```

**Why substring?**
- Fast and simple
- Works perfectly for multi-word phrases like `"recruiter bottleneck"`
- No need for complex NLP

**Phrases Covered (41 total):**
- Cost: `expensive`, `overpriced`, `too costly`, `waste of money`
- Bias: `bias`, `biased`, `discriminatory`, `black box`
- Technical: `buggy`, `crashes`, `glitchy`, `broken`
- UX: `bad ui`, `hard to use`, `confusing`, `outdated`
- Support: `no support`, `unresponsive`, `ghosted`
- Churn: `switching away`, `cancelled`, `dropped`, `replaced`

#### Pain-Point Mapping

```python
PAIN_POINT_MAP = {
    "cost": ["expensive", "overpriced", "too costly", ...],
    "bias": ["bias", "biased", "discriminatory", ...],
    ...
}
```

**Why categorize?**
- Groups similar complaints together
- Makes output actionable for sales (e.g., "customer struggling with cost")
- Easier to generate targeted outreach

#### Filtering

Two-filter system ensures quality:

```python
if not competitors:
    return None  # Not about our competitors
if not negative_phrases:
    return None  # Competitor mentioned but no complaint
return parsed_result
```

**Why filter?**
- Reduces noise — skips neutral posts about competitors
- Focuses on actual grievances, not just mentions
- Improves precision of output

---

## 4. Scoring Logic

### Scorer Module (`signals/scorer.py`)

**Responsibility:** Assign a confidence score (0–100) to each signal.

### Scoring Formula

```
Score starts at 0

+30  → Competitor detected (mandatory)
+ 8  → Per negative phrase (max 5 phrases = +40)
+10  → Per pain-point category (max 3 categories = +30)
+15  → Churn/switching bonus (if leaving language found)
────────────────────────────────
 115  Raw maximum (clamped to 100)
```

### Why These Weights?

| Factor | Weight | Reasoning |
|--------|--------|-----------|
| **Competitor base** | 30 | Every signal must have a competitor to be relevant. Sets the floor. |
| **Negative phrase** | 8 | More complaints = stronger signal. But cap at 5 (diminishing returns). |
| **Pain category** | 10 | Different pain types = more comprehensive problem. But cap at 3. |
| **Churn bonus** | 15 | "Switching away" = highest intent. Someone actively leaving. |

### Confidence Tiers

```
70–100   High confidence → strong buying intent
45–69    Medium confidence → worth monitoring  
0–44     Low confidence → weak or indirect
```

### Examples

| Signal | Score | Reasoning |
|--------|-------|-----------|
| "HackerRank is expensive" | 38 | +30 competitor, +8 phrase (cost) |
| "HackerRank expensive, slow, biased, switching" | 92 | +30, +24 (3 phrases), +20 (2 categories), +15 bonus |
| "HireVue crashes sometimes" | 48 | +30, +8 (buggy), +10 (technical_issues) |

### Why Cap at 100?

Raw scoring can exceed 100 with many matches (115 max). Capping ensures:
- All signals fit on 0-100 scale
- Prevents inflation from long posts with many matches
- Forces sales team to prioritize within high-confidence band

---

## 5. Output Format

### Signal Record Schema

```json
{
  "company": "hackerrank",                    # Primary competitor
  "all_competitors": ["hackerrank"],          # All found
  "signal_type": "competitor_grievance",      # Always this type
  "source_url": "https://reddit.com/...",     # Back to original
  "matched_keywords": [                        # Negative phrases found
    "expensive",
    "recruiter bottleneck",
    "switching away"
  ],
  "pain_points": [                            # Structured categories
    "cost",
    "recruiter_bottleneck",
    "churn_signal"
  ],
  "snippets": {                               # Context around phrases
    "expensive": "...hackerrank is expensive...",
    "switching away": "...we are switching away..."
  },
  "signal_score": 85,                         # 0-100 confidence
  "detected_at": "2026-04-25T10:30:00+00:00", # ISO-8601 UTC
  "reason": "Complaint about hackerrank...",  # Human-readable explanation
  "title": "Why we dropped HackerRank"        # Post headline
}
```

### Why This Structure?

- **Traceable** — source_url lets you verify the signal
- **Actionable** — pain_points tell you what to address in outreach
- **Transparent** — reason + snippets show why the signal fired
- **Sortable** — signal_score enables prioritization

---

## 6. Assumptions

### About Data

- All text is in English
- RSS feeds remain publicly accessible
- Competitor names don't overlap with common English words
- Posts are recent (within weeks to months)

### About Detection

- Complaint phrases in config are exhaustive (or close)
- Whole-word matching for competitors is sufficient
- Substring matching for phrases is sufficient
- Pain-point categories are comprehensive

### About Scale

- Processing < 1000 posts per run is acceptable
- Rate-limited fetching is OK (no real-time requirements)
- JSON file storage is sufficient (no database needed)

---

## 7. Limitations

### Technical

- **No LLM** — Rule-based only (per requirement). Can't understand nuanced language.
- **No sentiment analysis** — Only phrase presence detected, not strength of emotion
- **No context** — "I would love to use HackerRank" matches "love" and "HackerRank" but is positive, not negative
- **Single language** — English only

### Data

- **No historical data** — Can only fetch recent posts from RSS
- **RSS truncation** — Some feeds truncate article bodies; might miss complaints in full text
- **Coverage** — Limited to 5 chosen feeds; might miss signals on less popular platforms

### Operational

- **Rate limiting** — Can fetch ~95 new entries per run (1 sec/feed)
- **Feed availability** — If a feed goes down, we skip it silently
- **Keyword tuning** — Adding/removing keywords requires code changes

---

## 8. Future Improvements

### Short Term

1. **Add more data sources**
   - Product Hunt reviews
   - G2/Capterra reviews
   - Twitter/X posts
   - Blog comment sections

2. **Improve detection**
   - Fuzzy matching for competitor names (handle typos)
   - Negation detection ("not expensive" = positive, not negative)
   - Sarcasm detection

3. **Better scoring**
   - Sentiment magnitude (how angry is the author?)
   - Urgency signals (timeline words: "urgent", "ASAP")
   - Authority signals (poster's job title or seniority)

### Long Term

1. **Add lightweight ML**
   - Naive Bayes classifier for sentiment (not LLM)
   - Topic modeling to find new pain points automatically

2. **Real-time monitoring**
   - Webhook triggers on new signals
   - Slack/email alerts for high-score signals

3. **Feedback loop**
   - Track which signals led to sales
   - Retrain scoring weights based on conversion data

---

## 9. Configuration

### Tuning Detection

**All keywords and weights are in `utils/config.py`**

To increase sensitivity:
```python
SCORING["negative_phrase_match"] = 10  # was 8 — now fewer phrases needed
```

To increase specificity:
```python
SCORING["competitor_found"] = 50  # was 30 — need stronger signal
```

To add a competitor:
```python
COMPETITORS = ["hackerrank", "hirevue", "mynewcompetitor"]
```

To add a negative phrase:
```python
NEGATIVE_PHRASES = ["expensive", ..., "slow support"]
```

---

## 10. Testing Strategy

### Unit Tests (Examples)

```python
def test_detect_competitors():
    assert detect_competitors("hackerrank sucks") == ["hackerrank"]
    assert detect_competitors("whatever tool") == []  # lever not in whatever

def test_normalize_text():
    assert normalize_text("<p>EXPENSIVE</p>") == "expensive"

def test_calculate_score():
    assert calculate_score({...}) <= 100
```

### Integration Tests

```python
def test_full_pipeline():
    entries = load_sample_data(...)
    parsed = parse_entries(entries)
    signals = score_all(parsed)
    assert len(signals) == 2
    assert signals[0]["signal_score"] >= signals[1]["signal_score"]
```

### Manual Testing

```bash
python main.py --sample          # Should find 2 signals
python main.py --sample --min-score 80  # Should find 1 signal
```

---

## Summary

This design prioritizes:

1. **Modularity** — Easy to test, extend, deploy independently
2. **Simplicity** — Rule-based, no external dependencies, no LLMs
3. **Robustness** — Never crashes, handles errors gracefully, de-duplicates
4. **Clarity** — Each module has one job, code is well-documented
5. **Actionability** — Output is structured, sortable, and linked to sources

The system successfully identifies competitor grievance signals and produces structured, machine-readable output suitable for outreach targeting.