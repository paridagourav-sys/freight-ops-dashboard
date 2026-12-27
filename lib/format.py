from __future__ import annotations


def inr_group(n: float) -> str:
    n = int(round(n))
    sign = "-" if n < 0 else ""
    s = str(abs(n))
    if len(s) <= 3:
        return sign + s
    head, tail = s[:-3], s[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    parts.insert(0, head)
    return sign + ",".join(parts) + "," + tail


def rupees(x: float, *, compact: bool = True) -> str:
    if x is None:
        return "—"
    a = abs(x)
    sign = "-" if x < 0 else ""
    if compact:
        if a >= 1e7:
            return f"{sign}₹{a / 1e7:,.2f} Cr"
        if a >= 1e5:
            return f"{sign}₹{a / 1e5:,.2f} L"
        return f"{sign}₹{inr_group(a)}"
    return f"{sign}₹{inr_group(a)}"


def crore(x: float, *, digits: int = 2) -> str:
    if x is None:
        return "—"
    sign = "-" if x < 0 else ""
    return f"{sign}₹{abs(x) / 1e7:,.{digits}f} Cr"


def lakh(x: float, *, digits: int = 2) -> str:
    if x is None:
        return "—"
    sign = "-" if x < 0 else ""
    return f"{sign}₹{abs(x) / 1e5:,.{digits}f} L"


def per_litre(x: float, *, digits: int = 2) -> str:
    if x is None:
        return "—"
    return f"₹{x:,.{digits}f}/L"


def pct(x: float, digits: int = 1) -> str:
    if x is None:
        return "—"
    return f"{x:.{digits}f}%"


def hours(x: float) -> str:
    if x is None:
        return "—"
    return f"{x:.1f} h"


def bps(x: float) -> str:
    return f"{x:,.0f} bps"
