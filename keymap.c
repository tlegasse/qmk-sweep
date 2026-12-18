#include QMK_KEYBOARD_H

// Layer definitions
enum layers {
    BASE = 0,
    SYM,
    EXT,
    FNC,
    SETTINGS,
    GMOD,
    COUNT
};

// Custom keycodes for macros
enum custom_keycodes {
    TMUX_SRCH = SAFE_RANGE,
    VISUAL,
    VI_G,
    VI_Y,
    VI_D,
    VI_ESC,
    VI_O,
    VI_X,
    KEYLOG
};

// Combo definitions
enum combos {
    COMBO_ESC,
    COMBO_DEL,
    COMBO_CTRLA,
    COMBO_SAVE,
    COMBO_TAB,
    COMBO_TMUX_SRCH,
    COMBO_GMOD,
    COMBO_VI_ESC
};

const uint16_t PROGMEM combo_esc[] = {KC_C, KC_V, COMBO_END};
const uint16_t PROGMEM combo_del[] = {KC_I, KC_O, COMBO_END};
const uint16_t PROGMEM combo_ctrla[] = {KC_M, KC_COMM, COMBO_END};
const uint16_t PROGMEM combo_save[] = {KC_O, KC_P, COMBO_END};
const uint16_t PROGMEM combo_tab[] = {KC_W, KC_E, COMBO_END};
const uint16_t PROGMEM combo_tmux_srch[] = {KC_Q, KC_W, COMBO_END};
const uint16_t PROGMEM combo_gmod[] = {LT(EXT,KC_BSPC), LGUI_T(KC_ENT), COMBO_END};
// FNC's j + k (Down + Up): Esc, or cancel visual mode
const uint16_t PROGMEM combo_vi_esc[] = {KC_DOWN, KC_UP, COMBO_END};

combo_t key_combos[] = {
    [COMBO_ESC] = COMBO(combo_esc, KC_ESC),
    [COMBO_DEL] = COMBO(combo_del, KC_DEL),
    [COMBO_CTRLA] = COMBO(combo_ctrla, LCTL(KC_A)),
    [COMBO_SAVE] = COMBO(combo_save, LCTL(KC_SCLN)),
    [COMBO_TAB] = COMBO(combo_tab, KC_TAB),
    [COMBO_TMUX_SRCH] = COMBO(combo_tmux_srch, TMUX_SRCH),
    [COMBO_GMOD] = COMBO(combo_gmod, MO(GMOD)),
    [COMBO_VI_ESC] = COMBO(combo_vi_esc, VI_ESC)
};

const uint16_t PROGMEM keymaps[][MATRIX_ROWS][MATRIX_COLS] = {
    [BASE] = LAYOUT_split_3x5_2(
        KC_Q,           KC_W,           KC_E,           KC_R,           KC_T,           KC_Y,           KC_U,           KC_I,           KC_O,           KC_P,
        LT(FNC,KC_A),   LCTL_T(KC_S),   LALT_T(KC_D),   KC_F,           KC_G,           KC_H,           KC_J,           RALT_T(KC_K),   RCTL_T(KC_L),   KC_SCLN,
        KC_Z,           KC_X,           KC_C,           KC_V,           KC_B,           KC_N,           KC_M,           KC_COMM,        KC_DOT,         KC_SLSH,
                                                        OSM(MOD_LSFT),  LT(SYM,KC_SPC), LT(EXT,KC_BSPC),LGUI_T(KC_ENT)
    ),

    [SYM] = LAYOUT_split_3x5_2(
        LSFT(KC_Q),     LSFT(KC_W),     LSFT(KC_E),     LSFT(KC_5),     KC_TILD,        KC_GRV,         LSFT(KC_2),     LSFT(KC_3),     KC_MINS,        KC_EQL,
        LSFT(KC_1),     LSFT(KC_7),     KC_QUOT,        LSFT(KC_RBRC),  LSFT(KC_4),     LSFT(KC_6),     LSFT(KC_9),     LSFT(KC_0),     LSFT(KC_MINS),  LSFT(KC_EQL),
        LSFT(KC_Z),     LSFT(KC_8),     LSFT(KC_QUOT),  KC_RBRC,        KC_TRNS,        KC_TRNS,        LSFT(KC_BSLS),  KC_BSLS,        LSFT(KC_LBRC),  KC_LBRC,
                                                        KC_TRNS,        KC_TRNS,        KC_TRNS,        KC_TRNS
    ),

    [EXT] = LAYOUT_split_3x5_2(
        KC_TRNS,        KC_TRNS,        KC_TRNS,        KC_TRNS,        KC_TRNS,        KC_TRNS,        KC_1,           KC_2,           KC_3,           LSFT(KC_RBRC),
        KC_LGUI,        KC_LCTL,        KC_LALT,        KC_LSFT,        KC_TRNS,        KC_TRNS,        KC_4,           KC_5,           KC_6,           KC_0,
        KC_MPLY,        KC_MPRV,        KC_VOLD,        KC_VOLU,        KC_MNXT,        KC_TRNS,        KC_7,           KC_8,           KC_9,           KC_QUOT,
                                                        KC_TRNS,        KC_TRNS,        KC_TRNS,        KC_TRNS
    ),

    [FNC] = LAYOUT_split_3x5_2(
        KC_TRNS,        KC_HOME,        KC_END,         LCTL(KC_DOT),   VI_Y,           KC_TRNS,        VI_G,           KC_TRNS,        LCTL(KC_T),     KC_RGHT,
        KC_TRNS,        VI_O,           LCTL(KC_A),     LCTL(KC_SLSH),  KC_TAB,         VI_D,           KC_LEFT,        KC_TRNS,        LCTL(KC_PGUP),  LCTL(KC_PGDN),
        KC_TRNS,        KC_TRNS,        KC_DOWN,        KC_UP,          VI_X,           LCTL(KC_LEFT),  KC_TRNS,        LCTL(KC_RGHT),  VISUAL,         LCTL(KC_Y),
                                                        KC_TRNS,        KC_TRNS,        KC_TRNS,        KC_TRNS
    ),

    [SETTINGS] = LAYOUT_split_3x5_2(
        QK_BOOT,        KC_NO,          KC_NO,          KC_NO,          KC_NO,          KC_NO,          KC_NO,          KC_TRNS,        KC_NO,          QK_BOOT,
        KC_NO,          KC_NO,          KC_NO,          KEYLOG,         KC_NO,          KC_NO,          KC_NO,          KC_NO,          KC_NO,          KC_NO,
        KC_NO,          KC_NO,          KC_NO,          KC_NO,          KC_NO,          KC_NO,          KC_NO,          KC_NO,          KC_NO,          KC_NO,
                                                        KC_NO,          KC_NO,          KC_NO,          KC_NO
    ),

    [GMOD] = LAYOUT_split_3x5_2(
        KC_TRNS,        KC_TRNS,        KC_TRNS,        KC_TRNS,        KC_TRNS,        KC_TRNS,        LGUI(KC_1),     LGUI(KC_2),     LGUI(KC_3),     KC_TRNS,
        KC_TRNS,        KC_TRNS,        KC_TRNS,        KC_TRNS,        KC_TRNS,        KC_TRNS,        LGUI(KC_4),     LGUI(KC_5),     LGUI(KC_6),     LGUI(KC_0),
        KC_TRNS,        KC_TRNS,        KC_TRNS,        KC_TRNS,        KC_TRNS,        KC_TRNS,        LGUI(KC_7),     LGUI(KC_8),     LGUI(KC_9),     KC_TRNS,
                                                        KC_LSFT,        KC_TRNS,        KC_TRNS,        KC_TRNS
    ),

    // A + Backspace held together: the numpad types a vim count (10j, 3dd)
    // instead of digits. Everything else falls through to FNC.
    [COUNT] = LAYOUT_split_3x5_2(
        KC_TRNS,        KC_TRNS,        KC_TRNS,        KC_TRNS,        KC_TRNS,        KC_TRNS,        KC_1,           KC_2,           KC_3,           KC_TRNS,
        KC_TRNS,        KC_TRNS,        KC_TRNS,        KC_TRNS,        KC_TRNS,        KC_TRNS,        KC_4,           KC_5,           KC_6,           KC_0,
        KC_TRNS,        KC_TRNS,        KC_TRNS,        KC_TRNS,        KC_TRNS,        KC_TRNS,        KC_7,           KC_8,           KC_9,           KC_TRNS,
                                                        KC_TRNS,        KC_TRNS,        KC_TRNS,        KC_TRNS
    )
};

static const uint8_t PROGMEM key_index[MATRIX_ROWS][MATRIX_COLS] = LAYOUT_split_3x5_2(
     0,  1,  2,  3,  4,    5,  6,  7,  8,  9,
    10, 11, 12, 13, 14,   15, 16, 17, 18, 19,
    20, 21, 22, 23, 24,   25, 26, 27, 28, 29,
                30, 31,   32, 33
);

static bool keylog_on = false;

static uint8_t index_of(keyrecord_t *record) {
    return pgm_read_byte(&key_index[record->event.key.row][record->event.key.col]);
}

static uint16_t combo_index_of(uint16_t keycode) {
    for (uint16_t i = 0; i < ARRAY_SIZE(key_combos); i++) {
        if (key_combos[i].keycode == keycode) return i;
    }
    return UINT16_MAX;
}

static void keylog_raw(keyrecord_t *record) {
    if (!keylog_on || record->event.type != KEY_EVENT) return;
    uprintf("KL r %lu %u %u %u\n", (unsigned long)timer_read32(), record->event.time, index_of(record), record->event.pressed);
}

static void keylog_processed(uint16_t keycode, keyrecord_t *record) {
    if (!keylog_on) return;
    unsigned long now = timer_read32();
    if (record->event.type == COMBO_EVENT) {
        uprintf("KL c %lu %u %u %u\n", now, record->event.time, combo_index_of(keycode), record->event.pressed);
    } else if (record->event.type == KEY_EVENT) {
        uprintf("KL p %lu %u %u %u %u %04X %08lX\n", now, record->event.time, index_of(record), record->event.pressed,
                record->tap.count, keycode, (unsigned long)layer_state);
    }
}

static uint16_t last_press_time;
static uint16_t previous_press_time;
static uint16_t press_count;
static uint16_t press_order[MATRIX_ROWS][MATRIX_COLS];
static uint16_t last_tapped_order;

static bool comes_after(uint16_t order, uint16_t other) {
    return (int16_t)(order - other) > 0;
}

static uint16_t *press_order_of(keyrecord_t *record) {
    return &press_order[record->event.key.row][record->event.key.col];
}

static void track_taps(keyrecord_t *record) {
    if (record->event.type != KEY_EVENT) return;
    if (record->event.pressed) {
        *press_order_of(record) = ++press_count;
    } else if (comes_after(*press_order_of(record), last_tapped_order)) {
        last_tapped_order = *press_order_of(record);
    }
}

bool pre_process_record_user(uint16_t keycode, keyrecord_t *record) {
    keylog_raw(record);
    track_taps(record);
    if (record->event.pressed) {
        previous_press_time = last_press_time;
        last_press_time     = record->event.time;
    }
    return true;
}

bool combo_should_trigger(uint16_t combo_index, combo_t *combo, uint16_t keycode, keyrecord_t *record) {
    bool needs_pause = combo_index == COMBO_DEL || combo_index == COMBO_SAVE;
    bool is_underway = combo->state != 0;
    return !needs_pause || is_underway || TIMER_DIFF_16(last_press_time, previous_press_time) >= COMBO_IDLE_TERM;
}

// Handedness for CHORDAL_HOLD. Thumbs are '*' so Space/Bksp/Enter holds
// work with keys on either hand. A is '*' too, since most of FNC sits on
// the left hand under it.
const char chordal_hold_layout[MATRIX_ROWS][MATRIX_COLS] PROGMEM =
    LAYOUT_split_3x5_2(
        'L', 'L', 'L', 'L', 'L',  'R', 'R', 'R', 'R', 'R',
        '*', 'L', 'L', 'L', 'L',  'R', 'R', 'R', 'R', 'R',
        'L', 'L', 'L', 'L', 'L',  'R', 'R', 'R', 'R', 'R',
                       '*', '*',  '*', '*'
    );

#define COMMAND_MODS (MOD_MASK_CTRL | MOD_MASK_ALT | MOD_MASK_GUI)

static bool     last_was_command = false;
static uint16_t hold_press_time;

static bool is_home_row_hold(uint16_t keycode) {
    switch (keycode) {
        case LT(FNC, KC_A):
        case LCTL_T(KC_S):
        case LALT_T(KC_D):
        case RALT_T(KC_K):
        case RCTL_T(KC_L):
            return true;
    }
    return false;
}

static bool is_held_tap_hold(uint16_t keycode, keyrecord_t *record) {
    return (IS_QK_MOD_TAP(keycode) || IS_QK_LAYER_TAP(keycode)) && record->tap.count == 0;
}

static void track_commands(uint16_t keycode, keyrecord_t *record) {
    if (!record->event.pressed) return;
    if (is_held_tap_hold(keycode, record)) {
        hold_press_time = record->event.time;
        return;
    }
    if (IS_MODIFIER_KEYCODE(keycode) || IS_QK_ONE_SHOT_MOD(keycode)) return;
    last_was_command = (get_mods() & COMMAND_MODS) || IS_LAYER_ON(FNC) || IS_LAYER_ON(GMOD);
}

bool get_permissive_hold(uint16_t keycode, keyrecord_t *record) {
    return comes_after(last_tapped_order, *press_order_of(record));
}

uint16_t get_tapping_term(uint16_t keycode, keyrecord_t *record) {
    if (!is_home_row_hold(keycode)) return TAPPING_TERM;
    bool is_chord_key = keycode != LT(FNC, KC_A) && (get_mods() & COMMAND_MODS);
    return is_chord_key ? CHORD_TAPPING_TERM : HOME_ROW_HOLD_TERM;
}

// Flow Tap only for finger hold-taps; thumbs always allowed to hold
// immediately so symbols/numbers/GUI never lag after a letter.
uint16_t get_flow_tap_term(uint16_t keycode, keyrecord_t *record, uint16_t prev_keycode) {
    switch (keycode) {
        case LT(SYM, KC_SPC):
        case LT(EXT, KC_BSPC):
        case LGUI_T(KC_ENT):
            return 0;
    }
    if (last_was_command) return 0;
    return is_flow_tap_key(keycode) && is_flow_tap_key(prev_keycode) ? FLOW_TAP_TERM : 0;
}

// Tap-then-hold normally auto-repeats the tap. Off for Space, Enter and A so
// a quick tap followed by a hold gives the layer, not repeated characters.
uint16_t get_quick_tap_term(uint16_t keycode, keyrecord_t *record) {
    switch (keycode) {
        case LT(SYM, KC_SPC):
        case LGUI_T(KC_ENT):
        case LT(FNC, KC_A):
            return 0;
    }
    return QUICK_TAP_TERM;
}

// Caps Word on Dvorak. QMK's default list assumes QWERTY, but this board
// sends QWERTY keycodes that Dvorak turns into other characters.
bool caps_word_press_user(uint16_t keycode) {
    switch (keycode) {
        // QWERTY keycodes that type letters on Dvorak: capitalize
        case KC_A: case KC_B: case KC_C: case KC_D: case KC_F: case KC_G:
        case KC_H: case KC_I: case KC_J: case KC_K: case KC_L: case KC_M:
        case KC_N: case KC_O: case KC_P: case KC_R: case KC_S: case KC_T:
        case KC_U: case KC_V: case KC_X: case KC_Y:
        case KC_SCLN: case KC_COMM: case KC_DOT: case KC_SLSH:
        // Dvorak '-' becomes '_'
        case KC_QUOT:
            add_weak_mods(MOD_BIT(KC_LSFT));
            return true;
        // Keep the word going unshifted: digits, '_', Backspace, Delete
        case KC_1 ... KC_0:
        case LSFT(KC_QUOT):
        case KC_BSPC:
        case KC_DEL:
            return true;
        default:
            return false; // space, punctuation, etc. end Caps Word
    }
}

// Retro tap the thumbs where a "changed my mind" tap is harmless, and
// home-row letters let go of before TAPPING_TERM.
// Not Enter: a stray Enter in a terminal runs the command.
bool get_retro_tapping(uint16_t keycode, keyrecord_t *record) {
    switch (keycode) {
        case LT(SYM, KC_SPC):
        case LT(EXT, KC_BSPC):
            return true;
    }
    return is_home_row_hold(keycode) && TIMER_DIFF_16(record->event.time, hold_press_time) < TAPPING_TERM;
}

// Visual mode: FNC+v holds Shift so motions select. Any non-motion key
// (y, p, d, a letter...) drops Shift first, then fires normally.
// Uses right Shift so the left Shift thumb can't cancel it on release.
static bool visual_on   = false;
static bool visual_back = false; // last motion moved backwards

static void visual_set(bool on) {
    if (on == visual_on) return;
    visual_on = on;
    if (on) register_code(KC_RSFT); else unregister_code(KC_RSFT);
}

static bool is_motion(uint16_t keycode) {
    switch (keycode) {
        case KC_LEFT: case KC_RGHT: case KC_UP: case KC_DOWN:
        case KC_HOME: case KC_END: case KC_PGUP: case KC_PGDN:
        case LCTL(KC_LEFT): case LCTL(KC_RGHT):
        case VI_G:
            return true;
    }
    return false;
}

static bool is_back_motion(uint16_t keycode) {
    switch (keycode) {
        case KC_LEFT: case KC_UP: case KC_HOME: case KC_PGUP: case LCTL(KC_LEFT):
            return true;
    }
    return false;
}

// Run a key with the left Shift thumb lifted (for G, Y, D).
#define WITHOUT_LSFT(mods, body) do { del_mods(MOD_BIT(KC_LSFT)); body; set_mods(mods); send_keyboard_report(); } while (0)

// Ctrl+I / Ctrl+B are the QWERTY keycodes for Ctrl+C / Ctrl+X on Dvorak.
#define COPY LCTL(KC_I)
#define CUT  LCTL(KC_B)

// Select `total` lines starting with the current one (newlines included),
// then copy or cut. Used by yy/dd (total = count) and yj/dj (count + 1).
static void lines_down(uint16_t action, uint16_t total) {
    tap_code(KC_HOME);
    for (uint16_t i = 0; i < total; i++) tap_code16(S(KC_DOWN));
    tap_code16(action);
    if (action == COPY) tap_code(KC_LEFT);
}

// yk / dk: the current line plus `above` lines above it. A cut also
// removes the leftover newline so no blank line is left behind.
static void lines_up(uint16_t action, uint16_t above) {
    tap_code(KC_END);
    for (uint16_t i = 0; i < above; i++) tap_code16(S(KC_UP));
    tap_code16(S(KC_HOME));
    tap_code16(action);
    tap_code(action == CUT ? KC_DEL : KC_LEFT);
}

// Vim count, typed on the COUNT layer (A + Backspace + numpad).
static uint16_t vi_count = 0;

static uint16_t take_count(void) {
    uint16_t n = vi_count ? vi_count : 1;
    vi_count = 0;
    return n;
}

static bool uses_count(uint16_t keycode) {
    switch (keycode) {
        case KC_LEFT: case KC_RGHT: case KC_UP: case KC_DOWN:
        case LCTL(KC_LEFT): case LCTL(KC_RGHT):
        case VI_G: case VI_Y: case VI_D: case VI_X:
            return true;
    }
    return false;
}

static bool is_hold_or_mod(uint16_t keycode, keyrecord_t *record) {
    return is_held_tap_hold(keycode, record) || IS_MODIFIER_KEYCODE(keycode);
}

// Holding A and Backspace together turns on COUNT. Holding Space and
// Backspace together turns on SETTINGS. Letting go of A drops any
// half-typed count.
layer_state_t layer_state_set_user(layer_state_t state) {
    state = update_tri_layer_state(state, FNC, EXT, COUNT);
    state = update_tri_layer_state(state, SYM, EXT, SETTINGS);
    if (!layer_state_cmp(state, FNC)) vi_count = 0;
    return state;
}

// Double-tap window for yy / dd
#define LINE_TERM 300
static bool     yy_armed = false;
static uint16_t yy_timer = 0;
static bool     dd_armed = false;
static uint16_t dd_timer = 0;

// A lone d (outside visual mode) cuts once the dd window passes.
static bool any_key_down(void) {
    for (uint8_t row = 0; row < MATRIX_ROWS; row++) {
        if (matrix_get_row(row)) return true;
    }
    return false;
}

static void release_leftovers(void) {
    static uint32_t hands_on_time = 0;
    if (any_key_down()) hands_on_time = timer_read32();
    if (timer_elapsed32(hands_on_time) < HANDS_OFF_TERM) return;

    uint8_t wanted_mods = visual_on ? MOD_BIT(KC_RSFT) : 0;
    if (get_mods() == wanted_mods && !has_anykey() && !layer_state) return;
    clear_keyboard_but_mods();
    set_mods(wanted_mods);
    send_keyboard_report();
    layer_clear();
}

void housekeeping_task_user(void) {
    release_leftovers();
    if (dd_armed && timer_elapsed(dd_timer) >= LINE_TERM) {
        dd_armed = false;
        tap_code16(CUT);
    }
}

// Macro processing
bool process_record_user(uint16_t keycode, keyrecord_t *record) {
    keylog_processed(keycode, record);

    bool was_visual = visual_on;

    bool shifted = (get_mods() | get_oneshot_mods()) & MOD_BIT(KC_LSFT);
    if (record->event.pressed && keycode >= SAFE_RANGE) {
        del_oneshot_mods(MOD_BIT(KC_LSFT));
    }

    if (keycode == KEYLOG) {
        if (record->event.pressed) {
            keylog_on = !keylog_on;
            uprintf("KL %s %lu\n", keylog_on ? "on" : "off", (unsigned long)timer_read32());
        }
        return false;
    }

    track_commands(keycode, record);

    if (record->event.pressed) clear_weak_mods();

    // Count digits: accumulate, send nothing.
    if (IS_LAYER_ON(COUNT) && keycode >= KC_1 && keycode <= KC_0) {
        if (record->event.pressed) {
            uint16_t d = (keycode == KC_0) ? 0 : keycode - KC_1 + 1;
            vi_count = vi_count * 10 + d;
            if (vi_count > 999) vi_count = 999;
        }
        return false;
    }

    // A count that nothing uses is dropped by the next real key.
    if (vi_count && record->event.pressed && !uses_count(keycode) && !is_hold_or_mod(keycode, record)) {
        vi_count = 0;
    }

    // Operator + j/k: dj, dk, yj, yk (3dj = this line and 3 below).
    if (record->event.pressed && (keycode == KC_DOWN || keycode == KC_UP)) {
        if (dd_armed && timer_elapsed(dd_timer) < LINE_TERM) {
            dd_armed = false;
            uint16_t n = take_count();
            if (keycode == KC_DOWN) lines_down(CUT, n + 1); else lines_up(CUT, n);
            return false;
        }
        if (yy_armed && timer_elapsed(yy_timer) < LINE_TERM) {
            yy_armed = false;
            uint16_t n = take_count();
            if (keycode == KC_DOWN) lines_down(COPY, n + 1); else lines_up(COPY, n);
            return false;
        }
    }

    // Any other key resolves a pending lone d as a cut first.
    if (dd_armed && record->event.pressed && keycode != VI_D) {
        dd_armed = false;
        tap_code16(CUT);
    }

    // v toggles visual mode. V (Shift thumb + v) starts line-wise visual:
    // select the current line, then j/k grow or shrink it by lines.
    if (keycode == VISUAL) {
        if (record->event.pressed) {
            uint8_t mods = get_mods();
            if (shifted) {
                WITHOUT_LSFT(mods, tap_code(KC_HOME));
                visual_set(true);
                tap_code(KC_DOWN);
                visual_back = false;
            } else {
                visual_set(!visual_on);
            }
        }
        return false;
    }

    // A + j + k: leave visual mode and collapse the selection at the end
    // that was moving; outside visual mode it's just Esc.
    if (keycode == VI_ESC) {
        if (record->event.pressed) {
            if (visual_on) {
                visual_set(false);
                tap_code(visual_back ? KC_LEFT : KC_RGHT);
            } else {
                tap_code(KC_ESC);
            }
        }
        return false;
    }

    if (visual_on && record->event.pressed) {
        if (is_motion(keycode)) {
            if (keycode == VI_G) {
                visual_back = !shifted;
            } else {
                visual_back = is_back_motion(keycode);
            }
        } else {
            // Holding a layer or mod key (e.g. A for FNC) keeps the selection.
            if (!is_hold_or_mod(keycode, record)) visual_set(false);
        }
    }

    switch (keycode) {
        // Motions with a count repeat (10j, 3w). Without one they act
        // normally, so holding an arrow still auto-repeats.
        case KC_LEFT: case KC_RGHT: case KC_UP: case KC_DOWN:
        case LCTL(KC_LEFT): case LCTL(KC_RGHT):
            if (record->event.pressed && vi_count) {
                uint16_t n = take_count();
                for (uint16_t i = 0; i < n; i++) tap_code16(keycode);
                return false;
            }
            return true;

        // g: top (Ctrl+Home), so gg just works. G (Shift thumb + g): bottom.
        // With a count, 10g / 10G go to line 10.
        // In visual mode right Shift stays held, so both extend the selection.
        case VI_G:
            if (record->event.pressed) {
                uint8_t  mods = get_mods();
                uint16_t line = vi_count;
                vi_count = 0;
                if (line) {
                    WITHOUT_LSFT(mods, {
                        tap_code16(LCTL(KC_HOME));
                        for (uint16_t i = 1; i < line; i++) tap_code(KC_DOWN);
                    });
                } else if (shifted) {
                    WITHOUT_LSFT(mods, tap_code16(LCTL(KC_END)));
                } else {
                    tap_code16(LCTL(KC_HOME));
                }
            }
            return false;

        // y: copy. yy: copy line. Y: copy line. In visual mode: copy selection.
        case VI_Y:
            if (record->event.pressed) {
                uint8_t mods = get_mods();
                if (was_visual) {
                    vi_count = 0;
                    tap_code16(COPY);
                    yy_armed = false;
                } else if (shifted) {
                    uint16_t n = take_count();
                    WITHOUT_LSFT(mods, lines_down(COPY, n));
                    yy_armed = false;
                } else if (yy_armed && timer_elapsed(yy_timer) < LINE_TERM) {
                    lines_down(COPY, take_count());
                    yy_armed = false;
                } else {
                    tap_code16(COPY);
                    yy_armed = true;
                    yy_timer = timer_read();
                }
            }
            return false;

        // d: cut (after the dd window). dd: cut line. D: cut to end of line.
        // In visual mode: cut selection immediately.
        case VI_D:
            if (record->event.pressed) {
                uint8_t mods = get_mods();
                if (was_visual) {
                    vi_count = 0;
                    tap_code16(CUT);
                    dd_armed = false;
                } else if (shifted) {
                    vi_count = 0;
                    WITHOUT_LSFT(mods, { tap_code16(S(KC_END)); tap_code16(CUT); });
                    dd_armed = false;
                } else if (dd_armed && timer_elapsed(dd_timer) < LINE_TERM) {
                    lines_down(CUT, take_count());
                    dd_armed = false;
                } else {
                    dd_armed = true;
                    dd_timer = timer_read();
                }
            }
            return false;

        // o: open a line below. O (Shift thumb + o): open a line above.
        case VI_O:
            if (record->event.pressed) {
                uint8_t mods = get_mods();
                vi_count = 0;
                if (shifted) {
                    WITHOUT_LSFT(mods, { tap_code(KC_HOME); tap_code(KC_ENT); tap_code(KC_UP); });
                } else {
                    tap_code(KC_END);
                    tap_code(KC_ENT);
                }
            }
            return false;

        // x: delete under the cursor. X (Shift thumb + x): delete before it.
        // Takes a count (5x). In visual mode: cut the selection.
        case VI_X:
            if (record->event.pressed) {
                uint8_t mods = get_mods();
                if (was_visual) {
                    vi_count = 0;
                    tap_code16(CUT);
                } else {
                    uint16_t n   = take_count();
                    uint16_t key = shifted ? KC_BSPC : KC_DEL;
                    WITHOUT_LSFT(mods, { for (uint16_t i = 0; i < n; i++) tap_code(key); });
                }
            }
            return false;

        case TMUX_SRCH:
            if (record->event.pressed) {
                SEND_STRING(SS_LCTL("a") "-");
            }
            return false;
    }
    return true;
}
