import json
import os
import sys
import uuid

import uvicorn
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

from assistant.auth import login, resolve_token
from assistant.config import WINDOW, redis_client
from assistant.graph import graph
from assistant.memory import (
    history_key,
    list_threads,
    load_history,
    threads_key,
    touch_thread,
)
from assistant.tools import cart_key, view_cart

app = FastAPI(title="Hopscotch Shopping Assistant")

# Which copy answered. Set when the copy starts (see the bottom of this file).
INSTANCE = os.getenv("INSTANCE", "copy")


class LoginRequest(BaseModel):
    email: str


class ChatRequest(BaseModel):
    thread_id: str
    message: str


def user_from_header(authorization: str) -> str:
    token = authorization.removeprefix("Bearer ").strip()
    user_id = resolve_token(token)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Please sign in again.")
    return user_id


def new_thread(user_id: str) -> str:
    thread_id = f"thread_{uuid.uuid4().hex[:8]}"
    touch_thread(user_id, thread_id)
    return thread_id


@app.post("/login")
def login_route(body: LoginRequest):
    token = login(body.email)
    if token is None:
        raise HTTPException(status_code=404, detail="No Hopscotch account with that email.")
    user_id = resolve_token(token)
    # Every new sign-in opens this user's most recent chat.
    threads = list_threads(user_id)
    thread_id = threads[0] if threads else new_thread(user_id)
    return {"token": token, "thread_id": thread_id, "served_by": INSTANCE}


@app.post("/threads")
def new_thread_route(authorization: str = Header(default="")):
    user_id = user_from_header(authorization)
    return {"thread_id": new_thread(user_id), "served_by": INSTANCE}


@app.get("/threads")
def list_threads_route(authorization: str = Header(default="")):
    """This user's chats, most recent first, each titled by its first question."""
    user_id = user_from_header(authorization)
    chats = []
    for thread_id in list_threads(user_id):
        # The list is newest first, so index -1 is the chat's first question.
        first = redis_client.lindex(history_key(user_id, thread_id), -1)
        title = json.loads(first)["data"]["content"][:40] if first else "New chat"
        chats.append({"thread_id": thread_id, "title": title})
    return {"threads": chats, "served_by": INSTANCE}


@app.post("/chat")
def chat_route(body: ChatRequest, authorization: str = Header(default="")):
    user_id = user_from_header(authorization)
    config = {"configurable": {"user_id": user_id, "thread_id": body.thread_id}}
    result = graph.invoke({"question": body.message}, config=config)
    touch_thread(user_id, body.thread_id)
    return {"answer": result["messages"][-1].content, "served_by": INSTANCE}


@app.get("/history/{thread_id}")
def history_route(thread_id: str, authorization: str = Header(default="")):
    """Everything the demo screen shows: the chat, the cart and what Redis holds."""
    user_id = user_from_header(authorization)
    messages = load_history(user_id, thread_id, window=200)
    key = history_key(user_id, thread_id)
    cart = view_cart.invoke({}, config={"configurable": {"user_id": user_id}})
    return {
        "messages": [{"role": m.type, "content": m.content} for m in messages],
        "cart": cart,
        "redis": {
            "user_id": user_id,
            "history_key": key,
            "stored": redis_client.llen(key),
            "window": WINDOW,
            "threads_key": threads_key(user_id),
            "threads": redis_client.zcard(threads_key(user_id)),
            "cart_key": cart_key(user_id),
        },
        "served_by": INSTANCE,
    }


@app.get("/health")
def health():
    return {"status": "ok", "served_by": INSTANCE}


if __name__ == "__main__":
    # python api.py 8001  starts one copy; python api.py 8002  starts a second, separate copy.
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8001
    INSTANCE = f"copy :{port} (pid {os.getpid()})"
    uvicorn.run(app, host="127.0.0.1", port=port)
