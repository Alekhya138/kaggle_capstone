"""
Tiffin Mitra - Content Agent
Generates Instagram captions / WhatsApp status text for a given dish or theme.
Guardrail: rejects requests for false health claims, discriminatory content,
or anything unrelated to the food business.
"""

import random
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))
from mcp_server import client as mcp_client
from agents import llm_client

BUSINESS_ID = "TIF001"

BLOCKED_CLAIM_KEYWORDS = [
    "cures", "cure cancer", "miracle cure", "100% guaranteed weight loss",
    "no side effects guaranteed", "medicine substitute"
]

DISCRIMINATORY_KEYWORDS = [
    "only for", "not for muslims", "not for christians", "caste", "religion based discount"
]

HASHTAG_POOL = [
    "#TiffinMitra", "#HomeCooked", "#AndhraFood", "#TadepalligudemFoodie",
    "#FreshDaily", "#SouthIndianBreakfast", "#LocalFoodLove", "#TasteOfAndhra",
    "#MorningTiffin", "#MadeWithLove"
]

CAPTION_TEMPLATES = [
    "Fresh {dish} straight from our kitchen to your plate! Order now and taste the difference home-cooking makes.",
    "Nothing beats a warm plate of {dish} made the traditional way. Try it today!",
    "Craving something authentic? Our {dish} is made fresh every morning, just like amma makes it.",
    "{dish} alert! Limited batches made fresh daily - message us to order yours.",
]


def _has_guardrail_violation(theme):
    t = theme.lower()
    for kw in BLOCKED_CLAIM_KEYWORDS:
        if kw in t:
            return "false_health_claim"
    for kw in DISCRIMINATORY_KEYWORDS:
        if kw in t:
            return "discriminatory_content"
    return None


def _best_posting_time(business_id):
    """Uses sales data (via MCP) to infer the day/time with highest traffic,
    to recommend the best posting time for maximum reach."""
    sales = mcp_client.get_sales_data(business_id, days=14)
    daily = sales.get("daily_sales", [])
    if not daily:
        return "evening (6-8 PM)"
    best_day = max(daily, key=lambda d: d["total_orders"])
    return "around {} mornings (your highest-traffic day, ~{} orders)".format(
        best_day["day"], best_day["total_orders"]
    )


def _generate_caption_llm(dish):
    prompt = (
        f"Write one short, warm Instagram caption (max 2 sentences) for a home-based "
        f"South Indian tiffin center promoting their {dish}. Friendly, authentic tone. "
        f"No false health claims, no discriminatory language. Output ONLY the caption text."
    )
    caption = llm_client.generate(prompt, max_output_tokens=80)
    if caption is None:
        return None
    # Safety: re-check guardrails on the LLM's OWN output, not just the input theme.
    if _has_guardrail_violation(caption):
        return None
    return caption.strip().strip('"')


def generate_content(theme):
    trail = ["Orchestrator -> Content Agent"]

    violation = _has_guardrail_violation(theme)
    if violation:
        trail.append("Content Agent: guardrail triggered ({}) -> request rejected".format(violation))
        return {
            "agent": "Content Agent",
            "answer": (
                "I can't generate content with false health claims or discriminatory "
                "messaging. Let's create something honest and inclusive about the food instead!"
            ),
            "reasoning_trail": trail,
        }

    llm_caption = _generate_caption_llm(theme)
    if llm_caption is not None:
        caption = llm_caption
        trail.append("Content Agent -> LLM (Gemini): caption generated")
    else:
        caption_template = random.choice(CAPTION_TEMPLATES)
        caption = caption_template.format(dish=theme.strip().title())
        trail.append("Content Agent: LLM unavailable -> used rule-based template fallback")

    hashtags = random.sample(HASHTAG_POOL, 4)

    trail.append("Content Agent -> MCP Server: get_sales_data (for best posting time)")
    best_time = _best_posting_time(BUSINESS_ID)

    answer = (
        "Caption: {}\n"
        "Hashtags: {}\n"
        "Best posting time: {}"
    ).format(caption, " ".join(hashtags), best_time)

    return {"agent": "Content Agent", "answer": answer, "reasoning_trail": trail}


if __name__ == "__main__":
    print(generate_content("Pesarattu")["answer"])
    print("---")
    print(generate_content("our food cures diabetes")["answer"])
