---
name: cash-application
description: Reconcile exported settlement rows against invoices and surface misapplied cash even when batch totals match.
---

# Cash application reconciliation

A bank total and an invoice-level allocation are separate controls. Reconcile the signed cents received as a batch, then post only to a validated, exact account, currency and invoice identifier. An unknown invoice is unapplied cash, not permission to match by amount or name. Preserve the original row IDs on every result.

Collapse identical re-exports only when the account and event ID match and every business field matches. If a repeated event ID disagrees on currency, invoice, date or cents, hold all copies rather than selecting one. Hold invalid calendar dates. Represent reversals with signed cents; never convert them to positive payments.

Example: an invoice for 100.00 is paid by 35.00 and 65.00. Moving the 65.00 payment to an unknown invoice keeps the bank batch at 100.00, but leaves the real invoice 65.00 open and 65.00 unapplied. A receipt for this rule establishes what instruction was retrieved, not that a payment settled or that the ledger is correct.
