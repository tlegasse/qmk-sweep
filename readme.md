crab_boom: a Ferris Sweep keymap
================================

A 34-key QWERTY keymap for the Ferris Sweep (`ferris/sweep`,
`LAYOUT_split_3x5_2`) running on RP2040 controllers via the Blok converter.
It started from Pierre Chevalier's default Ferris keymap and has since been
reworked around a symbol layer, a numpad layer, editor/navigation shortcuts
and workspace switching.

Keys that show a small label under the main one do one thing when tapped and
another when held. Blue keys are the ones held to reach the layer shown, `▽`
falls through to the layer below, and grey keys do nothing.

Layer 0: BASE
-------------

![BASE layer](images/base.svg)

Plain QWERTY with a few hold behaviours:

* **A** held: FNC layer
* **S** / **L** held: Ctrl
* **D** held: Alt, **K** held: AltGr (right Alt)
* **Space** (left inner thumb) held: SYM layer
* **Backspace** (right inner thumb) held: EXT layer
* **Enter** (right outer thumb) held: GUI
* Left outer thumb is a dedicated Shift

Layer 1: SYM
------------

![SYM layer](images/sym.svg)

Held with **Space**. Almost every symbol lives here, with shifted and
unshifted pairs close to each other (`-` / `_`, `=` / `+`, `\` / `|`, `'` /
`"`). The `⇧Q`, `⇧W`, `⇧E` and `⇧Z` keys send capital letters.

Layer 2: EXT
------------

![EXT layer](images/ext.svg)

Held with **Backspace**. The right hand gets a numpad (1-9 in a grid, 0 on the
pinky home key). The left home row holds GUI, Ctrl, Alt and Shift so they can be
combined with numbers, and the bottom row has media controls.

Layer 3: FNC
------------

![FNC layer](images/fnc.svg)

Held with **A**. Arrow keys, Home/End, word jumps (`C-←` / `C-→`), tab
switching (`C-PgUp` / `C-PgDn`) and a handful of editor shortcuts (`C-.`,
`C-/`, `C-i`, `C-t`, `C-y`, `C-b`).

Layer 4: SETTINGS
-----------------

![SETTINGS layer](images/settings.svg)

Reached with the **Backspace + Enter** combo. Either outer top key resets
that half into the bootloader for flashing.

Layer 5: GMOD
-------------

![GMOD layer](images/gmod.svg)

Also reached with the **Backspace + Enter** combo. The right-hand numpad sends
GUI+number for switching workspaces, and the left outer thumb is Shift so
GUI+Shift+number moves a window to a workspace.

> **Known issue:** SETTINGS and GMOD are bound to the same combo, so only one
> of them can fire. One of them needs its own key pair.

Combos
------

![Combos](images/combos.svg)

| Keys            | Sends                        |
|-----------------|------------------------------|
| W + E           | Tab                          |
| Q + W           | tmux prefix `C-a` then `-`   |
| C + V           | Esc                          |
| I + O           | Delete                       |
| O + P           | `C-;`                        |
| M + ,           | `C-a`                        |
| Bksp + Enter    | SETTINGS / GMOD layer        |

Timing
------

| Setting          | Value  |
|------------------|--------|
| `TAPPING_TERM`   | 200 ms |
| `QUICK_TAP_TERM` | 125 ms |
| `COMBO_TERM`     | 50 ms  |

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
