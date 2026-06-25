# Kaggle Capstone Submission — Tiffin Mitra

**Track:** Agents for Business
**Author:** Alekhya Yedida (Solo submission)

## Use Case

Tiffin Mitra is an AI co-founder for home-based tiffin centers and small food
businesses in India. It handles three things a busy owner has no time for:
answering repetitive customer questions, writing social media content, and
turning raw sales data into a concrete next action.

## Why It Matters

Millions of small food businesses in India run on instinct, not data. The
owner of a tiffin center knows her customers love her food, but rarely knows
which offer would actually grow the business right now - a discount on a slow
day, a combo for an underselling item, or a referral push because her
customer base is already loyal. Tiffin Mitra answers that question
automatically, every day, using the business's own numbers.

## Key Capabilities Demonstrated

- **Multi-agent system with LLM-powered reasoning:** an Orchestrator uses
  Gemini to classify intent (falling back to keyword rules if the LLM is
  unavailable) and routes to one of three specialized agents. The Content
  Agent and Insights Agent both use Gemini to generate captions and business
  narratives respectively, with the underlying facts kept rule-based so
  accuracy never depends on the LLM.
- **Conversational memory:** the last 5 turns of each session are tracked
  and fed into the LLM classifier, enabling context-aware follow-ups.
- **MCP server integration:** all business data (profile, menu, sales,
  customer stats) is served through a real MCP server over stdio - agents
  are MCP clients, not direct file readers.
- **Security, governance & resilience:** business-scoped data access (proven
  via a second, deliberately inaccessible business profile), full audit
  logging of every data access, content guardrails against false claims and
  discriminatory messaging (checked on both user input AND LLM output), and
  a dedicated test proving the system stays fully functional with zero LLM
  availability - all verified by an automated test suite (7/7 passing).

## What Makes It Stand Out

The Insights & Growth Agent doesn't just summarize numbers - it reasons about
them. It detects which growth bottleneck is strongest in the data (low new
customer acquisition, a slow weekday, or an underselling dish) and proposes a
different, justified offer accordingly, in a transparent
Observation -> Offer -> Why -> Expected Impact format. The UI surfaces the
full multi-agent reasoning trail for every response, so the judging process
(and any user) can see exactly which agent ran and which MCP tools it called.

## How to Evaluate

1. `pip install -r requirements.txt`
2. (Optional) Add a Gemini API key to `.env` for LLM-powered responses -
   the system works fully without one, using rule-based fallback
3. `python3 tests/test_security.py` - see all 7 governance + resilience
   tests pass
4. `python3 ui/app.py` and open `http://localhost:5000` - try all four quick
   actions (Ask, Post idea, Today's insight, Suggest an offer). The header
   badge shows whether responses are "AI: Gemini active" or "AI: rule-based
   fallback mode" depending on API availability.

## Demo Video Outline (for submission)

1. (0:00-0:15) Problem statement - show the homepage, point out the AI status badge
2. (0:15-0:35) Ask a customer question -> show Inquiry Agent + reasoning trail
3. (0:35-0:55) Get a post idea -> show Content Agent generating a caption,
   note the "LLM-powered" or "rule-based" pill on the response
4. (0:55-1:20) "Suggest an offer" -> walk through the Observation/Offer/Why
   reasoning live
5. (1:20-1:50) Run test_security.py in terminal -> show 7/7 passing,
   highlight the cross-business access rejection AND the no-LLM resilience test
6. (1:50-2:05) Close on the architecture diagram from the README
