
import os
import math
from main import (calculate_sample_count, summarize_windows,
                  calculate_volume_and_cost, read_sensor_data,
                  verify_summaries)

passed = 0
failed = 0


def check(name, expected, actual):
    """Compare two values, print PASS or FAIL, and keep the count."""
    global passed, failed

    if isinstance(expected, (int, float)) and isinstance(actual, (int, float)):
        if isinstance(expected, int) and isinstance(actual, int):
            result = expected == actual
        else:
            result = math.isclose(expected, actual)
    else:
        result = expected == actual

    if result:
        print(f"{name}: expected={expected}, actual={actual} -> PASS")
        passed += 1
    else:
        print(f"{name}: expected={expected}, actual={actual} -> FAIL")
        failed += 1


# TEST 1: Sample count
check("Test 1 - sample count",
      36000, calculate_sample_count(10, 1))


# TEST 2: Normal window summaries
readings = [{"temperature_c": n} for n in range(1, 13)]

summaries = summarize_windows(readings, 1, 6)

expected_2 = [
    {"minimum": 1, "maximum": 6, "mean": 3.5},
    {"minimum": 7, "maximum": 12, "mean": 9.5}
]

check("Test 2 - window summaries", expected_2, summaries)


# TEST 3: Storage volume and cost
results = calculate_volume_and_cost(
    36000, [{}] * 60, [{}] * 6, 4, 12, 1, 10
)

check("Test 3 - raw bytes per run",
      144000, results["raw"]["bytes_run"])

check("Test 3 - raw MB per day",
      3.456, results["raw"]["mb_per_day"])

check("Test 3 - raw daily cost",
      34.56, results["raw"]["cost_per_day"])

check("Test 3 - one-minute bytes",
      720, results["1_min"]["bytes_run"])

check("Test 3 - ten-minute bytes",
      72, results["10_min"]["bytes_run"])


# TEST 4: Boundary window with leftover reading
readings_13 = [{"temperature_c": n} for n in range(1, 14)]

summaries_13 = summarize_windows(readings_13, 1, 6)

check("Test 4 - number of summaries",
      3, len(summaries_13))

check("Test 4 - final minimum",
      13, summaries_13[-1]["minimum"])

check("Test 4 - final maximum",
      13, summaries_13[-1]["maximum"])

check("Test 4 - final mean",
      13, summaries_13[-1]["mean"])


# TEST 5: Invalid window length
try:
    summarize_windows(readings, 1, 0)
    check("Test 5 - zero window length", "ValueError", "No error")
except ValueError:
    check("Test 5 - zero window length", "ValueError", "ValueError")


# TEST 6: Bad data in a CSV file
filename = "test_sensor_data.csv"

csv_content = """time_s,temperature_c
0.0,25.0
0.1,25.1
0.2,abc
0.3,25.3,7
0.4,500
0.5,25.5
0.5,25.6
"""

with open(filename, "w", encoding="utf-8") as file:
    file.write(csv_content)

settings = {
    "min_temperature_c": 0,
    "max_temperature_c": 100
}

clean, rejected = read_sensor_data(filename, settings)

check("Test 6 - clean rows", 3, len(clean))
check("Test 6 - rejected rows", 4, len(rejected))

expected_lines = [4, 5, 6, 8]
actual_lines = [row["line_number"] for row in rejected]

check("Test 6 - rejected line numbers",
      expected_lines, actual_lines)

expected_reasons = [
    "Non-numeric value",
    "Wrong number of columns",
    "Temperature outside allowed range",
    "Time is duplicate or goes backwards"
]

actual_reasons = [row["reason"] for row in rejected]

check("Test 6 - rejection reasons",
      expected_reasons, actual_reasons)

os.remove(filename)


# TEST 7: Verification
readings_12 = [{"temperature_c": n} for n in range(1, 13)]

summary_list = summarize_windows(readings_12, 1, 6)

matching = verify_summaries(
    readings_12, summary_list, summary_list
)

check("Test 7 - matching summaries", [], matching)

changed_summaries = [item.copy() for item in summary_list]
changed_summaries[0]["maximum"] = 99

mismatches = verify_summaries(
    readings_12, changed_summaries, summary_list
)

maximum_found = any("maximum" in message.lower()
                    for message in mismatches)

check("Test 7 - changed maximum", True, maximum_found)


# FINAL TEST COUNT
print()
print(f"Tests passed: {passed} out of {passed + failed}")
print(f"Tests failed: {failed}")
