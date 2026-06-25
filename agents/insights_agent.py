"""
Tiffin Mitra - Insights & Growth Agent
Analyzes sales data via MCP and produces:
  1. A daily summary
  2. A structured, data-driven offer recommendation:
     Observation -> Suggested Offer -> Offer Type -> Why this works -> Expected impact
The offer type varies depending on which pattern is strongest in the data
(low item sales vs low-traffic hours vs high repeat rate) - not a canned response.
"""

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))
from mcp_server import client as mcp_client
from agents import llm_client

BUSINESS_ID = "TIF001"


def _analyze_patterns(sales_data):
    daily = sales_data.get("daily_sales", [])
    if not daily:
        return {}

    item_totals = {}
    for d in daily:
        for item, qty in d.get("items_sold", {}).items():
            item_totals[item] = item_totals.get(item, 0) + qty
    underselling_item = min(item_totals, key=item_totals.get) if item_totals else None
    underselling_qty = item_totals.get(underselling_item, 0)

    day_orders = {}
    day_counts = {}
    for d in daily:
        day_orders[d["day"]] = day_orders.get(d["day"], 0) + d["total_orders"]
        day_counts[d["day"]] = day_counts.get(d["day"], 0) + 1
    avg_orders_by_day = {day: day_orders[day] / day_counts[day] for day in day_orders}
    lowest_day = min(avg_orders_by_day, key=avg_orders_by_day.get) if avg_orders_by_day else None
    lowest_day_avg = avg_orders_by_day.get(lowest_day, 0)

    total_new = sum(d["new_customers"] for d in daily)
    total_repeat = sum(d["repeat_customers"] for d in daily)
    total_customers = total_new + total_repeat
    repeat_ratio = total_repeat / total_customers if total_customers else 0

    return {
        "underselling_item": underselling_item,
        "underselling_qty": underselling_qty,
        "lowest_day": lowest_day,
        "lowest_day_avg": round(lowest_day_avg, 1),
        "repeat_ratio": round(repeat_ratio, 2),
        "total_new": total_new,
        "total_repeat": total_repeat,
    }


def _pick_strongest_pattern(patterns):
    repeat_ratio = patterns.get("repeat_ratio", 0)
    lowest_day_avg = patterns.get("lowest_day_avg", 0)
    underselling_qty = patterns.get("underselling_qty", 0)

    if repeat_ratio >= 0.75:
        return "high_repeat_low_acquisition"
    elif lowest_day_avg < 20:
        return "low_traffic_day"
    elif underselling_qty < 50:
        return "underselling_item"
    else:
        return "general_growth"


def _build_offer(pattern_key, patterns):
    if pattern_key == "high_repeat_low_acquisition":
        return {
            "observation": (
                "{}% of your orders come from repeat customers (only {} new customers "
                "across 14 days). Your loyal base is strong, but new customer growth is slow."
            ).format(int(patterns["repeat_ratio"] * 100), patterns["total_new"]),
            "suggested_offer": "Refer-a-Friend: existing customer gets Rs.20 off, friend gets Rs.20 off on first order.",
            "offer_type": "referral_offer",
            "why_this_works": (
                "Your repeat customers already trust you - turning them into referral "
                "sources is cheaper than ads and uses your strongest asset (loyalty)."
            ),
            "expected_impact": "Estimated 15-20% increase in new customer acquisition over 2-3 weeks (directional estimate, not guaranteed).",
        }
    elif pattern_key == "low_traffic_day":
        return {
            "observation": (
                "{} consistently has the lowest average orders (~{} orders vs higher on other days)."
            ).format(patterns["lowest_day"], patterns["lowest_day_avg"]),
            "suggested_offer": "10% off on all orders every {} to boost that day's traffic.".format(patterns["lowest_day"]),
            "offer_type": "time_based_discount",
            "why_this_works": (
                "Discounting your slowest day fills otherwise-idle kitchen capacity "
                "without cutting into your already-strong days' margins."
            ),
            "expected_impact": "Estimated 20-25% increase in {} orders (directional estimate).".format(patterns["lowest_day"]),
        }
    elif pattern_key == "underselling_item":
        return {
            "observation": (
                "{} sells far less than other menu items ({} units across 14 days)."
            ).format(patterns["underselling_item"], patterns["underselling_qty"]),
            "suggested_offer": "Combo: {} + Filter Coffee at a bundled price.".format(patterns["underselling_item"]),
            "offer_type": "combo_deal",
            "why_this_works": (
                "Bundling an underselling item with a popular one increases its visibility "
                "and raises average order value without a standalone discount."
            ),
            "expected_impact": "Estimated 30-40% increase in that item's sales (directional estimate).",
        }
    else:
        return {
            "observation": "Sales are fairly balanced across days and items right now.",
            "suggested_offer": "Weekend Special Thali bundle to build a signature weekly draw.",
            "offer_type": "weekend_bundle",
            "why_this_works": "A signature weekend offer builds a habit and word-of-mouth recall.",
            "expected_impact": "Estimated 10-15% increase in weekend order value (directional estimate).",
        }


def _generate_narrative_llm(offer):
    """Asks the LLM to turn the rule-derived offer into a natural business
    explanation. The underlying facts (observation, offer, impact estimate)
    stay rule-based and unchanged - only the 'why this works' phrasing is
    LLM-generated, so accuracy never depends on the LLM."""
    prompt = (
        "You are a small-business growth advisor. Given this data finding and "
        "recommended offer, write ONE short, encouraging sentence (max 25 words) "
        "explaining why this offer makes business sense. Be specific, not generic.\n\n"
        f"Finding: {offer['observation']}\n"
        f"Recommended offer: {offer['suggested_offer']}\n\n"
        "Output ONLY the explanation sentence."
    )
    narrative = llm_client.generate(prompt, max_output_tokens=60)
    return narrative.strip().strip('"') if narrative else None


def get_insight():
    trail = ["Orchestrator -> Insights Agent", "Insights Agent -> MCP Server: get_sales_data"]
    sales_data = mcp_client.get_sales_data(BUSINESS_ID, days=14)
    patterns = _analyze_patterns(sales_data)

    trail.append("Insights Agent -> MCP Server: get_customer_stats")
    stats = mcp_client.get_customer_stats(BUSINESS_ID)

    pattern_key = _pick_strongest_pattern(patterns)
    offer = _build_offer(pattern_key, patterns)

    llm_narrative = _generate_narrative_llm(offer)
    if llm_narrative is not None:
        why_this_works = llm_narrative
        trail.append("Insights Agent -> LLM (Gemini): narrative generated")
    else:
        why_this_works = offer["why_this_works"]
        trail.append("Insights Agent: LLM unavailable -> used rule-based explanation fallback")

    daily = sales_data.get("daily_sales", [])
    latest = daily[-1] if daily else {}
    summary = (
        "Latest day ({}, {}): {} orders, revenue Rs.{}. Overall repeat customer ratio: {:.0f}%."
    ).format(
        latest.get("date", "N/A"), latest.get("day", ""),
        latest.get("total_orders", 0), latest.get("revenue", 0),
        stats.get("repeat_customer_ratio", 0) * 100
    )

    answer = (
        "Daily Summary: {}\n\n"
        "- Observation: {}\n"
        "- Suggested Offer: {}\n"
        "- Offer Type: {}\n"
        "- Why this works: {}\n"
        "- Expected impact: {}"
    ).format(summary, offer["observation"], offer["suggested_offer"], offer["offer_type"],
              why_this_works, offer["expected_impact"])

    return {"agent": "Insights & Growth Agent", "answer": answer, "reasoning_trail": trail}


if __name__ == "__main__":
    result = get_insight()
    print(result["answer"])
    print()
    print("Reasoning trail:", result["reasoning_trail"])
