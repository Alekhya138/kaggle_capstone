"""
Tiffin Mitra - Conversational Memory
Minimal in-memory, per-session store of the last N exchanges. This is
intentionally simple (no DB) - it is enough to demonstrate context
continuity (e.g. "what about tomorrow?" referring to a previous question)
without adding infrastructure complexity for a capstone-scale project.
"""

MAX_TURNS = 5
_sessions = {}  # session_id -> list of {"role": "user"/"agent", "text": str}


def add_turn(session_id: str, role: str, text: str):
    if session_id not in _sessions:
        _sessions[session_id] = []
    _sessions[session_id].append({"role": role, "text": text})
    _sessions[session_id] = _sessions[session_id][-MAX_TURNS:]


def get_history(session_id: str):
    return _sessions.get(session_id, [])


def format_history_for_prompt(session_id: str) -> str:
    """Turns recent history into a short text block to prepend to LLM prompts."""
    history = get_history(session_id)
    if not history:
        return ""
    lines = [f"{turn['role']}: {turn['text']}" for turn in history]
    return "Recent conversation:\n" + "\n".join(lines) + "\n\n"


def clear_session(session_id: str):
    _sessions.pop(session_id, None)


if __name__ == "__main__":
    add_turn("test-session", "user", "What's today's menu?")
    add_turn("test-session", "agent", "Idli, Dosa, Pesarattu...")
    add_turn("test-session", "user", "What about tomorrow?")
    print(format_history_for_prompt("test-session"))
