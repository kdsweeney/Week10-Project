import streamlit as st
import requests
import json
import os
import time
import uuid
from datetime import datetime

st.set_page_config(page_title="My AI Chat", layout="wide")

CHATS_DIR = "chats"
MEMORY_FILE = "memory.json"
API_URL = "https://router.huggingface.co/v1/chat/completions"
MODEL = "meta-llama/Llama-3.2-1B-Instruct"

os.makedirs(CHATS_DIR, exist_ok=True)


def load_token():
    try:
        token = st.secrets["HF_TOKEN"]
        if not token or token == "paste_your_hugging_face_token_here":
            return None
        return token
    except Exception:
        return None


def load_memory():
    if os.path.exists(MEMORY_FILE):
        try:
            with open(MEMORY_FILE) as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def save_memory(memory):
    with open(MEMORY_FILE, "w") as f:
        json.dump(memory, f, indent=2)


def load_all_chats():
    chats = {}
    for fname in sorted(os.listdir(CHATS_DIR)):
        if fname.endswith(".json"):
            path = os.path.join(CHATS_DIR, fname)
            try:
                with open(path) as f:
                    chat = json.load(f)
                chats[chat["id"]] = chat
            except Exception:
                pass
    return chats


def save_chat(chat):
    path = os.path.join(CHATS_DIR, f"{chat['id']}.json")
    with open(path, "w") as f:
        json.dump(chat, f, indent=2)


def delete_chat_file(chat_id):
    path = os.path.join(CHATS_DIR, f"{chat_id}.json")
    if os.path.exists(path):
        os.remove(path)


def new_chat():
    chat_id = str(uuid.uuid4())[:8]
    return {
        "id": chat_id,
        "title": "New Chat",
        "created_at": datetime.now().strftime("%b %d, %H:%M"),
        "messages": []
    }


def build_system_prompt(memory):
    if not memory:
        return "You are a helpful assistant."
    traits = ", ".join(f"{k}: {v}" for k, v in memory.items())
    return f"You are a helpful assistant. Here is what you know about the user: {traits}. Use this to personalize your responses."


def call_api(messages, token, stream=False):
    headers = {"Authorization": f"Bearer {token}"}
    payload = {
        "model": MODEL,
        "messages": messages,
        "max_tokens": 512,
        "stream": stream
    }
    return requests.post(API_URL, headers=headers, json=payload, stream=stream, timeout=60)


def stream_response(messages, token):
    try:
        response = call_api(messages, token, stream=True)
        if response.status_code != 200:
            yield f"API error {response.status_code}: {response.text}"
            return
        full_text = ""
        for line in response.iter_lines():
            if not line:
                continue
            line = line.decode("utf-8") if isinstance(line, bytes) else line
            if line.startswith("data:"):
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    chunk = json.loads(data)
                    delta = chunk["choices"][0]["delta"].get("content", "")
                    if delta:
                        full_text += delta
                        yield delta
                        time.sleep(0.02)
                except Exception:
                    pass
        return
    except Exception as e:
        yield f"Error: {e}"


def extract_memory(user_message, token):
    prompt = (
        f"Given this user message, extract any personal facts or preferences as a flat JSON object. "
        f"Keys might include name, interests, preferred_language, communication_style, favorite_topics, or similar. "
        f"If there is nothing to extract, return {{}}. Return only the JSON object, no explanation.\n\nMessage: {user_message}"
    )
    try:
        response = call_api([{"role": "user", "content": prompt}], token, stream=False)
        if response.status_code != 200:
            return {}
        text = response.json()["choices"][0]["message"]["content"].strip()
        start = text.find("{")
        end = text.rfind("}") + 1
        if start == -1 or end == 0:
            return {}
        return json.loads(text[start:end])
    except Exception:
        return {}


def generate_title(first_message):
    words = first_message.strip().split()
    title = " ".join(words[:6])
    return title if title else "New Chat"


if "chats" not in st.session_state:
    st.session_state.chats = load_all_chats()

if "active_chat_id" not in st.session_state:
    if st.session_state.chats:
        st.session_state.active_chat_id = list(st.session_state.chats.keys())[-1]
    else:
        chat = new_chat()
        st.session_state.chats[chat["id"]] = chat
        st.session_state.active_chat_id = chat["id"]

if "memory" not in st.session_state:
    st.session_state.memory = load_memory()

token = load_token()

with st.sidebar:
    st.title("Chats")

    if st.button("New Chat", use_container_width=True):
        chat = new_chat()
        st.session_state.chats[chat["id"]] = chat
        save_chat(chat)
        st.session_state.active_chat_id = chat["id"]
        st.rerun()

    with st.expander("User Memory", expanded=True):
        if st.button("Clear Memory", use_container_width=True, type="primary"):
            st.session_state.memory = {}
            save_memory({})
            st.rerun()

        if st.session_state.memory:
            st.json(st.session_state.memory)
        else:
            st.caption("No memory stored yet.")

    st.markdown("---")
    st.markdown("**Recent Chats**")

    chats_sorted = sorted(
        st.session_state.chats.values(),
        key=lambda c: c.get("created_at", ""),
        reverse=True
    )

    for chat in chats_sorted:
        cid = chat["id"]
        is_active = cid == st.session_state.active_chat_id
        col1, col2 = st.columns([4, 1])
        with col1:
            label = f"**{chat['title']}**\n\n{chat.get('created_at', '')}" if is_active else f"{chat['title']}\n\n{chat.get('created_at', '')}"
            if st.button(label, key=f"chat_{cid}", use_container_width=True):
                st.session_state.active_chat_id = cid
                st.rerun()
        with col2:
            if st.button("✕", key=f"del_{cid}"):
                delete_chat_file(cid)
                del st.session_state.chats[cid]
                if st.session_state.active_chat_id == cid:
                    remaining = list(st.session_state.chats.keys())
                    if remaining:
                        st.session_state.active_chat_id = remaining[-1]
                    else:
                        chat = new_chat()
                        st.session_state.chats[chat["id"]] = chat
                        save_chat(chat)
                        st.session_state.active_chat_id = chat["id"]
                st.rerun()

st.title("My AI Chat")

if not token:
    st.error("Hugging Face token not found. Add HF_TOKEN to .streamlit/secrets.toml to use this app.")
    st.stop()

active_chat = st.session_state.chats.get(st.session_state.active_chat_id)
if not active_chat:
    st.warning("No active chat found.")
    st.stop()

for msg in active_chat["messages"]:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

user_input = st.chat_input("Type a message and press Enter")

if user_input:
    active_chat["messages"].append({"role": "user", "content": user_input})

    if active_chat["title"] == "New Chat" and len(active_chat["messages"]) == 1:
        active_chat["title"] = generate_title(user_input)

    with st.chat_message("user"):
        st.markdown(user_input)

    system_prompt = build_system_prompt(st.session_state.memory)
    api_messages = [{"role": "system", "content": system_prompt}] + active_chat["messages"]

    with st.chat_message("assistant"):
        placeholder = st.empty()
        full_response = ""
        for chunk in stream_response(api_messages, token):
            full_response += chunk
            placeholder.markdown(full_response + "▌")
        placeholder.markdown(full_response)

    active_chat["messages"].append({"role": "assistant", "content": full_response})
    save_chat(active_chat)

    extracted = extract_memory(user_input, token)
    if extracted:
        st.session_state.memory.update(extracted)
        save_memory(st.session_state.memory)

    st.rerun()
