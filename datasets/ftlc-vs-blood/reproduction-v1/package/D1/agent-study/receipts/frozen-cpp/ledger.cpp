#include <charconv>
#include <cstdint>
#include <iostream>
#include <map>
#include <string>
#include <string_view>
#include <system_error>

int main() {
    std::ios::sync_with_stdio(false);
    constexpr std::streamsize limit = 8 * 1024 * 1024;
    std::string input(limit + 1, '\0');
    std::cin.read(input.data(), input.size());
    if (std::cin.bad() || !std::cin.eof() || std::cin.gcount() > limit)
        return 2;

    // The backing buffer stays unchanged for the lifetime of all ID views.
    std::string_view remaining(input.data(), std::cin.gcount());
    std::map<std::string_view, std::int64_t> totals;
    bool header = true;
    unsigned rows = 0;
    while (!remaining.empty()) {
        auto lf = remaining.find('\n');
        auto line = remaining.substr(0, lf);
        if (lf == std::string_view::npos) {
            remaining = {};
        } else {
            remaining.remove_prefix(lf + 1);
            if (line.ends_with('\r')) line.remove_suffix(1);
        }
        if (header) {
            if (line != "id,amount_cents") return 2;
            header = false;
            continue;
        }
        if (++rows > 100000) return 2;
        auto comma = line.find(',');
        if (comma == 0 || comma > 24) return 2;
        auto id = line.substr(0, comma);
        for (char c : id) {
            if (!(('A' <= c && c <= 'Z') || ('a' <= c && c <= 'z') ||
                  ('0' <= c && c <= '9') || c == '_' || c == '-'))
                return 2;
        }
        auto amount = line.substr(comma + 1);
        std::int64_t value;
        auto end = amount.data() + amount.size();
        auto [next, error] = std::from_chars(amount.data(), end, value);
        if (error != std::errc{} || next != end ||
            value < -1000000000 || value > 1000000000)
            return 2;
        totals[id] += value; // At most 10^14 in absolute value.
    }
    if (header) return 2;
    std::cout << "id,total_cents\n";
    for (auto [id, sum] : totals)
        std::cout << id << ',' << sum << '\n';
}
