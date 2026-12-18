#!/usr/bin/env python3
"""Record and analyse key events from the board.

Turn logging on with SETTINGS + KEYLOG (hold Space + Backspace, tap the key
under the left index finger), then:

    python3 scripts/keylog.py record
    python3 scripts/keylog.py report
    python3 scripts/keylog.py report --examples

record saves events from `qmk console` until Ctrl-C. report prints counts
and timings; --examples adds the key sequences around suspect events.

The log holds everything typed while logging is on, passwords included.
Turn it off before typing anything secret.
"""
import argparse
import os
import re
import subprocess
import sys
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from draw_layers import COMBOS, LAYERS, SRC, find_key, label  # noqa: E402

DEFAULT_LOG = Path.home() / ".local/state/crab_boom/keylog.txt"
LINE = re.compile(r"\bKL (r|p|c|on|off)\b([\d A-Fa-f]*)")
CONFIG = (Path(__file__).resolve().parent.parent / "config.h").read_text()


def define(name, default):
    for text in (SRC, CONFIG):
        m = re.search(rf"#define {name}\s+(\d+)", text)
        if m:
            return int(m.group(1))
    return default


TAPPING_TERM = define("TAPPING_TERM", 200)
FLOW_TAP_TERM = define("FLOW_TAP_TERM", 150)
COMBO_TERM = define("COMBO_TERM", 50)
CORRECTION_WINDOW = 1000

BASE = LAYERS["BASE"]
HOLD_TAP = {i for i, kc in enumerate(BASE) if re.match(r"(LT|\w+_T|OSM)\(", kc)}
BSPC = BASE.index("LT(EXT,KC_BSPC)")
SPACE = BASE.index("LT(SYM,KC_SPC)")
COMMAND_KEYS = {i for i in HOLD_TAP if i < 30} | {BASE.index("LGUI_T(KC_ENT)")}
UNRESOLVED = None
HELD = 0


def name(i):
    main, hold = label(BASE[i])
    return f"{main}/{hold}" if hold else main


def unwrap(t32, t16):
    return t32 - ((t32 - t16) & 0xFFFF)


@dataclass
class Press:
    key: int
    down: int
    up: int | None = None
    tap: int | None = UNRESOLVED


@dataclass
class Session:
    presses: list = field(default_factory=list)
    combos: list = field(default_factory=list)


def parse(path):
    sessions, cur = [], None
    open_press, resolution = {}, {}
    for raw in path.read_text(errors="replace").splitlines():
        m = LINE.search(raw)
        if not m:
            continue
        kind, rest = m.group(1), m.group(2).split()
        if kind in ("on", "off"):
            cur = Session() if kind == "on" else None
            if cur:
                sessions.append(cur)
            open_press.clear()
            continue
        if cur is None:
            cur = Session()
            sessions.append(cur)
        try:
            t = unwrap(int(rest[0]), int(rest[1]))
            key, pressed = int(rest[2]), rest[3] == "1"
        except (IndexError, ValueError):
            continue
        if kind == "r":
            if pressed:
                open_press[key] = Press(key, t)
                cur.presses.append(open_press[key])
            elif key in open_press:
                open_press.pop(key).up = t
        elif kind == "p" and pressed and len(rest) > 4:
            resolution[(key, t)] = int(rest[4])
        elif kind == "c" and pressed:
            cur.combos.append((t, key))
    for s in sessions:
        for p in s.presses:
            if p.key in HOLD_TAP:
                p.tap = resolution.get((p.key, p.down), UNRESOLVED)
    return [s for s in sessions if s.presses]


def pct(values, q):
    if not values:
        return None
    v = sorted(values)
    return v[min(len(v) - 1, int(q / 100 * len(v)))]


def fmt(v):
    return "-" if v is None else f"{v:.0f}"


def spread(values, *qs):
    return "/".join(fmt(pct(values, q)) for q in qs)


def table(headers, rows):
    rows = [[str(c) for c in r] for r in rows]
    widths = [max([len(h)] + [len(r[i]) for r in rows]) for i, h in enumerate(headers)]
    out = ["  " + "  ".join(h.ljust(w) for h, w in zip(headers, widths)),
           "  " + "  ".join("-" * w for w in widths)]
    out += ["  " + "  ".join(c.ljust(w) for c, w in zip(r, widths)) for r in rows]
    print("\n".join(out))


def heading(text):
    print(text)
    print("=" * len(text))


def is_bspc_tap(p):
    return p.key == BSPC and p.tap != HELD


def followed_by_bspc(presses, i):
    if i + 1 >= len(presses):
        return False
    nxt = presses[i + 1]
    return is_bspc_tap(nxt) and nxt.down - presses[i].down <= CORRECTION_WINDOW


def context(presses, i, before=6, after=4):
    parts = []
    for j in range(max(0, i - before), min(len(presses), i + after + 1)):
        p = presses[j]
        main, hold = label(BASE[p.key])
        text = f"[{hold}]" if p.tap == HELD else main
        parts.append(f">{text}<" if j == i else text)
    return " ".join(parts)


class Examples:
    def __init__(self, enabled):
        self.enabled = enabled
        self.items = defaultdict(list)

    def add(self, topic, presses, i):
        if self.enabled and len(self.items[topic]) < 8:
            self.items[topic].append(context(presses, i))

    def show(self, topic, title=""):
        if self.enabled and self.items[topic]:
            print(f"  {title} examples:")
            for e in self.items[topic]:
                print("    " + e)


def overview(sessions):
    presses = [p for s in sessions for p in s.presses]
    pairs = [(a, b) for s in sessions for a, b in zip(s.presses, s.presses[1:])]
    active = sum(min(b.down - a.down, 5000) for a, b in pairs)
    typed = sum(1 for p in presses if p.tap != HELD and (p.key < 30 or p.key == SPACE))
    bspc = sum(1 for p in presses if is_bspc_tap(p))
    rolled = sum(1 for a, b in pairs if a.up is not None and a.up > b.down)
    plain = [p.up - p.down for p in presses if p.up and p.key not in HOLD_TAP]
    heading("Overview")
    print(f"  sessions {len(sessions)}, presses {len(presses)}, active time {active / 60000:.1f} min")
    if active:
        print(f"  speed ~{typed / 5 / (active / 60000):.0f} wpm while active")
    print(f"  Backspace taps {bspc} ({100 * bspc / len(presses):.1f}% of presses)")
    print(f"  rolled presses (previous key still down) {100 * rolled / max(1, len(pairs)):.0f}%")
    print(f"  plain key press length p50/p95/p99: {spread(plain, 50, 95, 99)} ms")
    print()


def hold_taps(sessions, ex):
    heading("Hold-tap keys")
    print(f"  slow tap: a tap held over {TAPPING_TERM - 50} ms. fast hold: a hold released before {TAPPING_TERM} ms.")
    print("  tap→Bksp: a tap followed by Backspace within 1 s, so a missed hold or a plain typo.")
    print("  quick hold: a fast hold started within 250 ms of the previous key, so maybe accidental.")
    rows = []
    for k in sorted(HOLD_TAP):
        c, tap_len = Counter(), []
        for s in sessions:
            ps = s.presses
            for i, p in enumerate(ps):
                if p.key != k or p.tap is UNRESOLVED:
                    continue
                length = p.up - p.down if p.up else None
                if p.tap != HELD:
                    c["taps"] += 1
                    if length is not None:
                        tap_len.append(length)
                        c["slow"] += length > TAPPING_TERM - 50
                    if k != BSPC and followed_by_bspc(ps, i):
                        c["fixed"] += 1
                        ex.add(f"fix{k}", ps, i)
                else:
                    c["holds"] += 1
                    if length is not None and length < TAPPING_TERM:
                        c["fast"] += 1
                        if i and p.down - ps[i - 1].down < 250:
                            c["quick"] += 1
                            ex.add(f"quick{k}", ps, i)
        if c["taps"] or c["holds"]:
            rows.append([name(k), c["taps"], c["holds"], spread(tap_len, 50, 95, 99),
                         c["slow"], c["fast"], c["fixed"], c["quick"]])
    table(["key", "taps", "holds", "tap ms p50/95/99", "slow tap", "fast hold", "tap→Bksp", "quick hold"], rows)
    for k in sorted(HOLD_TAP):
        ex.show(f"fix{k}", f"{name(k)} tap→Bksp")
        ex.show(f"quick{k}", f"{name(k)} quick hold")
    print()


def flow_tap(sessions):
    heading("Flow Tap")
    print(f"  Gap from the last key press or release to a hold-tap press. FLOW_TAP_TERM is {FLOW_TAP_TERM} ms.")
    print("  Many holds just over the term, or corrected taps under it, mean the term is too long.")
    rows = []
    for k in sorted(k for k in HOLD_TAP if k < 30):
        hold_gaps, tap_gaps, fixed = [], [], 0
        for s in sessions:
            ps = s.presses
            for i in range(1, len(ps)):
                p = ps[i]
                if p.key != k or p.tap is UNRESOLVED:
                    continue
                prev = ps[i - 1]
                gap = p.down - (prev.up if prev.up and prev.up < p.down else prev.down)
                (hold_gaps if p.tap == HELD else tap_gaps).append(gap)
                fixed += p.tap != HELD and gap < FLOW_TAP_TERM and followed_by_bspc(ps, i)
        if hold_gaps or tap_gaps:
            rows.append([name(k), len(hold_gaps), spread(hold_gaps, 5, 10, 25), fmt(pct(tap_gaps, 50)),
                         sum(FLOW_TAP_TERM <= g < FLOW_TAP_TERM + 75 for g in hold_gaps), fixed])
    table(["key", "holds", "hold gap p5/10/25", "tap gap p50", "holds ≤75 ms over", "corrected taps under"], rows)
    print()


def command_streak(sessions, ex):
    heading("Home-row keys and Enter pressed soon after a shortcut")
    print("  Time from releasing a held FNC, Ctrl, Alt or GUI key to the next press of one of them.")
    buckets = [(0, 200), (200, 400), (400, 600), (600, 800), (800, 1200), (1200, 3000)]
    stats = {b: Counter() for b in buckets}
    for s in sessions:
        ps = s.presses
        last_end = None
        for i, p in enumerate(ps):
            if p.key in COMMAND_KEYS and p.tap is not UNRESOLVED and last_end is not None:
                for b in buckets:
                    if b[0] <= p.down - last_end < b[1]:
                        stats[b]["held" if p.tap == HELD else "tapped"] += 1
                        if p.tap != HELD and followed_by_bspc(ps, i):
                            stats[b]["fixed"] += 1
                            ex.add("streak", ps, i)
            if p.key in COMMAND_KEYS and p.tap == HELD:
                last_end = p.up
            elif last_end is not None and p.down > last_end:
                last_end = None
    table(["gap", "held", "tapped", "tapped then Bksp"],
          [[f"{a}-{b} ms", c["held"], c["tapped"], c["fixed"]] for (a, b), c in stats.items()])
    ex.show("streak", "tapped then Bksp")
    print()


def combos(sessions, ex):
    heading("Combos")
    print("  accidental: fired, then Backspace within 1 s.")
    print(f"  missed: both keys typed as letters within {2 * COMBO_TERM} ms, then Backspace. COMBO_TERM is {COMBO_TERM} ms.")
    keys = []
    for ks, _ in COMBOS:
        try:
            keys.append({find_key(k)[0] for k in ks})
        except KeyError:
            keys.append(set())
    fired, accidental, missed, gaps = Counter(), Counter(), Counter(), defaultdict(list)
    for s in sessions:
        ps = s.presses
        downs = [p.down for p in ps]
        for t, ci in s.combos:
            if ci >= len(COMBOS):
                continue
            fired[ci] += 1
            j = bisect_right(downs, t)
            if j < len(ps) and is_bspc_tap(ps[j]) and ps[j].down - t <= CORRECTION_WINDOW:
                accidental[ci] += 1
                ex.add(f"combo{ci}", ps, max(0, j - 1))
            hits = [p.down for p in ps[bisect_left(downs, t - 3 * COMBO_TERM):j] if p.key in keys[ci]]
            if len(hits) >= 2:
                gaps[ci].append(max(hits) - min(hits))
        for i in range(1, len(ps)):
            a, b = ps[i - 1], ps[i]
            if b.down - a.down >= 2 * COMBO_TERM or HELD in (a.tap, b.tap):
                continue
            for ci, ks in enumerate(keys):
                if len(ks) == 2 and {a.key, b.key} == ks and followed_by_bspc(ps, i):
                    missed[ci] += 1
                    ex.add(f"combo{ci}", ps, i)
    rows = [[" + ".join(label(k)[0] for k in ks), label(action)[0], fired[ci], accidental[ci], missed[ci],
             spread(gaps[ci], 50, 95)] for ci, (ks, action) in enumerate(COMBOS)]
    table(["keys", "sends", "fired", "accidental", "missed", "key gap p50/95"], rows)
    for ci, (_, action) in enumerate(COMBOS):
        ex.show(f"combo{ci}", label(action)[0])
    print()


def corrections(sessions):
    heading("Keys most often followed by Backspace")
    total, fixed = Counter(), Counter()
    for s in sessions:
        for i, p in enumerate(s.presses):
            if p.key == BSPC:
                continue
            k = (p.key, p.tap == HELD)
            total[k] += 1
            fixed[k] += followed_by_bspc(s.presses, i)
    rows = sorted(((fixed[k] / n, k, n) for k, n in total.items() if n >= 20 and fixed[k]), reverse=True)
    table(["key", "presses", "then Bksp", "rate"],
          [[name(key) + (" (held)" if held else ""), n, fixed[(key, held)], f"{100 * rate:.1f}%"]
           for rate, (key, held), n in rows[:12]])
    print()


def record(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    print(f"Appending to {path}. Turn logging on with SETTINGS + KEYLOG. Ctrl-C to stop.", file=sys.stderr)
    proc = subprocess.Popen(["qmk", "console"], stdout=subprocess.PIPE, text=True, bufsize=1)
    count = 0
    try:
        with os.fdopen(fd, "a") as out:
            for line in proc.stdout:
                if LINE.search(line):
                    out.write(line.rstrip("\n") + "\n")
                    out.flush()
                    count += 1
                    if count % 1000 == 0:
                        print(f"  {count} events", file=sys.stderr)
                else:
                    print(line.rstrip(), file=sys.stderr)
    except KeyboardInterrupt:
        pass
    finally:
        proc.terminate()
    print(f"Saved {count} events.", file=sys.stderr)


def report(path, examples):
    sessions = parse(path)
    if not sessions:
        sys.exit(f"No key events in {path}")
    ex = Examples(examples)
    overview(sessions)
    hold_taps(sessions, ex)
    flow_tap(sessions)
    command_streak(sessions, ex)
    combos(sessions, ex)
    corrections(sessions)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("record", help="save key events from `qmk console`")
    r.add_argument("log", nargs="?", type=Path, default=DEFAULT_LOG)
    a = sub.add_parser("report", help="summarise a log")
    a.add_argument("log", nargs="?", type=Path, default=DEFAULT_LOG)
    a.add_argument("--examples", action="store_true", help="show key sequences around suspect events")
    args = ap.parse_args()
    if args.cmd == "record":
        record(args.log)
    else:
        report(args.log, args.examples)


if __name__ == "__main__":
    main()
