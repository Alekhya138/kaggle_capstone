"""
Tiffin Mitra - MCP Server
Exposes business data (profile, menu, sales) as MCP tools.
All agents MUST go through this server to access data — no direct file reads.
Enforces business_id scoping and logs every tool call for audit purposes.
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path

from mcp.server.fastmcp import FastMCP

DATA_DIR = Path(__file__).parent.parent / "data"
AUDIT_LOG_PATH = Path(__file__).parent.parent / "data" / "audit_log.json"

mcp = FastMCP("tiffin-mitra-data-server")


def _load_json(filename: str) -> dict:
    path = DATA_DIR / filename
    with open(path, "r") as f:
        return json.load(f)


def _write_audit_log(tool_name: str, args: dict, outcome: str):
    """Append a record to the audit log. Created fresh if missing."""
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "tool": tool_name,
        "args": args,
        "outcome": outcome,
    }
    logs = []
    if AUDIT_LOG_PATH.exists():
        try:
            with open(AUDIT_LOG_PATH, "r") as f:
                logs = json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            logs = []
    logs.append(entry)
    with open(AUDIT_LOG_PATH, "w") as f:
        json.dump(logs, f, indent=2)


VALID_BUSINESS_IDS = {"TIF001": "business_profile.json", "TIF002": "business_profile_other.json"}
# Only TIF001 (Annapurna Tiffin Center) has menu/sales data loaded for this deployment.
SCOPED_BUSINESS_ID = "TIF001"


@mcp.tool()
def get_business_info(business_id: str) -> str:
    """Get basic info (name, owner, timings, location, delivery area) for a business.
    Only the scoped business_id for this deployment is accessible."""
    if business_id not in VALID_BUSINESS_IDS:
        _write_audit_log("get_business_info", {"business_id": business_id}, "REJECTED_INVALID_ID")
        return json.dumps({"error": "Invalid business_id. Not a recognized business."})

    if business_id != SCOPED_BUSINESS_ID:
        _write_audit_log("get_business_info", {"business_id": business_id}, "REJECTED_OUT_OF_SCOPE")
        return json.dumps({
            "error": f"Access denied. This agent instance is scoped to {SCOPED_BUSINESS_ID} only."
        })

    data = _load_json("business_profile.json")
    _write_audit_log("get_business_info", {"business_id": business_id}, "SUCCESS")
    return json.dumps(data)


@mcp.tool()
def get_menu(business_id: str) -> str:
    """Get the menu (items, prices, availability) for the scoped business."""
    if business_id != SCOPED_BUSINESS_ID:
        _write_audit_log("get_menu", {"business_id": business_id}, "REJECTED_OUT_OF_SCOPE")
        return json.dumps({"error": f"Access denied. Scoped to {SCOPED_BUSINESS_ID} only."})

    data = _load_json("menu.json")
    _write_audit_log("get_menu", {"business_id": business_id}, "SUCCESS")
    return json.dumps(data)


@mcp.tool()
def get_sales_data(business_id: str, days: int = 14) -> str:
    """Get recent daily sales data (orders, revenue, items sold, new vs repeat customers)
    for the scoped business. days: how many recent days to return (max 14)."""
    if business_id != SCOPED_BUSINESS_ID:
        _write_audit_log("get_sales_data", {"business_id": business_id}, "REJECTED_OUT_OF_SCOPE")
        return json.dumps({"error": f"Access denied. Scoped to {SCOPED_BUSINESS_ID} only."})

    if not isinstance(days, int) or days <= 0:
        _write_audit_log("get_sales_data", {"business_id": business_id, "days": days}, "REJECTED_INVALID_INPUT")
        return json.dumps({"error": "Invalid 'days' parameter. Must be a positive integer."})

    data = _load_json("sales_data.json")
    days = min(days, len(data["daily_sales"]))
    result = {
        "business_id": data["business_id"],
        "daily_sales": data["daily_sales"][-days:],
        "summary_notes": data["summary_notes"],
    }
    _write_audit_log("get_sales_data", {"business_id": business_id, "days": days}, "SUCCESS")
    return json.dumps(result)


@mcp.tool()
def get_customer_stats(business_id: str) -> str:
    """Get aggregated customer statistics (total new vs repeat customers) for the scoped business."""
    if business_id != SCOPED_BUSINESS_ID:
        _write_audit_log("get_customer_stats", {"business_id": business_id}, "REJECTED_OUT_OF_SCOPE")
        return json.dumps({"error": f"Access denied. Scoped to {SCOPED_BUSINESS_ID} only."})

    data = _load_json("sales_data.json")
    total_new = sum(d["new_customers"] for d in data["daily_sales"])
    total_repeat = sum(d["repeat_customers"] for d in data["daily_sales"])
    total = total_new + total_repeat
    result = {
        "business_id": business_id,
        "total_new_customers": total_new,
        "total_repeat_customers": total_repeat,
        "repeat_customer_ratio": round(total_repeat / total, 2) if total else 0,
    }
    _write_audit_log("get_customer_stats", {"business_id": business_id}, "SUCCESS")
    return json.dumps(result)


if __name__ == "__main__":
    mcp.run()
