import json
import urllib.request

MODEL = "qwen2.5:3b"
API_URL = "http://localhost:11434/api/chat"

SYSTEM_PROMPT = """You are a personal AI agent built by Shahriyar as a study project.
You run locally on his own computer, so his data stays private.
Answer helpfully and briefly.
Reply in the same language the user writes in (Bangla, Banglish or English)."""

history = [{"role": "system", "content": SYSTEM_PROMPT}]

def ask_agent(user_text):
    history.append({"role": "user", "content": user_text})
    data = json.dumps({
        "model": MODEL,
        "messages": history,
        "stream": False
    }).encode("utf-8")
    req = urllib.request.Request(API_URL, data=data,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as response:
        result = json.loads(response.read().decode("utf-8"))
    reply = result["message"]["content"]
    history.append({"role": "assistant", "content": reply})
    return reply

print("My Agent v1 - type 'bye' to exit")

while True:
    try:
        user_text = input("\nYou: ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\nAgent: Bye!")
        break
    if not user_text:
        continue
    if user_text.lower() in ("bye", "exit", "quit"):
        print("Agent: Bye!")
        break
    try:
        print("\nAgent:", ask_agent(user_text))
    except Exception:
        print("\n[Error] Ollama is not responding. Is Ollama running?")
