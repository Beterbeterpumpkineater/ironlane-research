#include "queue.hpp"
#include <cerrno>
#include <string>
#include <unistd.h>

int main(int argc, char** argv) try {
    if (argc != 2) return 2;
    std::string_view arg(argv[1]);
    if (arg.size() != 1 || arg[0] < '1' || arg[0] > '8') return 2;

    constexpr std::size_t limit = 1u << 20;
    std::string input(limit + 1, '\0');
    std::size_t used = 0;
    while (used <= limit) {
        auto n = read(STDIN_FILENO, input.data() + used, input.size() - used);
        if (n < 0 && errno == EINTR) continue;
        if (n < 0) return 1;
        if (n == 0) break;
        used += n;
    }
    if (used > limit) return 2;
    std::vector<Job> jobs;
    if (!parse(std::string_view(input.data(), used), jobs)) return 2;
    run(jobs, arg[0] - '0');

    std::string output;
    for (const auto& job : jobs) {
        output.append(job.id).push_back('\t');
        output += std::to_string(job.result);
        output.push_back('\n');
    }
    std::string_view pending(output);
    while (!pending.empty()) {
        auto n = write(STDOUT_FILENO, pending.data(), pending.size());
        if (n < 0 && errno == EINTR) continue;
        if (n <= 0) return 1;
        pending.remove_prefix(n);
    }
    return 0;
} catch (...) {
    return 1;
}
