# Blood Covenant — the spell

**Status:** Cast

## Purpose

The spell judges one unsigned transaction against one policy file. The policy names the types, the ceilings, the destinations, and the signature state the transaction must respect. The spell reads the policy. The spell decodes the blob. The spell prints one verdict. The verdict stands between preparation and any request to sign: a transaction inside its policy may go forward to the independent signing boundary, and a transaction outside its policy stops here.

## Not the framework

The Blood Covenant framework stands inscribed in the book as the named flagship. The framework is an agent mandate system. The framework is sequenced and not built. This spell is not the framework. This spell holds no mandate store. This spell runs no agent. This spell carries no demonstration. This spell is the bounded verification substrate that shares the name. The substrate is one policy file, one blob, and one verdict. No reader should confuse the two, and this chapter names the distinction so none does.

## The law of this spell

Covenant never signs. Covenant never submits. Covenant holds no keys. No code path in this spell builds a signature, and the `require_unsigned` rule exists to refuse any blob that already carries one. The spell reads the one policy file named in its first argument and the blob named in its second. Nothing else reaches the spell.

## Stance

- **Stance:** Jailed.
- **Declared capabilities:** `std.sys.Stdio` and `std.sys.Fs`. The Fs service serves exactly one read: the policy file named on the command line.
- **Enforced restriction:** the compiler's capability jail. No Net service is declared or provided. No Env service is declared or provided beyond the argument read the runtime performs. The codec, the address derivation, and the amount reader come from the shared `xrpl` package by a pinned path dependency. The spell embeds no copy of any of them.
- **Stated plainly:** the spell judges the policy as written. A policy with no rules judges every well-formed transaction within. Policy strength is the operator's act, not the spell's.

## Protocol

Usage: `blood_covenant <policy-file> <blob-hex>`.

The policy file is line-based. A line that starts with `#` is a comment. A blank line is ignored. Every other line is one directive:

- `allow_type <Name>` — repeatable. When any allow_type line stands, a type not listed breaches as `type_not_allowed`.
- `deny_type <Name>` — repeatable. A listed type breaches as `type_denied`.
- `max_fee_drops <n>` — a Fee above n drops breaches as `fee_above_max`. A non-native Fee breaches too, because the rule cannot count it.
- `max_amount_drops <n>` — an Amount above n drops breaches as `amount_above_max`. An IOU Amount breaches as `amount_not_native`. A transaction with no Amount field stands silent under this rule.
- `allow_destination <address>` — repeatable. A Destination not listed breaches as `destination_not_allowed`. No Destination at all breaches as `no_destination`. The comparison runs on account ID bytes, never on address text.
- `require_unsigned` — a TxnSignature field, or a non-empty SigningPubKey, breaches as `signed`.
- `expire_after_ledger <n>` — a LastLedgerSequence above n breaches as `expiry_above_limit`. No LastLedgerSequence breaches as `no_expiry`.

An unknown directive, a missing value, or a malformed value is a policy error. The spell never ignores a line it cannot read.

Verdicts:

- `COVENANT verdict=within type=<TxTypeName>` — exit 0.
- `COVENANT verdict=breach rules=<names>` — exit 1. The names stand comma-joined, in policy-file order. Each policy rule contributes at most one name.
- `COVENANT_ERROR policy line=<n>` — exit 2. The policy line cannot be read.
- `COVENANT_ERROR policy_file` — exit 2. The policy file does not exist.
- `COVENANT_ERROR bad_blob` — exit 2. The blob does not decode, or it carries no TransactionType.
- `COVENANT_ERROR usage` — exit 2.

## Verification

- `blood check` passes. `blood lint` reports 0 findings.
- Blood tests: 13 of 13 pass. The tests cover every directive, the ceiling edges, the breach order, the policy errors, and the blob errors.
- Independent cross-check: `covenant.py` judges with a Python mirror written from this chapter, over blobs built by the xrpl-py codec. Level 1 agreement stands at 162 of 162 verdicts (18 policies against 9 blobs). Level 2 adversarial stands at 21 of 21 cases: an unknown policy line, an unknown line after a good one, a non-numeric limit, a bad destination in the policy, a valued require_unsigned, a truncated blob, an empty blob, a non-hex blob, an odd-length blob, an IOU under a drops ceiling, a destination outside the allowlist, a missing destination, an absent expiry, a signed blob, a keyed blob, the fee at the ceiling and one above, the amount at the ceiling and one above, a missing policy file, and a missing argument list.
- Level 3 qualification is not claimed. No reviewer outside the author has verified this spell. The spell stands at CAST on the book's ladder.
