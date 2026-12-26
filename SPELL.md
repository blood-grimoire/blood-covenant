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
- **Enforced restriction:** the compiler's capability jail. No Net service is declared or provided. No Env service is declared or provided beyond the argument read the runtime performs. The codec, the address derivation, and the amount reader come from the shared `xrpl` package by a pinned path dependency. The spell embeds no copy of any of them. The jail is compiler capability enforcement. The jail is not OS confinement. No sandbox and no container is claimed.
- **Stated plainly:** the spell judges the policy as written. A policy with no rules judges every well-formed transaction within. Policy strength is the operator's act, not the spell's.

## Protocol

Usage: `blood_covenant <policy-file> <blob-hex>`.

The policy file is line-based. A line that starts with `#` is a comment. A blank line is ignored. Every other line is one directive:

- `allow_type <Name>` — repeatable. When any allow_type line stands, a type not listed breaches as `type_not_allowed`.
- `deny_type <Name>` — repeatable. A listed type breaches as `type_denied`.
- `max_fee_drops <n>` — a Fee above n drops breaches as `fee_above_max`. A non-native Fee breaches too, because the rule cannot count it.
- `max_amount_drops <n>` — an Amount above n drops breaches as `amount_above_max`. An IOU Amount breaches as `amount_not_native`. A transaction with no Amount field stands silent under this rule.
- `allow_destination <address>` — repeatable. A Destination not listed breaches as `destination_not_allowed`. No Destination at all breaches as `no_destination`. The comparison runs on account ID bytes, never on address text.
- `require_unsigned` — the directive classifies the full signature state of the transaction. The states are unsigned, single-signed, multisigned, and malformed. Any state other than unsigned breaches as `signed`. A Signers array makes a transaction multisigned when each signer object is complete. An empty Signers array is malformed. A signer object with a missing part is malformed. An empty TxnSignature with no Signers array is malformed. A non-empty TxnSignature without a Signers array is single-signed. A non-empty SigningPubKey without a Signers array is single-signed.
- `expire_after_ledger <n>` — a LastLedgerSequence above n breaches as `expiry_above_limit`. No LastLedgerSequence breaches as `no_expiry`.

An unknown directive, a missing value, or a malformed value is a policy error. The spell never ignores a line it cannot read.

Verdicts:

- `COVENANT verdict=within type=<TxTypeName>` — exit 0.
- `COVENANT verdict=breach rules=<names>` — exit 1. The names stand comma-joined, in policy-file order. Each policy rule contributes at most one name.
- `COVENANT_ERROR policy line=<n>` — exit 2. The policy line cannot be read.
- `COVENANT_ERROR policy_file` — exit 2. The policy file does not exist.
- `COVENANT_ERROR bad_blob` — exit 2. The blob does not decode, or it carries no TransactionType.
- `COVENANT_ERROR usage` — exit 2.

## The checked conversion

A policy number reads through one checked decimal conversion. The check stands before the multiply. A value above the u64 maximum is a policy error at that line. The conversion is the Ward conversion in logic. The verdicts match the Ward conversion on identical inputs. The maximum value 18446744073709551615 stands as a valid ceiling. The value 18446744073709551616 is a policy error. A value with leading zeros reads at its numeric value. An empty value is a policy error. A value with a non-digit character is a policy error.

## Shared package debt

The shared xrpl package exports no checked decimal conversion. The package exports no signature state classifier. This spell mirrors the Ward checked conversion exactly. This spell holds a local signature classifier. Blood Ward holds an exact copy of the classifier. Both implementations belong in the shared package. The debt stands recorded here and in the Ward chapter.

## Framework record

The empty policy behavior of this spell stands unchanged. A framework requirement on empty policies stands recorded elsewhere. This chapter notes the record only.

## Verification

- `blood check` passes. `blood lint` reports 0 findings.
- Blood tests: 15 of 15 pass. The tests cover every directive, the ceiling edges, the breach order, the policy errors, and the blob errors. The tests also cover the u64 boundary values and the multisigned and malformed signature states.
- Independent cross-check: `covenant.py` judges with a Python mirror written from this chapter, over blobs built by the xrpl-py codec. Level 1 agreement stands at 216 of 216 verdicts (18 policies against 12 blobs). Level 2 adversarial stands at 30 of 30 cases: an unknown policy line, an unknown line after a good one, a non-numeric limit, a bad destination in the policy, a valued require_unsigned, a truncated blob, an empty blob, a non-hex blob, an odd-length blob, an IOU under a drops ceiling, a destination outside the allowlist, a missing destination, an absent expiry, a signed blob, a keyed blob, the fee at the ceiling and one above, the amount at the ceiling and one above, a missing policy file, a missing argument list, the fee ceiling at the u64 maximum, the fee ceiling one above the u64 maximum, the expiry ceiling one above the u64 maximum, a fee ceiling with leading zeros, a fee ceiling with an empty value, a fee ceiling with a non-digit value, a multisigned transaction under require_unsigned, an empty Signers array under require_unsigned, and an empty TxnSignature under require_unsigned.
- Level 3 qualification is not claimed. No reviewer outside the author has verified this spell. The spell stands at CAST on the book's ladder.
