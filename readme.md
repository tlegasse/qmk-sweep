crab_boom: a Ferris Sweep keymap
================================

A 34-key Dvorak keymap for the Ferris Sweep (`ferris/sweep`,
`LAYOUT_split_3x5_2`) running on RP2040 controllers via the Blok converter.
It started from Pierre Chevalier's default Ferris keymap and has since been
reworked around a symbol layer, a numpad layer, editor/navigation shortcuts
and workspace switching.

The firmware sends standard QWERTY keycodes and the operating system's
keyboard layout is set to US Dvorak, which produces the Dvorak layout. The
diagrams and descriptions below show what you actually type with Dvorak
active, not the keycode names in `keymap.c`. For example, `LCTL(KC_SCLN)` in
the source is Ctrl-S on screen.

Keys that show a small label under the main one do one thing when tapped and
another when held. Blue keys are the ones held to reach the layer shown, `▽`
falls through to the layer below, and grey keys do nothing.

Layer 0: BASE
-------------

![BASE layer](images/base.svg)

Dvorak with a few hold behaviours:

* **A** held: FNC layer
* **O** / **N** held: Ctrl
* **E** held: Alt, **T** held: AltGr (right Alt)
* **Space** (left inner thumb) held: SYM layer
* **Backspace** (right inner thumb) held: EXT layer
* **Enter** (right outer thumb) held: GUI
* Left outer thumb is a one-shot Shift: tap it, then the letter, or hold it
  like a normal Shift. A tap gives up after 3 s. Double-tap it for Caps Word
  (`FOO_BAR`), which ends at a space or punctuation

Layer 1: SYM
------------

![SYM layer](images/sym.svg)

Held with **Space**. Almost every symbol lives here. The right hand has
brackets and grouping symbols (`[ ]`, `{ }`, `( )`) beside `@ #` and the
pipe and slashes. The left hand has comparison and arithmetic symbols
(`< >`, `+ - = _ *`), along with `" ! : & % ~ $`.

Layer 2: EXT
------------

![EXT layer](images/ext.svg)

Held with **Backspace**. The right hand gets a numpad (1-9 in a grid, 0 on the
pinky home key, `+` and `-` above and below it). The left home row holds GUI,
Ctrl, Alt and Shift so they can be combined with numbers, and the bottom row
has media controls.

Layer 3: FNC
------------

![FNC layer](images/fnc.svg)

Held with **A**. Arrow keys, Home/End, word jumps (`C-←` / `C-→`), tab
switching (`C-PgUp` / `C-PgDn`) and the common editing shortcuts: copy,
paste (`C-v`), cut, undo (`C-z`), select all (`C-a`), find (`C-f`) and
redo (`C-y`). The small letter under each key is the vim key it stands for.

Keys follow vim letters as they sit on Dvorak (h/j/k/l arrows, w/b word
jumps, y/p/d copy/paste/cut, u undo, r redo). **v** toggles visual mode:
Shift stays held so motions select, and any non-motion key (y, p, d, Esc,
v again, or just typing) releases it before firing. Letting go of A and
re-holding it keeps the selection going.

**g** jumps to the top of the document (`C-Home`), so `gg` works as in vim;
**G** (Shift thumb + g) jumps to the bottom. In visual mode both extend the
selection.

| Keys    | Does                                                         |
|---------|--------------------------------------------------------------|
| y       | Copy (the selection in visual mode)                          |
| yy / Y  | Copy the current line                                        |
| d       | Cut (in visual mode at once; otherwise after the dd window)  |
| dd      | Cut the current line                                         |
| D       | Cut to the end of the line                                   |
| yj / yk | Copy this line and the one below / above                     |
| dj / dk | Cut this line and the one below / above                      |
| V       | Line-wise visual: select this line, j/k add lines            |
| o / O   | Open a new line below / above                                |
| x / X   | Delete the character under / before the cursor (`5x` works)  |
| j + k   | Combo: leave visual mode, or Esc when not in it              |

**Counts:** hold A and Backspace together and the numpad types a count
instead of digits. Let go of Backspace, then press the command: `10j`,
`3w`, `5dd`, `3yy`, `2dj`, `4yk`, `10G` (go to line 10). Letting go of A
clears a count, and any key that doesn't take one drops it.

V, Y, D, G, O and X use the Shift thumb. The yy/dd window is `LINE_TERM` (300 ms).

Layer 4: SETTINGS
-----------------

![SETTINGS layer](images/settings.svg)

Hold **Space** and **Backspace** together. Either outer top key resets that
half into the bootloader for flashing. The key under the
left index finger turns the key event log on and off (see Key event log).

Layer 5: GMOD
-------------

![GMOD layer](images/gmod.svg)

Reached with the **Backspace + Enter** combo. The right-hand numpad sends
GUI+number for switching workspaces, and the left outer thumb is Shift so
GUI+Shift+number moves a window to a workspace.

Layer 6: COUNT
--------------

![COUNT layer](images/count.svg)

On when A and Backspace are both held. The numpad builds a vim count for the
next FNC command instead of typing digits; every other key falls through
to FNC.

Combos
------

![Combos](images/combos.svg)

| Keys            | Sends                        |
|-----------------|------------------------------|
| , + .           | Tab                          |
| ' + ,           | tmux prefix `C-a` then `[`   |
| J + K           | Esc                          |
| C + R           | Delete (after a pause)       |
| R + L           | Save (`C-s`, after a pause)  |
| M + W           | `C-a`                        |
| J + K on FNC    | Esc / cancel visual mode     |
| Bksp + Enter    | GMOD layer                   |

C + R and R + L are common letter pairs, so they only fire when no other key
went down in the last `COMBO_IDLE_TERM` (150 ms). Hold the combo to repeat it.

Timing
------

| Setting          | Value  |
|------------------|--------|
| `TAPPING_TERM`   | 200 ms |
| `QUICK_TAP_TERM` | 125 ms (off for Space, Enter and A) |
| `COMBO_TERM`     | 35 ms  |
| `COMBO_IDLE_TERM` | 150 ms |
| `FLOW_TAP_TERM`  | 100 ms |
| `HOME_ROW_HOLD_TERM` | 150 ms |
| `CHORD_TAPPING_TERM` | 500 ms |

Key order decides between typing and a hold:

* Let go of the hold key first and it's typing: O down, T down, O up, T up
  types "ot".
* Press and release the other key while the hold key is still down and it's a
  shortcut, at any speed: O down, T down, T up, O up sends Ctrl+T. Ctrl and
  Alt need a key on the other hand for this.
* A, O, E, T and N also become holds after 150 ms; Space, Backspace and Enter
  after 200 ms. A lone home-row letter let go of before 200 ms still types.
* Flow Tap keeps home-row keys as letters for 100 ms after the last key while
  typing. It's off right after a Ctrl, Alt, GUI or FNC shortcut, so shortcuts
  can follow each other without a wait.
* With Shift held, a capital appears when the letter lifts or after 200 ms.
* Once every key has been up for `HANDS_OFF_TERM` (250 ms), anything still held
  by mistake is released.
* With Ctrl, Alt or GUI held, home-row keys have 500 ms to count as a letter,
  so a slow Ctrl+T still sends T.

Diagrams
--------

The images are drawn from `keymap.c`, so they never drift from the
firmware. After changing the keymap, run

```sh
python3 scripts/draw_layers.py
```

Labels are translated to what Dvorak produces. New custom keycodes need a
short label in the script's `CUSTOM` table.

Feel test
---------

```sh
python3 scripts/feel.py
python3 scripts/feel.py --hell
python3 scripts/feel.py --failures 20
python3 scripts/feel.py --keymap /path/to/a/changed/copy
```

Compiles `keymap.c` and `config.h` into QMK's native test harness and has a
simulated typist do prose, code, shell, vim, browser and window work at
100-125 wpm. Nothing is sent to the computer and the board isn't needed.

Workflows that go wrong get more playing time. Each failure is replayed with
small timing changes to find the smallest one that fixes it, which is what
you would have to do on purpose. The "clean" typist always lifts a shortcut's
letter before its hold key; the "loose" one sometimes doesn't.

It also measures exact timing limits, tries every two-letter roll, lists the
keys a full-size keyboard has that this one lacks, and checks the fixed rules
in `sim/rules.txt`. `--hell` takes about four minutes and adds every hold with
every key, bursts with 1 ms gaps, random mashing, five kinds of typist from 80
to 150 wpm, a slow link between the halves and slow scanning. It exits 1 if a
rule or a torture check breaks. Timing comes from the
key event log once that has 1,000 plain letter presses. USB and debounce are not
simulated.

Key event log
-------------

For tuning timings from real typing instead of guesses. With logging on,
the board reports every key press and release, how each hold-tap key
resolved, and which combos fired, over the QMK console.

```sh
python3 scripts/keylog.py record     # then SETTINGS + Log to start; Ctrl-C to stop
python3 scripts/keylog.py report     # counts and timings only
python3 scripts/keylog.py report --examples
```

The log goes to `~/.local/state/crab_boom/keylog.txt` (readable only by
you) and holds everything typed while logging is on, passwords included.
Turn logging off before typing anything secret. Logging is always off after
the board powers up.

The report covers tap and hold counts and press lengths for every hold-tap
key, taps corrected by Backspace (missed holds), fast holds started mid-typing
(accidental holds), Flow Tap gaps, hold-taps pressed soon after a shortcut,
combos that fired by accident or were missed, and the keys most often
followed by Backspace. `--examples` adds the key sequences around suspect
events.

Building and flashing
---------------------

This folder lives at `keyboards/ferris/keymaps/crab_boom` inside
`qmk_firmware`.

```sh
qmk compile -kb ferris/sweep -km crab_boom -e CONVERT_TO=blok
```

That writes `ferris_sweep_crab_boom_blok.uf2` to the root of `qmk_firmware`.
Flash each half in turn: put it into boot mode (hold BOOT while plugging in,
or use the SETTINGS layer) and run

```sh
sudo picotool load ~/qmk_firmware/ferris_sweep_crab_boom_blok.uf2
```
