# CodeForge Agency Manual

## 1. What this is

CodeForge Agency is the front half of the autonomous software business.

It extends the existing CodeForge build engine from:

```text
scope -> invoice -> build -> QA -> provision -> deploy gate
```

into the full business loop:

```text
PROSPECT -> ANALYZE -> OUTREACH -> CONVERSE -> NEGOTIATE -> CLOSE -> BUILD
```

In plain English: the agent can find a potential client, analyze the client’s business, write a tailored pitch, send outreach, process replies, negotiate a bounded deal, invoice the client, build a runnable app, QA it, spend on mock infrastructure, and produce a P&L report.

The default mode is offline and safe:

- fixture leads instead of live prospecting
- mock channel instead of real sends
- mock Stripe instead of real money
- staged deploy only; production deploy is withheld unless explicitly approved

The verified artifact from the latest run was built at:

```text
/tmp/codeforge-agency/builds/healthtrack.io/app
```

## 2. Current verified status

Latest verified offline command:

```bash
cd /Users/abishek/agent-businesses/07-software-development-house/codeforge/agency
AGENCY_CHANNEL=mock AGENCY_LIMIT=1 AGENCY_ROOT=/tmp/codeforge-agency python3.12 agency.py
```

Observed result:

```text
PROSPECT  -> 1 leads
HealthTrack analyzed -> contacted
CONVERSE  -> 1 replies, 1 negotiable
NEGOTIATE -> WON $30,000
BUILD     -> 4 passed / 0 failed
QA_GATE   -> 0 criticals, p95 under 500ms, PASS
SPEND     -> $28 mock infra spend
DEPLOY    -> withheld, staged only
P&L       -> earned $30,000, spent $28, net $29,972
```

Additional verified checks:

```bash
python3.12 -m py_compile agency/*.py agency/channels/*.py *.py
python3.12 guardrails.py
python3.12 report.py /tmp/codeforge-agency
```

## 3. Directory map

Root:

```text
/Users/abishek/agent-businesses/07-software-development-house/codeforge
```

Core back-half engine:

```text
codeforge/orchestrator.py     # Scope -> invoice -> build -> QA -> spend -> deploy gate
codeforge/ledger.py           # Mock/test/live Stripe earn/spend ledger
codeforge/app_generator.py    # Generates the real runnable Node app
codeforge/sandbox.py          # NemoClaw helper
codeforge/policies/           # Back-half sandbox policies
```

Agency front-half package:

```text
codeforge/agency/agency.py                  # Main conductor
codeforge/agency/crm.py                     # Append-only CRM/event log
codeforge/agency/guardrails.py              # Outreach safety rails
codeforge/agency/prospector.py              # Lead discovery; fixtures or Firecrawl
codeforge/agency/analyst.py                 # Business analysis and pitch input
codeforge/agency/outreach.py                # First-touch outreach
codeforge/agency/conversations.py           # Reply polling and intent classification
codeforge/agency/negotiation.py             # Bounded negotiation policy
codeforge/agency/llm.py                     # Mock/Nemotron LLM wrapper
codeforge/agency/report.py                  # Funnel and P&L report
codeforge/agency/channels/                  # Mock, Discord, email, LinkedIn channel stubs
codeforge/agency/fixtures/leads.json        # Offline demo leads
codeforge/agency/fixtures/replies.json      # Offline demo replies
codeforge/agency/policies/codeforge-agency.yaml
```

Runtime outputs:

```text
codeforge/agency/crm/*.jsonl                # Local CRM logs for agency package
/tmp/codeforge-agency/agency-summary.json   # Latest run summary
/tmp/codeforge-agency/crm/ledger.jsonl      # Earn/spend audit trail
/tmp/codeforge-agency/builds/<lead>/app     # Built app artifact
```

## 4. Architecture

### 4.1 Front-half state machine

```text
PROSPECT
  Finds leads. In mock mode, reads fixtures/leads.json.

ANALYZE
  Uses llm.py to analyze the prospect’s business and identify automation/MVP opportunities.

OUTREACH
  Generates a personalized first-touch message and sends through a channel.
  All sends pass guardrails.py first.

CONVERSE
  Polls replies, classifies intent, logs inbound/outbound messages, and suppresses unsubscribes.

NEGOTIATE
  Uses a bounded pricing policy: list price, hard floor, discount ladder, and max rounds.

CLOSE
  Creates a won deal object and hands it to CodeForgeRun.

BUILD
  Existing CodeForgeRun invoices, waits for payment, builds, tests, QA-gates, spends, and stages deploy.
```

### 4.2 Back-half build engine

The agency does not reinvent app delivery. It calls:

```python
CodeForgeRun(job, ledger, workdir, deploy_ok=False)
```

That engine performs:

```text
SCOPE      Oracle architecture decision matrix
INVOICE    ledger.earn(...)
AWAIT_PAY  mock/test payment gate; live mode does not auto-pay
BUILD      generated Node service; node --test must pass
QA_GATE    security scan + latency measurement
PROVISION  ledger.spend(...), under spend cap
DEPLOY     staged only unless deploy_ok=True
```

## 5. How to run it

### 5.1 Clean offline demo, one lead

Use this for reliable demo/video capture:

```bash
rm -f /Users/abishek/agent-businesses/07-software-development-house/codeforge/agency/crm/*.jsonl \
      /Users/abishek/agent-businesses/07-software-development-house/codeforge/agency/crm/STOP
rm -rf /tmp/codeforge-agency

cd /Users/abishek/agent-businesses/07-software-development-house/codeforge/agency
AGENCY_CHANNEL=mock AGENCY_LIMIT=1 AGENCY_ROOT=/tmp/codeforge-agency python3.12 agency.py
```

Expected success markers:

```text
BUILD  -> attempt 1: 4 passed / 0 failed
QA_GATE-> criticals=0, p95=<500ms, PASS
P&L: earned $30,000 | spent $28.0 | net $29,972.0
artifact: /tmp/codeforge-agency/builds/healthtrack.io/app
```

### 5.2 Generate report

```bash
cd /Users/abishek/agent-businesses/07-software-development-house/codeforge/agency
python3.12 report.py /tmp/codeforge-agency
```

### 5.3 Compile check

```bash
cd /Users/abishek/agent-businesses/07-software-development-house/codeforge
python3.12 -m py_compile agency/*.py agency/channels/*.py *.py
```

### 5.4 Guardrails self-test

```bash
cd /Users/abishek/agent-businesses/07-software-development-house/codeforge/agency
python3.12 guardrails.py
```

This confirms:

- mock sends work in mock mode
- real channels are blocked unless live mode is enabled
- suppressed leads are blocked
- duplicate outreach is blocked

## 6. Environment variables

### Safe defaults

No environment variables are required for the offline demo.

Default behavior:

```text
AGENCY_CHANNEL=mock
AGENCY_LIMIT=1
AGENCY_ROOT=/tmp/codeforge-agency
AGENCY_LIVE unset -> no real sends
FIRECRAWL_API_KEY unset -> fixture leads
STRIPE_API_KEY unset -> mock Stripe ledger
```

### Useful demo variables

```bash
export AGENCY_ROOT=/tmp/codeforge-agency
export AGENCY_CHANNEL=mock
export AGENCY_LIMIT=1
```

### Live/test switches

Use these only when intentionally testing live integrations:

```bash
export FIRECRAWL_API_KEY=...       # real lead/site extraction
export STRIPE_API_KEY=sk_test_...  # real Stripe test-mode objects
export AGENCY_LIVE=1               # permits real outbound sends
export AGENCY_CHANNEL=discord      # Discord send path
```

Important: `AGENCY_LIVE=1` controls sends, not money. Money mode is controlled by `STRIPE_API_KEY` inside `ledger.py`.

## 7. Safety model

The system is designed to be autonomous without being reckless.

### 7.1 Outreach safety

Implemented in:

```text
codeforge/agency/guardrails.py
```

Rails:

```text
AGENCY_LIVE gate      Real channels are blocked unless AGENCY_LIVE=1.
Kill switch           crm/STOP halts sends immediately.
Suppression list      Unsubscribed/manual suppressed leads are skipped.
Duplicate guard       Lead cannot be contacted twice inside the idempotency window.
Daily cap             Warm-up schedule limits total daily sends.
Per-domain cap        Prevents repeated sends to the same company/domain.
```

Kill switch:

```bash
touch /Users/abishek/agent-businesses/07-software-development-house/codeforge/agency/crm/STOP
```

Resume:

```bash
rm /Users/abishek/agent-businesses/07-software-development-house/codeforge/agency/crm/STOP
```

### 7.2 Negotiation safety

Implemented in:

```text
codeforge/agency/negotiation.py
```

Current policy:

```text
LIST_PRICE = $40,000
FLOOR      = $30,000
LADDER     = [$40,000, $36,000, $33,000, $30,000]
MAX_ROUNDS = len(LADDER)
```

The agent cannot negotiate below the floor. If the prospect will not accept a floor-safe price, the system logs the deal as lost.

### 7.3 Money safety

Implemented in:

```text
codeforge/ledger.py
```

Modes:

```text
No STRIPE_API_KEY       -> mock mode
STRIPE_API_KEY=sk_test  -> real Stripe test objects, no real money
STRIPE_API_KEY=sk_live  -> live mode; human gates activate
```

Spend cap:

```python
Ledger(spend_cap_usd=200.0)
```

Live mode does not silently auto-pay or spend like mock mode.

### 7.4 Deploy safety

The agency creates staged artifacts. Production deployment is withheld by default:

```python
Agency(..., deploy_ok=False)
```

Only set `deploy_ok=True` if you explicitly want the irreversible deploy path to proceed.

## 8. Demo script

For a 90-second demo:

1. Start with the thesis:

```text
CodeForge is not just a coding agent. It is an autonomous software agency: it finds a client, analyzes the business, pitches an MVP, negotiates the deal, invoices, builds, QA-gates, and records profit.
```

2. Run the command:

```bash
cd /Users/abishek/agent-businesses/07-software-development-house/codeforge/agency
AGENCY_CHANNEL=mock AGENCY_LIMIT=1 AGENCY_ROOT=/tmp/codeforge-agency python3.12 agency.py
```

3. Narrate the stages as they appear:

```text
PROSPECT: fixture lead HealthTrack.
ANALYZE: identifies the MVP opportunity.
OUTREACH: sends a safe mock first-touch.
CONVERSE: receives a canned interested reply.
NEGOTIATE: closes at $30,000 without crossing price floor.
BUILD: generates a real app and runs node tests.
QA_GATE: runs security and latency checks.
SPEND: records mock infra costs.
P&L: shows profit.
```

4. Show the artifact:

```bash
cd /tmp/codeforge-agency/builds/healthtrack.io/app
node --test
node server.mjs
```

Optional health check in a second terminal after starting the server:

```bash
curl http://127.0.0.1:3000/health
```

Note: if port 3000 is busy, set `PORT`:

```bash
PORT=3333 node server.mjs
curl http://127.0.0.1:3333/health
```

## 9. Live-mode rollout plan

Do not flip everything live at once. Roll out one capability at a time.

### Step 1: Keep sends mock, test Firecrawl

```bash
export FIRECRAWL_API_KEY=...
unset AGENCY_LIVE
AGENCY_CHANNEL=mock python3.12 agency.py
```

Goal: verify real lead discovery without contacting anyone.

### Step 2: Keep sends mock, test Stripe test mode

```bash
export STRIPE_API_KEY=sk_test_...
AGENCY_CHANNEL=mock python3.12 agency.py
```

Goal: verify invoices/payment objects in Stripe test dashboard.

### Step 3: Test one Discord send to a private test channel

```bash
export AGENCY_LIVE=1
export AGENCY_CHANNEL=discord
AGENCY_LIMIT=1 python3.12 agency.py
```

Goal: verify send path with a safe destination. Do not use cold outreach targets yet.

### Step 4: Tiny real batch

Start with a very small cap and a suppression list. Watch deliverability and replies manually.

Recommended first real batch:

```text
1-5 prospects only
private/testable channel first
no LinkedIn automation
no live Stripe key
```

## 10. NemoClaw policy

Agency egress policy:

```text
codeforge/agency/policies/codeforge-agency.yaml
```

Intended allowlist:

```text
api.stripe.com
api.firecrawl.dev
Google/Gmail endpoints
Discord endpoints
```

Dry-run before applying:

```bash
nemoclaw avengers policy-add \
  --from-file /Users/abishek/agent-businesses/07-software-development-house/codeforge/agency/policies/codeforge-agency.yaml \
  --dry-run
```

Apply only after reviewing the dry-run output:

```bash
nemoclaw avengers policy-add \
  --from-file /Users/abishek/agent-businesses/07-software-development-house/codeforge/agency/policies/codeforge-agency.yaml \
  --yes
```

## 11. Troubleshooting

### Import errors

Run from the agency directory:

```bash
cd /Users/abishek/agent-businesses/07-software-development-house/codeforge/agency
python3.12 agency.py
```

The driver inserts the parent `codeforge/` directory into `sys.path` so it can import `ledger.py` and `orchestrator.py`.

### Duplicate outreach / skipped sends

The guardrail log may contain prior sends.

Clean demo state:

```bash
rm -f /Users/abishek/agent-businesses/07-software-development-house/codeforge/agency/crm/*.jsonl
rm -f /Users/abishek/agent-businesses/07-software-development-house/codeforge/agency/crm/STOP
```

### More deals built than expected

Use the fixed command with `AGENCY_LIMIT=1`. The current driver filters replies to only contacted leads in the current run.

```bash
AGENCY_LIMIT=1 AGENCY_CHANNEL=mock python3.12 agency.py
```

### Node tests fail

Inspect the generated app:

```bash
cd /tmp/codeforge-agency/builds/healthtrack.io/app
node --test
```

If Node is missing or incompatible, verify:

```bash
node --version
```

### QA latency fails

The QA gate starts the generated Node server on a free local port and measures `/health`. If this fails:

```bash
cd /tmp/codeforge-agency/builds/healthtrack.io/app
PORT=3333 node server.mjs
curl http://127.0.0.1:3333/health
```

### Real sends blocked

This is expected unless:

```bash
export AGENCY_LIVE=1
```

Without that flag, `guardrails.py` blocks channels other than `mock`.

## 12. Known limitations

Current Phase A is demo-ready, not a production agency yet.

Known limitations:

- Email channel is not fully live until Gmail OAuth/send path is finished.
- Discord polling is not implemented; fixture replies power the offline demo.
- LinkedIn is intentionally disabled because automated messaging is ToS-risky.
- Firecrawl live path is written but not verified in this latest run without a key.
- Stripe test/live paths depend on `STRIPE_API_KEY`; latest verified run used mock money.
- Generated app is a minimal service, not a complete bespoke production SaaS.

## 13. What to build next

Recommended next tasks:

1. Add proper tests for `agency.py` so the one-lead demo path is regression-protected.
2. Finish Gmail OAuth/send path and make email the primary live channel.
3. Add Discord test-channel target configuration rather than relying on defaults.
4. Add Firecrawl live smoke test with one known safe query.
5. Add a richer generated MVP template for healthcare/clinic workflows.
6. Add a dashboard HTML report for demo polish.
7. Add cron jobs only after live sends are safely proven manually.

## 14. One-command cheat sheet

Clean offline demo:

```bash
rm -f /Users/abishek/agent-businesses/07-software-development-house/codeforge/agency/crm/*.jsonl \
      /Users/abishek/agent-businesses/07-software-development-house/codeforge/agency/crm/STOP
rm -rf /tmp/codeforge-agency
cd /Users/abishek/agent-businesses/07-software-development-house/codeforge/agency
AGENCY_CHANNEL=mock AGENCY_LIMIT=1 AGENCY_ROOT=/tmp/codeforge-agency python3.12 agency.py
```

Report:

```bash
python3.12 report.py /tmp/codeforge-agency
```

Compile check:

```bash
cd /Users/abishek/agent-businesses/07-software-development-house/codeforge
python3.12 -m py_compile agency/*.py agency/channels/*.py *.py
```

Inspect built app:

```bash
cd /tmp/codeforge-agency/builds/healthtrack.io/app
node --test
PORT=3333 node server.mjs
```

Health check:

```bash
curl http://127.0.0.1:3333/health
```
