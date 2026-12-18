"""The harsh half of the feel test: python3 scripts/feel.py --hell"""
import random
import sys
from argparse import Namespace
from collections import Counter

import feel
from feel import ALT, CTRL, FINGER, GUI, KEY, KEY_NAMES, LAYER_NAMES, SHIFT, Style, code_token, pretty, token

TYPISTS = {
    "average": Style(),
    "light and quick": Style(dwell=75, dwell_sd=12, lead=45, lead_sd=15, tail=15, tail_sd=15),
    "heavy fingers": Style(dwell=130, dwell_sd=22, lead=90, lead_sd=25, tail=30, tail_sd=30),
    "uneven": Style(dwell=105, dwell_sd=38, lead=75, lead_sd=45, tail=20, tail_sd=45, combo_gap_sd=15),
    "rushes shortcuts": Style(lead=32, lead_sd=8, tail=12, tail_sd=12),
}
HOLDS = {"o": (CTRL, "L", 150), "n": (CTRL, "R", 150), "e": (ALT, "L", 150), "t": (ALT, "R", 150),
         "a": ("FNC", "*", 150), "Enter": (GUI, "*", 200), "Space": ("SYM", "*", 200), "Bksp": ("EXT", "*", 200)}
COMBO_LETTERS = set("jkcrlmw',.")
HOME_ROW = set("aoetn")
SENTENCE = "the quick brown fox"


def events_of(presses):
    return sorted([e for key, down, up in presses for e in ((down, key, True), (up, key, False))], key=lambda e: e[0])


def show(events):
    return "  ".join(f"{at}{'↓' if down else '↑'}{KEY_NAMES[key]}" for at, key, down in events)


def verdict(name, tried, bad, examples):
    print(f"  {'FAIL' if bad else 'ok  '}  {name}: {bad:,} of {tried:,} wrong" if bad else
          f"  ok    {name}: {tried:,} tried")
    for line in examples[:3]:
        print(f"          {line}")
    return bad


def base(key):
    return token(KEY_NAMES[key])


def held_output(engine, hold, key):
    what = HOLDS[hold][0]
    if isinstance(what, int):
        return [(what, base(key)[1])]
    if what == "FNC":
        move = next((m for m, i in feel.Typist.FNC_KEYS.items() if i == key), None)
        if move:
            return feel.Typist.nav_output(Namespace(fnc=engine.layers[LAYER_NAMES.index("FNC")],
                                                    FNC_KEYS=feel.Typist.FNC_KEYS), move)
    code = engine.layers[LAYER_NAMES.index(what)][key]
    if code == 1:
        return [base(key)]
    tok = code_token(code)
    return [tok] if tok and tok[1] < 0xA0 else None


def hold_wins(hold, key, lead, hold_for, key_for):
    """The agreed rule: nested or held past the term is a hold, anything else is typing."""
    _, side, term = HOLDS[hold]
    other = "L" if key % 10 < 5 else "R"
    key_up = lead + key_for
    if lead >= term:
        return True
    if side == other and KEY_NAMES[key] != "a":
        if KEY_NAMES[key] not in HOME_ROW:
            return None if KEY_NAMES[key] in COMBO_LETTERS and lead + 37 >= term else False
        return key_up > term and hold_for > term
    return hold_for > key_up or hold_for >= term


def every_hold(engine):
    tries = []
    for hold in HOLDS:
        for key in range(30):
            if KEY_NAMES[key] == hold:
                continue
            want = held_output(engine, hold, key)
            if want is None:
                continue
            for lead in (2, 12, 33, 71, 117, 147, 163, 213, 301):
                for hold_for in (25, 64, 98, 133, 148, 153, 197, 204, 260, 420):
                    for key_for in (11, 42, 87, 139):
                        if lead < hold_for and abs(hold_for - lead - key_for) > 1:
                            is_hold = hold_wins(hold, key, lead, hold_for, key_for)
                            if is_hold is not None:
                                tries.append((hold, key, lead, hold_for, key_for,
                                              want if is_hold else [token(hold), base(key)]))
    runs = [events_of([(KEY[h], 0, hf), (k, lead, lead + kf)]) for h, k, lead, hf, kf, _ in tries]
    bad, groups = 0, {}
    for (hold, key, *_, want), events, (got, stuck) in zip(tries, runs, engine.play(runs)):
        out = [g for _, g in got]
        if out != want or stuck:
            bad += 1
            groups.setdefault((hold, " ".join(map(pretty, want)), " ".join(map(pretty, out))), events)
    return verdict("every hold with every key, against the lift-order rule", len(tries), bad,
                   [f"wanted {w}, got {g or 'nothing'}: {show(e)}" for (_, w, g), e in groups.items()])


def staccato(engine, rng):
    """No two keys overlap, so nothing but the typed letters may ever come out."""
    letters, runs, wants = list(range(30)) + [KEY["Space"]] * 6 + [KEY["Enter"]], [], []
    for n in range(3000):
        at, presses, want = 0, [], []
        pace = (1, 4, 12, 30, 60, 200)[n % 6]
        for _ in range(40):
            key, dwell = rng.choice(letters), rng.randint(8, 138)
            presses.append((key, at, at + dwell))
            want.append(base(key))
            at += dwell + rng.randint(1, pace)
        runs.append(events_of(presses))
        wants.append(want)
    bad, examples = 0, []
    for events, want, (got, stuck) in zip(runs, wants, engine.play(runs)):
        if [g for _, g in got] != want or stuck:
            bad += 1
            small = shrink(engine, events, lambda ev, res: [g for _, g in res[0]] != [base(k) for _, k, d in ev if d]) \
                if len(examples) < 3 else events
            examples.append(show(small))
    return verdict("40-key bursts with no overlap, gaps down to 1 ms", len(runs), bad, examples)


def shrink(engine, events, still_bad):
    """Drop whole key presses for as long as the failure survives."""
    while True:
        pairs = []
        for i, (_, key, down) in enumerate(events):
            if down:
                j = next(j for j in range(i + 1, len(events)) if events[j][1] == key)
                pairs.append((i, j))
        smaller = [[e for n, e in enumerate(events) if n not in pair] for pair in pairs if len(pairs) > 1]
        if not smaller:
            return events
        hit = next((ev for ev, res in zip(smaller, engine.play(smaller)) if still_bad(ev, res)), None)
        if hit is None:
            return events
        events = hit


def mash(rng, keys, presses, spread, longest):
    """A key needs 35 ms to come up and go down again, so presses never repeat faster."""
    free, out, at = {}, [], 0
    for _ in range(presses):
        at += rng.randint(0, spread)
        key = rng.choice(keys)
        down = max(at, free.get(key, -35) + 35)
        up = down + rng.randint(5, longest)
        free[key] = up
        out.append((key, down, up))
    return events_of(out)


def mashing(engine, rng, hours_scale):
    """Random mashing has no right answer, but the board must always come back."""
    tail = [(KEY["Space" if c == " " else c], i * 170, i * 170 + 70) for i, c in enumerate(SENTENCE)]
    want = [base(k) for k, _, _ in tail]
    no_v = [k for k in range(34) if KEY_NAMES[k] != "v"]
    kinds = {"fists (34 keys, up to 2 s)": (no_v, 60, 25, 2000), "fast hands": (no_v, 80, 60, 180),
             "hold keys only": ([KEY[k] for k in (*HOLDS, "Shift")], 50, 45, 400),
             "combo keys only": ([KEY[k] for k in "jkcrlmw',."] + [KEY["a"], KEY["Bksp"], KEY["Enter"]], 60, 18, 120)}
    failures = 0
    for name, (keys, presses, spread, longest) in kinds.items():
        runs = []
        for _ in range(int(1500 * hours_scale)):
            events = mash(rng, keys, presses, spread, longest)
            rest = events[-1][0] + 5500
            runs.append((events, events + [(at + rest, k, d) for at, k, d in events_of(tail)]))
        results = engine.play([full for _, full in runs])
        stuck, wrong, examples = 0, 0, []

        def unrecovered(res, size=len(want)):
            return [(m & ~SHIFT, c) for _, (m, c) in res[0]][-size:] != want

        for (events, _), res in zip(runs, results):
            if not (res[1] or unrecovered(res)):
                continue
            stuck += res[1]
            wrong += not res[1]
            if len(examples) < 2:
                def with_tail(ev):
                    return ev + [(at + ev[-1][0] + 5500, k, d) for at, k, d in events_of(tail)]

                def play_small(small):
                    return engine.play([with_tail(small)])[0]
                proxy = Namespace(play=lambda many: [play_small(m) for m in many])
                small = shrink(proxy, events, lambda ev, r: r[1] or unrecovered(r))
                got = play_small(small)
                examples.append(f"{'key stuck' if got[1] else 'typed ' + repr(' '.join(pretty(g) for _, g in got[0][-8:]))}: "
                                f"{show(small)}")
        failures += verdict(f"mashing, {name}", len(runs), stuck + wrong, examples)
    return failures


def split_delay(events, rng, worst):
    """The far half reports late by a varying amount, as over a slow link."""
    out, last = [], {}
    for at, key, down in events:
        late = rng.randint(0, worst) if FINGER[key] >= 5 else 0
        at = max(at + late, last.get(key, -1) + 1)
        last[key] = at
        out.append((at, key, down))
    return sorted(out, key=lambda e: e[0])


def slow_scans(events, every):
    out, last = [], {}
    for at, key, down in events:
        at = max(-(-at // every) * every, last.get(key, -every) + every)
        last[key] = at
        out.append((at, key, down))
    return sorted(out, key=lambda e: e[0])


def workflow_rate(engine, style, wpm, loose, seed, hours, warp=None):
    rng, batch, used = random.Random(seed), [], 0.0
    names = list(feel.WORKFLOWS)
    while used < hours * 3600_000 or len(batch) % len(names):
        t = feel.Typist(engine, random.Random(rng.random()), style, wpm, loose)
        name = names[len(batch) % len(names)]
        feel.WORKFLOWS[name](t)
        batch.append((name, t.intents))
        used += t.now
    runs = [feel.to_events(i) for _, i in batch]
    if warp:
        runs = [warp(r) for r in runs]
    keys, bad, stuck, jobs = 0, 0, 0, []
    for (name, intents), (got, is_stuck) in zip(batch, engine.play(runs)):
        problems = feel.compare(intents, got)[0]
        keys += sum(len(n.presses()) for n in intents)
        bad += len(problems)
        stuck += is_stuck
        jobs += [(name, intents, p) for p in problems]
    return 1000 * bad / keys, stuck, jobs


def worst_habit(engine, jobs, seed):
    if not jobs:
        return "nothing"
    sample = jobs if len(jobs) <= 60 else random.Random(seed).sample(jobs, 60)
    failures, _ = feel.diagnose(engine, sample)
    if not failures:
        return "needs a longer lead-up"
    (kind, fix), n = Counter((f.kind, f.fix) for f in failures).most_common(1)[0]
    return f"{kind}: {fix} ({100 * n // len(failures)}%)"


def typists(engine, args, log_style):
    feel.heading("Different hands, different speeds")
    print("  Mistakes per 1,000 key presses: lifting in the right order / in any order.")
    speeds, rows, stuck = (80, 100, 125, 150), [], 0
    for name, style in TYPISTS.items():
        row, jobs = [name], []
        for wpm in speeds:
            cells = []
            for loose in (False, True):
                rate, n, found = workflow_rate(engine, style, wpm, loose, args.seed, args.hell_hours)
                cells.append(f"{rate:.1f}")
                stuck += n
                if not loose:
                    jobs += found
            row.append(" / ".join(cells))
        rows.append(row + [worst_habit(engine, jobs, args.seed)])
    feel.table(["typist", *(f"{w} wpm" for w in speeds), "most common cause, right order"], rows)
    print()
    feel.heading("Imperfect hardware")
    print("  Same typing at 112 wpm, average typist.")
    rng = random.Random(args.seed)
    warps = {"perfect": None, "right half up to 3 ms late": lambda e: split_delay(e, rng, 3),
             "right half up to 10 ms late": lambda e: split_delay(e, rng, 10),
             "only looks every 5 ms": lambda e: slow_scans(e, 5), "only looks every 10 ms": lambda e: slow_scans(e, 10)}
    rows = []
    for name, warp in warps.items():
        cells = []
        for loose in (False, True):
            rate, n, _ = workflow_rate(engine, log_style, 112, loose, args.seed, args.hell_hours, warp)
            cells.append(f"{rate:.1f}")
            stuck += n
        rows.append([name, *cells])
    feel.table(["hardware", "right order", "any order"], rows)
    print()
    return stuck


def run(engine, args, style):
    rng = random.Random(args.seed)
    feel.heading("Torture")
    print("Torture...", file=sys.stderr)
    failures = every_hold(engine)
    failures += staccato(engine, rng)
    failures += mashing(engine, rng, args.hell_hours)
    print()
    stuck = typists(engine, args, style)
    if stuck:
        print(f"  {stuck} runs left a key stuck down")
    return failures + stuck
