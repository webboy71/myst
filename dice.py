#!/usr/bin/env python3
"""
Myst Dice Engine — parse and roll common tabletop-RPG dice notation.

Supports:
  - Standard dice:        2d6, 1d20, d8, 3d10
  - d100 / percentile:    d% , 1d100
  - Fudge / Fate dice:    4dF          (each die = -1, 0, +1)
  - Modifiers:            2d6+3, 1d20-2, 2d8+1d6+4
  - Advantage/Disadvantage: 2d20kh1 (keep highest), 2d20kl1 (keep lowest)
  - Keep/Drop:            4d6kh3, 4d6kl1, 4d6dh1, 4d6dl1
  - Exploding dice:       3d6! , 3d6!>5 , 3d6!<2 , d10!10
  - Rerolls:              4d6r1 , 4d6r<2 , 4d6r>5 (reroll once), rr = reroll repeatedly
  - Target/success pools: 5d10>=6 , 6d6<3 , 4d8=8   (count successes)

The engine is pure stdlib (random) — no dependencies.
"""

from __future__ import annotations

import random
import re
import sys

__all__ = ["roll", "roll_notation", "DiceResult", "main"]


# --------------------------------------------------------------------------- #
# Tokenising dice groups: count, sides, then a run of modifiers
# --------------------------------------------------------------------------- #

# A dice term like 2d6kh1!>5 — count optional, sides required.
_TERM_RE = re.compile(
    r"""
    (?P<count>\d*)          # number of dice (default 1)
    [dD]                    # 'd' delimiter
    (?P<sides>\d+|F|f|%|100)  # sides: number, Fudge, or percentile
    (?P<mods>.*)            # trailing modifiers (kh/kl/dh/dl/!/r/<>=)
    """,
    re.VERBOSE,
)


class DiceResult:
    """The outcome of rolling one notation expression."""

    def __init__(self, notation: str):
        self.notation = notation
        self.total = 0
        self.groups: list[dict] = []  # each group: {dice, sides, rolls, keep, drop, exploded, rerolls, sign}
        self.successes = None

    def __repr__(self) -> str:  # pragma: no cover
        return f"<DiceResult {self.notation} = {self.total}>"


def _roll_die(rng: random.Random, sides):
    """Roll one die. Returns an int, or for fudge dice returns -1/0/1."""
    if sides == "F":
        return rng.randint(-1, 1)
    return rng.randint(1, sides)


def _keep_drop(rolls, mods, rng):
    """Apply keep/drop modifiers (khN, klN, dhN, dlN). Returns kept list."""
    kept = list(rolls)
    m = re.search(r"kh(\d+)", mods)
    if m:
        n = int(m.group(1))
        kept = sorted(rolls, reverse=True)[:n]
    m = re.search(r"kl(\d+)", mods)
    if m:
        n = int(m.group(1))
        kept = sorted(rolls)[:n]
    m = re.search(r"dh(\d+)", mods)
    if m:
        n = int(m.group(1))
        drop = sorted(rolls, reverse=True)[:n]
        kept = [x for x in rolls if x not in drop] or kept
    m = re.search(r"dl(\d+)", mods)
    if m:
        n = int(m.group(1))
        drop = sorted(rolls)[:n]
        kept = [x for x in rolls if x not in drop] or kept
    return kept


def _roll_group(count, sides, mods, rng):
    """Roll a single dice group and return its dict of results."""
    # Determine keep/drop as soon as possible (affects how many raw dice to roll)
    keep_n = None
    m = re.search(r"kh(\d+)", mods)
    if m:
        keep_n = int(m.group(1))
    m = re.search(r"kl(\d+)", mods)
    if m:
        keep_n = int(m.group(1))

    reroll_patterns = []
    for pat in re.finditer(r"(r+)l?([<>]?\d+)", mods):
        once = pat.group(1) != "rr"
        cond = pat.group(2)
        reroll_patterns.append((once, cond))

    explode_patterns = []
    for pat in re.finditer(r"(!+)([<>]?\d*)?", mods):
        if pat.group(1):
            explode_patterns.append(pat.group(1))

    rolls = []
    exploded = 0
    rerolled = 0

    # Roll the (possibly more than keep_n) dice. If keeping, roll a few extra
    # so keep/drop always has something to choose from.
    roll_count = count
    if keep_n is not None:
        roll_count = max(count, keep_n)

    for _ in range(roll_count):
        value = _roll_die(rng, sides)

        # Reroll handling
        while reroll_patterns:
            reroll_this_die = False
            for once, cond in reroll_patterns:
                if _matches_condition(value, sides, cond):
                    reroll_this_die = True
                    break
            if not reroll_this_die:
                break
            value = _roll_die(rng, sides)
            rerolled += 1
            if any(once for once, _ in reroll_patterns):
                # a single-shot (r) pattern only rerolls once; drop it for this die
                reroll_patterns = [(False, c) if o else (o, c) for o, c in reroll_patterns]
                # but keep rolling others; simplest: break to avoid infinite
                if not any(not o for o, _ in reroll_patterns):
                    break
            if rerolled > 1000:  # safety valve
                break

        rolls.append(value)

    # Exploding dice: reroll dice that hit the explode trigger and add them
    if explode_patterns:
        more = []
        for v in list(rolls):
            while _should_explode(v, sides, explode_patterns[0]):
                new = _roll_die(rng, sides)
                more.append(new)
                exploded += 1
                if exploded > 1000:
                    break
                v = new
        rolls.extend(more)

    kept = _keep_drop(rolls, mods, rng)
    group_total = sum(kept)
    return {
        "dice": count,
        "sides": sides,
        "rolls": rolls,
        "kept": kept,
        "total": group_total,
        "exploded": exploded,
        "rerolled": rerolled,
    }


def _matches_condition(value, sides, cond):
    """Return True if `value` should be rerolled/exploded per condition."""
    cond = cond or ""
    if not cond:
        return False
    if cond.startswith(">"):
        return value > int(cond[1:])
    if cond.startswith("<"):
        return value < int(cond[1:])
    # plain number or '='
    target = int(cond.lstrip("="))
    return value == target


def _should_explode(value, sides, mod):
    """For explode modifier like '!', '!>5', '!<2' — decide whether to roll again."""
    if mod in ("!", "!!"):
        max_val = 1 if sides == "F" else int(sides)
        return value == max_val
    cond = mod.replace("!", "").replace("!", "")
    if not cond:
        max_val = 1 if sides == "F" else int(sides)
        return value == max_val
    return _matches_condition(value, sides, cond)


def _parse_term(term: str, rng: random.Random) -> dict:
    """Parse one dice term (or a bare number) and roll it."""
    term = term.strip()
    if not term:
        return {"kind": "number", "value": 0, "total": 0}

    m = _TERM_RE.match(term)
    if not m:
        # not dice — treat as a plain integer constant
        return {"kind": "number", "value": int(term), "total": int(term)}

    count = int(m.group("count")) if m.group("count") else 1
    sides = m.group("sides")
    if sides in ("%", "100"):
        sides = 100
    elif sides == "F":
        sides = "F"
    else:
        sides = int(sides)

    mods = m.group("mods") or ""
    group = _roll_group(count, sides, mods, rng)
    return {"kind": "dice", **group}


def roll_notation(notation: str, rng: random.Random | None = None) -> DiceResult:
    """Roll a full notation string like '2d20kh1+1d6+3' and return a DiceResult."""
    if rng is None:
        rng = random.Random()

    result = DiceResult(notation.strip())
    total = 0
    sign = 1
    expr = notation.strip()

    # Split into terms on +/-, keeping track of signs
    parts = re.split(r"([+-])", expr)
    # parts like ['2d6', '+', '3', '-', '1d4']
    terms = []
    i = 0
    current_sign = 1
    for part in parts:
        if part in ("+", "-"):
            current_sign = 1 if part == "+" else -1
        else:
            if part.strip() == "":
                continue
            parsed = _parse_term(part, rng)
            parsed["sign"] = current_sign
            terms.append(parsed)
            total += current_sign * parsed["total"]

    result.groups = terms
    result.total = total

    # Success counting: e.g. 5d10>=6
    sm = re.search(r"([<>]=?|=)(\d+)\s*$", expr)
    if sm:
        op = sm.group(1)
        target = int(sm.group(2))
        dice_rolls = []
        for t in terms:
            if t.get("kind") == "dice":
                dice_rolls.extend(t.get("kept", t.get("rolls", [])))
        count = 0
        for v in dice_rolls:
            if _compare(v, op, target):
                count += 1
        result.successes = count
        result.total = count

    return result


def _compare(value, op, target):
    if op == ">":
        return value > target
    if op == ">=":
        return value >= target
    if op == "<":
        return value < target
    if op == "<=":
        return value <= target
    if op == "=":
        return value == target
    return False


def roll(notation: str) -> DiceResult:
    """Public one-shot: roll a notation string using a fresh PRNG."""
    return roll_notation(notation)


def _format_result(result: DiceResult, verbosity: int = 1) -> str:
    """Pretty-print a DiceResult."""
    lines = []
    if result.groups:
        parts_desc = []
        for g in result.groups:
            if g["kind"] == "number":
                sign = "+" if g["sign"] >= 0 else "-"
                parts_desc.append(f"{sign}{abs(g['value'])}")
            else:
                sign = "" if g["sign"] >= 0 else "-"
                d = g["dice"]
                s = g["sides"]
                rolls = g.get("rolls", [])
                kept = g.get("kept", rolls)
                sdesc = f"{sign}{d}d{s}"
                if verbosity >= 1:
                    sdesc += f" [{', '.join(str(x) for x in rolls)}]"
                    if len(kept) != len(rolls):
                        sdesc += f" keep->[{', '.join(str(x) for x in kept)}]"
                parts_desc.append(sdesc)
        lines.append("  ".join(parts_desc))

    if result.successes is not None:
        lines.append(f"Successes: {result.successes}")
    else:
        lines.append(f"Total: {result.total}")
    return "\n".join(lines)


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    if not argv:
        print("Myst Dice Engine")
        print("Usage: python dice.py '<notation>' [--verbose]\n")
        print("Examples:")
        print("  python dice.py '1d20+5'")
        print("  python dice.py '2d20kh1+3'    (advantage)")
        print("  python dice.py '3d6!'         (exploding)")
        print("  python dice.py '4d6kh3'       (best 3 of 4)")
        print("  python dice.py '5d10>=6'      (success pool)")
        print("  python dice.py '4dF'          (Fudge dice)")
        return 0

    verbose = "--verbose" in argv
    notations = [a for a in argv if not a.startswith("--")]
    for n in notations:
        try:
            r = roll(n)
            print(f"{n} => {_format_result(r, 2 if verbose else 1)}")
        except (ValueError, re.error) as e:
            print(f"'{n}' -> error: {e}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())