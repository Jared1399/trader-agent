#this is just a test file so I can write whatever I want to try
from openai import OpenAI
import sys
from pathlib import Path

project_root = Path(__file__).resolve().parents[1]
if str(project_root) not in sys.path:
	sys.path.insert(0, str(project_root))

from config.settings import ( OPENAI_API_KEY,OPENAI_API_URL )

client = OpenAI(api_key=OPENAI_API_KEY, base_url=OPENAI_API_URL)

models = client.models.list()
print(models)