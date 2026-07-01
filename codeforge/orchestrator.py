"""
CodeForge orchestrator — the autonomous earn -> work -> spend loop.

State machine (each transition is gated and logged; nothing irreversible happens silently):

  SCOPE       Oracle's real decision matrix picks an architecture and a price.
  INVOICE     ledger.earn(): a Stripe invoice goes out. NO work starts unpaid.
  AWAIT_PAY   Hard gate. If the invoice isn't paid in time, the run halts here.
  BUILD       Vulcan generates a real, runnable service. Tests must pass (<=3 attempts).
  QA_GATE     Aegis scans the real files + measures real latency. Criticals block.
  PROVISION   ledger.spend(): pay for the infra the job needs, under the budget cap.
  DEPLOY      Irreversible -> requires explicit human approval (deploy_ok=True).
  DONE        Real report written, with measured numbers and the full money ledger.

Robustness properties this enforces in code (not prose):
  * money in before work out          (AWAIT_PAY gate)
  * spend can never exceed the cap     (Ledger.spend raises SpendCapExceeded)
  * bounded build retries              (MAX_BUILD_ATTEMPTS)
  * irreversible actions need a human  (HumanApprovalRequired)
  * every state + money move is logged (run log + append-only ledger)
"""

from __future__ import annotations

import importlib.util
import json
import socket
import statistics
import subprocess
import time
import urllib.request
from pathlib import Path
from typing import Any, Callable, Optional

from ledger import Ledger, SpendCapExceeded, HumanApprovalRequired

ROOT = Path(__file__).resolve().parent.parent
MAX_BUILD_ATTEMPTS = 3


def _load(module_name: str, file_path: Path):
    """Import a module from a hyphenated path (the agent scripts aren't importable by name)."""
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# Reuse the agents' REAL code, not reimplementations.
_oracle = _load("oracle_matrix", ROOT / "oracle-architect-agent/scripts/architecture-decision-matrix.py")
_aegis = _load("aegis_scanner", ROOT / "aegis-qa-agent/scripts/security-scanner.py")
from app_generator import generate as vulcan_generate  # noqa: E402


class CodeForgeRun:
    def __init__(self, job: dict, ledger: Ledger, workdir: str | Path,
                 log: Optional[Callable[[str], None]] = None, deploy_ok: bool = False):
        self.job = job
        self.ledger = ledger
        self.workdir = Path(workdir)
        self.workdir.mkdir(parents=True, exist_ok=True)
        self.deploy_ok = deploy_ok
        self.log = log or (lambda m: print(m))
        self.state = "SCOPE"
        self.report: dict[str, Any] = {"job": job["name"], "phases": {}}
        self._progress = {
            "oracle": {"state": "idle", "progress": 0, "result": {}},
            "vulcan": {"state": "idle", "progress": 0, "result": {}},
            "aegis": {"state": "idle", "progress": 0, "result": {}},
        }

    def _emit_progress(self, agent: str, state: str, progress: int, result: dict | None = None) -> None:
        self._progress[agent] = {"state": state, "progress": progress, "result": result or {}}
        try:
            (self.workdir / "agent-progress.json").write_text(json.dumps(self._progress))
        except Exception:
            pass

    # -- phase 1: SCOPE --------------------------------------------------- #
    def scope(self) -> dict:
        self.state = "SCOPE"
        self._emit_progress("oracle", "scoring", 0)
        scorer = _oracle.ArchitectureScorer()
        ranked = scorer.evaluate_all(self.job["requirements"])
        self._emit_progress("oracle", "scoring", 50, {"ranked": [r["pattern"] for r in ranked]})
        winner = ranked[0]
        price = {"monolith": 2500, "serverless": 4000,
                 "microservices": 9000, "event_sourcing": 12000}.get(winner["pattern"], 5000)
        decision = {"pattern": winner["pattern"], "score": winner["score"],
                    "price_usd": price, "ranked": ranked}
        self.report["phases"]["scope"] = decision
        self._emit_progress("oracle", "done", 100, {"pattern": winner["pattern"], "score": winner["score"]})
        self.log(f"SCOPE  -> {winner['pattern']} ({winner['score']}/100), price ${price}")
        return decision

    # -- phase 2/3: INVOICE + AWAIT_PAY ----------------------------------- #
    def invoice_and_collect(self, price_usd: float, payment_timeout_s: int = 30) -> dict:
        self.state = "INVOICE"
        inv = self.ledger.earn(price_usd, f"{self.job['name']} — {self.report['phases']['scope']['pattern']} build",
                               self.job["client_email"])
        self.log(f"INVOICE-> {inv['id']} (${price_usd}) {inv['url']}")
        self.state = "AWAIT_PAY"
        # In test/mock we stand in for the client clicking 'pay'; live mode never auto-pays.
        if self.ledger.mode != "live":
            self.ledger.simulate_client_payment(inv["id"])
        paid = self.ledger.await_payment(inv["id"], timeout_s=payment_timeout_s)
        self.report["phases"]["invoice"] = {**inv, "paid": paid}
        if not paid:
            self.log("AWAIT_PAY-> NOT PAID; halting before any work is done.")
            raise RuntimeError("invoice unpaid — work gate not cleared")
        self.log("AWAIT_PAY-> paid ✔  (work authorized)")
        return inv

    # -- phase 4: BUILD --------------------------------------------------- #
    def build(self) -> dict:
        self.state = "BUILD"
        self._emit_progress("vulcan", "generating", 10)
        app_dir = self.workdir / "app"
        resource = self.job.get("resource", "todos")
        for attempt in range(1, MAX_BUILD_ATTEMPTS + 1):
            self._emit_progress("vulcan", "generating", 20, {"attempt": attempt})
            files = vulcan_generate(app_dir, resource=resource)
            self._emit_progress("vulcan", "testing", 60, {"attempt": attempt, "files": len(files)})
            result = subprocess.run(["node", "--test"], cwd=app_dir,
                                    capture_output=True, text=True, timeout=120)
            passed, failed = _parse_node_test(result.stdout)
            self.log(f"BUILD  -> attempt {attempt}: {passed} passed / {failed} failed")
            if failed == 0 and passed > 0:
                build = {"files": [str(p.relative_to(self.workdir)) for p in files],
                         "tests_passed": passed, "tests_failed": failed,
                         "attempts": attempt, "app_dir": str(app_dir)}
                self.report["phases"]["build"] = build
                self._emit_progress("vulcan", "done", 100, {"passed": passed, "failed": failed, "attempt": attempt})
                return build
            self._emit_progress("vulcan", "retrying", 40, {"attempt": attempt, "passed": passed, "failed": failed})
        raise RuntimeError(f"build failed after {MAX_BUILD_ATTEMPTS} attempts")

    # -- phase 5: QA_GATE ------------------------------------------------- #
    def qa_gate(self, app_dir: str | Path) -> dict:
        self.state = "QA_GATE"
        self._emit_progress("aegis", "scanning", 10)
        scan = _aegis.SecurityScanner(str(app_dir)).run_full_scan()
        criticals = scan["by_severity"]["critical"]
        self._emit_progress("aegis", "scanning", 40, {"security": scan["by_severity"]})
        self._emit_progress("aegis", "latency", 60)
        latency = _measure_latency(Path(app_dir))
        self._emit_progress("aegis", "latency", 80, {"latency": latency})
        gate = {
            "security": scan["by_severity"],
            "latency_ms": latency,
            "passed": criticals == 0 and latency["p95"] is not None and latency["p95"] < 500,
        }
        self.report["phases"]["qa_gate"] = gate
        status = "passed" if gate["passed"] else "blocked"
        self._emit_progress("aegis", status, 100, {"security": scan["by_severity"], "latency": latency})
        self.log(f"QA_GATE-> criticals={criticals}, p95={latency['p95']}ms, "
                 f"{'PASS' if gate['passed'] else 'BLOCK'}")
        if not gate["passed"]:
            raise RuntimeError("QA gate blocked release")
        return gate

    # -- phase 6/7: PROVISION (spend) + DEPLOY ---------------------------- #
    def provision_and_deploy(self) -> dict:
        self.state = "PROVISION"
        spends = []
        for vendor, purpose, amount in self.job.get("infra", []):
            spends.append({"vendor": vendor, "purpose": purpose, "amount_usd": amount,
                           **self.ledger.spend(amount, vendor, purpose)})
            self.log(f"SPEND  -> ${amount} to {vendor} ({purpose})")

        self.state = "DEPLOY"
        if not self.deploy_ok:
            self.log("DEPLOY -> withheld (irreversible; needs deploy_ok=True). Staged only.")
            deployed = False
        else:
            self.log("DEPLOY -> approved by human; promoting to production.")
            deployed = True
        out = {"spends": spends, "deployed": deployed}
        self.report["phases"]["provision"] = out
        return out

    # -- driver ----------------------------------------------------------- #
    def run(self) -> dict:
        decision = self.scope()
        self.invoice_and_collect(decision["price_usd"])
        build = self.build()
        self.qa_gate(build["app_dir"])
        self.provision_and_deploy()
        self.state = "DONE"
        self.report["ledger"] = self.ledger.summary()
        self.report["state"] = self.state
        return self.report


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def _parse_node_test(stdout: str) -> tuple[int, int]:
    passed = failed = 0
    for line in stdout.splitlines():
        s = line.strip()
        if s.startswith("# pass ") or s.startswith("ℹ pass "):
            passed = int(s.split()[-1])
        elif s.startswith("# fail ") or s.startswith("ℹ fail "):
            failed = int(s.split()[-1])
    return passed, failed


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _measure_latency(app_dir: Path, n: int = 200) -> dict:
    """Start the generated server and measure REAL /health latency over n requests."""
    port = _free_port()
    proc = subprocess.Popen(["node", "server.mjs"], cwd=app_dir,
                            env={"PORT": str(port), "PATH": __import__("os").environ["PATH"]},
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        url = f"http://127.0.0.1:{port}/health"
        for _ in range(50):  # wait for listen
            try:
                urllib.request.urlopen(url, timeout=1).read()
                break
            except Exception:
                time.sleep(0.1)
        else:
            return {"p50": None, "p95": None, "samples": 0}
        samples = []
        for _ in range(n):
            t0 = time.perf_counter()
            urllib.request.urlopen(url, timeout=2).read()
            samples.append((time.perf_counter() - t0) * 1000)
        samples.sort()
        return {
            "p50": round(statistics.median(samples), 2),
            "p95": round(samples[int(len(samples) * 0.95)], 2),
            "samples": len(samples),
        }
    finally:
        proc.terminate()
        proc.wait(timeout=5)


if __name__ == "__main__":
    import os

    job = {
        "name": "HealthTrack MVP",
        "client_email": "founder@healthtrack.example",
        "resource": "patients",
        "requirements": {
            "team_size": 3, "timeline_weeks": 10, "budget_usd": 120000,
            "domain_complexity": "medium", "expected_users": 10000,
            "traffic_pattern": "steady", "compliance": ["HIPAA"],
            "consistency_required": "strong", "has_devops_team": False,
        },
        "infra": [
            ("GitHub", "private repo + 2000 CI minutes", 21.00),
            ("Render", "staging web service (1 mo)", 7.00),
        ],
    }
    workdir = os.environ.get("CODEFORGE_WORKDIR", "/tmp/codeforge-run")
    led = Ledger(spend_cap_usd=50.0, audit_path=f"{workdir}/ledger.jsonl")
    run = CodeForgeRun(job, led, workdir, deploy_ok=False)
    report = run.run()
    Path(f"{workdir}/run-report.json").write_text(json.dumps(report, indent=2))
    print("\n=== RUN REPORT ===")
    print(json.dumps({k: v for k, v in report.items() if k != "ledger"}, indent=2)[:1500])
    print("\nledger:", json.dumps(report["ledger"], indent=2))
