import asyncio
import json
from datetime import datetime, timezone
from playwright.async_api import async_playwright
from playwright_stealth import Stealth


# ==================================================
# Helper: safe int
# ==================================================
def to_int(val: str) -> int:
    val = val.strip()
    return int(val) if val.isdigit() else 0


# ==================================================
# Extract match detail page
# ==================================================
async def extract_match_detail(page):
    try:
        breadcrumbs = page.locator(
            '[data-testid="wcl-breadcrumbsItem"] span[itemprop="name"]'
        )
        breadcrumb_texts = await breadcrumbs.all_inner_texts()

        sport = breadcrumb_texts[0].lower()
        country = breadcrumb_texts[1].upper()
        league = breadcrumb_texts[2].split("-")[0].strip()
        season = "2025/26"

        home_team = await page.locator(
            '.duelParticipant__home .participant__participantName a'
        ).inner_text()

        away_team = await page.locator(
            '.duelParticipant__away .participant__participantName a'
        ).inner_text()

        start_time_text = await page.locator(
            '.duelParticipant__startTime'
        ).inner_text()

        start_dt = datetime.strptime(
            start_time_text.strip(), "%d.%m.%Y %H:%M"
        ).replace(tzinfo=timezone.utc)

        match_period = await page.locator(
            '.detailScore__status .fixedHeaderDuel__detailStatus'
        ).inner_text()

        period_text = match_period.lower()
        if any(x in period_text for x in ["quarter", "half", "break", "ot", "overtime"]):
            status = "live"
        elif any(x in period_text for x in ["finished", "final"]):
            status = "finished"
        else:
            status = "scheduled"

        score_values = await page.locator(
            '.detailScore__wrapper span'
        ).all_inner_texts()

        home_score = to_int(score_values[0])
        away_score = to_int(score_values[2])

        home_parts = await page.locator(
            '.smh__home.smh__part--1, '
            '.smh__home.smh__part--2, '
            '.smh__home.smh__part--3, '
            '.smh__home.smh__part--4'
        ).all_inner_texts()

        away_parts = await page.locator(
            '.smh__away.smh__part--1, '
            '.smh__away.smh__part--2, '
            '.smh__away.smh__part--3, '
            '.smh__away.smh__part--4'
        ).all_inner_texts()

        home_parts += [""] * (4 - len(home_parts))
        away_parts += [""] * (4 - len(away_parts))

        q1h, q2h, q3h, q4h = map(to_int, home_parts[:4])
        q1a, q2a, q3a, q4a = map(to_int, away_parts[:4])

        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "sport": sport,
            "country": country,
            "league": league,
            "season": season,
            "home_team": home_team,
            "away_team": away_team,
            "match_start_time_UTC": start_dt.isoformat(),
            "match_period": match_period,
            "status": status,
            "match_url": page.url,
            "score": {
                "current": {"home": home_score, "away": away_score},
                "periods": {
                    "q1": {"home": q1h, "away": q1a},
                    "q2": {"home": q2h, "away": q2a},
                    "q3": {"home": q3h, "away": q3a},
                    "q4": {"home": q4h, "away": q4a},
                },
                "halves": {
                    "first_half": {"home": q1h + q2h, "away": q1a + q2a},
                    "second_half": {"home": q3h + q4h, "away": q3a + q4a},
                },
            },
        }

    except Exception as e:
        print(f"❌ Extract error: {e}")
        return None


# ==================================================
# Fetch live match URLs (direct LIVE URL)
# ==================================================
async def fetch_live_match_urls(page):
    try:
        await page.goto(
            "https://www.flashscore.com/basketball/?live=true",
            wait_until="networkidle"
        )

        await page.wait_for_selector(
            "div.event__match--live",
            timeout=20000
        )

        matches = page.locator("div.event__match--live")
        count = await matches.count()

        print(f"🟢 Found {count} live matches")

        urls = []
        for i in range(count):
            href = await matches.nth(i).locator(
                "a.eventRowLink"
            ).get_attribute("href")
            if href:
                urls.append(href)

        return urls

    except Exception as e:
        print(f"⚠️ Live fetch error: {e}")
        return []


# ==================================================
# Save JSON snapshot
# ==================================================
def save_all_match_scores(results):
    with open("all_match_scores.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print(
        f"💾 Saved {len(results)} matches"
        if results else "💾 No live matches (file cleared)"
    )


# ==================================================
# Main 24/7 loop
# ==================================================
async def main():
    async with Stealth().use_async(async_playwright()) as p:

        async def start_browser():
            browser = await p.chromium.launch(
                headless=True,
                args=["--disable-blink-features=AutomationControlled"]
            )
            context = await browser.new_context(
                timezone_id="UTC",
                locale="en-US"
            )

            # Disable images (RAM + CPU saver)
            await context.route(
                "**/*",
                lambda route, request:
                    route.abort()
                    if request.resource_type == "image"
                    else route.continue_()
            )

            page = await context.new_page()
            return browser, context, page

        browser, context, page = await start_browser()

        REFRESH_INTERVAL = 10
        RESTART_AFTER_ITERATIONS = 500
        iteration = 0

        while True:
            try:
                iteration += 1
                print(f"\n{'='*60}")
                print(f"ITERATION {iteration} — {datetime.now(timezone.utc).isoformat()}")
                print(f"{'='*60}")

                if iteration % RESTART_AFTER_ITERATIONS == 0:
                    print("🔄 Restarting browser to free memory...")
                    await browser.close()
                    browser, context, page = await start_browser()

                match_urls = await fetch_live_match_urls(page)

                if not match_urls:
                    print("⚠️ No matches or temporary block. Cooling down...")
                    await asyncio.sleep(30)
                    continue

                results = []
                for i, url in enumerate(match_urls, 1):
                    detail_page = await context.new_page()
                    try:
                        print(f"Scraping {i}/{len(match_urls)}: {url}")
                        await detail_page.goto(url, wait_until="networkidle")
                        await detail_page.wait_for_selector(
                            ".duelParticipant__container",
                            timeout=15000
                        )

                        data = await extract_match_detail(detail_page)
                        if data:
                            results.append(data)
                            print(
                                f"✓ {data['home_team']} vs {data['away_team']} "
                                f"{data['score']['current']['home']}-"
                                f"{data['score']['current']['away']}"
                            )
                    finally:
                        await detail_page.close()

                save_all_match_scores(results)
                print(f"⏳ Next refresh in {REFRESH_INTERVAL} seconds...\n")
                await asyncio.sleep(REFRESH_INTERVAL)

            except Exception as e:
                print(f"🔥 Loop crash recovered: {e}")
                await asyncio.sleep(5)


if __name__ == "__main__":
    asyncio.run(main())
