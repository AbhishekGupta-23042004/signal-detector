# Competitor Grievance Signal Detector 🚀

An automated system built for **Vikaas.ai** to identify potential leads by monitoring competitor complaints (HackerRank, HireVue, Codility) across public RSS feeds and forums.

## 🏗️ Project Structure
The repository is organized into modular components to ensure maintainability and serverless compatibility:
- **`main.py`**: The entry point/CLI runner for the application.
- **`signals/`**: Contains the core logic modules (`fetcher.py`, `parser.py`, `scorer.py`).
- **`utils/`**: Shared utilities (`helpers.py`) and centralized configuration (`config.py`).
- **`data/`**: Storage for sample input data for offline testing.
- **`outputs/`**: Final machine-readable JSON signal records.

## 🚀 Setup & Execution

### 1. Installation
Install the required libraries (ensure you have Python 3.x installed):
```bash
pip install requests feedparser beautifulsoup4 lxml rich
```

### 2. Running the Detector
**Offline Mode (Sample Data):**
Use this to verify the parsing and scoring logic without an internet connection.
```bash
python main.py --sample
```

**Live Mode (Real-time RSS):**
Fetches the latest posts from Reddit and Hacker News.
```bash
python main.py
```

## 📝 Design Explanation

### Data Ingestion Approach
- **Multi-Source Fetching**: The system supports local JSON ingestion for testing and live RSS feed parsing for production.
- **Session-Based Stealth**: Uses a `requests.Session` with realistic browser headers (User-Agent, Accept-Language, etc.) to bypass anti-bot protections on platforms like Reddit.
- **Resilience**: Implements error handling for "Bad Gateway" (502) or "Forbidden" (403) responses, ensuring the pipeline continues even if one source fails.

### Scoring Logic
Signals are scored on a **0-100 scale** to prioritize outreach:
- **Base Score (30 pts)**: Awarded for a confirmed competitor match.
- **Grievance Weight (10 pts per category)**: Points are added for each unique pain point detected (e.g., bias, slow process, cost).
- **Churn Intent (15 pts)**: A bonus is applied if keywords indicate a user is actively seeking an alternative.
- **Normalization**: Scores are capped at 100 to provide a consistent high-priority threshold.

### Assumptions and Limitations
- **Keyword Accuracy**: The system assumes that specific negative phrases correlate with genuine business grievances.
- **Data Freshness**: Live detection depends on the update frequency of public RSS feeds.
- **Contextual Nuance**: As a rule-based system, it may occasionally flag neutral mentions if they contain multiple keywords, though the scoring logic helps filter these out.

---

### Final Deliverables Checklist (Per Assignment PDF)
- [x] **Source Code**: Modularized into fetcher, parser, and scorer.
- [x] **README**: Complete setup and design documentation provided above.
- [x] **Example Input**: `data/sample_entries.json` included.
- [x] **Sample JSON Output**: `outputs/signals.json` generated with required fields (company, signal_score, detected_at, etc.).
- [x] **No Paid APIs**: Built entirely using free, public data sources.
