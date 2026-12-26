"""Replay pinned rule retrieval and independently run synthetic accounting."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

from demo import cases, review

ROOT = Path(__file__).resolve().parent
EVIDENCE = ROOT / "evidence"
RULES = {"statement-window": '"independent bank window"',
         "remittance-mapping": '"independent remittance target"'}


class ProofError(Exception):
    pass


def require(condition, message):
    if not condition:
        raise ProofError(message)


def digest(data):
    raw = json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def cli(mode, bundle):
    result = subprocess.run([os.environ.get("KNOLO", "knolo"), "receipt", mode,
                             str(bundle), "--pack", str(EVIDENCE / "skills.v5")],
                            capture_output=True, text=True, timeout=30)
    require(result.returncode == 0, f"Knolo {mode} failed: {result.stderr.strip()}")
    return json.loads(result.stdout)


def proof(rule, bundle, manifest):
    require(bundle is not None and bundle.is_file(), f"{rule}: missing receipt")
    envelope = json.loads(bundle.read_text())
    checked, cite = cli("verify", bundle), cli("cite", bundle)
    pin = manifest["pack"]
    require(envelope["pack"] == cite["pack"] == pin
            and all(checked.get(k) == v for k, v in pin.items()), "pin mismatch")
    require(checked.get("ok") is True and checked.get("decision") == "allow"
            and checked.get("integrity") == "record-and-replay"
            and checked.get("redactedCaller") is True, "expected authorized redacted replay")
    rec = envelope["receipt"]
    require(checked.get("receiptId") == rec.get("receiptId"), "receipt ID mismatch")
    require(rec["query"] == RULES[rule], f"{rule}: wrong query")
    obj = manifest["rules"][rule]["object_id"]
    hits = [{"objectId": obj, "kind": "chunk"}]
    require(rec["queryResult"]["hits"] == rec["authorization"]["allowedHits"] == hits
            and [h["objectId"] for h in rec["returned"]] == [obj],
            f"{rule}: wrong or missing rule result")
    return {"rule": rule, "receipt_id": checked["receiptId"], "object_id": obj, "cite": cite}


def rule_gate(bundles, manifest):
    try:
        return {"status": "VERIFIED_RETRIEVAL",
                "rules": [proof(rule, bundles.get(rule), manifest) for rule in RULES]}
    except (ProofError, KeyError, OSError, ValueError, TypeError, subprocess.SubprocessError) as exc:
        return {"status": "ABSTAIN", "reason": str(exc)}


def render(case, gate):
    raw = review(**case)
    return {"fixture_hash": digest(case), "accounting_hash": digest(raw),
            "rule_status": gate["status"], "diagnostic_accounting": raw,
            "supported_review": raw["ready_for_posting_review"]
            if gate["status"] == "VERIFIED_RETRIEVAL" else None}


def main():
    subprocess.run([sys.executable, "-B", "-m", "unittest", "-q"], cwd=ROOT, check=True)
    manifest = json.loads((EVIDENCE / "rules.json").read_text())
    bundles = {rule: EVIDENCE / f"{rule}.receipt.json" for rule in RULES}
    good = rule_gate(bundles, manifest)
    require(good["status"] == "VERIFIED_RETRIEVAL", str(good))
    missing = rule_gate({"statement-window": bundles["statement-window"]}, manifest)
    wrong = rule_gate({**bundles, "remittance-mapping": bundles["statement-window"]}, manifest)
    example = cases()["matched"]
    require(missing["status"] == wrong["status"] == "ABSTAIN", "negative control failed")
    require("missing receipt" in missing["reason"] and "wrong query" in wrong["reason"],
            "negative controls did not reach their intended gates")
    for bad in (missing, wrong):
        result = render(example, bad)
        require(result["supported_review"] is None and
                result["accounting_hash"] == render(example, good)["accounting_hash"],
                "proof failures must abstain without altering diagnostic accounting")
    report = {"scope": "Synthetic only; receipt proves retrieval, not accounting or posting authority.",
              "pack": manifest["pack"], "retrieval": good,
              "cases": {name: render(case, good) for name, case in cases().items()},
              "negative_controls": {"missing_rule": missing, "valid_wrong_rule": wrong}}
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
