# Sale-day surge: many parents shop at the same moment, spread across both copies.
# Start both copies first, then run:  python surge.py 10
# Each parent gives a size and adds a thermal set on one copy, then asks for the size back on the other.

import sys
from concurrent.futures import ThreadPoolExecutor

import requests

from assistant.config import redis_client
from assistant.tools import cart_key

COPIES = ["http://127.0.0.1:8001", "http://127.0.0.1:8002"]
SIZES = ["3-4Y", "4-5Y", "5-6Y", "6-7Y"]


def shop(n: int) -> dict:
    email, size = f"parent{n:02d}@example.com", SIZES[n % len(SIZES)]
    first, second = COPIES[n % 2], COPIES[(n + 1) % 2]  # the two messages land on different copies

    login = requests.post(first + "/login", json={"email": email}, timeout=30).json()
    headers = {"Authorization": f"Bearer {login['token']}"}

    message = f"My child wears {size} and my budget is 1,000. Add the thermal set TH-301 in that size."
    requests.post(first + "/chat", headers=headers, timeout=90,
                  json={"thread_id": login["thread_id"], "message": message})
    reply = requests.post(second + "/chat", headers=headers, timeout=90,
                          json={"thread_id": login["thread_id"], "message": "Which size did I tell you?"}).json()
    return {"n": n, "size": size, "answer": reply["answer"]}


if __name__ == "__main__":
    parents = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    with ThreadPoolExecutor(max_workers=parents) as pool:
        results = list(pool.map(shop, range(1, parents + 1)))

    recalled = own_cart = 0
    for r in results:
        cart = redis_client.hgetall(cart_key(f"user_{100 + r['n']}"))  # fields look like "TH-301|5-6Y"
        only_mine = all(field.endswith("|" + r["size"]) for field in cart)
        recalled += r["size"] in r["answer"]
        own_cart += only_mine
        print(f"parent{r['n']:02d} said {r['size']}: cart {list(cart)}, answer {r['answer'][:40]!r}")

    print(f"\nAnswers that recalled the right size on the other copy: {recalled} of {parents}")
    print(f"Carts holding only their owner's size: {own_cart} of {parents}")
