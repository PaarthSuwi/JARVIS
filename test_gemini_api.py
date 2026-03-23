
import asyncio
import httpx
import os
from dotenv import load_dotenv

load_dotenv()

async def test_combination(api_key, base_url, model):
    print(f"\n--- Testing: {base_url} | {model} ---")
    url = f"{base_url}chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": "Hello"}],
        "max_tokens": 10
    }
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(url, headers=headers, json=payload, timeout=10.0)
            print(f"Status: {response.status_code}")
            if response.status_code == 200:
                print("SUCCESS!")
                print(response.json()['choices'][0]['message']['content'])
                return True
            else:
                print(f"Error: {response.text[:200]}")
                return False
        except Exception as e:
            print(f"Exception: {e}")
            return False

async def main():
    api_key = os.getenv("API_KEY")
    
    combinations = [
        ("https://generativelanguage.googleapis.com/v1beta/openai/", "gemini-1.5-flash"),
        ("https://generativelanguage.googleapis.com/v1beta/openai/", "models/gemini-1.5-flash"),
        ("https://generativelanguage.googleapis.com/v1beta/", "gemini-1.5-flash"),
        ("https://generativelanguage.googleapis.com/v1beta/", "models/gemini-1.5-flash"),
        ("https://generativelanguage.googleapis.com/v1/openai/", "gemini-1.5-flash"),
        ("https://generativelanguage.googleapis.com/v1/openai/", "models/gemini-1.5-flash"),
    ]
    
    for base_url, model in combinations:
        if await test_combination(api_key, base_url, model):
            print(f"\n✅ FOUND WORKING CONFIG: BASE_URL={base_url}, MODEL_NAME={model}")
            break

if __name__ == "__main__":
    asyncio.run(main())
