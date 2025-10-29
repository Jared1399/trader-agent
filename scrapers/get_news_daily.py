from datetime import datetime
from playwright.sync_api import sync_playwright
from playwright_stealth import Stealth
import time, random
from scrapers.historic_news_scrapper import extract_events_from_tbody
from config.settings import (
    FX_DATA_SOURCE, AU_DATA_SOURCE
)

def get_todays_url(option="FX"):
    base_urls = {
        "AU":AU_DATA_SOURCE,
        "FX":FX_DATA_SOURCE
    }

    date = datetime.now().strftime("%b%d.%Y").lower()
    url = base_urls[option]

    return f"{url}{date}-{date}"

def scrape_todays_news(interest=None):
	with Stealth().use_sync(sync_playwright()) as p:
		browser = p.chromium.launch(headless=True)
		page = browser.new_page()
		output=''
		try:
			url = get_todays_url()

			for attempt in range(2):
				try:
					page.goto(url, wait_until='networkidle', timeout=15000)
					break
				except Exception:
					time.sleep(random.uniform(2,4))

			if "Calendar" not in page.title():
				print("Blocked requests")
				return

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
					extracted = extract_events_from_tbody(page, html_content)
					filtered = [e for e in extracted if e.get('currency') in interest]

					for item in filtered:
						output += f"{item['currency']} {item['description']},\n"

		finally:
			browser.close()
			print("Finished scraping.")

		return output
	

if __name__ == "__main__":
	print(scrape_todays_news(interest=['NZD','USD']))