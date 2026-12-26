# blood-covenant

<p align="center"><img src="assets/logo.png" width="280"></p>

**Status: CAST** — cast 2026-12-25 in Batch C of the exsanguination map. Level 3 qualification is not claimed.

**Capabilities:** `std.sys.Stdio`, `std.sys.Fs` (one read: the policy file named on the command line). Jailed. The spell holds no keys, signs nothing, and submits nothing.

## What the spell does

Blood Covenant judges one unsigned transaction against one policy file. The verdict stands between preparation and any request to sign. A transaction inside its policy may go forward to the independent signing boundary. A transaction outside its policy stops here.

This spell is not the Blood Covenant framework. The framework is an agent mandate system. The framework stands inscribed in the book and sequenced. It is not built. This spell holds no mandate store. This spell runs no agent. This spell is the bounded verification substrate that shares the name: one policy file, one blob, one verdict.

Usage: `blood_covenant <policy-file> <blob-hex>`.

The policy file is line-based. A line that starts with `#` is a comment. A blank line is ignored. Every other line is one directive: `allow_type <Name>`, `deny_type <Name>`, `max_fee_drops <n>`, `max_amount_drops <n>`, `allow_destination <address>`, `require_unsigned`, `expire_after_ledger <n>`. An unknown directive, a missing value, or a malformed value is a policy error. The spell never ignores a line it cannot read. The full rule semantics stand in SPELL.md.

Verdicts: `COVENANT verdict=within type=<TxTypeName>` (exit 0); `COVENANT verdict=breach rules=<names in policy-file order>` (exit 1); `COVENANT_ERROR policy line=<n>`, `COVENANT_ERROR policy_file`, `COVENANT_ERROR bad_blob`, `COVENANT_ERROR usage` (exit 2).

The blob decodes through the shared `xrpl` package. The spell embeds no codec copy and no address logic of its own. Amounts and fees read through the package amounts API. Destination comparison runs on account ID bytes through the package address derivation.

## Cast receipts

- `blood check` passes. `blood lint` reports 0 findings.
- Blood tests: 13 of 13 pass.
- Independent cross-check (`covenant.py`, a Python mirror written from the chapter spec, over blobs built by the xrpl-py codec): Level 1 agreement 162 of 162 verdicts. Level 2 adversarial 21 of 21 cases.
- Binary: `blood_covenant`, 219,024 bytes.
- The Path dependency on the shared package needs both packages declared in a workspace at their common ancestor (`~/workspace/grimoire-chapters/workspace.blood` in the court's working tree). A lone clone needs the sibling `blood-xrpl` checkout and the same registration to build.
- Two faults fell during the cast and stand corrected on the record. The first signed-blob test fixture carried transcription damage and failed as a bad blob; the fixture now stands machine-copied from the codec. The first destination lookup used the wrong field code; the definitions table in the shared package names Destination at AccountID code 3, and the judge now reads it there.

## The law

Blood is an early pre-alpha language. Nothing in this org touches keys, payments, or production systems. Every spell declares its reach in its own source, and the compiler enforces the declaration. A manifest describes intent. Only the compiler, the execution environment, and independent tests enforce it.

*Agents bound by Blood.*
