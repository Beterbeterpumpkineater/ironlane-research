#include "queue.hpp"

std::uint32_t compute(std::uint32_t x, std::uint32_t iterations) noexcept {
    for (std::uint32_t i = 0; i < iterations; ++i) {
        x = x * 1664525u + 1013904223u;
        x ^= x >> 13;
    }
    return x;
}
