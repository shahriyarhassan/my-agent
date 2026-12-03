# My Agent

My own personal AI agent - a study project, built step by step.
Runs 100% locally and free with Ollama, so my data stays on my computer.

## Phase 1 (done - 3 Dec 2026)
- Terminal chatbot using Ollama + Qwen2.5 3B
- Remembers the conversation while it runs (history)

## Phase 2 (in progress)
- Tools via Ollama tool calling - done: get_current_time, calculate (safe, AST-based)
- Desktop shortcut: run_agent.bat (double-click to start)
- Next: file reading, web search

## How to run
1. Install Ollama
2. ollama pull qwen2.5:3b
3. python agent.py   (or double-click run_agent.bat)

## Roadmap
- Phase 2: tools (time, calculator, files, web search)
- Phase 3: long-term memory + my own notes/reminders
- Phase 4: Gmail/Calendar integration + simple UI (desktop app first, phone later)
