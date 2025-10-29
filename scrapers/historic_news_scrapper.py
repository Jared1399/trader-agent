from datetime import datetime, timedelta
from playwright.sync_api import sync_playwright
from playwright_stealth import Stealth
from lxml import html
import time, random, re
from html import unescape
import sqlite3
import numpy as np
from utils.ollama_embed_text import generate_text_embedding

from config.settings import (
    FX_DATA_SOURCE, 
    AU_DATA_SOURCE, 
    AU_DATA_SOURCE_BASE_URL, 
    FX_DATA_SOURCE_BASE_URL
)

def get_date_list(months_back=3):
    base_urls = [
        AU_DATA_SOURCE,
        FX_DATA_SOURCE
    ]
    urls = []

    end_date = datetime.now() + timedelta(days=1)
    start_date = end_date - timedelta(days=months_back * 30)

    current_date = start_date
    while current_date <= end_date:
        start_str = current_date.strftime("%b%d.%Y").lower()
        end_str = (current_date + timedelta(days=1)).strftime("%b%d.%Y").lower()

        for base_url in base_urls:
            urls.append(f"{base_url}{start_str}-{end_str}")

        current_date += timedelta(days=1)

    return urls


def clean_html(raw_html: str) -> str:
    text = re.sub(r'<[^>]+>', '', raw_html or "")
    return unescape(text.strip().replace("\n", " "))


def generate_description(event_data, details):
    data = details.get("data", {})
    specs = data.get("specs", [])
    history = data.get("history", {}).get("events", [])

    notice = ""
    usual_effect = ""
    why_traders_care = ""

    for spec in specs:
        title = clean_html(spec.get("title", "")).lower()
        html_text = clean_html(spec.get("html", "")).lower().replace(';','')

        if "notice" in title:
            notice = html_text
        elif "usual effect" in title:
            usual_effect = html_text
        elif "why traders" in title:
            why_traders_care = html_text

    history_summary = []
    for h in history[:3]:
        actual = h.get('actual', 'N/A')
        forecast = h.get('forecast', 'N/A')
        previous = h.get('previous', 'N/A')
        if all([actual, forecast, previous]):
            history_summary.append(
                f"On {h.get('date')}, actual was {actual} versus forecast {forecast} (previous {previous})."
            )

    history_text = " ".join(history_summary) if history_summary else "No recent historical data available."

    description_parts = [
        f"Event: {event_data.get('event_title', 'Unknown')}",
        f"FF Notice says {notice}",
        f"The usual effect is {usual_effect}",
        f"Traders care about this because {why_traders_care}"
    ]

    if history_summary:
        description_parts.insert(1, f"Impact: {history_text}")

    description = ", ".join(description_parts)
    description = re.sub(r'\s+', ' ', description).strip()

    return description


def create_embedding_text(event: dict) -> str:
    actual = event.get('actual') or 'N/A'
    forecast = event.get('forecast') or 'N/A'
    previous = event.get('previous') or 'N/A'

    direction = ""
    try:
        actual_val = float(actual.replace('%','').strip())
        forecast_val = float(forecast.replace('%','').strip())
        if actual_val > forecast_val:
            direction = "Result stronger than expected, bullish for currency."
        elif actual_val < forecast_val:
            direction = "Result weaker than expected, bearish for currency."
        else:
            direction = "Result met expectations, neutral impact."
    except:
        direction = ""

    text = (
        f"{event.get('currency')} | {event.get('event_title')} | "
        f"{event.get('impact', 'Unknown Impact')} | "
        f"Actual: {actual}, Forecast: {forecast}, Previous: {previous}. "
        f"{direction} {event.get('description', '')}"
    )
    return text


def insert_into_db(event: dict):
    text = create_embedding_text(event)
    try:
        response = generate_text_embedding(text=text)

        embedding = np.array(response, dtype=np.float32)

        conn = sqlite3.connect("data/forex_events.db")
        cursor = conn.cursor()
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS forex_events (
            event_id TEXT PRIMARY KEY,
            currency TEXT,
            event_title TEXT,
            impact TEXT,
            actual TEXT,
            forecast TEXT,
            previous TEXT,
            description TEXT,
            embedding BLOB
        )
        """)
        cursor.execute("""
        INSERT OR REPLACE INTO forex_events
        (event_id, currency, event_title, impact, actual, forecast, previous, description, embedding)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            event.get("event_id"),
            event.get("currency"),
            event.get("event_title"),
            event.get("impact"),
            event.get("actual"),
            event.get("forecast"),
            event.get("previous"),
            text,
            embedding.tobytes()
        ))
        conn.commit()
        conn.close()
        print(f"Event {event['event_id']} succesfuly embedded.")
    except Exception as e:
        print(f"Error embedding event {event.get('event_id')}: {e}")


def extract_events_from_tbody(page, html_content):
    events = []
    tree = html.fromstring(html_content)
    event_rows = tree.xpath('//tr[contains(@class, "calendar__row") and @data-event-id]')

    for row in event_rows:
        event_data = {
            'event_id': str(row.get('data-event-id')),
            'time': ''.join(row.xpath('.//td[contains(@class, "calendar__time")]//text()') or ''),
            'currency': ''.join(row.xpath('.//td[contains(@class, "calendar__currency")]//text()') or 'XAUUSD'),
            'event_title': ''.join(row.xpath('.//td[contains(@class, "calendar__event")]//span[contains(@class, "calendar__event-title")]//text()') or ''),
            'impact': ''.join(row.xpath('.//td[contains(@class, "calendar__impact")]//span/@title') or ''),
            'actual': ''.join(row.xpath('.//td[contains(@class, "calendar__actual")]//text()') or ''),
            'forecast': ''.join(row.xpath('.//td[contains(@class, "calendar__forecast")]//text()') or ''),
            'previous': ''.join(row.xpath('.//td[contains(@class, "calendar__previous")]//text()') or ''),
            'description': None
        }

        try:
            base_url = AU_DATA_SOURCE_BASE_URL if event_data['currency'] == 'XAUUSD' else FX_DATA_SOURCE_BASE_URL

            api_url = f'{base_url}/calendar/details/{'2'if event_data['currency'] == 'XAUUSD' else '1'}-{event_data["event_id"]}'

            response = page.evaluate(f"""async (url) => {{
                const resp = await fetch(url);
                return await resp.json();
            }}""", api_url)
            if response:
                event_data['description'] = generate_description(event_data, response)

        except Exception as e:
            print(f"Error fetching details for {event_data['event_id']}: {e}")

        events.append(event_data)
    return events


def scrape_with_stealth():
    with Stealth().use_sync(sync_playwright()) as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        try:
            url_list = get_date_list()
            for url in url_list:
                print(f"\nStarting next request to {url}")

                for attempt in range(2):
                    try:
                        page.goto(url, wait_until='networkidle', timeout=15000)
                        break
                    except Exception:
                        time.sleep(random.uniform(2,4))

                if "Calendar" not in page.title():
                    continue

                tbody_count = page.evaluate("""() => {
                    const table = document.evaluate(
                        '//*[@id="content"]/section[2]/div[3]/div/div/div/div/table',
                        document, null, XPathResult.FIRST_ORDERED_NODE_TYPE, null
                    ).singleNodeValue;
                    return table ? table.getElementsByTagName('tbody').length : 0;
                }""")

                for i in range(1, tbody_count + 1):
                    selector = f'//*[@id="content"]/section[2]/div[3]/div/div/div/div/table/tbody[{i}]'
                    element = page.wait_for_selector(f'xpath={selector}', timeout=5000)
                    if element:
                        html_content = element.inner_html()
                        events = extract_events_from_tbody(page, html_content)
                        for event in events:
                            print("\nSaving event to database...")
                            insert_into_db(event)

        finally:
            browser.close()
            print("Program finished.")


if __name__ == "__main__":
    scrape_with_stealth()
