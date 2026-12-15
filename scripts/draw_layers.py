#!/usr/bin/env python3
"""Redraw images/*.svg from keymap.c.

Labels show what you get with the OS layout set to US Dvorak, matching the
readme. Run from the keymap folder:

    python3 scripts/draw_layers.py
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = (ROOT / "keymap.c").read_text()

# --- geometry (34 keys: three rows of ten, then four thumbs) ---------------
COL_X = [24, 94, 164, 234, 304, 444, 514, 584, 654, 724]
COL_Y = [92.5, 64.5, 54.0, 64.5, 75.0, 75.0, 64.5, 54.0, 64.5, 92.5]
THUMBS = [(276.0, 302.5), (356.5, 320.0), (461.5, 320.0), (542.0, 302.5)]
KEY = 64


def key_pos(i):
    if i < 30:
        return float(COL_X[i % 10]), COL_Y[i % 10] + 70 * (i // 10)
    return THUMBS[i - 30]


# --- keycode -> label ------------------------------------------------------
QWERTY = "qwertyuiop[]asdfghjkl;'zxcvbnm,./-=`\\"
DVORAK = "',.pyfgcrl/=aoeuidhtns-;qjkxbmwvz[]`\\"
QW2DV = dict(zip(QWERTY, DVORAK))
SHIFTED = dict(zip("',./=-;[]`\\1234567890",
                   '"<>?+_:{}~|!@#$%^&*()'))
NAMED_CHARS = {"SCLN": ";", "COMM": ",", "DOT": ".", "SLSH": "/", "QUOT": "'",
               "LBRC": "[", "RBRC": "]", "MINS": "-", "EQL": "=", "GRV": "`",
               "BSLS": "\\"}
NAMES = {
    "KC_TILD": "~", "KC_SPC": "Space", "KC_BSPC": "Bksp", "KC_ENT": "Enter",
    "KC_TAB": "Tab", "KC_ESC": "Esc", "KC_DEL": "Del",
    "KC_LEFT": "←", "KC_RGHT": "→", "KC_UP": "↑", "KC_DOWN": "↓",
    "KC_HOME": "Home", "KC_END": "End", "KC_PGUP": "PgUp", "KC_PGDN": "PgDn",
    "KC_LSFT": "Shift", "KC_RSFT": "Shift", "KC_LCTL": "Ctrl", "KC_RCTL": "Ctrl",
    "KC_LALT": "Alt", "KC_RALT": "AltGr", "KC_LGUI": "GUI",
    "KC_MPLY": "Play", "KC_MPRV": "Prev", "KC_MNXT": "Next",
    "KC_VOLD": "Vol−", "KC_VOLU": "Vol+", "QK_BOOT": "Boot",
}
CUSTOM = {
    "TMUX_SRCH": "^a [", "VISUAL": "Visual", "VI_G": "Top", "VI_Y": "Copy",
    "VI_D": "Cut", "VI_O": "Open", "VI_X": "Del", "VI_ESC": "cancel",
    "KEYLOG": "Log",
}
MOD_TAP = {"LCTL_T": "Ctrl", "RCTL_T": "Ctrl", "LALT_T": "Alt",
           "RALT_T": "AltGr", "LGUI_T": "GUI", "LSFT_T": "Shift"}
PREFIX = {"LCTL": "C-", "LGUI": "G-", "LALT": "A-"}


def char_of(kc):
    """Dvorak character for a basic keycode, or None."""
    name = kc[3:] if kc.startswith("KC_") else None
    if not name:
        return None
    if len(name) == 1:
        return QW2DV.get(name.lower(), name.lower())
    if name in NAMED_CHARS:
        return QW2DV[NAMED_CHARS[name]]
    return None


def label(kc):
    """(main label, hold label or None) for a keycode string."""
    kc = kc.strip()
    m = re.fullmatch(r"(\w+)\((.*)\)", kc)
    if m:
        fn, arg = m.groups()
        if fn == "LT":
            layer, tap = [a.strip() for a in arg.split(",", 1)]
            return label(tap)[0], layer_name(layer)
        if fn in MOD_TAP:
            return label(arg)[0], MOD_TAP[fn]
        if fn == "LSFT":
            c = char_of(arg)
            return (SHIFTED.get(c, c.upper()) if c else "S-" + label(arg)[0]), None
        if fn in PREFIX:
            inner = label(arg)[0]
            return PREFIX[fn] + inner, None
        if fn == "OSM":
            return "Shift", "1-shot"
        if fn == "MO":
            return layer_name(arg), None
    if kc in NAMES:
        return NAMES[kc], None
    if kc in CUSTOM:
        return CUSTOM[kc], None
    c = char_of(kc)
    if c:
        return c.upper(), None
    return kc.replace("KC_", ""), None


# --- parse keymap.c --------------------------------------------------------
def split_args(body):
    out, depth, cur = [], 0, ""
    for ch in body:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


def strip_comments(text):
    return re.sub(r"//[^\n]*", "", text)


enum_body = re.search(r"enum layers\s*\{(.*?)\}", SRC, re.S).group(1)
LAYER_NAMES = [n.split("=")[0].strip() for n in strip_comments(enum_body).split(",") if n.strip()]


def layer_name(ref):
    ref = ref.strip()
    return LAYER_NAMES[int(ref)] if ref.isdigit() else ref


keymaps_src = SRC[SRC.index("keymaps[]"):]
keymaps_src = keymaps_src[:keymaps_src.index("\n};")]
LAYERS = {}
for name, body in re.findall(r"\[(\w+)\]\s*=\s*LAYOUT_split_3x5_2\((.*?)\n\s*\)", strip_comments(keymaps_src), re.S):
    keys = split_args(body)
    assert len(keys) == 34, (name, len(keys))
    LAYERS[name] = keys

COMBO_KEYS = {n: [k for k in split_args(b) if k != "COMBO_END"]
              for n, b in re.findall(r"const uint16_t PROGMEM (\w+)\[\]\s*=\s*\{(.*?)\};", SRC)}
COMBOS = [(COMBO_KEYS[keys], action.strip())
          for keys, action in re.findall(r"\[\w+\]\s*=\s*COMBO\((\w+),\s*(.*?)\)\s*,?\s*$", SRC, re.M)]
TRI = [tuple(layer_name(x) for x in t)
       for t in re.findall(r"update_tri_layer_state\(state,\s*(\w+),\s*(\w+),\s*(\w+)\)", SRC)]


def find_key(kc):
    """Index of a keycode, looking at BASE first, then the other layers."""
    for name in ["BASE"] + [n for n in LAYERS if n != "BASE"]:
        if kc in LAYERS[name]:
            return LAYERS[name].index(kc), name
    raise KeyError(kc)


def layer_key(layer):
    """Index of the BASE key that holds a layer, if any."""
    for i, kc in enumerate(LAYERS["BASE"]):
        m = re.fullmatch(r"LT\((\w+),.*\)", kc)
        if m and layer_name(m.group(1)) == layer:
            return i
    return None


def held_keys(layer):
    i = layer_key(layer)
    if i is not None:
        return {i}
    for a, b, c in TRI:
        if c == layer:
            return {layer_key(a), layer_key(b)}
    for keys, action in COMBOS:
        if action == f"MO({layer})":
            return {find_key(k)[0] for k in keys}
    return set()


# --- SVG -------------------------------------------------------------------
INK, MUTED, SUB, BLUE = "#1f2328", "#8c959f", "#6e7781", "#0969da"


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def size_for(t):
    return 20 if len(t) == 1 else 15 if len(t) <= 5 else 12


def key_svg(i, main, sub=None, fill="#ffffff", color=INK):
    x, y = key_pos(i)
    out = [f'<rect x="{x}" y="{y}" width="{KEY}" height="{KEY}" rx="8" fill="{fill}" stroke="#afb8c1"/>']
    cx = x + KEY / 2
    if main:
        ty = y + (32 if sub else 38)
        out.append(f'<text x="{cx}" y="{ty}" font-size="{size_for(main)}" text-anchor="middle" fill="{color}">{esc(main)}</text>')
    if sub:
        out.append(f'<text x="{cx}" y="{y + 55}" font-size="11" text-anchor="middle" fill="{SUB}" font-weight="600">{esc(sub)}</text>')
    return out


def frame(title, body):
    return "\n".join([
        '<svg xmlns="http://www.w3.org/2000/svg" width="818" height="435" viewBox="0 0 818 435" font-family="ui-sans-serif, system-ui, sans-serif">',
        '<rect width="100%" height="100%" rx="12" fill="#ffffff" stroke="#d0d7de"/>',
        f'<text x="24" y="36" font-size="18" font-weight="700" fill="{INK}">{esc(title)}</text>' if title else "",
        *body, "</svg>", ""]).replace("\n\n", "\n")


def base_letter(i):
    return label(LAYERS["BASE"][i])[0].lower()


def draw_layer(name):
    held = held_keys(name) if name != "BASE" else set()
    vim = name == "FNC"  # show the vim letter under each key
    body = []
    for i, kc in enumerate(LAYERS[name]):
        if i in held:
            body += key_svg(i, label(LAYERS["BASE"][i])[0], "held", "#ddf4ff", BLUE)
        elif kc == "KC_TRNS":
            body += key_svg(i, "▽", fill="#f6f8fa", color=MUTED)
        elif kc == "KC_NO":
            body += key_svg(i, "", fill="#f6f8fa", color=MUTED)
        else:
            main, sub = label(kc)
            if vim and not sub and i < 30:
                sub = base_letter(i)
            body += key_svg(i, main, sub)
    return frame(name, body)


def draw_combos():
    body = []
    for i, kc in enumerate(LAYERS["BASE"]):
        body += key_svg(i, label(kc)[0], fill="#f6f8fa", color=MUTED)
    badges = {}
    for keys, action in COMBOS:
        found = [find_key(k) for k in keys]
        idx = tuple(sorted(i for i, _ in found))
        text = label(action)[0]
        if any(l != "BASE" for _, l in found):
            continue  # layer-only combos (FNC j+k) share base keys; see readme
        badges.setdefault(idx, []).append(text)
    for idx, texts in badges.items():
        text = " / ".join(texts)
        pts = [key_pos(i) for i in idx]
        cx = sum(x for x, _ in pts) / len(pts) + KEY / 2
        if all(i >= 30 for i in idx):
            cy = max(y for _, y in pts) + KEY + 11.2
        else:
            cy = sum(y for _, y in pts) / len(pts) + KEY / 2
        w = sum(8.4 if c.isupper() else 7.2 for c in text) + 9
        body.append(f'<rect x="{cx - w / 2:.1f}" y="{cy - 11:.1f}" width="{w:.1f}" height="22" rx="11" fill="#ddf4ff" stroke="{BLUE}"/>')
        body.append(f'<text x="{cx:.1f}" y="{cy + 4.6:.1f}" font-size="12" text-anchor="middle" fill="{BLUE}" font-weight="600">{esc(text)}</text>')
    return frame("Combos (press both keys together)", body)


def main():
    out = ROOT / "images"
    out.mkdir(exist_ok=True)
    for name in LAYERS:
        (out / f"{name.lower()}.svg").write_text(draw_layer(name))
    (out / "combos.svg").write_text(draw_combos())
    print("wrote", ", ".join(sorted(p.name for p in out.glob("*.svg"))), file=sys.stderr)


if __name__ == "__main__":
    main()
