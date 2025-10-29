from telegram import Bot
import asyncio
import json
import re
from config.settings import (
    TELEGRAM_BOT_TOKEN, TELEGRAM_BOT_CHAT_ID
)

def format_signal_message(input_text) -> str:
    if isinstance(input_text, dict):
        signal = input_text
    else:
        try:
            signal = json.loads(input_text)
        except Exception:
            try:
                cleaned = re.sub(r"```[a-zA-Z]*\n", "", input_text)
                cleaned = cleaned.replace('```', '')
                start = cleaned.find('{')
                end = cleaned.rfind('}')
                if start != -1 and end != -1:
                    json_str = cleaned[start:end+1]
                    signal = json.loads(json_str)
                else:
                    raise
            except Exception:
                signal = { 'type': 'UNKNOWN', 'entry': '', 'tp': [], 'sl': '', 'lot_size': '' }
    signal_type = signal.get('type', '')
    
    if "BUY" in signal_type.upper():
        icon = "🟢"
    elif "SELL" in signal_type.upper():
        icon = "🔴"
    else:
        icon = "⚪"
    
    tp = signal.get('tp', [])
    if len(tp) == 2:
        tp_text = f"[{tp[0]}, {tp[1]}]"
    elif len(tp) == 1:
        tp_text = f"{tp[0]}"
    else:
        tp_text = f"{tp}"
    
    message = f"""
💥💥 NEW {signal.get('symbol')} POSITION 💥💥
{"="*36}

{icon} {signal_type}
💰 Lot Size: {signal.get('lot_size')}
📍 Entry Price: {signal.get('entry')}
🎯 Take Profit: {tp_text}
🛑 Stop Loss: {signal.get('sl')}
{"="*36}
"""
    
    return message

def send_message_telegram(mensaje):

    async def enviar():
        bot = Bot(token=str(TELEGRAM_BOT_TOKEN))
        await bot.send_message(chat_id=str(TELEGRAM_BOT_CHAT_ID), text=format_signal_message(mensaje))
    
    asyncio.run(enviar())



if __name__ == "__main__":
  signal = {
      'type': 'BUY MARKET', 
      'entry': 1.2350, 
      'tp': [1.2400, 1.2450], 
      'sl': 1.2300, 
      'timeframe': 'M5', 
      'lot_size': 0.1
  }

  send_message_telegram(signal)