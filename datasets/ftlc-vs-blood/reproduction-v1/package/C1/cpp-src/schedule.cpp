#include "queue.hpp"
#include <algorithm>
#include <atomic>
#include <thread>

void run(std::vector<Job>& jobs, unsigned threads) {
    const auto count = std::min<std::size_t>(threads, jobs.size());
    std::atomic_size_t next{0};
    std::vector<std::jthread> workers;
    workers.reserve(count);
    try {
        for (std::size_t w = 0; w < count; ++w) {
            workers.emplace_back([&](std::stop_token stop) noexcept {
                while (!stop.stop_requested()) {
                    auto index = next.fetch_add(1, std::memory_order_relaxed);
                    if (index >= jobs.size()) break;
                    auto& job = jobs[index];
                    job.result = compute(job.seed, job.iterations);
                }
            });
        }
    } catch (...) {
        for (auto& worker : workers) worker.request_stop();
        throw; // jthread destructors join before next goes out of scope.
    }
    for (auto& worker : workers) worker.join();
}
