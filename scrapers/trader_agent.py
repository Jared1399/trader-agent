from openai import OpenAI
import time
import requests
from utils.FAISS_search import semantic_search_faiss
from scrapers.get_news_daily import scrape_todays_news
from utils.telegram_bot import send_message_telegram
from config.settings import (
    OPENAI_API_KEY, AGENT_PROMPT, MODEL_CONTEXT,OPENAI_API_URL
)

COST_PER_1000_TOKENS = 0.00015
client = OpenAI(api_key=OPENAI_API_KEY, base_url=OPENAI_API_URL)

def trader_agent(instrument=None):
    now = int(time.time())
    two_hours_ago = now - 7200 
    base_url = "https://mds-api.forexfactory.com/bars"
    headers = {"User-Agent": "Mozilla/5.0"}


    m1_data = None
    m5_data = None

    for interval in ["M1", "M5"]:
        params = {
            "instrument": instrument,
            "interval": interval,
            "from": two_hours_ago,
            "to": now,
            "per_page": 100,
            "extra_fields": ""
        }

        print(f"\nFetching interval {interval} data...")
        try:
            response = requests.get(base_url, params=params, headers=headers)
            print("Status:", response.status_code)

            
            if response.headers.get("content-type", "").startswith("application/json"):
                data = response.json()
                print(f"{interval} data succesfully received")

                
                if interval == "M1":
                    for item in data['data']:
                        item.pop('data_source_id', None)
                    m1_data = data
                else:
                    for item in data['data']:
                        item.pop('data_source_id', None)
                    m5_data = data

            else:
                print(f"Non valid response for {interval} data:")
                print(response.text[:300])

        except Exception as e:
            print(f"Request error on ({interval}): {e}")

    print(f"\n[{params.get('instrument')}]")
    print("M1:", "Data loaded" if m1_data else "No data")
    print("M5:", "Data loaded" if m5_data else "No data")

    interest =  str(params.get('instrument')).split("/") 
    todays_news = scrape_todays_news(interest=interest)
    similar_news = semantic_search_faiss(query_text=str(todays_news), currency_list=interest, top_n=3)

    insights = ''

    for news in similar_news:
        insights += f"{news['metadata']['description']}\n"

    prompt = str(AGENT_PROMPT).format(
        pair=params.get("instrument"),
        todays_news=todays_news,
        insights=insights,
        m1_data=m1_data,
        m5_data=m5_data,
    )

    model_context = str(MODEL_CONTEXT) 

    print("sending prompt")

    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": model_context},
            {"role": "user", "content": prompt}
        ],
        extra_body={
            "enable_thinking": True,
            "cache": {
                "mode": "none" 
            }
        },
        stream=False
    )

    if response.usage and hasattr(response.usage, "total_tokens"):
        total_tokens = response.usage.total_tokens
        cost_usd = total_tokens / 1000 * COST_PER_1000_TOKENS
        print(f"Total token amount: {total_tokens}")
        print(f"Approximated cost for this request: ${cost_usd:.5f} USD")
    else:
        print("Could not get total token amount.")
        
    print(response.choices[0].message.content)
    send_message_telegram(response.choices[0].message.content)



if __name__ == "__main__":
    trader_agent()