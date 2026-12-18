#define QMK_KEYBOARD_H "crab_layout.h"
#pragma GCC diagnostic ignored "-Wunused-variable"
#pragma GCC diagnostic ignored "-Wunused-function"
#define keymaps crab_keymaps
#include CRAB_KEYMAP
#undef keymaps

uint16_t crab_key(uint8_t layer, uint8_t row, uint8_t col) {
    return pgm_read_word(&crab_keymaps[layer][row][col]);
}

uint8_t crab_layer_count(void) {
    return ARRAY_SIZE(crab_keymaps);
}

void crab_reset(void) {
    visual_set(false);
    visual_back = false;
    vi_count    = 0;
    yy_armed    = false;
    dd_armed    = false;
    caps_word_off();
    clear_oneshot_mods();
    layer_clear();
    clear_keyboard();
}
