import os
import requests

# Use Jina AI API for embedding instead of local PyTorch
def get_embedding(text):
    api_key = os.getenv("JINA_API_KEY")
    url = "https://api.jina.ai/v1/embeddings"
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": "jina-embeddings-v2-base-en",
        "input": [text]
    }
    
    response = requests.post(url, headers=headers, json=data)
    return response.json()['data'][0]['embedding']