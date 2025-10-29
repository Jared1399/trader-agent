from ollama import Client

def generate_text_embedding(text):
  client = Client() 
  res = client.embeddings(model='mxbai-embed-large', prompt=text)
  return res['embedding']

if __name__ == "__main__":  
  print(generate_text_embedding("awa de uwu con mucho ewe")[:10])