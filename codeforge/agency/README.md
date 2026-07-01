# CodeForge Agency — the full autonomous business

For the full operator manual, demo script, safety model, and troubleshooting guide, see [`MANUAL.md`](MANUAL.md).

Extends the `codeforge/` build engine with the **front of the funnel** so the agents run the
*whole* business: find clients → analyze them → reach out → reply → negotiate → close → build
→ get paid. One loop, gated and logged at every step, confined inside a NemoClaw sandbox.

```
PROSPECT → ANALYZE → OUTREACH → CONVERSE → NEGOTIATE → CLOSE ─► CodeForgeRun (invoice→build→QA→spend→deploy)
find/lead  suggest    reach,     reply,     bounded     agreed
           automation full-auto  classify   policy      terms
                      + rails    intent
        every transition → crm/events.jsonl   ·   one shared Stripe ledger = one P&L
```

## Run it (offline, end-to-end)

```bash
cd codeforge/agency
python3.12 agency.py            # fixtures + mock Stripe + dry-run channels
python3.12 report.py /tmp/codeforge-agency
```

Last verified run: 5 prospects → 3 negotiated & won → **3 real apps built (4/4 tests each)** →
**earned $99,000, spent $84, net $98,916** (mock money). Real artifacts land in
`/tmp/codeforge-agency/builds/<lead>/app/`.

## Safety — "fully autonomous" without self-destructing

There is no human approval click, but every outward send must clear [`guardrails.py`](guardrails.py):

| Rail | Effect |
|---|---|
| Mode | dry-run unless `AGENCY_LIVE=1` (mirrors the ledger's `sk_live_` gate) |
| Kill-switch | `crm/STOP` file halts all sends instantly |
| Suppression | `crm/suppression.txt` + auto-added on any "unsubscribe" reply |
| Idempotency | a lead is never contacted twice (checked against the event log) |
| Daily cap + warm-up | ramps from `warmup_start` so a fresh domain isn't flagged |
| Per-domain | at most one cold touch per domain |

Negotiation is bounded too: a hard price floor, a fixed discount ladder, max rounds — it walks
away rather than cross the floor or loop (proven in the negotiation checks).

## Flip to live (each switch is independent, no code change)

| Capability | Switch |
|---|---|
| Real lead-gen + site analysis | `export FIRECRAWL_API_KEY=...` |
| Nemotron for analysis/messages/intent | `export AGENCY_LLM_LIVE=1` (hermes gateway) |
| Real Stripe invoices/charges | `export STRIPE_API_KEY=sk_test_...` |
| Real sends | `export AGENCY_LIVE=1` |
| Channel | `AGENCY_CHANNEL=discord` (live now) `\| email` (after Gmail OAuth) |
| Confine egress in NemoClaw | `nemoclaw avengers policy-add --from-file policies/codeforge-agency.yaml --yes` |

LinkedIn is intentionally dry-run/optional — automating it violates LinkedIn's ToS. Discord and
email are the dependable channels.

## Files

`crm.py` event-sourced pipeline state · `guardrails.py` send rails · `prospector.py` PROSPECT ·
`analyst.py` ANALYZE · `channels/` Discord/Email/LinkedIn · `outreach.py` OUTREACH ·
`conversations.py` CONVERSE · `negotiation.py` NEGOTIATE · `agency.py` conductor + close ·
`report.py` funnel + P&L · `llm.py` Nemotron wrapper · `policies/codeforge-agency.yaml` egress.
