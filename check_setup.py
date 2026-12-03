# Run this first: python check_setup.py
# It checks the three things the session needs: the packages, Redis and the model.

from assistant.config import llm, redis_client

print("1. Packages: OK")

try:
    redis_client.ping()
    print("2. Redis: OK")
except Exception as e:
    raise SystemExit(f"2. Redis: FAILED ({type(e).__name__}). Check REDIS_URL in .env. Upstash URLs start with rediss://")

try:
    reply = llm.invoke("Reply with the single word OK.")
    print("3. Model:", reply.content)
except Exception as e:
    raise SystemExit(f"3. Model: FAILED ({type(e).__name__}). Check OPENROUTER_API_KEY in .env.")

print("\nAll set.")
