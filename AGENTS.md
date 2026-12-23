# Coding Agent Rules (AI GTM Automation Engine - Phase 1)

1. Read `PHASE1_BUILD_PLAN.md` fully before writing code.
2. Build one milestone at a time. Run acceptance checks, report results, and stop.
3. Build only what is listed in the build plan. No extra frameworks, microservices, queues, vector DBs, or JS build steps.
4. Keep it simple: plain Python functions, one SQLite file, server-rendered Jinja2 pages.
5. Ask before guessing if anything conflicts or is unclear.
6. Every module must run offline with `LLM_MODE=mock` and `SERVICES_MODE=mock`.
7. Mock LLM files live at `mock/llm_responses/<brand_id>/<prompt_name>.json`.
8. Product independence: zero brand or domain-specific words in code or prompt templates. All brand data belongs in `brands/<brand_id>/`.
9. Human approval is mandatory before publishing, calendar sync, or outbound list sends. (Only the single lead-form acknowledgement email sends automatically.)
10. Approved facts only: prices, numbers, statistics, and claims must come from `approved_facts` or `offers`.
11. Calculations in code: metrics, dates, prices, and UTM links are computed in Python, never by an LLM.
12. Privacy: never send lead names, emails, or phone numbers to an LLM.
13. Free tools only; secrets in `.env` only. Never commit `.env`.