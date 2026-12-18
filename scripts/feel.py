#!/usr/bin/env python3
"""Find out where the board makes you think.

    python3 scripts/feel.py
    python3 scripts/feel.py --hours 10 --seed 7
    python3 scripts/feel.py --hell
    python3 scripts/feel.py --failures 20
    python3 scripts/feel.py --keymap /path/to/a/changed/copy

Compiles keymap.c and config.h into QMK's native test harness and has a
simulated typist use the result: prose, code, shell, vim, browser and window
work at 100-125 wpm. Every key has a known right answer, the one a full-size
keyboard would give. Workflows that go wrong get more playing time, and each
failure is replayed with small timing changes until the smallest one that
fixes it is known. That change is what you would have to do on purpose.

Two typists play the same work. "clean" always lets go of a shortcut's letter
before the key holding the layer or modifier. "loose" sometimes lets go of
the holding key first, as people do on a normal keyboard.

Timing comes from your key log once it has enough presses, and from typical
fast-typist numbers until then.

--hell adds every hold with every key, bursts, random mashing, five kinds of
typist from 80 to 150 wpm and imperfect hardware. Exits 1 if a fixed rule in
sim/rules.txt or a torture check breaks.
"""
import argparse
import difflib
import os
import random
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import keylog  # noqa: E402
from draw_layers import LAYER_NAMES, QW2DV, SHIFTED  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
QMK = ROOT.parents[3]
TEST_NAME = "crab_boom_sim"

CTRL, SHIFT, ALT, GUI = 1, 2, 4, 8
US_HID = {c: 4 + i for i, c in enumerate("abcdefghijklmnopqrstuvwxyz")}
US_HID |= {c: 30 + i for i, c in enumerate("1234567890")}
US_HID |= dict(zip("-=[]\\", range(45, 50))) | dict(zip(";'`,./", range(51, 57)))
HID = {QW2DV.get(c, c): code for c, code in US_HID.items()}
NAMED = {"Enter": 40, "Esc": 41, "Bksp": 42, "Tab": 43, "Space": 44, "Ins": 73, "Home": 74, "PgUp": 75,
         "Del": 76, "End": 77, "PgDn": 78, "Right": 79, "Left": 80, "Down": 81, "Up": 82, "PrtSc": 70}
NAMED |= {f"F{i}": 57 + i for i in range(1, 13)}
NAME_OF = {v: k for k, v in (HID | NAMED).items()}
UNSHIFTED = {v: k for k, v in SHIFTED.items()}

KEY_NAMES = list("',.pyfgcrlaoeuidhtns;qjkxbmwvz") + ["Shift", "Space", "Bksp", "Enter"]
KEY = {k: i for i, k in enumerate(KEY_NAMES)}
FINGER = [0, 1, 2, 3, 3, 6, 6, 7, 8, 9] * 3 + [4, 4, 5, 5]
HOLDS = {"C": ("o", "n"), "A": ("e", "t"), "G": ("Enter", "Enter")}
MOD_BIT = {"C": CTRL, "A": ALT, "G": GUI, "S": SHIFT}


def token(text):
    mods = 0
    while len(text) > 2 and text[1] == "-" and text[0] in MOD_BIT:
        mods |= MOD_BIT[text[0]]
        text = text[2:]
    if text in NAMED:
        return mods, NAMED[text]
    if text in UNSHIFTED and text not in HID:
        return mods | SHIFT, HID[UNSHIFTED[text]]
    if len(text) == 1 and text.isupper():
        return mods | SHIFT, HID[text.lower()]
    return mods, HID[text]


def plain(tok):
    mods, code = tok
    prefix = "".join(f"{m}-" for m, bit in (("C", CTRL), ("A", ALT), ("G", GUI), ("S", SHIFT)) if mods & bit)
    return prefix + (NAME_OF.get(code, f"?{code}") if code else "alone")


def pretty(tok):
    mods, code = tok
    base = NAME_OF.get(code, "")
    if mods & SHIFT and base in SHIFTED:
        return pretty_mods(mods & ~SHIFT) + SHIFTED[base]
    if mods == SHIFT and len(base) == 1:
        return base.upper()
    return pretty_mods(mods) + (base or "tapped alone")


def pretty_mods(mods):
    return "".join(f"{m}+" for m, bit in (("Ctrl", CTRL), ("Alt", ALT), ("GUI", GUI), ("Shift", SHIFT)) if mods & bit)


class Engine:
    def __init__(self):
        self.elf = None
        self.layers = []

    def build(self, source):
        target = QMK / "tests" / TEST_NAME
        shutil.rmtree(target, ignore_errors=True)
        try:
            shutil.copytree(ROOT / "sim", target)
            (target / "paths.h").write_text(
                f'#define CRAB_KEYMAP "{source}/keymap.c"\n#define CRAB_CONFIG "{source}/config.h"\n')
            done = subprocess.run(["make", f"test:{TEST_NAME}"], cwd=QMK, capture_output=True, text=True)
        finally:
            shutil.rmtree(target, ignore_errors=True)
        if done.returncode:
            sys.exit(f"The keymap did not build for the simulator:\n{(done.stdout + done.stderr)[-3000:]}")
        self.elf = QMK / ".build/test" / f"{TEST_NAME}.elf"
        self.play([[]])

    def play(self, runs):
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = Path(tmp) / "in", Path(tmp) / "out"
            src.write_text("".join(
                " ".join(f"{int(at)} {key} {int(down)}" for at, key, down in events) + "\n" for events in runs))
            env = os.environ | {"CRAB_IN": str(src), "CRAB_OUT": str(dst)}
            done = subprocess.run([str(self.elf)], env=env, capture_output=True, text=True)
            lines = dst.read_text().splitlines() if dst.exists() else []
        results = []
        for line in lines:
            kind, *rest = line.split()
            if kind == "layer" and len(self.layers) < len(LAYER_NAMES):
                self.layers.append([int(c) for c in rest])
            elif kind == "run":
                stuck = rest[-1:] == ["STUCK"]
                got = [tuple(map(int, r.split(":"))) for r in rest if r != "STUCK"]
                results.append(([(at, (mods, code)) for at, mods, code in got], stuck))
        if len(results) != len(runs):
            sys.exit(f"The simulator stopped after {len(results)} of {len(runs)} runs:\n{done.stdout[-2000:]}")
        return results


def code_token(code):
    if 0x4000 <= code < 0x5000 or 0x2000 <= code < 0x4000:
        return 0, code & 0xFF
    if code < 0x100:
        return (0, code) if code > 3 else None
    if code < 0x2000:
        bits = (code >> 8) & 0x0F
        return bits, code & 0xFF
    return None


@dataclass
class Press:
    key: int
    down: float
    up: float


@dataclass
class Intent:
    kind: str
    want: list
    keys: list = field(default_factory=list)
    hold: Press | None = None

    def presses(self):
        return ([self.hold] if self.hold else []) + self.keys

    def start(self):
        return min(p.down for p in self.presses())


@dataclass
class Style:
    dwell: float = 100
    dwell_sd: float = 20
    lead: float = 75
    lead_sd: float = 25
    tail: float = 25
    tail_sd: float = 30
    combo_gap_sd: float = 9
    source: str = "typical fast-typist numbers"


def measured_style(path):
    style = Style()
    if not path.exists():
        return style
    presses = [p for s in keylog.parse(path) for p in s.presses if p.up]
    letters = [p.up - p.down for p in presses if p.key not in keylog.HOLD_TAP and p.up - p.down < 250]
    if len(letters) < 1000:
        return style
    style.dwell = statistics.median(letters)
    style.dwell_sd = min(40, statistics.pstdev(letters))
    style.source = f"your key log ({len(letters)} letter presses)"
    return style


class Typist:
    """Turns intended output into key presses with human timing."""

    def __init__(self, engine, rng, style, wpm, loose):
        self.rng, self.style, self.loose = rng, style, loose
        self.step = 12000 / wpm
        self.now = 50.0
        self.last_on_finger = {}
        self.layer_release = 0.0
        self.intents = []
        self.where = {}
        for layer in ("EXT", "SYM", "BASE"):
            for i, code in enumerate(engine.layers[LAYER_NAMES.index(layer)]):
                tok = code_token(code)
                if tok and i < 34:
                    self.where[tok] = (layer, i)
        self.fnc = engine.layers[LAYER_NAMES.index("FNC")]

    def gauss(self, mean, sd, low):
        return max(low, self.rng.gauss(mean, sd))

    def press(self, key, at, dwell=None):
        finger = FINGER[key]
        prev = self.last_on_finger.get(finger)
        if prev:
            prev.up = max(prev.down + 40, min(prev.up, at - 15))
            at = max(at, prev.up + 10)
        p = Press(key, at, at + (dwell or self.gauss(self.style.dwell, self.style.dwell_sd, 45)))
        self.last_on_finger[finger] = p
        self.now = at
        return p

    def gap(self, key, scale=1.0):
        factor = 1.0
        if self.intents:
            last = FINGER[self.intents[-1].presses()[-1].key]
            this = FINGER[key]
            if last == this:
                factor = 1.45
            elif (last < 5) != (this < 5):
                factor = 0.85
        return max(25, self.step * scale * factor * self.rng.lognormvariate(-0.04, 0.28))

    def add(self, kind, want, keys, hold=None):
        self.intents.append(Intent(kind, want, keys, hold))

    def held(self, hold_key, inner, scale=1.0):
        s = self.style
        start = max(self.now + self.gap(hold_key, scale), self.layer_release + 10)
        hold = self.press(hold_key, start, 1000)
        pressed = []
        for n, keys in enumerate(inner):
            lead = self.gauss(s.lead, s.lead_sd, 25) if n == 0 else self.gap(keys[0], 1.15)
            pressed.append(self.chord(keys, self.now + lead))
        last = [p for group in pressed for p in group][-1]
        tail = self.rng.gauss(s.tail, s.tail_sd) if self.loose else self.gauss(s.tail, s.tail_sd / 2, 8)
        hold.up = max(last.down + 15, last.up + tail)
        self.layer_release = hold.up
        self.now = max(self.now, hold.up - self.step * 0.5)
        return hold, pressed

    def chord(self, keys, at):
        out = []
        for key in keys:
            out.append(self.press(key, at))
            at = out[-1].down + min(28, abs(self.rng.gauss(0, self.style.combo_gap_sd)))
        return out

    def text(self, text):
        i = 0
        while i < len(text):
            c = text[i]
            tok = token({"\n": "Enter", " ": "Space", "\b": "Bksp", "\t": "Tab"}.get(c, c))
            if c == "\t":
                self.combo(",.", "Tab")
                i += 1
                continue
            if tok in self.where:
                layer, key = self.where[tok]
                if layer == "BASE":
                    at = max(self.now + self.gap(key), self.layer_release + 10)
                    self.add("typing", [tok], [self.press(key, at)])
                    i += 1
                    continue
                run = [(tok, key)]
                while i + len(run) < len(text):
                    nxt = text[i + len(run)]
                    if nxt.isspace() or nxt == "\b":
                        break
                    place = self.where.get(token(nxt))
                    if not place or place[0] != layer:
                        break
                    run.append((token(nxt), place[1]))
                hold, pressed = self.held(KEY["Space" if layer == "SYM" else "Bksp"], [[k] for _, k in run], 1.1)
                kind = "symbol" if layer == "SYM" else "number"
                self.add(kind, [t for t, _ in run], [p for g in pressed for p in g], hold)
                i += len(run)
                continue
            caps = re.match(r"[A-Z][A-Z_]+", text[i:])
            if caps:
                self.capitals(caps.group())
                i += len(caps.group())
                continue
            layer, key = self.where[(0, tok[1])]
            shift = self.press(KEY["Shift"], max(self.now + self.gap(KEY["Shift"]), self.layer_release + 10))
            letter = self.press(key, shift.down + self.gauss(self.style.lead + 15, self.style.lead_sd, 35))
            self.add("capital", [tok], [letter], shift)
            i += 1

    def capitals(self, word):
        want = [token(c) for c in word]
        if len(word) < 4 and word.isalpha():
            hold, pressed = self.held(KEY["Shift"], [[self.where[0, code][1]] for _, code in want])
            self.add("capital", want, [p for g in pressed for p in g], hold)
            return
        shift = KEY["Shift"]
        keys = [self.press(shift, max(self.now + self.gap(shift), self.layer_release + 10), 60)]
        keys.append(self.press(shift, keys[0].up + self.gauss(60, 15, 30), 60))
        for tok, c in zip(want, word):
            if c == "_":
                hold, pressed = self.held(KEY["Space"], [[self.where[tok][1]]])
                keys += [hold, pressed[0][0]]
            else:
                key = self.where[0, tok[1]][1]
                keys.append(self.press(key, max(self.now + self.gap(key), self.layer_release + 10)))
        self.add("caps word", want, keys)

    def pause(self, ms):
        self.now += self.gauss(ms, ms * 0.25, 60)

    def switch(self):
        self.now += 60 + self.rng.lognormvariate(5.1, 0.45)

    def combo(self, keys, *want):
        idx = [KEY[k] for k in keys]
        if self.rng.random() < 0.5:
            idx.reverse()
        at = max(self.now + self.gap(idx[0]), self.layer_release + 10)
        self.add("combo", [token(w) for w in want], self.chord(idx, at))

    def shortcut(self, mod, *targets):
        inner, want = [], []
        for t in targets:
            inner.append([KEY[","], KEY["."]] if t == "Tab" else [KEY[t]])
            mods, code = token(t)
            want.append((mods | MOD_BIT[mod], code))
        left, right = HOLDS[mod]
        on_left = FINGER[inner[0][0]] < 5
        hold, pressed = self.held(KEY[right if on_left else left], inner)
        self.add(f"{pretty_mods(MOD_BIT[mod])}key", want, [p for g in pressed for p in g], hold)

    def workspace(self, digit):
        key = self.where[token(digit)][1]
        start = max(self.now + self.gap(KEY["Bksp"]), self.layer_release + 10)
        both = [Press(KEY[k], start + d, 0) for k, d in (("Bksp", 0), ("Enter", self.rng.uniform(0, 15)))]
        inner = self.press(key, start + self.gauss(self.style.lead + 25, self.style.lead_sd, 45))
        for p in both:
            p.up = inner.up + self.gauss(25, 10, 8)
        self.last_on_finger[FINGER[KEY["Bksp"]]] = both[1]
        self.layer_release = both[0].up
        self.now = max(self.now, both[0].up - self.step * 0.5)
        self.add("workspace", [(GUI, token(digit)[1])], both + [inner])

    FNC_KEYS = {"j": 22, "k": 23, "h": 16, "l": 9, "0": 1, "$": 2, "b": 25, "w": 27, "y": 4, "g": 6, "d": 15,
                "o": 11, "x": 24, "v": 28, "p": 3, "u": 13, "[": 18, "]": 19}

    def nav(self, moves):
        keys = [self.FNC_KEYS[m] for m in moves]
        hold, pressed = self.held(KEY["a"], [[k] for k in keys])
        self.add("A layer", self.nav_output(moves), [p for g in pressed for p in g], hold)

    def nav_output(self, moves):
        want, visual, i = [], False, 0
        while i < len(moves):
            m, two = moves[i], moves[i:i + 2]
            if m == "v":
                visual = not visual
            elif m in "jkhl0$bw":
                mods, code = code_token(self.fnc[self.FNC_KEYS[m]])
                want.append((mods | (SHIFT if visual else 0), code))
            elif m == "g":
                want.append((CTRL | (SHIFT if visual else 0), NAMED["Home"]))
            elif two == "dd" and not visual:
                want += [token("Home"), token("S-Down"), token("C-x")]
                i += 1
            elif two == "yy" and not visual:
                want += [token("C-c"), token("Home"), token("S-Down"), token("C-c"), token("Left")]
                i += 1
            elif m in "dy":
                want.append(token("C-x" if m == "d" else "C-c"))
                visual = False
            elif m == "x":
                want.append(token("C-x" if visual else "Del"))
                visual = False
            elif m == "o":
                want += [token("End"), token("Enter")]
                visual = False
            else:
                want.append(code_token(self.fnc[self.FNC_KEYS[m]]))
                visual = False
            i += 1
        return want


WORDS = """the of and to in is that for it on are as with they be at one have this from or had by hot but some what
there we can out other were all your when up use word how said an each she which do their time if will way about many
then them would write like so these her long make thing see him two has look more day could go come did my sound no
most number who over know water than call first people may down side been now find any new work part take get place
made live where after back little only round man year came show every good me give our under name very through just
form much great think say help low line before turn cause same mean differ move right boy old too does tell sentence
set three want air well also play small end put home read hand port large spell add even land here must big high such
follow act why ask men change went light kind off need house picture try us again animal point mother world near build
self earth father across create scroll architecture early girl source search merge correct accurate record current
direct control error string return const order another north other then method none note nothing toe eat oath tone""".split()
PROSE = [
    "I think the other one works better, but let me check it again.",
    "The current version of the script creates a new record on each run.",
    "Are there any concerns about the order of the results?",
    "We merged the changes early on Thursday; nothing else is in the way.",
    "It's a great idea, and I don't see another option (for now).",
    "Our search across the world turned up 12 errors in 2026.",
    "On the other hand, not every article needs to be correct.",
]
CODE = [
    "const result = await fetch(url, { method: 'POST' });\n",
    "for (let i = 0; i < items.length; i++) {\n",
    "if (!user || user.role !== \"admin\") return null;\n",
    "def search(source, term=None):\n",
    "return [x for x in rows if x[\"id\"] == 42]\n",
    "#define COMBO_TERM 35\n",
    "export const total = (a, b) => a + b * 1.07;\n",
    "<div class=\"card\">{{ product.title | escape }}</div>\n",
    "assert error.code == 404, f\"{error}\"\n",
]
SHELL = [
    "git status\n", "git commit -m \"Fix cart total\"\n", "cd ~/src && ls -la\n", "grep -rn 'TODO' src/ | head -20\n",
    "docker compose up -d\n", "rm -rf node_modules/ && npm install\n", "vim src/core/search.rs\n",
    "curl -s localhost:3000/api | jq '.[0]'\n", "echo $HOME >> notes.txt\n",
]


def prose(t):
    for _ in range(2):
        t.text(" ".join(t.rng.choices(WORDS, k=12)) + " ")
        t.text(t.rng.choice(PROSE) + " ")


def typos(t):
    for _ in range(6):
        word = t.rng.choice([w for w in WORDS if len(w) > 3])
        cut = t.rng.randint(1, 3)
        t.text(" " + word)
        t.pause(140)
        t.text("\b" * cut)
        t.text(word[-cut:])


def code(t):
    for line in t.rng.sample(CODE, 4):
        t.text(line)
        if t.rng.random() < 0.4:
            t.text("\t")


def shell(t):
    for line in t.rng.sample(SHELL, 4):
        t.text(line)
        t.switch()
        if t.rng.random() < 0.3:
            t.shortcut("C", t.rng.choice("crlud"))


def vim(t):
    rng = t.rng
    for _ in range(5):
        t.text(rng.choice(["jjj", "kkkk", "5j", "12k", "gg", "G", "ww", "bb", "}", "{", "/search\n", "nn", "/error\n"]))
        t.switch()
        t.text(rng.choice(["ciw", "cw", "A ", "o", "O", "I", "ci\"", "ci(", "S"]))
        t.text(" ".join(rng.choices(WORDS, k=rng.randint(1, 4))))
        t.combo("jk", "Esc")
        t.text(rng.choice([":w\n", "dd", "yyp", "u", "dap", ">>", "ddp", ":%s/old/new/g\n", "zz", "."]))
        t.switch()
        if rng.random() < 0.4:
            t.shortcut("C", *rng.choice(["w", "r", "o", "d", "u", "ww"]))


def editing(t):
    rng = t.rng
    for _ in range(5):
        t.text(" ".join(rng.choices(WORDS, k=3)))
        t.switch()
        t.nav(rng.choice(["jjj", "kk", "hhh", "bb", "$", "0", "wwl", "gg", "dd", "vwwy", "vjjx", "yyj", "o", "bvwd", "kkk$"]))
        if rng.random() < 0.5:
            t.pause(90)
            t.nav(rng.choice(["j", "kk", "p", "u", "b", "$", "ll"]))
        t.pause(120)


def browser(t):
    rng = t.rng
    for _ in range(4):
        t.shortcut("G", rng.choice("hl"))
        t.pause(100)
        t.shortcut("C", rng.choice("tl"))
        t.pause(160)
        t.text(rng.choice(["github.com/qmk\n", "other error string\n", "news\n", "an article on roses\n", "example.com\n"]))
        t.switch()
        t.shortcut("C", rng.choice("fwr"))
        t.pause(120)
        t.nav(rng.choice(["[", "]]", "jjjj"]))
        t.pause(120)


def windows(t):
    rng = t.rng
    for _ in range(5):
        t.shortcut("G", *rng.choice(["h", "l", "j", "kk", "q", "d", "f"]))
        t.pause(110)
        t.workspace(rng.choice("123456789"))
        t.pause(110)
        rng.choice([lambda: t.shortcut("A", "Tab"), lambda: t.shortcut("C", "Tab"), lambda: t.shortcut("A", "h")])()
        t.pause(130)
        t.text(rng.choice(["on ", "no ", "the ", "ls\n", "and "]))


def mixed(t):
    rng = t.rng
    for _ in range(5):
        t.text(rng.choice(["create ", "source ", "early ", "another one ", "total = 10;\n"]))
        rng.choice([
            lambda: (t.pause(280), t.combo("cr", "Del")),
            lambda: (t.pause(280), t.combo("rl", "C-s")),
            lambda: (t.switch(), t.shortcut("C", rng.choice("cvxzab"))),
            lambda: (t.pause(100), t.shortcut("C", "Bksp")),
            lambda: (t.pause(100), t.nav("bb")),
            lambda: t.combo("mw", "C-a"),
        ])()
        t.pause(120)


WORKFLOWS = {"prose": prose, "fixing typos": typos, "code": code, "shell": shell, "vim": vim,
             "A-layer editing": editing, "browser": browser, "windows": windows, "mixed": mixed}


def to_events(intents, origin=0.0):
    events = []
    for intent in intents:
        for p in intent.presses():
            down = round(p.down - origin)
            events += [(down, p.key, True), (max(down + 1, round(p.up - origin)), p.key, False)]
    return sorted(events, key=lambda e: e[0])


@dataclass
class Problem:
    first: int
    last: int
    want: list
    got: list


def compare(intents, got):
    want = [(tok, i) for i, intent in enumerate(intents) for tok in intent.want]
    matcher = difflib.SequenceMatcher(None, [w for w, _ in want], [g for _, g in got], autojunk=False)
    problems, delays = [], []
    for op, a0, a1, b0, b1 in matcher.get_opcodes():
        if op == "equal":
            for a, b in zip(range(a0, a1), range(b0, b1)):
                intent = intents[want[a][1]]
                if intent.kind == "typing":
                    delays.append((intent.keys[0].key, got[b][0] - round(intent.keys[0].down)))
            continue
        if a1 > a0:
            first, last = want[a0][1], want[a1 - 1][1]
        else:
            first = last = max((i for i, n in enumerate(intents) if n.start() <= got[b0][0] + 1), default=0)
        problems.append(Problem(first, last, [w for w, _ in want[a0:a1]], [g for _, g in got[b0:b1]]))
    return problems, delays


def passes(intents, result):
    got, stuck = result
    return not stuck and [g for _, g in got] == [w for n in intents for w in n.want]


NAMES = {"typing": "the next letter", "capital": "the capital", "caps word": "the caps word", "symbol": "the symbol",
         "number": "the number", "combo": "the combo", "A layer": "the A-layer move", "workspace": "the workspace switch"}
STEPS = (3, 6, 10, 15, 20, 30, 40, 50, 65, 80, 100, 130, 160, 200, 250, 300)


@dataclass
class Step:
    """One press inside a failure window: which intent it belongs to and its timing."""
    intent: int
    is_hold: bool
    key: int
    down: float
    up: float


def step_events(steps):
    events = []
    for s in steps:
        down = round(s.down)
        events += [(down, s.key, True), (max(down + 1, round(s.up)), s.key, False)]
    return sorted(events, key=lambda e: e[0])


def moved(steps, ms, when):
    return [Step(s.intent, s.is_hold, s.key, s.down + ms, s.up + ms) if when(s) else s for s in steps]


def stretched(steps, ms, when):
    return [Step(s.intent, s.is_hold, s.key, s.down, s.up + ms) if when(s) else s for s in steps]


def fixes(window, steps, index):
    """Every small timing change worth trying, as (description, ms, changed steps)."""
    target = window[index]
    mine = [s for s in steps if s.intent == index]
    has_hold = target.hold and target.kind != "capital"
    name = NAMES.get(target.kind, "the shortcut")

    def is_later(s):
        return s.intent > index

    def is_my_hold(s):
        return s.intent == index and s.is_hold

    if has_hold:
        hold, last = next(s for s in mine if s.is_hold), mine[-1]
        need = last.up - hold.up + 2
        if need > 0:
            yield (f"let go of the key before {hold_name(target)}", need,
                   moved(stretched(steps, need, is_my_hold), need, is_later))
    if target.kind == "combo":
        gap = mine[1].down - mine[0].down
        yield "press both combo keys at the same time", gap, moved(steps, -gap, lambda s: s is mine[1])
    for ms in STEPS:
        if index:
            yield f"pause before {name}", ms, moved(steps, ms, lambda s: s.intent >= index)
        if has_hold:
            longer = moved(steps, ms, lambda s: is_later(s) or (s.intent == index and not s.is_hold))
            yield f"hold {hold_name(target)} longer first", ms, stretched(longer, ms, is_my_hold)
        if target.kind == "typing" and mine[0].up - mine[0].down - ms >= 25:
            yield "tap the letter quicker", ms, stretched(steps, -ms, lambda s: s is mine[0])


def hold_name(intent):
    name = KEY_NAMES[intent.hold.key]
    return {"Bksp": "Backspace"}.get(name, name if len(name) > 1 else name.upper())


@dataclass
class Failure:
    kind: str
    fix: str
    ms: float
    want: str
    got: str
    workflow: str
    events: list


def describe(target, problem):
    if target.kind in ("typing", "capital", "caps word"):
        if any(mods & (CTRL | ALT | GUI) or code >= NAMED["Ins"] for mods, code in problem.got):
            return "typing sets off a shortcut"
        if len(problem.got) < len(problem.want):
            return "a typed letter is lost"
        return "typing comes out wrong"
    return f"{NAMES.get(target.kind, target.kind)} comes out wrong".removeprefix("the ")


def cut(intents, problem, before):
    lo, hi = max(0, problem.first - before), min(len(intents), problem.last + 3)
    window = intents[lo:hi]
    origin = min(n.start() for n in window) - 20
    steps = [Step(i, p is n.hold, p.key, p.down - origin, p.up - origin)
             for i, n in enumerate(window) for p in n.presses()]
    return window, steps, problem.first - lo, problem.last - lo


def diagnose(engine, jobs):
    """Replay each failure alone, then find the smallest change that fixes it."""
    windows = [(workflow, problem, *cut(intents, problem, before))
               for workflow, intents, problem in jobs for before in (4, 12)]
    results = engine.play([step_events(w[3]) for w in windows])
    tries, picks, lost = [], [], 0
    for n in range(0, len(windows), 2):
        pick = next((m for m in (n, n + 1) if not passes(windows[m][2], results[m])), None)
        if pick is None:
            lost += 1
            continue
        picks.append(pick)
        _, _, window, steps, first, last = windows[pick]
        for index in range(first, min(last + 2, first + 3, len(window))):
            tries += [(pick, label, ms, step_events(changed)) for label, ms, changed in fixes(window, steps, index)]
    best = {}
    for (pick, label, ms, _), result in zip(tries, engine.play([t[3] for t in tries])):
        if passes(windows[pick][2], result) and (pick not in best or ms < best[pick][1]):
            best[pick] = label, ms
    failures = []
    for pick in picks:
        workflow, problem, window, steps, first, _ = windows[pick]
        label, ms = best.get(pick, ("no single change fixes it", None))
        failures.append(Failure(describe(window[first], problem), label, ms,
                                " ".join(map(pretty, problem.want)) or "nothing",
                                " ".join(map(pretty, problem.got)) or "nothing", workflow, step_events(steps)))
    return failures, lost


SPEEDS = (100, 112, 125)


def play_workflows(engine, args, style, loose):
    rng = random.Random(args.seed)
    stats = {(name, wpm): Counter() for name in WORKFLOWS for wpm in SPEEDS}
    delays, jobs, stuck = defaultdict(list), defaultdict(list), 0
    rounds = 6
    budget = args.hours * 3600_000 / rounds

    def rate(name):
        keys = sum(stats[name, w]["keys"] for w in SPEEDS)
        return sum(stats[name, w]["bad"] for w in SPEEDS) / keys if keys else 0

    for _ in range(rounds):
        weights = [0.3 + 100 * rate(name) for name in WORKFLOWS]
        batch, used = [], 0.0
        while used < budget:
            name = rng.choices(list(WORKFLOWS), weights)[0]
            wpm = rng.choice(SPEEDS)
            typist = Typist(engine, random.Random(rng.random()), style, wpm, loose)
            WORKFLOWS[name](typist)
            batch.append((name, wpm, typist.intents))
            used += typist.now
        for (name, wpm, intents), (got, is_stuck) in zip(batch, engine.play([to_events(b[2]) for b in batch])):
            problems, late = compare(intents, got)
            stats[name, wpm]["keys"] += sum(len(n.presses()) for n in intents)
            stats[name, wpm]["bad"] += len(problems)
            stuck += is_stuck
            for key, ms in late:
                delays[key].append(ms)
            jobs[name] += [(name, intents, p) for p in problems]
    each = max(1, args.diagnose // len(WORKFLOWS))
    sample = [j for found in jobs.values() for j in (found if len(found) <= each else rng.sample(found, each))]
    failures, lost = diagnose(engine, sample)
    return {"stats": stats, "delays": delays, "rate": {n: 1000 * rate(n) for n in WORKFLOWS}, "failures": failures,
            "lost": lost, "stuck": stuck, "keys": sum(c["keys"] for c in stats.values())}


def sweep(engine, make, values):
    values = list(values)
    return dict(zip(values, ([g for _, g in got] for got, _ in engine.play([make(v) for v in values]))))


def ev(*presses):
    return sorted([e for k, down, up in presses for e in ((down, KEY[k], True), (up, KEY[k], False))],
                  key=lambda e: e[0])


def edge(table, good):
    hits = [v for v, got in table.items() if good(got)]
    if not hits:
        return "never"
    return "none" if min(hits) == min(table) else f"{min(hits)} ms"


def limits(engine):
    heading("Exact limits, measured on your keymap")
    rows = []
    cases = [("Ctrl (O)", "o", "h", "C-h"), ("Ctrl (N)", "n", "u", "C-u"), ("Alt (E)", "e", "h", "A-h"),
             ("Alt (T)", "t", "u", "A-u"), ("A layer", "a", "h", "Left"), ("GUI (Enter)", "Enter", "h", "G-h"),
             ("Symbols (Space)", "Space", "h", "("), ("Numbers (Bksp)", "Bksp", "t", "5")]
    for title, hold, key, want in cases:
        wanted = [token(want)]
        nested = sweep(engine, lambda v: ev((hold, 0, v + 22), (key, v, v + 20)), range(1, 200))
        early = sweep(engine, lambda v: ev((hold, 0, v), (key, v - 15, v + 60)), range(20, 400))
        typed = sweep(engine, lambda v: ev(("g", 0, 60), (hold, 60 + v, 160 + v), (key, 110 + v, 140 + v)), range(1, 400))
        rows.append([title, edge(nested, wanted.__eq__), edge(early, wanted.__eq__),
                     edge(typed, lambda g: g[1:] == wanted)])
    table(["hold", "minimum lead", "minimum hold", "wait after a letter"], rows)
    print("  minimum lead: wait needed before pressing the letter, if the letter lifts first.")
    print("  minimum hold: how long the hold key must be down, if it lifts first.")
    print("  wait after a letter: pause needed between typing and the shortcut.")
    print()
    rows = []
    for keys, want in (("jk", "Esc"), ("cr", "Del"), ("rl", "C-s"), (",.", "Tab"), ("mw", "C-a")):
        a, b = keys
        wanted = [token(want)]
        apart = sweep(engine, lambda v: ev((a, 0, 90), (b, v, v + 90)), range(0, 80))
        after = sweep(engine, lambda v: ev(("g", 0, 60), (a, v, v + 80), (b, v + 5, v + 85)), range(20, 400))
        rows.append([" + ".join(keys.upper()), want.replace("C-", "Ctrl+").upper() if "-" in want else want,
                     f"{max(v for v, g in apart.items() if g == wanted)} ms",
                     edge(after, lambda g: g[1:] == wanted)])
    table(["combo", "sends", "fires if within", "wait after a letter"], rows)
    print()


def pairs(engine):
    """Every rolled pair of letters, after a pause, mid-word and after a shortcut."""
    heading("Every two-letter roll")
    used = {a + b for w in WORDS for a, b in zip(w, w[1:])}
    contexts = {"first thing after a pause": [], "in the middle of typing": [("Space", 0, 70)],
                "right after a Ctrl shortcut": [("o", 0, 150), ("h", 60, 120)]}
    letters = [k for k in KEY_NAMES[:30]]
    for title, before in contexts.items():
        start = 0 if not before else 110 if len(before) == 1 else 350
        tries = []
        for a in letters:
            for b in letters:
                if a == b or FINGER[KEY[a]] == FINGER[KEY[b]]:
                    continue
                for gap in (8, 15, 25, 35, 50, 80, 110):
                    for dwell in (80, 110, 140):
                        if gap < dwell:
                            tries.append((a, b, gap, dwell))
        runs = [ev(*before, (a, start, start + d), (b, start + g, start + g + d)) for a, b, g, d in tries]
        bad, skip = defaultdict(list), len(before) - (len(before) == 2)
        for (a, b, gap, dwell), (got, _) in zip(tries, engine.play(runs)):
            toks = [g for _, g in got][skip:]
            if toks != [token(a), token(b)]:
                bad[(frozenset(a + b), " ".join(map(pretty, toks)))].append(gap)
        print(f"  {title}: {len({(t[0], t[1]) for t in tries})} pairs, "
              f"{'all type correctly' if not bad else 'these do not:'}")
        for (ks, got), gaps in sorted(bad.items(), key=lambda kv: -max(kv[1])):
            a, b = sorted(ks)
            real = [p.upper() for p in (a + b, b + a) if p in used]
            note = f"common in words ({', '.join(real)})" if real else "rare in words"
            print(f"    {a.upper()} and {b.upper()} within {max(gaps)} ms send {got}; {note}")
    print()


FULL_SIZE = {
    "letters and digits": list("abcdefghijklmnopqrstuvwxyz0123456789"),
    "punctuation": list("`~!@#$%^&*()-_=+[]{}\\|;:'\",.<>/?"),
    "editing": ["Enter", "Esc", "Bksp", "Tab", "Space", "Del", "Ins", "PrtSc"],
    "navigation": ["Home", "End", "PgUp", "PgDn", "Left", "Right", "Up", "Down"],
    "F-keys": [f"F{i}" for i in range(1, 13)],
}


def coverage(engine):
    heading("Keys a full-size keyboard has that this one doesn't")
    have = {code_token(c) for layer in engine.layers for c in layer}
    have |= {token("Esc"), token("Del"), token("Tab")}
    missing = False
    for group, keys in FULL_SIZE.items():
        gone = [k for k in keys if token(k) not in have]
        if gone:
            missing = True
            print(f"  {group}: {', '.join(gone)}")
    if not missing:
        print("  none")
    fnc = engine.layers[LAYER_NAMES.index("FNC")]
    leaks = [KEY_NAMES[i].upper() for i in range(30) if fnc[i] == 1 and KEY_NAMES[i] != "a"]
    if leaks:
        print(f"  Letters that still type while A is held: {' '.join(leaks)}")
    print()


def rules(engine):
    heading("Fixed rules (sim/rules.txt)")
    cases = []
    for line in (ROOT / "sim/rules.txt").read_text().splitlines():
        if line.strip():
            name, script, want = [p.strip() for p in line.split("|")]
            now, events = 0, []
            for word in script.split():
                if word[0] in "+-" and len(word) > 1:
                    events.append((now, KEY[word[1:]], word[0] == "+"))
                    now += 1
                else:
                    now += int(word)
            cases.append((name, events, want))
    broken = 0
    for (name, _, want), (got, stuck) in zip(cases, engine.play([c[1] for c in cases])):
        text = " ".join(plain(g) for _, g in got)
        if text != want or stuck:
            broken += 1
            print(f"  BROKEN  {name}: wanted [{want}], got [{text}]{' and a key stuck' if stuck else ''}")
    print(f"  {len(cases) - broken} of {len(cases)} hold")
    print()
    return broken


heading = keylog.heading
table = keylog.table


def speed_rate(run, wpm):
    cells = [run["stats"][name, wpm] for name in WORKFLOWS]
    return statistics.mean(1000 * c["bad"] / c["keys"] for c in cells if c["keys"])


def grouped(run):
    """Failures by kind and fix, as a rate with every workflow counting equally."""
    per_workflow = Counter(f.workflow for f in run["failures"])
    groups = defaultdict(list)
    for f in run["failures"]:
        groups[f.kind, f.fix].append(f)
    rows = []
    for (kind, fix), fs in groups.items():
        rate = sum(run["rate"][f.workflow] / per_workflow[f.workflow] for f in fs) / len(WORKFLOWS)
        rows.append((rate, kind, fix, fs))
    return sorted(rows, key=lambda r: -r[0])


def report(clean, loose, args, style):
    heading("How often it goes wrong")
    print(f"  {clean['keys'] + loose['keys']:,} key presses at 100-125 wpm. Timing: {style.source}.")
    print("  Mistakes per 1,000 key presses. A full-size keyboard would score 0 on the same presses.")
    rows = [[n, f"{clean['rate'][n]:.1f}", f"{loose['rate'][n]:.1f}"] for n in WORKFLOWS]
    rows += [[f"all, {w} wpm", f"{speed_rate(clean, w):.1f}", f"{speed_rate(loose, w):.1f}"] for w in SPEEDS]
    table(["workflow", "clean", "loose"], rows)
    if clean["stuck"] or loose["stuck"]:
        print(f"  Runs that left a key stuck down: {clean['stuck'] + loose['stuck']}")
    print()
    for title, run in (("What takes brain power, lifting keys in the right order (clean)", clean),
                       ("What takes brain power, lifting keys in any order (loose)", loose)):
        heading(title)
        rows = []
        for rate, kind, fix, fs in grouped(run)[:args.top]:
            ms = [f.ms for f in fs if f.ms is not None]
            want, got = Counter((f.want, f.got) for f in fs).most_common(1)[0][0]
            rows.append([f"{rate:.2f}", kind, fix, f"{keylog.pct(ms, 50):.0f}/{keylog.pct(ms, 90):.0f} ms" if ms else "-",
                         f"{want[:22]} -> {got[:22]}"])
        if rows:
            table(["per 1,000", "what happens", "smallest fix", "typical/worst", "example"], rows)
        else:
            print("  Nothing went wrong.")
        if run["lost"]:
            print(f"  {run['lost']} failures only happen with a longer lead-up and were left out.")
        print()
    heading("Delay before a letter appears")
    delays = defaultdict(list)
    for run in (clean, loose):
        for key, ms in run["delays"].items():
            delays[key] += ms
    groups = {"home-row holds (A O E T N)": "aoetn", "combo letters (J K C R L M W ' , .)": "jkcrlmw',.",
              "thumbs (Space Bksp Enter)": ["Space", "Bksp", "Enter"]}
    named = {KEY[k] for ks in groups.values() for k in ks}
    groups["every other letter"] = [k for i, k in enumerate(KEY_NAMES[:30]) if i not in named]
    rows = []
    for title, ks in groups.items():
        ms = [d for k in ks for d in delays[KEY[k]]]
        if ms:
            instant = 100 * sum(d <= 2 for d in ms) / len(ms)
            rows.append([title, f"{instant:.0f}%", f"{keylog.pct(ms, 50):.0f}", f"{keylog.pct(ms, 95):.0f}"])
    table(["keys", "instant", "median ms", "slowest 5% ms"], rows)
    print("  A full-size keyboard is always instant.")
    print()


def show_failures(run, count):
    for f in run["failures"][:count]:
        print(f"  [{f.workflow}] wanted {f.want}, got {f.got}. Fix: {f.fix}" + (f" ({f.ms:.0f} ms)" if f.ms else ""))
        print("    " + "  ".join(f"{at}{'↓' if down else '↑'}{KEY_NAMES[key]}" for at, key, down in f.events))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hours", type=float, default=4, help="hours of simulated work per typist (default 4)")
    ap.add_argument("--seed", type=int, default=1, help="same seed, same typing")
    ap.add_argument("--keymap", type=Path, default=ROOT, metavar="DIR",
                    help="folder with another keymap.c and config.h to try")
    ap.add_argument("--hell", action="store_true", help="add the torture tests")
    ap.add_argument("--hell-hours", type=float, default=1, help="scale of the torture tests (default 1)")
    ap.add_argument("--diagnose", type=int, default=270, help="failures to replay per typist (default 400)")
    ap.add_argument("--top", type=int, default=12, help="rows in the brain-power tables")
    ap.add_argument("--failures", type=int, default=0, metavar="N", help="also print N failures key by key")
    ap.add_argument("--log", type=Path, default=keylog.DEFAULT_LOG, help="key log to take your timing from")
    args = ap.parse_args()

    print("Building your keymap for the simulator...", file=sys.stderr)
    engine = Engine()
    engine.build(args.keymap.resolve())
    style = measured_style(args.log)
    broken = rules(engine)
    print("Typing...", file=sys.stderr)
    clean = play_workflows(engine, args, style, loose=False)
    loose = play_workflows(engine, args, style, loose=True)
    report(clean, loose, args, style)
    limits(engine)
    pairs(engine)
    coverage(engine)
    if args.hell:
        import hell
        broken += hell.run(engine, args, style)
    for title, run in (("clean", clean), ("loose", loose)):
        if args.failures:
            heading(f"Failures, {title} typist")
            show_failures(run, args.failures)
            print()
    sys.exit(1 if broken else 0)


if __name__ == "__main__":
    main()
