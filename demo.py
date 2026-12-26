"""Offline reconciliation of fictional invoice and settlement rows."""
from collections import defaultdict
from datetime import date
from copy import deepcopy
import json

INVOICES = {("P9", "USD", "INV-A"): 10000, ("P9", "USD", "INV-B"): 10000}
WINDOW = ("2026-12-23", "2026-12-24")
REMITTANCE = [dict(account="P9", currency="USD", event=f"E{i}", invoice="INV-A") for i in (1, 2, 3)]
BASE = [
    dict(account="P9", event="E1", currency="USD", invoice="INV-A", day="2026-12-23", cents=3500),
    dict(account="P9", event="E2", currency="USD", invoice="INV-A", day="2026-12-23", cents=6500),
]


def fields_ok(row, keys):
    return isinstance(row, dict) and all(type(row.get(k)) is str and row[k]
        and row[k].strip() == row[k] and "/" not in row[k] for k in keys)


def valid_day(value):
    try:
        return type(value) is str and date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def valid_receipt(row):
    return (fields_ok(row, ("account", "event", "currency", "invoice"))
            and type(row.get("cents")) is int and valid_day(row.get("day")))


def reconcile(rows, window=None, invoices=None):
    """Accept standardized rows; separately flag duplicates, holds and unapplied cash."""
    groups = defaultdict(list)
    opened = dict(INVOICES if invoices is None else invoices)
    result = dict(validated_batch_cents={}, posted=[], duplicate=[], held=[], unapplied=[])
    for i, row in enumerate(rows, 1):
        if not fields_ok(row, ("account", "event")):
            result["held"].append((i, "invalid_fields"))
            continue
        groups[row["account"], row["event"]].append((i, row))
    for candidates in groups.values():
        i, row = candidates[0]
        if not all(valid_receipt(r) for _, r in candidates):
            result["held"].extend((n, "invalid_fields") for n, _ in candidates)
            continue
        if any(r != row for _, r in candidates):
            result["held"].extend((n, "conflicting_event") for n, _ in candidates)
            continue
        if window and not window[0] <= row["day"] < window[1]:
            result["held"].extend((n, "outside_window") for n, _ in candidates)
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
    result["held"].sort()
    result["accepted_rows"] = sorted(n for n, _, _ in result["posted"] + result["unapplied"])
    return result


def review(rows, statement, remittance=None, window=None, invoices=None):
    """Check observed allocations against a separate bank total and remittance."""
    invoices = INVOICES if invoices is None else invoices
    valid_window = (isinstance(window, (list, tuple)) and len(window) == 2
                    and all(valid_day(x) for x in window) and window[0] < window[1])
    result = reconcile(rows, window=window if valid_window else None, invoices=invoices)
    observed = result["validated_batch_cents"]
    valid_statement = (isinstance(statement, dict) and bool(statement)
                       and all(type(k) is str and len(k.split("/")) == 2
                               and all(p and p.strip() == p for p in k.split("/"))
                               and type(v) is int for k, v in statement.items()))
    differences = ({k: statement[k] - observed.get(k, 0) for k in sorted(statement)}
                   if valid_statement and valid_window else {})
    uncovered = sorted(set(observed) - (set(statement) if valid_statement else set()))
    bank = ("INDETERMINATE" if not valid_statement or not valid_window or result["held"] or uncovered
            else "MISMATCH" if any(differences.values()) else "MATCH")

    expected, invalid, exceptions = defaultdict(set), set(), []
    if not isinstance(remittance, (list, tuple)) and remittance is not None:
        exceptions.append({"reason": "invalid_remittance_source"})
    for r in remittance if isinstance(remittance, (list, tuple)) else []:
        if not fields_ok(r, ("account", "currency", "event")):
            exceptions.append({"reason": "invalid_remittance_key"})
            continue
        key = (r["account"], r["currency"], r["event"])
        if not fields_ok(r, ("invoice",)) or (r["account"], r["currency"], r["invoice"]) not in invoices:
            invalid.add(key)
        else:
            expected[key].add(r["invoice"])

    controls = []
    for i in result["accepted_rows"]:
        r = rows[i - 1]
        key = (r["account"], r["currency"], r["event"])
        choices = sorted(expected[key])
        status = ("INVALID" if key in invalid else "MISSING" if not choices else
                  "CONFLICT" if len(choices) != 1 else "MISAPPLIED" if choices[0] != r["invoice"] else "MATCH")
        check = dict(row=i, account=r["account"], currency=r["currency"], event=r["event"],
                     actual_invoice=r["invoice"], expected_invoices=choices, status=status)
        controls.append(check)
        if status != "MATCH":
            exceptions.append(dict(check, reason=status.lower()))
    allocation = "HOLD" if result["held"] or result["unapplied"] or exceptions else "CLEAR"
    return dict(result, statement_cents=statement, window=list(window) if valid_window else None,
                statement_minus_validated_cents=differences, batches_without_statement_total=uncovered,
                bank_control=bank, allocation_control=allocation, remittance_controls=controls,
                remittance_exceptions=exceptions,
                ready_for_posting_review=bank == "MATCH" and allocation == "CLEAR")


def cases():
    alt = [dict(r) for r in BASE]
    alt[1]["invoice"] = "INV-B"
    outside = [BASE[0], dict(BASE[1], day=WINDOW[1])]
    scenarios = {
        "matched": (BASE, 10000, REMITTANCE[:2]),
        "misapplied": (alt, 10000, REMITTANCE[:2]),
        "missing": (BASE[:1], 10000, REMITTANCE[:2]),
        "conflicting": (BASE + [dict(BASE[1], cents=6600)], 10000, REMITTANCE[:2]),
        "remittance_missing": (BASE, 10000, REMITTANCE[:1]),
        "remittance_conflict": (BASE, 10000, REMITTANCE[:2] + [dict(REMITTANCE[1], invoice="INV-B")]),
        "outside_statement_window": (outside, 10000, REMITTANCE[:2]),
        "reversal_and_holds": (BASE + [dict(BASE[1]), dict(BASE[0], event="E3", cents=-500),
                                       dict(BASE[0], event="E4", day="2026-02-30", cents=100)], 9500, REMITTANCE)
    }
    return {name: dict(rows=deepcopy(rows), statement={"P9/USD": cents},
                       remittance=deepcopy(remits), window=list(WINDOW))
            for name, (rows, cents, remits) in scenarios.items()}


def compare():
    return {name: review(**case) for name, case in cases().items()}


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2))
