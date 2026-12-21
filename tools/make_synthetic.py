"""Generate a labeled SYNTHETIC golden set: policies with varied phrasing, distractor numbers and optional fields.
Ground truth is known by construction. These are NOT real policies: use them to test plumbing and robustness,
and add real public policy wordings (see docs/LABELING.md) before quoting accuracy numbers.
Usage: python tools/make_synthetic.py   (deterministic, seed 42)"""
import json, random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
rng = random.Random(42)


def inr(n: int) -> str:
    s = str(n); head, tail = s[:-3], s[-3:]
    parts = []
    while len(head) > 2: parts.insert(0, head[-2:]); head = head[:-2]
    if head: parts.insert(0, head)
    return ",".join(parts + [tail]) if parts else tail


FILLER = [
    "Definitions: 'Hospital' means an institution registered under applicable law with qualified nursing staff round the clock.",
    "Portability: You may apply to port this policy to another insurer at least 45 days before renewal, subject to underwriting.",
    "Grievance redressal: Write to our grievance officer; unresolved complaints may be taken to the insurance ombudsman.",
    "Tax benefit: Premium paid may qualify for deduction under applicable tax law; consult your tax adviser.",
    "Renewal: This policy is renewable for life subject to payment of premium within 30 days of the due date.",
    "Network hospitals: Cashless treatment is available at network hospitals; the list is updated on our website.",
    "Cancellation: We may cancel for fraud by giving 30 days written notice.",
    "Rider note: Under the optional personal accident rider the sum insured is Rs. 2,00,000.",
]


def build(i: int):
    si = rng.choice([300000, 500000, 750000, 1000000, 1500000, 2000000])
    prem = rng.randrange(8000, 30000, 100)
    init_days = rng.choice([15, 30, 45, 90])
    ped_unit = rng.choice(["months", "years"])
    ped = rng.choice([12, 24, 36, 48]) if ped_unit == "months" else rng.choice([2, 3, 4])
    copay = rng.choice([None, 10, 15, 20])
    room = rng.choice([None, "1% of the Sum Insured per day", "Rs. 5,000 per day", "2% of the Sum Insured per day"])
    sub = rng.choice([None, "Cataract surgery is limited to Rs. 30,000 per eye", "Hernia repair is limited to Rs. 60,000", "Knee replacement is limited to Rs. 1,20,000"])
    excl = rng.sample(["cosmetic surgery", "adventure sports injuries", "treatment outside India", "self-inflicted injury", "war and nuclear risks"], 3)
    claim_h = rng.choice([24, 48, 72])
    free = rng.choice([15, 30])
    v = rng.randrange(3)

    S, E = {}, {}  # field -> (sentence, page) ; field -> expected substring
    S["sum_insured"] = ([f"Sum Insured: Rs. {inr(si)} per policy year.", f"The maximum amount payable in a policy year (the Sum Insured) is Rs. {inr(si)}.", f"Cover amount: Rs. {inr(si)} annually."][v], 1)
    E["sum_insured"] = inr(si)
    S["premium"] = ([f"Premium: Rs. {inr(prem)} per year, payable annually.", f"You pay an annual premium of Rs. {inr(prem)}.", f"Premium payable: Rs. {inr(prem)} each year."][v], 1)
    E["premium"] = inr(prem)
    S["free_look"] = ([f"Free-look period: You may cancel within {free} days of receiving this policy for a refund of premium.", f"If you disagree with the terms you can return the policy within {free} days for a refund.", f"A {free}-day free-look period applies from receipt of the policy."][v], 1)
    E["free_look"] = f"{free} days" if v != 2 else f"{free}-day"
    S["waiting_initial"] = ([f"Initial waiting period: Claims arising within the first {init_days} days of the policy are not payable, except those caused by an accident.", f"No claim is payable for illness during the first {init_days} days from the start date; accidents are exempt.", f"A {init_days}-day initial waiting period applies, except for accidental injury."][v], 2)
    E["waiting_initial"] = f"{init_days} days" if v != 2 else f"{init_days}-day"
    S["waiting_pre_existing"] = ([f"Pre-existing diseases are covered only after {ped} {ped_unit} of continuous coverage.", f"Conditions that existed before purchase become payable after {ped} {ped_unit} of uninterrupted renewal.", f"Waiting period for pre-existing conditions: {ped} {ped_unit}."][v], 2)
    E["waiting_pre_existing"] = f"{ped} {ped_unit}"
    if copay:
        S["co_pay"] = ([f"A co-payment of {copay}% applies to every claim.", f"You bear {copay}% of each admissible claim amount (co-pay).", f"Co-payment: {copay}% on all claims."][v], 3)
        E["co_pay"] = f"{copay}%"
    else:
        E["co_pay"] = None
    if room:
        S["room_rent_limit"] = ([f"Room rent is limited to {room} for a normal room.", f"Room rent eligibility: {room}.", f"Hospital room charges are capped at {room}."][v], 3)
        E["room_rent_limit"] = room.split(" per day")[0].replace(" for a normal room", "")
    else:
        E["room_rent_limit"] = None
    if sub:
        S["sub_limits"] = (sub + ".", 3)
        E["sub_limits"] = sub.split("limited to ")[1].split(" per")[0]
    else:
        E["sub_limits"] = None
    S["exclusions"] = (f"We do not pay for {excl[0]}, {excl[1]} and {excl[2]}.", 4)
    E["exclusions"] = excl[0]
    S["claim_process"] = ([f"Intimate us within {claim_h} hours of an emergency hospitalization.", f"Notify the insurer in {claim_h} hours of any emergency admission.", f"Claim intimation must reach us within {claim_h} hours of emergency admission."][v], 4)
    E["claim_process"] = f"{claim_h} hours"

    pages = {1: [], 2: [], 3: [], 4: []}
    pages[1].append(f"SYNTHETIC HEALTH POLICY #{i:02d} (generated for testing, not a real product)")
    for f, (sent, pg) in S.items():
        pages[pg].append(sent)
    for pg in pages:
        pages[pg].extend(rng.sample(FILLER, 2))
        rng.shuffle(pages[pg])
    text = "\n\n".join(f"=== PAGE {pg} ===\n" + "\n".join(lines) for pg, lines in pages.items()) + "\n"
    fake = {}
    for f, (sent, pg) in S.items():
        fake[f] = {"value": E[f], "quote": sent, "page": pg}
    for f in E:
        fake.setdefault(f, {"value": None, "quote": None, "page": None})
    return text, E, fake


def main():
    n = 12
    for i in range(1, n + 1):
        text, expected, fake = build(i)
        name = f"syn_{i:02d}"
        (ROOT / "data/synthetic" / f"{name}.txt").write_text(text, encoding="utf-8")
        (ROOT / "tests/golden" / f"{name}.golden.json").write_text(json.dumps({"policy": f"data/synthetic/{name}.txt", "synthetic": True, "expected": expected}, indent=2), encoding="utf-8")
        (ROOT / "tests/golden" / f"{name}.fake.json").write_text(json.dumps(fake, indent=2), encoding="utf-8")
    print(f"wrote {n} synthetic policies")


if __name__ == "__main__":
    main()
