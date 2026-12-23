# Phase 1 mock data

All companies, people, emails, prices and numbers here are **fictional**, for testing only.
Emails use the reserved `example.com/.org/.net` domains, so nothing can be sent to a real person.

Copy these folders into the project root (`gtm-engine/`). They match `PHASE1_BUILD_PLAN.md`.

## Brands

| Folder | Fictional company | Purpose |
| --- | --- | --- |
| `brands/monsooncoast/` | Monsoon Coast Journeys: luxury private Kerala trips for UK, US and EU travellers | Main test brand (works like VisitToKerala) |
| `brands/hillsideleaf/` | Hillside Leaf Tea Co.: online tea subscription | Second brand; a different product proves the engine is product-independent (FR1.12) |

When the real VisitToKerala details arrive, add `brands/visittokerala/` with the same files.

## Files and what they test

| File | Used by | What it tests |
| --- | --- | --- |
| `brands/*/profile.yaml` | M0 | Valid profile: brand kit, voice, offers, approved facts, cadence, lead reply |
| `brands/monsooncoast/profile_invalid.yaml` | M0 test | Must report 3 missing fields by name |
| `brands/*/assets/logo.png`, `brochure.pdf` | M0, M3, M5 | Asset checks, branded images, email attachment |
| `brands/*/data/research.csv` | M1 | Normal import and ranking (30 rows / 8 rows) |
| `tests/fixtures/research_with_errors.csv` + `.expected.json` | M1 test | 2 duplicates and 3 invalid rows with line numbers |
| `brands/monsooncoast/data/calendar_history.csv` | M2 | Last 4 weeks of posted items; planner must avoid repeating them |
| `brands/*/data/google_ads.csv` | M4 | 8 weeks of daily ads data; includes a low-CTR keyword, a poor-CPA keyword and a low-conversion keyword |
| `brands/*/data/social.csv` | M4 | Post metrics joined to content by `utm_content`; one post under the engagement threshold |
| `tests/fixtures/analytics_small/*` | M4 test | Tiny files with hand-calculated expected metrics and flags |
| `tests/fixtures/leads.json` | M5 test | Valid, duplicate, no consent, honeypot, invalid email, no UTM |
| `brands/monsooncoast/data/leads_seed.csv` | M5, M6 | 25 past leads to fill the Leads page and weekly summary |
| `brands/monsooncoast/data/ai_visibility_log.csv` | M6 | Sample monthly AI-visibility checks |
| `mock/llm_responses/<brand>/*.json` | All LLM steps | Canned outputs for `LLM_MODE=mock`, one per prompt name |
| `mock/services/*` | M2, M5, router | Calendar event, email responses, LLM error cases for fallback tests |
| `mock/pexels/*` | M3 images | Search results and 6 placeholder photos |
| `tests/evals/drafts.jsonl` | M3 checks | 9 drafts with known problems + 3 clean drafts |
| `scripts/generate_mock_analytics.py` | M4 | Regenerate analytics data with a different seed |
| `.env.example` | All | Runs fully in mock mode with no API keys |

## Two small additions to the build plan

1. Mock LLM files are stored per brand: `mock/llm_responses/<brand_id>/<prompt_name>.json`.
   This keeps the second brand's mock output about tea, not Kerala.
2. Add `SERVICES_MODE=mock`: Google Calendar, email and Pexels write to `output/` instead of calling APIs,
   so the whole loop runs offline.

Paste this to the coding agent with milestone 1:

```
Mock data is in MOCK_DATA_README.md. Use mock/llm_responses/<brand_id>/<prompt_name>.json for mock mode,
and add SERVICES_MODE=mock as described there. All tests must use these files.
```
