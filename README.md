# 🏀 Live Basketball Match Scraper (Flashscore)

## Overview

This project is a **24/7 asynchronous web scraper** built with **Playwright (async)** to continuously track **live basketball matches** from Flashscore and extract structured match data in near real time.

The scraper:
- Detects all currently live basketball matches
- Opens each match detail page
- Extracts teams, scores, periods, timing, league metadata
- Stores a JSON snapshot on every refresh cycle
- Runs indefinitely with automatic crash recovery and browser restarts

This is suitable for **data feeds, analytics systems, betting models, or dashboards**.

---

## Features

- Fully asynchronous (high performance)
- Stealth mode to reduce bot detection
- Automatic crash recovery
- Periodic browser restart to prevent memory leaks
- Images disabled to reduce CPU/RAM usage
- Clean and structured JSON output
- UTC-normalized timestamps

---

## Tech Stack

- Python 3.9+
- Playwright (Async)
- playwright-stealth
- asyncio

---

## Data Extracted

For every live match, the following data is captured:

- Sport
- Country
- League
- Season
- Home team
- Away team
- Match start time (UTC)
- Match status (scheduled / live / finished)
- Current score
- Quarter-wise scores (Q1–Q4)
- First half and second half totals
- Match URL
- Snapshot timestamp (UTC)

---

## Output

The scraper generates a single JSON file:

all_match_scores.json

The file is **overwritten on every refresh** and always contains the latest snapshot of live matches.

---

## Installation

### 1. Clone the repository
git clone <repo-url>
cd live-basketball-scraper

### 2. Create a virtual environment (recommended)
python -m venv venv
source venv/bin/activate   # Linux / macOS
venv\Scripts\activate    # Windows

### 3. Install dependencies
pip install playwright playwright-stealth
playwright install chromium

---

## Running the Scraper

python main.py

Behavior after startup:
- Runs continuously
- Refreshes data every 10 seconds
- Automatically restarts browser after 500 iterations
- Recovers from crashes without stopping

Stop manually using CTRL + C.

---

## Configuration

Key runtime parameters inside main():

REFRESH_INTERVAL = 10
RESTART_AFTER_ITERATIONS = 500

Adjust only if you understand the trade-off between refresh rate, stability, and detection risk.

---

## Architecture Overview

fetch_live_match_urls():
- Loads Flashscore LIVE basketball page
- Collects URLs of all live matches

extract_match_detail():
- Scrapes match metadata and scores from detail pages
- Normalizes all values into structured JSON

main():
- Manages browser lifecycle
- Controls refresh loop
- Handles crash recovery and persistence

---

## Anti-Detection Measures

- playwright-stealth
- Headless Chromium
- Image requests blocked
- Network idle waits
- Controlled refresh intervals

This reduces detection risk, but does not eliminate it.

---

## Known Limitations

- Season value is hard-coded (2025/26)
- Assumes quarter-based scoring
- DOM selectors depend on Flashscore layout
- No proxy rotation
- No database persistence

---

## Legal & Ethical Notice

This project is intended for educational, analytical, or internal use only.

Scraping third-party websites may violate their Terms of Service.
You are solely responsible for compliance and usage.

---

## Author

Saurabh Sunil Amrutkar
