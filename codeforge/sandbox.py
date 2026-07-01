"""
NemoClaw integration for CodeForge.

The orchestrator handles money and runs generated code, so it must run *inside* a NemoClaw
sandbox whose egress is confined to Stripe. This module is a thin, auditable wrapper around
the `nemoclaw` CLI — it shells out and prints the exact commands, so there is no hidden
behaviour.

Deployment model:
  1. apply_policy(...)         -> egress is now Stripe-only (api.stripe.com:443).
  2. nemoclaw <box> skill install ./codeforge   -> push this runtime into the sandbox.
  3. The sandbox's always-on agent runs orchestrator.py with STRIPE_API_KEY set as a
     sandbox secret. The spend cap + human gates in ledger.py are the second safety layer.

Layer npm/pypi/github presets on top only when a job's build needs network beyond Stripe.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

POLICY = Path(__file__).resolve().parent / "policies" / "codeforge-stripe.yaml"


def _run(cmd: list[str]) -> int:
    print("$", " ".join(cmd))
    return subprocess.run(cmd).returncode


def apply_policy(sandbox: str = "avengers", dry_run: bool = True) -> int:
    """Confine the sandbox's egress to Stripe. Dry-run by default — pass dry_run=False to apply."""
    cmd = ["nemoclaw", sandbox, "policy-add", "--from-file", str(POLICY)]
    cmd.append("--dry-run" if dry_run else "--yes")
    return _run(cmd)


def list_policies(sandbox: str = "avengers") -> int:
    return _run(["nemoclaw", sandbox, "policy-list"])


def install_skill(sandbox: str = "avengers") -> int:
    """Deploy this codeforge runtime into the sandbox as an installed skill."""
    return _run(["nemoclaw", sandbox, "skill", "install", str(Path(__file__).resolve().parent)])


if __name__ == "__main__":
    import sys
    box = sys.argv[1] if len(sys.argv) > 1 else "avengers"
    print(f"# validating Stripe-only egress policy against '{box}' (dry-run)")
    apply_policy(box, dry_run=True)
