# Cash Application Reconciliation · Lane 3

**The bank ties at $100. The $65 still went to the wrong invoice.**

Both invoices are real within this synthetic ledger. The bank statement says $100 arrived. The import applies $35 to INV-A and $65 to INV-B. A separately supplied remittance says the $65 belongs to INV-A. The demo flags the mismatch instead of suggesting a new posting or guessing from dollar amounts.

| Fixture | Raw import | Bank control | Allocation control | Why |
| --- | ---: | --- | --- | --- |
| Correct | $100 | Match | Clear | The independent instruction names the same invoice |
| Valid but wrong invoice | $100 | Match | Hold | E2 names INV-A in the remittance; the import shows INV-B |
| Missing or conflicting remittance | $100 | Match | Hold | The intended target cannot be confirmed |
| Same dollars, wrong statement day | $100 | Indeterminate | Hold | E2 is at the exclusive endpoint of the batch window |

In the misapplied case, INV-A remains **$65 open as imported**, and INV-B is a known invoice. This is not an unknown-invoice test.

## One-command reviewer check

Python 3.10+ and Node 20+ with the public Knolo CLI pinned at 6.2.11:

```sh
npm install -g @knolo/cli@6.2.11
python3 -B proof_demo.py
```

The second command runs 10 finance tests, verifies and cites both saved Knolo receipts against the pinned image, and prints the accounting decisions and evidence together. It then substitutes a **valid receipt from the same image for the wrong rule**, and separately drops a required receipt. Both controls must withhold the evidence-backed review result. The unverified diagnostic calculation does not change. The check is offline after the CLI install; no model, account, or credentials are needed.

- [Worked trace](evidence/reviewer-trace.json) includes fixture and result fingerprints, rule object IDs, receipt IDs and outcomes.
- [Statement rule](skills/statement-window/SKILL.md) · [verify](evidence/statement-window.verify.json) · [cite](evidence/statement-window.cite.json)
- [Remittance rule](skills/remittance-mapping/SKILL.md) · [verify](evidence/remittance-mapping.verify.json) · [cite](evidence/remittance-mapping.cite.json)
- [Image](evidence/skills.v5) · [Image pin and rule IDs](evidence/rules.json)

The image was built with `@knolo/box@0.1.2`. Both receipts came from read-only `knolo_search` over local stdio with `@knolo/mcp@0.2.4`, then were exported with caller redaction. The two literal lookup phrases are in `proof_demo.py`.

The receipt verifies retrieval of the expected rule. It does **not** verify that funds settled, that the inputs are authentic, or that posting is authorized. The deterministic Python checks compare supplied, fictional inputs; “clear” means ready for separate human review. All evidence is synthetic, no private data is included, and no posting or payment is possible.

Apache-2.0. OpenAI's assistant built and tested this revision with independent AI review. Christian Morse (@Morseyy) authorized the public submission.
