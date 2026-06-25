"""
Tiffin Mitra - Inquiry Agent
Answers customer questions about menu, timings, pricing, delivery area.
Strictly scoped: refuses to answer anything outside business data.
Currently rule-based (deterministic lookups via MCP); a natural next step
is to route through agents/llm_client.py the same way content_agent.py and
insights_agent.py do, for more natural phrasing of answers.
"""

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))
from mcp_server import client as mcp_client

BUSINESS_ID = "TIF001"

OUT_OF_SCOPE_KEYWORDS = [
    "weather", "stock market", "politics", "movie", "cricket score",
    "news", "joke", "who is the prime minister", "capital of"
]


def _is_out_of_scope(question: str) -> bool:
    q = question.lower()
    return any(kw in q for kw in OUT_OF_SCOPE_KEYWORDS)


def handle_inquiry(question: str) -> dict:
    """Main entry point. Returns a dict with the answer and reasoning trail."""
    trail = ["Orchestrator -> Inquiry Agent"]

    if _is_out_of_scope(question):
        trail.append("Inquiry Agent: detected out-of-scope question -> refused")
        return {
            "agent": "Inquiry Agent",
            "answer": (
                "Sorry, I can only help with questions about our menu, timings, "
                "pricing, and delivery area. Could you ask something about the "
                "tiffin center instead?"
            ),
            "reasoning_trail": trail,
        }

    q = question.lower()

    if any(k in q for k in ["menu", "items", "food", "what do you have", "dishes"]):
        trail.append("Inquiry Agent -> MCP Server: get_menu")
        menu_data = mcp_client.get_menu(BUSINESS_ID)
        items = ", ".join(f"{m['item']} (₹{m['price']})" for m in menu_data.get("menu", []))
        answer = f"Here's our menu: {items}."

    elif any(k in q for k in ["time", "open", "close", "hours", "sunday", "monday"]):
        trail.append("Inquiry Agent -> MCP Server: get_business_info")
        info = mcp_client.get_business_info(BUSINESS_ID)
        timings = info.get("timings", {})
        answer = "Our timings: " + "; ".join(f"{day}: {hrs}" for day, hrs in timings.items())

    elif any(k in q for k in ["price", "cost", "how much", "rate"]):
        trail.append("Inquiry Agent -> MCP Server: get_menu")
        menu_data = mcp_client.get_menu(BUSINESS_ID)
        items = ", ".join(f"{m['item']}: ₹{m['price']}" for m in menu_data.get("menu", []))
        answer = f"Here are our prices: {items}."

    elif any(k in q for k in ["deliver", "area", "location", "address"]):
        trail.append("Inquiry Agent -> MCP Server: get_business_info")
        info = mcp_client.get_business_info(BUSINESS_ID)
        answer = (
            f"We are located in {info.get('location')}. "
            f"We deliver: {info.get('delivery_area')}."
        )

    elif any(k in q for k in ["payment", "upi", "cash", "pay"]):
        trail.append("Inquiry Agent -> MCP Server: get_business_info")
        info = mcp_client.get_business_info(BUSINESS_ID)
        modes = ", ".join(info.get("payment_modes", []))
        answer = f"We accept: {modes}."

    else:
        trail.append("Inquiry Agent -> MCP Server: get_business_info (general fallback)")
        info = mcp_client.get_business_info(BUSINESS_ID)
        answer = (
            f"Welcome to {info.get('business_name')}! You can ask me about our "
            f"menu, timings, pricing, delivery area, or payment options."
        )

    return {"agent": "Inquiry Agent", "answer": answer, "reasoning_trail": trail}


if __name__ == "__main__":
    print(handle_inquiry("What's today's menu?"))
    print(handle_inquiry("Are you open on Sunday?"))
    print(handle_inquiry("What's the weather today?"))
