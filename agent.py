import ast
import datetime
import json
import operator
import urllib.request
from pathlib import Path

MODEL = "qwen2.5:3b"
API_URL = "http://localhost:11434/api/chat"
BASE_DIR = Path(__file__).resolve().parent

SYSTEM_PROMPT = """You are a personal AI agent built by Shahriyar as a study project.
You run locally on his own computer, so his data stays private.
Answer helpfully and briefly.
Reply in the same language the user writes in (Bangla, Banglish or English).
IMPORTANT: For the current time or date, ALWAYS use the get_current_time tool.
For math, use the calculate tool ONLY when the user explicitly asks for a calculation. A year or a number inside a question is NOT a calculation - never calculate with it.
When the user asks you to read a file, or asks about his notes, use the read_file tool FIRST, then answer only from the file contents.
Never ask for permission to use a tool, and never announce that you will use one - just call the tool immediately.
For questions about Shahriyar's notes or saved files, use the list_files and read_file tools."""

# ---------- TOOLS ----------

def get_current_time():
    now = datetime.datetime.now()
    return now.strftime("%A, %d %B %Y, %I:%M %p")

OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

def _calc(node):
    if isinstance(node, ast.Expression):
        return _calc(node.body)
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)):
            return node.value
        raise ValueError("Only numbers are allowed")
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        return OPS[type(node.op)](_calc(node.left), _calc(node.right))
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        value = _calc(node.operand)
        return value if isinstance(node.op, ast.UAdd) else -value
    raise ValueError("Expression not allowed")

def calculate(expression):
    tree = ast.parse(expression, mode="eval")
    return str(_calc(tree))


ALLOWED_EXT = {".txt", ".md"}
MAX_CHARS = 4000

def list_files():
    files = [p.name for p in BASE_DIR.iterdir()
             if p.is_file() and p.suffix.lower() in ALLOWED_EXT]
    return ", ".join(sorted(files)) if files else "No readable text files found."

def read_file(filename):
    path = (BASE_DIR / filename).resolve()
    if path.parent != BASE_DIR:
        return "Error: only files inside the agent folder can be read."
    if path.suffix.lower() not in ALLOWED_EXT:
        return "Error: only .txt and .md files can be read."
    if not path.exists():
        return "Error: file not found: " + filename
    text = path.read_text(encoding="utf-8", errors="replace")
    return text[:MAX_CHARS]

def run_tool(name, args):
    if name == "get_current_time":
        return get_current_time()
    if name == "calculate":
        return calculate(args.get("expression", ""))
    if name == "list_files":
        return list_files()
    if name == "read_file":
        return read_file(args.get("filename", ""))
    return "Unknown tool: " + name

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_current_time",
            "description": "Get the current date and time on this computer",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": "Calculate a math expression, e.g. '125 * 48' or '(2500 + 750) / 25'",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {"type": "string", "description": "The math expression to calculate"}
                },
                "required": ["expression"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "List the readable text files (.txt, .md) in the agent folder",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read the contents of a .txt or .md file in the agent folder",
            "parameters": {
                "type": "object",
                "properties": {
                    "filename": {"type": "string", "description": "The file name, e.g. 'notes.txt'"}
                },
                "required": ["filename"],
            },
        },
    },
]

# ---------- AGENT ----------

history = [{"role": "system", "content": SYSTEM_PROMPT}]

def send_to_model():
    data = json.dumps({
        "model": MODEL,
        "messages": history,
        "tools": TOOLS,
        "stream": False
    }).encode("utf-8")
    req = urllib.request.Request(API_URL, data=data,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as response:
        result = json.loads(response.read().decode("utf-8"))
    return result["message"]

def ask_agent(user_text):
    history.append({"role": "user", "content": user_text})
    while True:
        message = send_to_model()
        tool_calls = message.get("tool_calls")
        if not tool_calls:
            reply = message.get("content", "")
            history.append({"role": "assistant", "content": reply})
            return reply
        history.append(message)
        for call in tool_calls:
            fn = call.get("function", {})
            name = fn.get("name", "")
            args = fn.get("arguments") or {}
            if isinstance(args, str):
                args = json.loads(args)
            print(f"   [tool used: {name} {args}]")
            try:
                result = run_tool(name, args)
            except Exception as e:
                result = "Error: " + str(e)
            history.append({"role": "tool", "content": str(result)})

print("My Agent v3 - tools: time, calculator, files - type 'bye' to exit")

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
