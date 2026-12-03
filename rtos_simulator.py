import csv
import statistics
from pathlib import Path

OUTPUT = Path("results")
OUTPUT.mkdir(exist_ok=True)

SIMULATION_TIME_MS = 10_000


def simulate(tasks, scenario_name):
    active_jobs = []
    all_jobs = []
    next_job_id = 0

    for t in range(SIMULATION_TIME_MS):
        # 1. Release periodic jobs
        for task in tasks:
            if t % task["period"] == 0:
                job = {
                    "job_id": next_job_id,
                    "task": task["name"],
                    "priority": task["priority"],
                    "release": t,
                    "deadline": t + task["period"],
                    "remaining": task["execution"],
                    "completion": None,
                    "deadline_miss": False,
                }
                next_job_id += 1
                active_jobs.append(job)
                all_jobs.append(job)

        # 2. Mark jobs that have passed their deadlines
        for job in active_jobs:
            if t >= job["deadline"] and job["remaining"] > 0:
                job["deadline_miss"] = True

        # 3. Select the highest-priority ready job
        if active_jobs:
            running = min(
                active_jobs,
                key=lambda job: (job["priority"], job["release"])
            )

            # Execute for one simulated millisecond
            running["remaining"] -= 1

            # 4. Record completion
            if running["remaining"] == 0:
                running["completion"] = t + 1
                active_jobs.remove(running)

    # Jobs still running when the simulation ends are incomplete
    for job in active_jobs:
        job["deadline_miss"] = True

    rows = []
    for job in all_jobs:
        completed = job["completion"] is not None

        rows.append({
            "scenario": scenario_name,
            "job_id": job["job_id"],
            "task": job["task"],
            "priority": job["priority"],
            "release_ms": job["release"],
            "deadline_ms": job["deadline"],
            "completion_ms": job["completion"],
            "response_time_ms": (
                job["completion"] - job["release"]
                if completed else None
            ),
            "deadline_miss": job["deadline_miss"],
            "completed": completed,
        })

    return rows


# Smaller priority number = higher priority.
scenarios = {
    "baseline": [
        {"name": "Sensor", "period": 20, "execution": 3, "priority": 1},
        {"name": "Process", "period": 50, "execution": 8, "priority": 2},
        {"name": "Transmit", "period": 100, "execution": 15, "priority": 3},
    ],
    "moderate_load": [
        {"name": "Sensor", "period": 20, "execution": 5, "priority": 1},
        {"name": "Process", "period": 50, "execution": 15, "priority": 2},
        {"name": "Transmit", "period": 100, "execution": 25, "priority": 3},
    ],
    "high_load": [
        {"name": "Sensor", "period": 20, "execution": 8, "priority": 1},
        {"name": "Process", "period": 50, "execution": 20, "priority": 2},
        {"name": "Transmit", "period": 100, "execution": 40, "priority": 3},
    ],
}


def summarize(rows):
    completed = [
        row for row in rows
        if row["completed"]
    ]

    response_times = [
        row["response_time_ms"] for row in completed
    ]

    total = len(rows)
    misses = sum(row["deadline_miss"] for row in rows)

    return {
        "jobs": total,
        "completed_jobs": len(completed),
        "average_response_ms": (
            statistics.mean(response_times) if response_times else None
        ),
        "maximum_response_ms": (
            max(response_times) if response_times else None
        ),
        "response_stddev_ms": (
            statistics.pstdev(response_times)
            if len(response_times) > 1 else 0
        ),
        "deadline_miss_rate_percent": (
            100 * misses / total if total else 0
        ),
    }


all_rows = []
summary_rows = []

for name, tasks in scenarios.items():
    rows = simulate(tasks, name)
    all_rows.extend(rows)

    summary = summarize(rows)
    summary["scenario"] = name
    summary_rows.append(summary)

with open(OUTPUT / "job_results.csv", "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=all_rows[0].keys())
    writer.writeheader()
    writer.writerows(all_rows)

with open(OUTPUT / "summary.csv", "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=summary_rows[0].keys())
    writer.writeheader()
    writer.writerows(summary_rows)

print("Experiment completed.")
for row in summary_rows:
    print(row)

print("\nSaved results to:")
print(OUTPUT / "job_results.csv")
print(OUTPUT / "summary.csv")