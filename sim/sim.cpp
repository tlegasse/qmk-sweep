#include "keyboard_report_util.hpp"
#include "test_common.hpp"
#include <algorithm>
#include <cstdlib>
#include <fstream>
#include <sstream>
#include <vector>

extern "C" {
uint16_t crab_key(uint8_t layer, uint8_t row, uint8_t col);
uint8_t  crab_layer_count(void);
void     crab_reset(void);
}

using testing::_;
using testing::Invoke;
using testing::NiceMock;

namespace {
constexpr int KEYS        = 34;
constexpr int COLS        = 10;
constexpr int QUIET_MS    = 600;
constexpr int SETTLE_MS   = 500;
constexpr int FLASH_MODS  = 0x0C;
constexpr int SHIFT_MOD   = 0x02;

struct Event {
    int  at;
    int  key;
    bool pressed;
};

uint8_t fold_sides(uint8_t mods) {
    return (mods | (mods >> 4)) & 0x0F;
}

class Host {
   public:
    void receive(const report_keyboard_t& report, int now) {
        bool any_key = false;
        for (uint8_t key : report.keys) {
            if (!key) continue;
            any_key = true;
            if (std::find(std::begin(last_.keys), std::end(last_.keys), key) == std::end(last_.keys)) {
                emit(now, fold_sides(report.mods), key);
            }
        }
        if (any_key) used_ = true;
        if (report.mods) {
            seen_mods_ |= fold_sides(report.mods);
        } else {
            bool lone = seen_mods_ && !used_ && !(seen_mods_ & ~FLASH_MODS);
            if (lone) emit(now, seen_mods_, 0);
            seen_mods_ = 0;
            used_      = any_key;
        }
        last_ = report;
    }
    bool stuck() const {
        return (fold_sides(last_.mods) & ~SHIFT_MOD) || std::any_of(std::begin(last_.keys), std::end(last_.keys), [](uint8_t k) { return k; });
    }
    void clear() {
        out_.str("");
        seen_mods_ = 0;
        used_      = false;
    }
    std::string text() const {
        return out_.str();
    }

   private:
    void emit(int now, int mods, int key) {
        out_ << ' ' << now << ':' << mods << ':' << key;
    }
    report_keyboard_t  last_      = {};
    uint8_t            seen_mods_ = 0;
    bool               used_      = false;
    std::ostringstream out_;
};
} // namespace

class Sim : public TestFixture {
   public:
    void SetUp() override {
        for (int layer = 0; layer < crab_layer_count(); layer++) {
            for (int i = 0; i < MATRIX_ROWS * MATRIX_COLS; i++) {
                add_key(KeymapKey(layer, i % COLS, i / COLS, i < KEYS ? crab_key(layer, i / COLS, i % COLS) : KC_NO));
            }
        }
    }

    std::string play(std::vector<Event>& events) {
        NiceMock<TestDriver> driver;
        Host                 host;
        int                  now = 0;
        ON_CALL(driver, send_keyboard_mock(_)).WillByDefault(Invoke([&](report_keyboard_t& r) { host.receive(r, now); }));
        crab_reset();
        idle_for(QUIET_MS);
        host.clear();
        std::stable_sort(events.begin(), events.end(), [](const Event& a, const Event& b) { return a.at < b.at; });
        size_t next = 0;
        int    end  = events.empty() ? 0 : events.back().at + SETTLE_MS;
        for (; now < end; now++) {
            for (; next < events.size() && events[next].at <= now; next++) {
                const Event& e = events[next];
                e.pressed ? press_key(e.key % COLS, e.key / COLS) : release_key(e.key % COLS, e.key / COLS);
            }
            idle_for(1);
        }
        std::string result = host.text() + (host.stuck() ? " STUCK" : "");
        testing::Mock::VerifyAndClearExpectations(&driver);
        return result;
    }
};

TEST_F(Sim, Play) {
    const char* in_path  = std::getenv("CRAB_IN");
    const char* out_path = std::getenv("CRAB_OUT");
    if (!in_path || !out_path) GTEST_SKIP();

    std::ofstream out(out_path);
    for (int layer = 0; layer < crab_layer_count(); layer++) {
        out << "layer";
        for (int i = 0; i < KEYS; i++) out << ' ' << crab_key(layer, i / COLS, i % COLS);
        out << '\n';
    }

    std::ifstream in(in_path);
    std::string   line;
    while (std::getline(in, line)) {
        std::istringstream parts(line);
        std::vector<Event> events;
        int                at, key, pressed;
        while (parts >> at >> key >> pressed) events.push_back({at, key, pressed != 0});
        out << "run" << play(events) << '\n';
    }
}
