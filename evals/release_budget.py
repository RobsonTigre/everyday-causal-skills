"""Release planning and bounded execution."""
import heapq
import math


def _jobs(ledger, seconds_by_case):
    jobs = {}
    for name, case in ledger["cases"].items():
        if case["status"] == "done":
            continue
        count = sum(slot["status"] != "done" for slot in case["slots"])
        seconds = seconds_by_case.get(name)
        if count and (seconds is None or seconds <= 0 or not math.isfinite(seconds)):
            jobs[name] = math.inf  # An explicit override schedules unknowns first.
        else:
            jobs[name] = count * seconds if count else 0
    return jobs


def launch_order(ledger, seconds_by_case):
    jobs = _jobs(ledger, seconds_by_case)
    return sorted(jobs, key=jobs.get, reverse=True)


def estimate_seconds(ledger, seconds_by_case, workers):
    """Schedule whole cases longest first, allowing 15% for overhead."""
    loads = [0.0] * workers
    for seconds in sorted(_jobs(ledger, seconds_by_case).values(), reverse=True):
        if not math.isfinite(seconds):
            return None
        heapq.heapreplace(loads, loads[0] + seconds)
    return max(loads) * 1.15


DEFAULT_SECONDS = 2 * 60 * 60
RESERVE_SECONDS = 10  # Allow the process group to shut down and checkpoint.


def refusal(estimate, budget_seconds=DEFAULT_SECONDS, *, override=False):
    if override:
        return None
    if estimate is None:
        return "Release cost is unknown for one or more pending cases."
    if estimate > budget_seconds - RESERVE_SECONDS:
        return "Estimated work plus shutdown time exceeds the release budget."


if __name__ == "__main__":
    import signal

    import runner

    # Let the transport's finally block interrupt Codex in its separate process group.
    def stop_runner(signum, frame):
        raise SystemExit(128 + signum)

    signal.signal(signal.SIGTERM, stop_runner)
    runner.main()
