#pragma once
#include <cstdint>
#include <cstring>
#include <deque>
#include <vector>

struct SerialPort {
    std::vector<uint8_t> tx;
    std::deque<uint8_t> rx;
    unsigned baud = 0;
    void begin(unsigned rate) { baud = rate; }
    void setTimeout(int) {}
    void flush() {}
    void write(uint8_t byte) { tx.push_back(byte); }
    int available() const { return rx.size(); }
    int read() {
        if (rx.empty()) return -1;
        int byte = rx.front();
        rx.pop_front();
        return byte;
    }
};

extern SerialPort Serial1, Serial8;

// Advances the poll deadline deterministically. Not a timing measurement.
inline uint32_t micros() {
    static uint32_t tick = 0;
    return ++tick;
}
