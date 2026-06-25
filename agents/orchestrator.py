"""
Tiffin Mitra - Orchestrator Agent
Classifies the incoming request's intent and routes it to the correct sub-agent.
Logs every routing decision for the audit trail / reasoning display.
"""

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))
from agents import inquiry_agent, content_agent, insights_agent, llm_client, memory

INTENT_KEYWORDS = {
    "content_request": ["post", "caption", "instagram", "whatsapp status", "hashtag", "promote", "advertise"],
    "offer_request": ["offer", "discount", "promotion", "deal", "combo"],
    "sales_insight": ["sales", "insight", "summary", "revenue", "performance", "today's report", "how are we doing"],
    "customer_inquiry": ["menu", "timing", "open", "close", "price", "cost", "deliver", "payment", "hour"],
}

VALID_INTENTS = set(INTENT_KEYWORDS.keys())


FILLER_PHRASES = [
    "give me a post idea for", "post idea for", "create a post about",
    "write a caption for", "caption for", "instagram post for",
    "promote", "advertise",
]


def _extract_theme(user_input):
    text = user_input.strip()
    lowered = text.lower()
    for phrase in FILLER_PHRASES:
        if phrase in lowered:
            idx = lowered.find(phrase) + len(phrase)
            remainder = text[idx:].strip()
            if remainder:
                return remainder
    return text if text else "today's special"


def classify_intent_rule_based(user_input):
    text = user_input.lower()
    scores = {intent: 0 for intent in INTENT_KEYWORDS}
    for intent, keywords in INTENT_KEYWORDS.items():
        for kw in keywords:
            if kw in text:
                scores[intent] += 1

    best_intent = max(scores, key=scores.get)
    if scores[best_intent] == 0:
        return "customer_inquiry"  # safe default
    return best_intent


def classify_intent_llm(user_input, session_id=None):
    """Asks the LLM to classify intent into one of the 4 fixed categories.
    Returns None if the LLM is unavailable or returns something unparseable,
    so the caller can fall back to classify_intent_rule_based."""
    history_block = memory.format_history_for_prompt(session_id) if session_id else ""
    prompt = (
        f"{history_block}"
        "You are an intent classifier for a tiffin center's AI assistant. "
        "Classify the user's message into EXACTLY ONE of these categories:\n"
        "- customer_inquiry (questions about menu, timings, pricing, delivery, payment)\n"
        "- content_request (wants a social media post/caption)\n"
        "- sales_insight (wants a sales summary/report)\n"
        "- offer_request (wants a discount/offer/promotion suggestion)\n\n"
        f"User message: \"{user_input}\"\n\n"
        "Reply with ONLY the category name, nothing else."
    )
    raw = llm_client.generate(prompt, max_output_tokens=20)
    if raw is None:
        return None
    candidate = raw.strip().lower().split()[0] if raw.strip() else ""
    candidate = candidate.strip(".,:;\"'")
    return candidate if candidate in VALID_INTENTS else None


def classify_intent(user_input, session_id=None):
    """Tries LLM classification first; falls back to rule-based keyword
    matching if the LLM is unavailable (no API key, quota exceeded, network
    error, or an unparseable response). This fallback is what keeps the
    system fully functional offline."""
    llm_result = classify_intent_llm(user_input, session_id=session_id)
    if llm_result is not None:
        return llm_result, "llm"
    return classify_intent_rule_based(user_input), "rule_based"


def handle_request(user_input, action_hint=None, session_id="default"):
    """
    action_hint: optional explicit action from UI buttons
      ('ask' / 'content' / 'insight' / 'offer') to skip classification ambiguity.
    session_id: identifies the conversation, used for short-term memory.
    """
    classification_method = "explicit_action"
    if action_hint == "ask":
        intent = "customer_inquiry"
    elif action_hint == "content":
        intent = "content_request"
    elif action_hint == "insight":
        intent = "sales_insight"
    elif action_hint == "offer":
        intent = "offer_request"
    else:
        intent, classification_method = classify_intent(user_input, session_id=session_id)

    trail = [f"Orchestrator: classified intent -> {intent} (via {classification_method})"]

    if intent == "customer_inquiry":
        result = inquiry_agent.handle_inquiry(user_input)
    elif intent == "content_request":
        theme = _extract_theme(user_input)
        result = content_agent.generate_content(theme)
    elif intent in ("sales_insight", "offer_request"):
        result = insights_agent.get_insight()
    else:
        result = inquiry_agent.handle_inquiry(user_input)

    memory.add_turn(session_id, "user", user_input or f"[{action_hint} button]")
    memory.add_turn(session_id, "agent", result["answer"][:200])

    full_trail = trail + result["reasoning_trail"]
    return {
        "agent": result["agent"],
        "answer": result["answer"],
        "reasoning_trail": full_trail,
        "intent": intent,
        "classification_method": classification_method,
    }


if __name__ == "__main__":
    tests = [
        ("What's on the menu today?", "ask"),
        ("Give me a post idea for Pesarattu", "content"),
        ("How are sales doing? Any offer suggestion?", "insight"),
        ("Suggest an offer for us", "offer"),
    ]
    for question, hint in tests:
        print("Q:", question)
        result = handle_request(question, action_hint=hint)
        print("Agent:", result["agent"])
        print("Answer:", result["answer"])
        print("Trail:", " | ".join(result["reasoning_trail"]))
        print("=" * 60)
