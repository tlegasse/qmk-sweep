/*
Copyright 2020 Pierre Chevalier <pierrechevalier83@gmail.com>

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 2 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program.  If not, see <http://www.gnu.org/licenses/>.
*/

#pragma once
// Set the mouse settings to a comfortable speed/accuracy trade-off,
// assuming a screen refresh rate of 60 Htz or higher
// The default is 50. This makes the mouse ~3 times faster and more accurate
#define MOUSEKEY_INTERVAL 16
// The default is 20. Since we made the mouse about 3 times faster with the previous setting,
// give it more time to accelerate to max speed to retain precise control over short distances.
#define MOUSEKEY_TIME_TO_MAX 40
// The default is 300. Let's try and make this as low as possible while keeping the cursor responsive
#define MOUSEKEY_DELAY 100
// It makes sense to use the same delay for the mouseweel
#define MOUSEKEY_WHEEL_DELAY 100
// The default is 100
#define MOUSEKEY_WHEEL_INTERVAL 50
// The default is 40
#define MOUSEKEY_WHEEL_TIME_TO_MAX 100
#define COMBO_TERM 35  // Timeout in ms; combo keys wait at most this long
#define COMBO_SHOULD_TRIGGER
#define COMBO_IDLE_TERM 150

// Pick good defaults for enabling homerow modifiers
#define TAPPING_TERM 200
#define TAPPING_TERM_PER_KEY
#define HOME_ROW_HOLD_TERM 150
#define CHORD_TAPPING_TERM 500
#define QUICK_TAP_TERM 125
// Per key: off for Space, Enter and A so tap-then-hold gives SYM / GUI / FNC
#define QUICK_TAP_TERM_PER_KEY

// Double-tap the Shift thumb for Caps Word (FOO_BAR); hold Shift as usual
#define DOUBLE_TAP_SHIFT_TURNS_ON_CAPS_WORD

#define ONESHOT_TIMEOUT 3000

// Hold resolves as soon as another key is pressed AND released inside it
// (kills the 200ms wait for SYM/EXT/GUI holds)
#define PERMISSIVE_HOLD
#define PERMISSIVE_HOLD_PER_KEY

// Home-row mods only become mods when the next key is on the other hand
#define CHORDAL_HOLD

#define HANDS_OFF_TERM 250

// Hold-taps pressed within this long of a previous letter resolve as taps
// (scoped to non-thumb keys in get_flow_tap_term)
#define FLOW_TAP_TERM 100

// Holding Space/Backspace past the tapping term and letting go with no other
// key still types the space/backspace (see get_retro_tapping)
#define RETRO_TAPPING
#define RETRO_TAPPING_PER_KEY
#define DUMMY_MOD_NEUTRALIZER_KEYCODE KC_RIGHT_CTRL
#define MODS_TO_NEUTRALIZE {MOD_BIT(KC_LEFT_ALT), MOD_BIT(KC_RIGHT_ALT)}

// Underglow configuration
#ifdef RGBLIGHT_ENABLE
#    define RGBLIGHT_EFFECT_BREATHING
#    define RGBLIGHT_EFFECT_RAINBOW_MOOD
#    define RGBLIGHT_EFFECT_RAINBOW_SWIRL
#    define RGBLIGHT_EFFECT_SNAKE
#    define RGBLIGHT_EFFECT_KNIGHT
#    define RGBLIGHT_EFFECT_CHRISTMAS
#    define RGBLIGHT_EFFECT_STATIC_GRADIENT
#    define RGBLIGHT_EFFECT_RGB_TEST
#    define RGBLIGHT_EFFECT_ALTERNATING
#    define RGBLIGHT_EFFECT_TWINKLE
#    define RGBLIGHT_HUE_STEP 8
#    define RGBLIGHT_SAT_STEP 8
#    define RGBLIGHT_VAL_STEP 8
#endif
