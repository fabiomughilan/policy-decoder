"""Field-by-field comparison of two decoded policies.
Numeric fields get a neutral 'which is lower/higher' note; everything else is shown side by side.
Only VERIFIED values take part in numeric comparison. This is information, not a recommendation."""
import re
from dataclasses import dataclass
from .extract import Finding

KIND = {"sum_insured": "amount", "premium": "amount", "waiting_initial": "days", "waiting_pre_existing": "days",
        "co_pay": "percent", "room_rent_limit": "percent", "free_look": "days"}


def parse_amount(s: str) -> float | None:
    m = re.search(r"\d[\d,]*(?:\.\d+)?", s or "")
    return float(m.group(0).replace(",", "")) if m else None


def parse_days(s: str) -> float | None:
    m = re.search(r"(\d+(?:\.\d+)?)\s*(day|month|year)", (s or "").lower())
    if not m:
        return None
    return float(m.group(1)) * {"day": 1, "month": 30, "year": 365}[m.group(2)]


def parse_percent(s: str) -> float | None:
    m = re.search(r"(\d+(?:\.\d+)?)\s*%", s or "")
    return float(m.group(1)) if m else None


PARSERS = {"amount": parse_amount, "days": parse_days, "percent": parse_percent}


@dataclass
class Row:
    field: str
    label: str
    a: Finding
    b: Finding
    status: str          # same | different | only_a | only_b | neither | unverified
    note: str = ""


def _usable(f: Finding) -> bool:
    return f.value is not None and f.verified


def compare(fa: list[Finding], fb: list[Finding], fields: list[dict]) -> list[Row]:
    meta = {f["id"]: f for f in fields}
    rows = []
    for a, b in zip(fa, fb):
        assert a.field == b.field
        if a.value is None and b.value is None:
            rows.append(Row(a.field, a.label, a, b, "neither")); continue
        if (a.value is not None and not a.verified) or (b.value is not None and not b.verified):
            rows.append(Row(a.field, a.label, a, b, "unverified", "A value could not be verified against its source; check manually.")); continue
        if a.value is None:
            rows.append(Row(a.field, a.label, a, b, "only_b", "Stated only in policy B; A does not state it.")); continue
        if b.value is None:
            rows.append(Row(a.field, a.label, a, b, "only_a", "Stated only in policy A; B does not state it.")); continue
        kind = KIND.get(a.field)
        pa = PARSERS[kind](a.value) if kind else None
        pb = PARSERS[kind](b.value) if kind else None
        if pa is not None and pb is not None:
            if pa == pb:
                rows.append(Row(a.field, a.label, a, b, "same")); continue
            lower = "A" if pa < pb else "B"
            bw = meta.get(a.field, {}).get("better_when")
            note = f"{lower} is lower."
            if bw == "lower":
                note += " (Lower is usually more favorable for the policyholder.)"
            elif bw == "higher":
                note = f"{'B' if lower == 'A' else 'A'} is higher. (Higher is usually more favorable.)"
            rows.append(Row(a.field, a.label, a, b, "different", note)); continue
        same = re.sub(r"\W+", "", a.value.lower()) == re.sub(r"\W+", "", b.value.lower())
        rows.append(Row(a.field, a.label, a, b, "same" if same else "different", "" if same else "Wording differs; read both quotes."))
    return rows


def render_comparison(rows: list[Row], name_a: str = "A", name_b: str = "B") -> str:
    out = [f"# Policy comparison: {name_a} vs {name_b}", "_Educational, not insurance advice. Differences are shown with source quotes._\n"]
    for r in rows:
        if r.status == "neither":
            out.append(f"## {r.label}\nNot stated in either document.\n"); continue
        cite = lambda f: (f"{f.value} _(p.{f.page}: \"{f.quote}\")_" if f.value and f.verified else (f"UNVERIFIED claim: {f.value}" if f.value else "not stated"))
        out.append(f"## {r.label}  [{r.status.replace('_', ' ')}]")
        out.append(f"- **{name_a}:** {cite(r.a)}")
        out.append(f"- **{name_b}:** {cite(r.b)}")
        if r.note:
            out.append(f"- {r.note}")
        out.append("")
    return "\n".join(out)
