import requests
import streamlit as st

# Demo front end. Learners do not write this file.
# The browser keeps only the token and the open thread ID. Chats and the cart live in Redis.
COPIES = ["http://127.0.0.1:8001", "http://127.0.0.1:8002"]

EXAMPLES = [
    "My son is 5 and wears 5-6Y. Keep each item under 1,500.",
    "Show me jackets.",
    "Add the second one.",
    "Any sweaters?",
    "What's in my cart?",
]

st.set_page_config(page_title="Hopscotch Shopping Assistant", page_icon="🧥", layout="wide")
st.session_state.setdefault("requests_sent", 0)
st.session_state.setdefault("served", {})  # which copy wrote each answer, for the labels only


def call(method: str, path: str, body: dict | None = None):
    """Send each request to the next copy, like a load balancer. Skip a copy that is down."""
    for _ in COPIES:
        base = COPIES[st.session_state.requests_sent % len(COPIES)]
        st.session_state.requests_sent += 1
        try:
            headers = {"Authorization": f"Bearer {st.session_state.get('token', '')}"}
            r = requests.request(method, base + path, json=body, headers=headers, timeout=90)
        except requests.ConnectionError:
            continue
        if r.status_code == 401:
            st.session_state.pop("token", None)
            st.error("Your sign-in expired. Please sign in again.")
            st.stop()
        if r.status_code != 200:
            st.error(f"{base} answered {r.status_code}. Check that copy's terminal; it is often a Redis problem.")
            st.stop()
        return r.json()
    st.error("No copy is running. Start one with: python api.py 8001")
    st.stop()


def is_up(base: str) -> bool:
    try:
        return requests.get(base + "/health", timeout=2).ok
    except requests.RequestException:
        return False


def sign_in(email: str):
    result = call("POST", "/login", {"email": email})  # every sign-in gets a new token
    st.session_state.update(email=email, token=result["token"], thread_id=result["thread_id"])


def ask(text: str):
    st.session_state.question = text


def open_chat(thread_id: str):
    st.session_state.thread_id = thread_id


# ---------- Sign in ----------
if "token" not in st.session_state:
    st.title("🧥 Hopscotch winter sale")
    email = st.text_input("Email", value="asha@example.com")
    if st.button("Sign in", type="primary"):
        sign_in(email)
        st.rerun()
    st.caption("Sample accounts: asha@example.com, ravi@example.com, meera@example.com")
    st.stop()

# ---------- Send a message, typed or clicked ----------
question = st.chat_input("Tell me your child's size and budget, then ask for jackets, sweaters, boots...")
question = question or st.session_state.pop("question", None)
if question:
    reply = call("POST", "/chat", {"thread_id": st.session_state.thread_id, "message": question})
    st.session_state.served[reply["answer"]] = reply["served_by"]

screen = call("GET", f"/history/{st.session_state.thread_id}")
chats = call("GET", "/threads")["threads"]

# ---------- Left: account, chats, example questions ----------
with st.sidebar:
    st.header("🧥 Hopscotch")
    st.write(f"Signed in as {st.session_state.email}")
    if st.button("Sign out", width="stretch"):
        for key in ("token", "thread_id"):  # the browser forgets everything; Redis keeps the chats and cart
            st.session_state.pop(key)
        st.rerun()

    st.subheader("Your chats")
    if st.button("➕ New chat", width="stretch"):
        st.session_state.thread_id = call("POST", "/threads")["thread_id"]
        st.rerun()
    for chat in chats:
        is_open = chat["thread_id"] == st.session_state.thread_id
        st.button(chat["title"], key=chat["thread_id"], width="stretch", type="primary" if is_open else "secondary",
                  on_click=open_chat, args=(chat["thread_id"],))

    st.subheader("Try asking")
    for text in EXAMPLES:
        st.button(text, width="stretch", type="tertiary", on_click=ask, args=(text,))

# ---------- Middle: the chat. Right: what is behind it ----------
chat_col, info_col = st.columns([3, 2], gap="large")

with chat_col, st.container(height=520, border=True):
    for message in screen["messages"]:
        role = "user" if message["role"] == "human" else "assistant"
        with st.chat_message(role, avatar="🙂" if role == "user" else "🛍️"):
            st.markdown(message["content"])
            if message["content"] in st.session_state.served:
                st.caption(f":gray-badge[answered by {st.session_state.served[message['content']]}]")

with info_col:
    with st.container(border=True):
        st.markdown("**🛒 Cart**")
        for item in screen["cart"]["items"]:
            st.write(f"{item['quantity']} x {item['name']} ({item['size']})")
        st.markdown(f"**Total: INR {screen['cart']['total']:,}**")

    with st.container(border=True):
        st.markdown("**Backend copies**")
        for base in COPIES:
            st.markdown(f"{':green-badge[up]' if is_up(base) else ':red-badge[down]'} `{base}`")

    with st.container(border=True):
        redis = screen["redis"]
        st.markdown("**Inside Redis**")
        a, b, c = st.columns(3)
        a.metric("Stored", redis["stored"], help="Messages of this chat in Redis.")
        b.metric("Sent", min(redis["stored"], redis["window"]), help="Messages sent to the model (the window).")
        c.metric("Chats", redis["threads"], help="Chats this user has.")
        st.markdown(f"Token `{st.session_state.token[:8]}...` belongs to `{redis['user_id']}`")
        st.markdown(f"History `{redis['history_key']}`")
        st.markdown(f"Chat list `{redis['threads_key']}`")
        st.markdown(f"Cart `{redis['cart_key']}`")
        st.caption(f"This screen was loaded from {screen['served_by']}.")
