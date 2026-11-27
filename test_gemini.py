
import os
from dotenv import load_dotenv
from google import genai

# Load environment variables from .env
load_dotenv()

# Read API key
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError(
        "GEMINI_API_KEY not found. Check your .env file."
    )

# Initialize Gemini client
client = genai.Client(api_key=api_key)

print("Gemini client initialized successfully!")

try:
    # Send a test prompt
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents="Explain what a RAG pipeline is in exactly 2 sentences."
    )

    print("\nGemini API Response:")
    print(response.text)

    print("\nGemini API connection test successful!")

except Exception as e:
    print("\nGemini API connection failed!")
    print("Error:", e)
