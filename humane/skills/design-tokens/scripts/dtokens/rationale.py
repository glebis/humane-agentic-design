"""Per-token rationale: why a value was chosen, where it may move, and when to
break it.

SKILL CONVENTION, on any token node:

    "$extensions": {
      "community.design-tokens.rationale": {
        "why": "32 not 24: the card grid needs one gutter that reads at 360px",
        "range": ["24px", "40px"],
        "except": ["dense data tables use space.sm"],
        "approved": {"by": "design lead", "date": "2026-12-03"}
      }
    }

A token file keeps the value and forgets the reason; without the reason nobody,
human or agent, can extend the set faithfully. Only `why` is required once the
block exists. Every check here is advisory — rationale is optional, so its
absence is never reported; a malformed or contradicted one is.
"""

import re

from . import model

RATIONALE_KEY = "community.design-tokens.rationale"

_QTY_RE = re.compile(r"^\s*(-?\d+(?:\.\d+)?)\s*([a-z%]*)\s*$", re.IGNORECASE)


def collect(tree):
    """Map dotted path -> rationale dict, for tokens that declare one."""
    out = {}
    for path, entry in model.index(tree).items():
        ext = entry["node"].get("$extensions")
        block = ext.get(RATIONALE_KEY) if isinstance(ext, dict) else None
        if block is not None:
            out[path] = block
    return out


def as_quantity(value):
    """Parse a measurable value into (number, unit), or None if unmeasurable.

    Accepts plain numbers (unit ""), DTCG {value, unit} objects, and strings
    like "16px" / "1.5rem" / "200ms". clamp(), calc(), var() and colors are
    unmeasurable — None, never a guess."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return (float(value), "")
    if isinstance(value, dict) and isinstance(value.get("value"), (int, float)):
        return (float(value["value"]), str(value.get("unit", "")))
    if isinstance(value, str):
        m = _QTY_RE.match(value)
        if m:
            return (float(m.group(1)), m.group(2).lower())
    return None


def range_verdict(value, lo, hi):
    """Decide whether `value` sits within the declared [lo, hi] range.

    Each argument is a (number, unit) tuple from `as_quantity`. Return one of:
      "inside"     — value is within the range
      "outside"    — value is measurably outside it (this becomes a warning)
      "unmeasured" — the comparison cannot be made honestly (reported as a
                     gap, never as a violation)

    The policy question is units. A range of ["24px", "40px"] on a token
    whose value is "2rem" is in the same physical neighbourhood but not the
    same unit; converting needs a root font size this file does not know.
    """
    # A unit mismatch is a verification gap, not a violation: converting rem
    # or em to px needs a root size this file does not declare, and a guessed
    # conversion would turn a gap into a false finding.
    (v, vu), (a, au), (b, bu) = value, lo, hi
    if not (vu == au == bu):
        return "unmeasured"
    low, high = min(a, b), max(a, b)
    return "inside" if low <= v <= high else "outside"


def warnings(tree, resolved=None):
    """Advisories for rationale blocks that are present but unusable or
    contradicted by the token's own value."""
    out = []
    resolved = resolved or {}
    for path, block in sorted(collect(tree).items()):
        if not isinstance(block, dict):
            out.append(f"{path}: rationale must be an object with at least 'why'")
            continue
        why = block.get("why")
        if not isinstance(why, str) or not why.strip():
            out.append(f"{path}: rationale has no 'why' — a range or exception "
                       "without its reason cannot be extended faithfully")
        rng = block.get("range")
        if rng is None:
            continue
        bounds = [as_quantity(b) for b in rng] if isinstance(rng, list) and len(rng) == 2 else None
        if not bounds or None in bounds:
            out.append(f"{path}: rationale 'range' must be [min, max] of measurable "
                       f"values, got {rng!r}")
            continue
        current = resolved.get(path, {}).get("value")
        qty = as_quantity(current)
        verdict = range_verdict(qty, *bounds) if qty else "unmeasured"
        if verdict == "outside":
            out.append(f"{path}: value {current!r} is outside its declared range "
                       f"{rng!r} — change the value or record the new reason")
        elif verdict == "unmeasured":
            out.append(f"{path}: range {rng!r} not checked — value {current!r} "
                       "cannot be compared to it (unmeasured, not a violation)")
    return out


def rows(resolved):
    """DESIGN.md rows: (token, value, why, range, exceptions, approved), from
    the rationale the resolver carries. Blocks without a `why` are skipped —
    `warnings` reports them; a table row with no reason would be noise."""
    out = []
    for path in sorted(resolved):
        block = resolved[path].get("rationale")
        if not isinstance(block, dict) or not block.get("why"):
            continue
        rng = block.get("range")
        appr = block.get("approved") or {}
        approved = " · ".join(str(appr[k]) for k in ("by", "date") if appr.get(k)) \
            if isinstance(appr, dict) else str(appr)
        value = resolved.get(path, {}).get("value", "")
        out.append((
            f"`{path}`",
            f"`{value}`" if value != "" else "",
            block["why"],
            f"{rng[0]} – {rng[1]}" if isinstance(rng, list) and len(rng) == 2 else "",
            "; ".join(str(e) for e in block.get("except") or []),
            approved,
        ))
    return out
