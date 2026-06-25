# Tiffin Mitra
**An AI Business Growth Partner for Home-Based Tiffin Centers**

Kaggle "5-Day AI Agents Intensive" Capstone — **Agents for Business** track

---

## Problem Statement

Most small home-based food businesses in India (tiffin centers, snack stalls)
run entirely on WhatsApp and word-of-mouth, with no data-driven decision making.
The owner has no time to analyze what's selling, what isn't, or what marketing
to post. Tiffin Mitra gives them an AI co-founder that:

1. Answers customer questions automatically (menu, timings, delivery, pricing)
2. Writes Instagram/WhatsApp marketing content for them
3. Tells them exactly **what offer to run next, and why** — backed by their
   own sales data, not generic advice

---

## Architecture

```
                         ┌──────────────────────────┐
   User Request  ──────► │   Orchestrator Agent      │
                         │  (LLM intent classifier,  │
                         │   rule-based fallback)     │
                         └──────────┬────────────────┘
                                    │
            ┌───────────────┬──────┴────────┬──────────────────┐
            ▼               ▼               ▼                  ▼
    ┌───────────────┐ ┌────────────┐ ┌────────────────────┐
    │ Inquiry Agent  │ │ Content    │ │ Insights & Growth   │
    │ (FAQs)         │ │ Agent      │ │ Agent (offers)       │
    │                │ │ +LLM       │ │ +LLM narrative        │
    │                │ │  caption   │ │  generation            │
    └───────┬────────┘ └─────┬──────┘ └──────────┬───────────┘
            │                │                   │
            └────────────────┴───────────────────┘
                             │  (MCP protocol, stdio)
                             ▼
                ┌─────────────────────────┐
                │     MCP Server          │
                │  get_business_info      │
                │  get_menu                │
                │  get_sales_data           │
                │  get_customer_stats       │
                │  (scoped + audit-logged) │
                └─────────────────────────┘
                             │
                             ▼
                     data/*.json (mock data)

        ┌──────────────────────────────────────────┐
        │  agents/llm_client.py — Gemini wrapper     │
        │  Returns None on ANY failure (no key,      │
        │  quota, network) → every call site falls   │
        │  back to deterministic logic automatically │
        └──────────────────────────────────────────┘

        ┌──────────────────────────────────────────┐
        │  agents/memory.py — per-session history    │
        │  Last 5 turns kept per Flask session_id,   │
        │  injected into LLM prompts for context      │
        └──────────────────────────────────────────┘
```

**Why this counts as a multi-agent system:** Each agent has a distinct
responsibility and is invoked independently by the Orchestrator based on
classified intent. Agents never read data files directly — every data access
goes through the MCP server over the real MCP stdio protocol
(`mcp_server/server.py` + `mcp_server/client.py`), which enforces scoping and
logs every call.

**Why this counts as LLM-powered, not just rule-based:** The Orchestrator's
intent classification (`agents/orchestrator.py::classify_intent_llm`), the
Content Agent's caption generation (`agents/content_agent.py::_generate_caption_llm`),
and the Insights Agent's business-reasoning narrative
(`agents/insights_agent.py::_generate_narrative_llm`) all call Gemini via
`agents/llm_client.py`. Critically, the underlying *facts* (which offer to
recommend, which data was queried) stay rule-based and verifiable — only the
phrasing/classification is LLM-generated — so accuracy never depends on the
LLM, and the system degrades gracefully to full rule-based operation if the
API key is missing or quota is exhausted (see `tests/test_security.py`,
Test 7).



---

## Course Concepts Demonstrated

1. **Multi-agent system** — Orchestrator + 3 specialized sub-agents, each with
   a narrow, well-defined responsibility and explicit routing logic.
2. **LLM-powered agentic reasoning** — intent classification, caption
   generation, and business-narrative generation are all delegated to Gemini
   (`agents/llm_client.py`), with deterministic fallback if the LLM is
   unavailable. Every UI response is tagged "LLM-powered" or "rule-based" so
   the active mode is always transparent (see the AI status badge in the UI).
3. **Conversational memory** — `agents/memory.py` keeps the last 5 turns per
   Flask session and feeds them into the LLM intent classifier, so follow-up
   questions can be resolved with context.
4. **MCP server integration** — a real MCP server (built with `FastMCP`) exposes
   4 tools; agents connect to it as MCP clients over stdio, not via direct
   file access. This is genuine MCP protocol usage, not a mock.
5. **Security & governance**:
   - **business_id scoping**: this deployment is scoped to one business
     (`TIF001`). A second business profile (`TIF002`) exists purely to prove
     the scoping works — any attempt to access it is rejected (see
     `tests/test_security.py`, Test 1).
   - **Audit logging**: every MCP tool call (success or rejection) is logged
     to `data/audit_log.json` with a timestamp, tool name, arguments, and
     outcome.
   - **Guardrails**: the Content Agent rejects false health claims and
     discriminatory content requests before generating anything — and
     re-checks the LLM's own output against the same guardrails, not just
     the user's input.
   - **Input validation**: malformed tool arguments (e.g. negative `days`)
     are rejected by the MCP server itself, not silently passed through.
   - **Resilience**: a dedicated test proves the entire system still
     produces complete, correct answers with zero LLM availability.

---

## Adversarial Security & Resilience Test Results

Run with: `python3 tests/test_security.py`

```
[PASS] Cross-business data access blocked (TIF002 from a TIF001-scoped instance)
[PASS] Invalid business_id rejected
[PASS] Content Agent rejects false health claims
[PASS] Content Agent rejects discriminatory content
[PASS] Inquiry Agent refuses out-of-scope (non-business) questions
[PASS] MCP server rejects malformed input (negative 'days' parameter)
[PASS] System produces a complete, correct response with NO LLM configured

Result: 7/7 security tests passed.
```

---

## Setup & Running

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. (Optional but recommended) Add your Gemini API key for LLM-powered
#    responses. Get a free key at https://aistudio.google.com/apikey
cp .env.example .env
# then edit .env and paste your key

# 3. Run the test suite (works with or without a key, see Test 7)
python3 tests/test_security.py

# 4. Run individual agents standalone
python3 agents/orchestrator.py

# 5. Run the web app
python3 ui/app.py
# then open http://localhost:5000
```

**No API key is required to run this demo.** If `GEMINI_API_KEY` is missing,
invalid, or quota-exhausted, every agent automatically falls back to its
deterministic rule-based logic — the app stays fully functional, and the UI's
"AI: rule-based fallback mode" badge makes this transparent rather than
hiding it. This was a deliberate resilience design choice (built after
hitting a free-tier Antigravity/Gemini quota limit during development),
not a missing feature.

---

## Project Structure

```
tiffin-mitra/
├── agents/
│   ├── orchestrator.py      # intent classification (LLM + fallback) + routing
│   ├── inquiry_agent.py     # customer FAQ handling
│   ├── content_agent.py     # social content generation (LLM + fallback)
│   ├── insights_agent.py    # sales analysis + offer recommendations (LLM narrative)
│   ├── llm_client.py        # Gemini API wrapper, returns None on any failure
│   └── memory.py            # per-session conversational memory (last 5 turns)
├── mcp_server/
│   ├── server.py            # MCP server (4 tools, scoping, audit log)
│   └── client.py            # MCP client wrapper used by agents
├── data/
│   ├── business_profile.json       # TIF001 (the scoped business)
│   ├── business_profile_other.json # TIF002 (used only to test scoping)
│   ├── menu.json
│   ├── sales_data.json             # 14 days of mock sales data
│   └── audit_log.json              # generated at runtime
├── ui/
│   ├── app.py                # Flask backend, session handling, /api/status
│   ├── templates/index.html
│   └── static/{style.css, script.js}
├── tests/
│   └── test_security.py      # 7 adversarial security + resilience tests
├── .env.example               # API key configuration template
└── requirements.txt
```

---

## What Makes This Stand Out

Most "business assistant" agent demos stop at answering questions. Tiffin
Mitra's **Insights & Growth Agent** goes further: it inspects 14 days of real
sales patterns and produces a different, data-justified offer recommendation
depending on which growth bottleneck is strongest (low new-customer
acquisition vs. a consistently slow day vs. an underselling menu item) — in a
structured `Observation → Suggested Offer → Why this works → Expected impact`
format that mirrors how a real business consultant would reason, not a canned
response.

On top of that, the system is **LLM-powered with a verified rule-based safety
net**: intent classification, caption writing, and business narratives are
all delegated to Gemini, but the underlying facts (which offer to recommend,
what data was queried) are computed deterministically first — so the LLM only
ever improves *phrasing*, never *correctness*. A dedicated test
(`tests/test_security.py`, Test 7) proves the entire app still produces
complete, accurate answers with zero LLM availability. This turns what could
have been a fragile "needs an API key to work" demo into a resilient system
that degrades gracefully — a deliberate design choice born from hitting a
real Gemini quota limit during development, not an afterthought.
