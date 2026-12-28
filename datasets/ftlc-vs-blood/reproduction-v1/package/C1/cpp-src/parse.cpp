#include "queue.hpp"
#include <ranges>
#include <charconv>

namespace {
bool valid_id(std::string_view id) {
    if (id.empty() || id.size() > 24) return false;
    for (char c : id) {
        if (!(('A' <= c && c <= 'Z') || ('a' <= c && c <= 'z') ||
              ('0' <= c && c <= '9') || c == '_' || c == '-')) return false;
    }
    return true;
}

bool decimal(std::string_view s, std::uint32_t& value) {
    if (s.empty()) return false;
    const auto end = s.data() + s.size();
    auto [ptr, error] = std::from_chars(s.data(), end, value, 10);
    return error == std::errc{} && ptr == end;
}
}

bool parse(std::string_view input, std::vector<Job>& jobs) {
    std::uint32_t remaining = 20'000'000;
    for (auto line : std::views::split(input, '\n')) {
        std::string_view row(line);
        if (row.empty() && line.begin() == input.end()) break;
        if (jobs.size() == 128) return false;
        auto first = row.find('\t');
        if (first == row.npos) return false;
        auto second = row.find('\t', first + 1);
        if (second == row.npos) return false;

        Job job{};
        job.id = row.substr(0, first);
        if (!valid_id(job.id) ||
            !decimal(row.substr(first + 1, second - first - 1), job.iterations) ||
            !decimal(row.substr(second + 1), job.seed) ||
            job.iterations > 2'000'000 || job.iterations > remaining) return false;
        for (const auto& prior : jobs)
            if (prior.id == job.id) return false;
        remaining -= job.iterations;
        jobs.push_back(job);
    }
    return true;
}
