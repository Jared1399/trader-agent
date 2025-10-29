import questionary
from scrapers.trader_agent import trader_agent

def select_agent_instrument():
    option = questionary.select(
      "Select your instrument to trade",
      choices=[
          "Gold/USD", 
          "EUR/USD",
          "GBP/USD",
      ]
    ).ask()
    print(f"Running agent for {option} trades")
    trader_agent(option)





if __name__ == "__main__":  
  select_agent_instrument()