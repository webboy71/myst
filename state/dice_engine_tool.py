"""
Myst Dice Roller — the authoritative RPG dice engine for the Myst game master.

This file is the Open WebUI "tool" content for `myst_dice_roller`. The GM MUST
use the `roll_dice` tool for every die roll instead of improvising outcomes.

You can also run this engine directly from the command line:
    python dice.py '1d20+5'
    python dice.py '2d20kh1+3'

Supported notation: 2d6, 1d20+5, 2d20kh1 (advantage), 2d20kl1 (disadvantage),
4d6kh3, 4d6dl1, 3d6! (exploding), 4d6r1 (reroll 1s), 5d10>=6 (success pool),
6d6<3, 4dF (Fudge dice), d% (percentile).
"""
import random
import re


class Tools:
    class Valves:
        pass

    def roll_dice(self, notation: str) -> str:
        """
        Roll dice using standard tabletop RPG notation and return the result.

        :param notation: Dice notation string. Examples: "1d20+5", "2d6",
            "2d20kh1" (advantage), "2d20kl1" (disadvantage), "4d6kh3",
            "4d6dl1", "3d6!" (exploding), "4d6r1" (reroll 1s), "5d10>=6"
            (success pool), "6d6<3", "4dF" (Fudge dice), "d%" (percentile).
        :return: A human-readable string describing the rolled dice and the
            result, e.g. "1d20+5 [17] = 22" or "5d10>=6 [7,2,3,9,4] successes 3/5".
        """
        try:
            return self._roll(notation.strip())
        except Exception as e:
            return f"Error rolling '{notation}': {e}"

    # ------------------------------------------------------------------ #

    def _roll(self, expr: str) -> str:
        # Split off a trailing success condition like ">=6", "<3", "=8"
        sm = re.search(r"([<>]=?|=)(\d+)\s*$", expr)
        condition = None
        if sm:
            condition = (sm.group(1), int(sm.group(2)))
            expr = expr[: sm.start()].strip()

        total = 0
        parts = []
        all_dice = []

        # Split into signed terms: "2d6+1d4-3" -> ['2d6','+','1d4','-','3']
        tokens = re.split(r"([+-])", expr)
        sign = 1
        for tok in tokens:
            if tok in ("+", "-"):
                sign = 1 if tok == "+" else -1
                continue
            if not tok.strip():
                continue
            desc, val, dice_used = self._parse_term(tok.strip())
            if sign < 0:
                total -= val
                parts.append("-" + desc)
            else:
                total += val
                parts.append(("+" if parts else "") + desc)
            all_dice.extend(dice_used)

        joined = " ".join(parts).strip()

        if condition:
            op, target = condition
            successes = sum(1 for v in all_dice if self._cmp(v, op, target))
            return f"{joined} [{', '.join(map(str, all_dice))}] successes {successes}/{len(all_dice)} vs {target}"

        return f"{joined} [{', '.join(map(str, all_dice))}] = {total}"

    def _parse_term(self, term: str):
        m = re.match(r"^(\d*)d(\d+|F|f|%)(.*)$", term, re.I)
        if not m:
            return term, int(term), []
        count = int(m.group(1)) if m.group(1) else 1
        sides = m.group(2)
        sides = 100 if sides in ("%", "100") else ("F" if sides.upper() == "F" else int(sides))
        mods = m.group(3) or ""

        rolls = [self._die(sides) for _ in range(count)]

        # Rerolls: rN (once) or rrN (repeatedly), optional < > prefix
        rr = re.search(r"r(r?)l?([<>]?\d+)", mods)
        if rr:
            repeated = rr.group(1) == "r"
            cond = rr.group(2)
            guard = 0
            for i in range(len(rolls)):
                while self._matches(rolls[i], cond):
                    rolls[i] = self._die(sides)
                    guard += 1
                    if guard > 500:
                        break
                    if not repeated:
                        break

        # Exploding: ! or !N / !>N / !<N
        ex = re.search(r"!([<>]?\d*)?", mods)
        if ex:
            cond = ex.group(1) or None
            extra = []
            for v in list(rolls):
                cur = v
                guard = 0
                while self._explodes(cur, sides, cond):
                    cur = self._die(sides)
                    extra.append(cur)
                    guard += 1
                    if guard > 500:
                        break
            rolls.extend(extra)

        kept = self._keepdrop(rolls, mods)

        label = f"{count}d{sides}"
        if len(kept) != len(rolls):
            m2 = re.search(r"(kh|kl|dh|dl)(\d+)", mods)
            kk = m2.group(1) if m2 else "kh"
            nn = m2.group(2) if m2 else str(len(kept))
            label += f"({kk}{nn})"
        return label, sum(kept), kept

    def _die(self, sides):
        if sides == "F":
            return random.randint(-1, 1)
        return random.randint(1, sides)

    def _matches(self, value, cond):
        cond = cond or ""
        if not cond:
            return False
        if cond.startswith(">"):
            return value > int(cond[1:])
        if cond.startswith("<"):
            return value < int(cond[1:])
        return value == int(cond.lstrip("="))

    def _explodes(self, value, sides, cond):
        if cond is None:
            return value == (1 if sides == "F" else int(sides))
        return self._matches(value, cond)

    def _keepdrop(self, rolls, mods):
        kept = list(rolls)
        m = re.search(r"kh(\d+)", mods)
        if m:
            kept = sorted(rolls, reverse=True)[: int(m.group(1))]
        m = re.search(r"kl(\d+)", mods)
        if m:
            kept = sorted(rolls)[: int(m.group(1))]
        m = re.search(r"dh(\d+)", mods)
        if m:
            drop = sorted(rolls, reverse=True)[: int(m.group(1))]
            kept = [x for x in rolls if x not in drop] or kept
        m = re.search(r"dl(\d+)", mods)
        if m:
            drop = sorted(rolls)[: int(m.group(1))]
            kept = [x for x in rolls if x not in drop] or kept
        return kept

    def _cmp(self, value, op, target):
        if op == ">":
            return value > target
        if op == ">=":
            return value >= target
        if op == "<":
            return value < target
        if op == "<=":
            return value <= target
        return value == target