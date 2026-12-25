# Cash Application Reconciliation
Catch a misapplied payment even when bank totals balance. This all-synthetic demo is a private candidate for Lane 3 of [Knolo’s Open-Source Challenge](https://github.com/HiveForensics-AI/knolo-core/issues/294).

The baseline applies $35 and $65 to the same $100 invoice. The counterexample changes only the second row’s invoice ID. The USD batch still totals $100, but the real invoice is $65 underpaid and the second payment is $65 unapplied. An additional case covers re-exports, invalid dates and a signed reversal. Code takes standardized synthetic rows, not raw bank data; output does not initiate posting or payments.

## Reproduce the finance demo
From this directory, run `python3 -B -m unittest -v` and `python3 -B demo.py`. Python 3.10+; standard library only. The validated batch total excludes held and duplicate rows and is grouped by account and currency; it is not a substitute for an independent bank statement total.

## Verify the evidence offline
With Node 20+ and the public `@knolo/cli@6.2.11` already installed, run:
```sh
knolo receipt verify evidence/demo.receipt.json --pack evidence/skills.v5
knolo receipt cite evidence/demo.receipt.json --pack evidence/skills.v5
```
The original read-only `knolo_search` for the phrase `"unapplied cash"` returned an exact hit in `skills/cash-application/SKILL.md`. The portable receipt binds that retrieval to the exported image. It does not verify any payment, invoice, or conclusion produced by the Python demo.

The image was built with `@knolo/box@0.1.2` and served locally with `@knolo/mcp@0.2.4`. Source scope included only the original synthetic rule; no memory, transcripts, credentials or outside data. No export overrides were used. Caller data is redacted in the portable receipt. The published-pack note is in the separate private handoff file.

The `review` function takes an independent signed statement total per account and currency for the same batch window. Three cases separate the controls: matched and misapplied imports both tie to the statement; a missing receipt creates a $65 mismatch; conflicting copies produce an indeterminate result, not a guessed missing amount. Held rows are excluded rather than double-counted. Readiness means the synthetic batch is ready for a separate posting review; it is not posting authorization. A negative invoice balance is a net credit, not validated refund authority.
