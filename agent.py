import ast
import datetime
import json
import operator
import urllib.request

MODEL = "qwen2.5:3b"
API_URL = "http://localhost:11434/api/chat"

SYSTEM_PROMPT = """You are a personal AI agent built by Shahriyar as a study project.
You run locally on his own computer, so his data stays private.
Answer helpfully and briefly.
Reply in the same language the user writes in (Bangla, Banglish or English).
IMPORTANT: For the current time or date, ALWAYS use the get_current_time tool.
For any math calculation, ALWAYS use the calculate tool - never calculate in your head."""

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

def run_tool(name, args):
    if name == "get_current_time":
        return get_current_time()
    if name == "calculate":
        return calculate(args.get("expression", ""))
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

print("My Agent v2 - tools: time, calculator - type 'bye' to exit")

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
