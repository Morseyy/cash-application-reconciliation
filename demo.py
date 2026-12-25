"""Offline reconciliation of fictional invoice and settlement rows."""
from collections import defaultdict
from datetime import date
from copy import deepcopy
import json

INVOICES = {("P9", "USD", "INV-A"): 10000}
BASE = [
    dict(account="P9", event="E1", currency="USD", invoice="INV-A", day="2026-12-23", cents=3500),
    dict(account="P9", event="E2", currency="USD", invoice="INV-A", day="2026-12-23", cents=6500),
]


def valid_receipt(row):
    try:
        return (date.fromisoformat(row["day"]).isoformat() == row["day"]
                and type(row["cents"]) is int
                and all(type(row[key]) is str and bool(row[key])
                        for key in ("account", "event", "currency", "invoice")))
    except (KeyError, TypeError, ValueError):
        return False


def reconcile(rows):
    """Accept standardized rows; separately flag duplicates, holds and unapplied cash."""
    groups = defaultdict(list)
    opened = dict(INVOICES)
    result = dict(validated_batch_cents={}, posted=[], duplicate=[], held=[], unapplied=[])
    for i, row in enumerate(rows, 1):
        groups[row["account"], row["event"]].append((i, row))
    for candidates in groups.values():
        i, row = candidates[0]
        if not all(valid_receipt(r) for _, r in candidates):
            result["held"].extend((n, "invalid_fields") for n, _ in candidates)
            continue
        if any(r != row for _, r in candidates):
            result["held"].extend((n, "conflicting_event") for n, _ in candidates)
            continue
        result["duplicate"].extend(n for n, _ in candidates[1:])
        batch_key = row["account"] + "/" + row["currency"]
        batch = result["validated_batch_cents"]
        batch[batch_key] = batch.get(batch_key, 0) + row["cents"]
        key = row["account"], row["currency"], row["invoice"]
        entry = (i, row["invoice"], row["cents"])
        if key not in opened:
            result["unapplied"].append(entry)
        else:
            opened[key] -= row["cents"]
            result["posted"].append(entry)
    result["invoice_open_cents"] = {"/".join(key): cents for key, cents in opened.items()}
    return result


def review(rows, statement):
    """Statement is an independent aggregate for the same account/currency/window.

    Conservative hold: any uncertain import row prevents asserting a bank match.
    This is an allocation-readiness check, not an invoice delinquency verdict.
    """
    reconciled = reconcile(rows)
    observed = reconciled["validated_batch_cents"]
    differences = {key: statement[key] - observed.get(key, 0) for key in statement}
    uncovered = sorted(set(observed) - set(statement))
    bank = ("INDETERMINATE" if not statement or reconciled["held"] or uncovered else
            "MISMATCH" if any(differences.values()) else "MATCH")
    allocation = "HOLD" if reconciled["held"] or reconciled["unapplied"] else "CLEAR"
    return dict(reconciled, statement_cents=statement,
                statement_minus_validated_cents=differences,
                batches_without_statement_total=uncovered,
                bank_control=bank, allocation_control=allocation,
                ready_for_posting_review=bank == "MATCH" and allocation == "CLEAR")


def compare():
    alt = deepcopy(BASE)
    alt[1]["invoice"] = "INV-B"
    scenario = BASE + [dict(BASE[1]), dict(BASE[0], event="E3", cents=-500),
                       dict(BASE[0], event="E4", day="2026-02-30", cents=100)]
    statement = {"P9/USD": 10000}
    return dict(matched=review(BASE, statement), misapplied=review(alt, statement),
                missing=review(BASE[:1], statement),
                conflicting=review(BASE + [dict(BASE[1], cents=6600)], statement),
                reversal_and_holds=review(scenario, {"P9/USD": 9500}))


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2))
