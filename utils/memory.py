from typing import List, Dict

MAX_MESSAGES = 16

def add_message(history: List[Dict[str, str]], role: str, content: str):
    history.append({"role": role, "content": content})
    # Keep a bounded recent history to control prompt size.
    if len(history) > MAX_MESSAGES:
        del history[:-MAX_MESSAGES]
    return history

def format_history(history: List[Dict[str, str]]) -> str:
    if not history:
        return "No previous conversation."
    return "\n".join(
        f"{item['role'].upper()}: {item['content']}"
        for item in history
    )
