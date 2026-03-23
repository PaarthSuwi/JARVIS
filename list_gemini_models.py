
import asyncio
import httpx
import os
from dotenv import load_dotenv

load_dotenv()

async def list_models():
    api_key = os.getenv("API_KEY")
    print(f"Listing Models for Gemini API...")
    
    # Try both v1 and v1beta
    for version in ["v1", "v1beta"]:
        print(f"\n--- API Version: {version} ---")
        url = f"https://generativelanguage.googleapis.com/{version}/models?key={api_key}"
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(url, timeout=10.0)
                print(f"Status: {response.status_code}")
                if response.status_code == 200:
                    models = response.json().get("models", [])
                    for m in models:
                        print(f"  - {m['name']}")
                else:
                    print(f"Error: {response.text[:200]}")
            except Exception as e:
                print(f"Exception: {e}")

if __name__ == "__main__":
    asyncio.run(list_models())
