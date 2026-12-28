#pragma once
#include <cstdint>
#include <string_view>
#include <vector>

struct Job {
    std::string_view id;
    std::uint32_t iterations, seed, result = 0;
};

bool parse(std::string_view input, std::vector<Job>& jobs);
std::uint32_t compute(std::uint32_t x, std::uint32_t iterations) noexcept;
void run(std::vector<Job>& jobs, unsigned threads);
