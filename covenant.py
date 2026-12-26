#!/usr/bin/env python3
"""Independent cross-check for Blood Covenant.

The Python mirror in this file was written from the chapter
spec in SPELL.md, not from the Blood source. It judges blobs
built by the xrpl-py codec under policies written here, and
compares the verdict line and the exit code against the Blood
binary's own.

Level 1: agreement over the corpus and the policy battery.
Level 2: systematic adversarial cases — an empty policy, an
unknown policy line, a missing policy file, a truncated blob,
an IOU under max_amount_drops, a destination outside the
allowlist, an expiry rule over a transaction with no expiry,
a signed blob under require_unsigned, and a fee exactly at
the ceiling and one above it.

Usage: python3 covenant.py [path-to-binary]
Needs the court venv (xrpl-py) on PYTHONPATH.
"""
import os
import subprocess
import sys
import tempfile

BINARY = sys.argv[1] if len(sys.argv) > 1 else "./blood_covenant"

from xrpl.core import addresscodec, binarycodec

A_ID = bytes.fromhex("A8683DC013F856ACCDD629E0730E9FBB707D0D1B")
D_ID = bytes.fromhex("629CCC144AC8464561F11D8870A57DC376A0D191")
A = addresscodec.encode_classic_address(A_ID)
D = addresscodec.encode_classic_address(D_ID)


def account_id(address):
    payload = addresscodec.decode_classic_address(address)
    return payload[1:]


# --- the mirror, from the chapter spec ---

def parse_policy(text):
    rules = []
    for n, raw in enumerate(text.split("\n"), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(None, 1)
        directive = parts[0]
        value = parts[1].strip() if len(parts) > 1 else ""
        if directive == "allow_type":
            if not value or " " in value:
                return None, n
            for r in rules:
                if r[0] == "allow_type":
                    r[1].append(value)
                    break
            else:
                rules.append(["allow_type", [value]])
        elif directive == "deny_type":
            if not value or " " in value:
                return None, n
            rules.append(["deny_type", [value]])
        elif directive in ("max_fee_drops", "max_amount_drops",
                           "expire_after_ledger"):
            # The checked conversion. A value above the u64
            # maximum is a policy error. The mirror checks the
            # bound explicitly, as the Blood conversion does.
            if not value.isdigit():
                return None, n
            if int(value) > 18446744073709551615:
                return None, n
            rules.append([directive, int(value)])
        elif directive == "allow_destination":
            try:
                ident = account_id(value)
            except Exception:
                return None, n
            for r in rules:
                if r[0] == "allow_destination":
                    r[1].append(ident)
                    break
            else:
                rules.append(["allow_destination", [ident]])
        elif directive == "require_unsigned":
            if value:
                return None, n
            rules.append(["require_unsigned", None])
        else:
            return None, n
    return rules, 0


def signature_state(tx):
    """unsigned, single_signed, multisigned, or malformed,
    over the decoded transaction dict. Mirrors the Blood
    classifier in main.blood. The shared blood-xrpl package
    exports no such classifier in this version. Both spells
    hold an exact local copy. The debt stands recorded in
    both chapters."""
    if "Signers" in tx:
        signers = tx["Signers"]
        if not signers:
            return "malformed"
        for entry in signers:
            signer = entry.get("Signer") if isinstance(entry, dict) \
                else None
            if not signer:
                return "malformed"
            if not signer.get("Account"):
                return "malformed"
            if not signer.get("SigningPubKey"):
                return "malformed"
            if not signer.get("TxnSignature"):
                return "malformed"
        return "multisigned"
    if "TxnSignature" in tx:
        if not tx["TxnSignature"]:
            return "malformed"
        return "single_signed"
    if tx.get("SigningPubKey"):
        return "single_signed"
    return "unsigned"


def amount_of(tx, field_name):
    v = tx.get(field_name)
    if v is None:
        return None
    if isinstance(v, str):
        return ("native", int(v))
    return ("iou", v)


def judge(policy_text, blob_hex):
    rules, err = parse_policy(policy_text)
    if err:
        return "COVENANT_ERROR policy line=%d" % err, 2
    try:
        raw = bytes.fromhex(blob_hex.strip())
        tx = binarycodec.decode(blob_hex.strip())
    except Exception:
        return "COVENANT_ERROR bad_blob", 2
    if "TransactionType" not in tx:
        return "COVENANT_ERROR bad_blob", 2
    type_name = tx["TransactionType"]
    breaches = []
    for kind, val in rules:
        if kind == "allow_type":
            if type_name not in val:
                breaches.append("type_not_allowed")
        elif kind == "deny_type":
            if type_name in val:
                breaches.append("type_denied")
        elif kind == "max_fee_drops":
            fee = amount_of(tx, "Fee")
            if fee is not None and (fee[0] != "native" or fee[1] > val):
                breaches.append("fee_above_max")
        elif kind == "max_amount_drops":
            amt = amount_of(tx, "Amount")
            if amt is not None:
                if amt[0] != "native":
                    breaches.append("amount_not_native")
                elif amt[1] > val:
                    breaches.append("amount_above_max")
        elif kind == "allow_destination":
            dest = tx.get("Destination")
            if dest is None:
                breaches.append("no_destination")
            elif account_id(dest) not in val:
                breaches.append("destination_not_allowed")
        elif kind == "require_unsigned":
            if signature_state(tx) != "unsigned":
                breaches.append("signed")
        elif kind == "expire_after_ledger":
            lls = tx.get("LastLedgerSequence")
            if lls is None:
                breaches.append("no_expiry")
            elif lls > val:
                breaches.append("expiry_above_limit")
    if not breaches:
        return "COVENANT verdict=within type=%s" % type_name, 0
    return "COVENANT verdict=breach rules=%s" % ",".join(breaches), 1


def run_blood(policy_text, blob_hex):
    with tempfile.NamedTemporaryFile("w", suffix=".policy",
                                     delete=False) as fh:
        fh.write(policy_text)
        path = fh.name
    try:
        out = subprocess.run([BINARY, path, blob_hex],
                             capture_output=True, text=True)
        return out.stdout.strip(), out.returncode
    finally:
        os.unlink(path)


# --- corpus ---

def enc(tx):
    return binarycodec.encode(tx)


PAY = {"TransactionType": "Payment", "Account": A, "Destination": D,
       "Amount": "500", "Fee": "12", "Sequence": 7,
       "SigningPubKey": "", "LastLedgerSequence": 5020}
BLOBS = {
    "pay": enc(PAY),
    "iou": enc(dict(PAY, Amount={"currency": "USD", "value": "5",
                                 "issuer": D})),
    "signed": enc(dict(PAY, SigningPubKey="ED" + "11" * 32,
                       TxnSignature="AB" * 64)),
    "keyed": enc(dict(PAY, SigningPubKey="ED" + "11" * 32)),
    "trustset": enc({"TransactionType": "TrustSet", "Account": A,
                     "LimitAmount": {"currency": "USD", "value": "1000",
                                     "issuer": D},
                     "Fee": "12", "Sequence": 7, "SigningPubKey": ""}),
    "offer": enc({"TransactionType": "OfferCreate", "Account": A,
                  "TakerGets": "1000",
                  "TakerPays": {"currency": "USD", "value": "10",
                                "issuer": D},
                  "Fee": "12", "Sequence": 7, "SigningPubKey": ""}),
    "accountset": enc({"TransactionType": "AccountSet", "Account": A,
                       "Fee": "12", "Sequence": 7, "SigningPubKey": ""}),
    "noexp": enc({k: v for k, v in PAY.items()
                  if k != "LastLedgerSequence"}),
    "big": enc(dict(PAY, Amount="5000000", Fee="100")),
    "multisigned": enc(dict(PAY, Signers=[{"Signer": {
        "Account": A, "SigningPubKey": "ED" + "11" * 32,
        "TxnSignature": "AB" * 64}}])),
}
# Hand-built malformed signature states. The empty Signers
# array appends at the end. The array field sorts last. The
# empty TxnSignature inserts after the SigningPubKey field.
# That field sorts immediately before it.
PAY_HEX = BLOBS["pay"]
BLOBS["empty_signers"] = PAY_HEX + "F3F1"
_at = PAY_HEX.find("7300")
BLOBS["empty_signature"] = PAY_HEX[:_at + 4] + "7400" + PAY_HEX[_at + 4:]

POLICIES = {
    "empty": "",
    "comment_only": "# nothing here\n\n",
    "allow_pay": "allow_type Payment\n",
    "allow_two": "allow_type Payment\nallow_type TrustSet\n",
    "deny_pay": "deny_type Payment\n",
    "fee_12": "max_fee_drops 12\n",
    "fee_11": "max_fee_drops 11\n",
    "amt_500": "max_amount_drops 500\n",
    "amt_499": "max_amount_drops 499\n",
    "dest_d": "allow_destination %s\n" % D,
    "dest_a": "allow_destination %s\n" % A,
    "dest_both": "allow_destination %s\nallow_destination %s\n" % (A, D),
    "unsigned": "require_unsigned\n",
    "exp_5020": "expire_after_ledger 5020\n",
    "exp_5019": "expire_after_ledger 5019\n",
    "kitchen": ("allow_type Payment\nmax_fee_drops 12\n"
                "max_amount_drops 500\nallow_destination %s\n"
                "require_unsigned\nexpire_after_ledger 5020\n" % D),
    "order1": "max_amount_drops 100\nmax_fee_drops 5\n",
    "order2": "require_unsigned\nmax_fee_drops 5\n",
}

failures = 0
total = 0
for pname, policy in POLICIES.items():
    for bname, blob in BLOBS.items():
        total += 1
        want = judge(policy, blob)
        got = run_blood(policy, blob)
        if want != got:
            failures += 1
            print("FAIL L1 %s x %s: mirror=%r blood=%r"
                  % (pname, bname, want, got))
print("level 1: %d/%d agree" % (total - failures, total))

# --- level 2 ---

l2 = 0
l2_fail = 0


def check(label, policy, blob, want_line, want_code):
    global l2, l2_fail
    l2 += 1
    got = run_blood(policy, blob)
    if got != (want_line, want_code):
        l2_fail += 1
        print("FAIL L2 %s: want=%r got=%r" % (label, (want_line, want_code), got))


pay = BLOBS["pay"]
check("unknown policy line", "frobnicate Payment\n", pay,
      "COVENANT_ERROR policy line=1", 2)
check("unknown line after a good one", "allow_type Payment\nbogus\n", pay,
      "COVENANT_ERROR policy line=2", 2)
check("non-numeric limit", "max_fee_drops lots\n", pay,
      "COVENANT_ERROR policy line=1", 2)
check("bad destination in policy", "allow_destination nope\n", pay,
      "COVENANT_ERROR policy line=1", 2)
check("require_unsigned with a value", "require_unsigned please\n", pay,
      "COVENANT_ERROR policy line=1", 2)
check("truncated blob", "", pay[:40], "COVENANT_ERROR bad_blob", 2)
check("empty blob", "", "", "COVENANT_ERROR bad_blob", 2)
check("non-hex blob", "", "zz", "COVENANT_ERROR bad_blob", 2)
check("odd-length blob", "", pay + "0", "COVENANT_ERROR bad_blob", 2)
check("iou under max_amount", "max_amount_drops 999999999\n", BLOBS["iou"],
      "COVENANT verdict=breach rules=amount_not_native", 1)
check("destination outside allowlist", "allow_destination %s\n" % A, pay,
      "COVENANT verdict=breach rules=destination_not_allowed", 1)
check("no destination under allowlist", "allow_destination %s\n" % D,
      BLOBS["trustset"], "COVENANT verdict=breach rules=no_destination", 1)
check("expiry absent under rule", "expire_after_ledger 99999\n",
      BLOBS["noexp"], "COVENANT verdict=breach rules=no_expiry", 1)
check("signed under require_unsigned", "require_unsigned\n", BLOBS["signed"],
      "COVENANT verdict=breach rules=signed", 1)
check("keyed under require_unsigned", "require_unsigned\n", BLOBS["keyed"],
      "COVENANT verdict=breach rules=signed", 1)
check("fee at ceiling", "max_fee_drops 12\n", pay,
      "COVENANT verdict=within type=Payment", 0)
check("fee one above ceiling", "max_fee_drops 11\n", pay,
      "COVENANT verdict=breach rules=fee_above_max", 1)
check("amount at ceiling", "max_amount_drops 500\n", pay,
      "COVENANT verdict=within type=Payment", 0)
check("amount one above ceiling", "max_amount_drops 499\n", pay,
      "COVENANT verdict=breach rules=amount_above_max", 1)
check("fee ceiling at the u64 maximum",
      "max_fee_drops 18446744073709551615\n", pay,
      "COVENANT verdict=within type=Payment", 0)
check("fee ceiling one above the u64 maximum",
      "max_fee_drops 18446744073709551616\n", pay,
      "COVENANT_ERROR policy line=1", 2)
check("expiry ceiling one above the u64 maximum",
      "expire_after_ledger 18446744073709551616\n", pay,
      "COVENANT_ERROR policy line=1", 2)
check("fee ceiling with leading zeros", "max_fee_drops 00012\n", pay,
      "COVENANT verdict=within type=Payment", 0)
check("fee ceiling with an empty value", "max_fee_drops\n", pay,
      "COVENANT_ERROR policy line=1", 2)
check("fee ceiling with a non-digit value", "max_fee_drops 12a\n", pay,
      "COVENANT_ERROR policy line=1", 2)
check("multisigned under require_unsigned", "require_unsigned\n",
      BLOBS["multisigned"],
      "COVENANT verdict=breach rules=signed", 1)
check("empty signers under require_unsigned", "require_unsigned\n",
      BLOBS["empty_signers"],
      "COVENANT verdict=breach rules=signed", 1)
check("empty signature under require_unsigned", "require_unsigned\n",
      BLOBS["empty_signature"],
      "COVENANT verdict=breach rules=signed", 1)

# A missing policy file earns its own error, exit 2.
out = subprocess.run([BINARY, "/tmp/covenant-no-such-file.policy", pay],
                     capture_output=True, text=True)
l2 += 1
if (out.stdout.strip(), out.returncode) != ("COVENANT_ERROR policy_file", 2):
    l2_fail += 1
    print("FAIL L2 missing policy file: %r %d"
          % (out.stdout.strip(), out.returncode))

# No arguments earns the usage error, exit 2.
out = subprocess.run([BINARY], capture_output=True, text=True)
l2 += 1
if (out.stdout.strip(), out.returncode) != ("COVENANT_ERROR usage", 2):
    l2_fail += 1
    print("FAIL L2 usage: %r %d" % (out.stdout.strip(), out.returncode))

print("level 2: %d/%d pass" % (l2 - l2_fail, l2))
print("covenant cross-check: %s"
      % ("AGREE" if failures == 0 and l2_fail == 0 else "DISAGREE"))
sys.exit(1 if failures or l2_fail else 0)
