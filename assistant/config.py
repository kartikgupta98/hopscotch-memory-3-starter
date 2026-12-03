import os

import dotenv
from langchain_openai import ChatOpenAI
from redis import Redis

dotenv.load_dotenv()

# Memory 1 used OPEN_ROUTER_API_KEY, LangGraph 4 used OPENROUTER_API_KEY. Either works.
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY") or os.getenv("OPEN_ROUTER_API_KEY")
REDIS_URL = os.getenv("REDIS_URL")

if not OPENROUTER_API_KEY:
    raise SystemExit("OPENROUTER_API_KEY is missing: copy .env.example to .env and add your key.")
if not REDIS_URL:
    raise SystemExit("REDIS_URL is missing: add the Redis URL you used in Memory 1 to .env.")

# The same model and OpenRouter setup as LangGraph 4.
llm = ChatOpenAI(
    openai_api_key=OPENROUTER_API_KEY,
    openai_api_base="https://openrouter.ai/api/v1",
    model_name="openai/gpt-4o-mini-2024-07-18",
    temperature=0,
)

# One connection pool per running copy, created once when the copy starts.
# decode_responses=True gives back str instead of bytes.
redis_client = Redis.from_url(REDIS_URL, decode_responses=True)

TOKEN_TTL_SECONDS = 60 * 60          # a sign-in lasts one hour
CHAT_TTL_SECONDS = 7 * 24 * 60 * 60  # a chat nobody touches for 7 days is deleted
CART_TTL_SECONDS = 7 * 24 * 60 * 60  # so is a cart
WINDOW = 20                          # messages sent to the model each turn (keep it even)
