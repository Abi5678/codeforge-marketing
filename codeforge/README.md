# CodeForge runtime — earn / build / spend, inside NemoClaw

This package turns the three CodeForge agents (Oracle / Vulcan / Aegis) into one
**autonomous loop that earns and spends real money through Stripe, confined inside a
NemoClaw sandbox** — the Hermes Accelerated Business Hackathon premise.

Everything here is real and runnable. There are no fabricated metrics; the numbers in a
run report are measured at runtime.

## The loop

```
SCOPE      Oracle's decision matrix picks an architecture + a price
INVOICE    ledger.earn()  -> a Stripe invoice goes to the client      [EARN]
AWAIT_PAY  hard gate: no work starts until the invoice is paid
BUILD      Vulcan generates a real Node service; `node --test` must pass (≤3 tries)
QA_GATE    Aegis scans the real files + measures real latency; criticals block
PROVISION  ledger.spend() -> pay GitHub/Render/etc. for infra         [SPEND]
DEPLOY     irreversible -> requires explicit human approval
DONE       run-report.json with measured numbers + the full money ledger
```

## Safety properties (enforced in code, not prose)

| Property | Where | Proven by |
|---|---|---|
| Money in before work out | `AWAIT_PAY` gate | unpaid invoice → run halts, no build dir created |
| Spend can never exceed cap | `Ledger.spend` → `SpendCapExceeded` | over-cap spend raises and halts |
| Live money needs a human | `Ledger` live mode → `HumanApprovalRequired` | `sk_live_` blocks autonomous spend + auto-pay |
| Bounded build retries | `MAX_BUILD_ATTEMPTS` | build gives up after 3 failed attempts |
| Egress confined to Stripe | `policies/codeforge-stripe.yaml` | `nemoclaw policy-add --dry-run` opens only `api.stripe.com` |
| Full audit trail | append-only `ledger.jsonl` + `run-report.json` | every earn/spend logged with ts, ref, mode |

## Run it

```bash
cd codeforge

# 1) Full earn→build→QA→spend loop (mock Stripe, fully offline)
python3.12 orchestrator.py            # writes /tmp/codeforge-run/run-report.json

# 2) Just the money loop
python3.12 ledger.py

# 3) Validate the NemoClaw Stripe-only egress policy against your sandbox
python3.12 sandbox.py avengers        # dry-run; review, then apply with dry_run=False
```

### Flip to real Stripe (test mode)

```bash
export STRIPE_API_KEY=sk_test_...     # from dashboard.stripe.com (test mode)
python3.12 orchestrator.py
```

With a `sk_test_` key the same code creates **real** Stripe objects: a customer, a finalized
invoice with a `hosted_invoice_url`, and card PaymentIntents for each spend — all visible in
the Stripe test dashboard, no real money moved. A `sk_live_` key switches on the human-approval
gates automatically. No code change between mock, test, and live — only the key.

### Run inside NemoClaw

```bash
nemoclaw avengers policy-add --from-file codeforge/policies/codeforge-stripe.yaml --yes
nemoclaw avengers skill install ./codeforge
# set STRIPE_API_KEY as a sandbox secret; the sandbox agent runs orchestrator.py
```

The sandbox can move money through Stripe but cannot reach any other host. The spend cap and
human gates in `ledger.py` are the second layer if a Stripe-scoped key were ever misused.

## Files

- `ledger.py` — Stripe earn/spend, spend cap, audit trail, mock/test/live modes (stdlib only)
- `orchestrator.py` — the gated state machine wiring Oracle → pay → Vulcan → Aegis → spend
- `app_generator.py` — Vulcan's real, runnable codegen (replaces the non-compiling TS generator)
- `sandbox.py` — NemoClaw policy + skill-install wrapper
- `policies/codeforge-stripe.yaml` — Stripe-only egress preset (validated against `nemoclaw`)
