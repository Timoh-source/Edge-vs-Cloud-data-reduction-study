import csv
import random
import math
import os
import matplotlib.pyplot as plt


SECONDS_PER_HOUR = 3600
HOURS_PER_DAY = 24
BYTES_PER_MB = 1_000_000

SENSOR_DATA_FILE = os.path.join("data", "sensor_data.csv")
REJECTED_ROWS_FILE = os.path.join("data", "rejected_rows.csv")


def read_parameters(filename):
    """
    Read, validate, and convert project settings from a text file.

    The file must contain one key=value setting per line. Blank lines and
    lines beginning with # are ignored. The function checks for malformed
    lines, duplicate or unknown names, missing settings, non-numeric or
    non-finite values, negative values, disallowed zero values, whole-number
    requirements, and a minimum temperature that is not below the maximum.

    Args:
        filename (str): Path to the parameters file.

    Returns:
        dict: All validated settings, converted to their required data types.
    """

    # Each setting has its required data type and whether zero is allowed.
    parameter_rules = {
        "sample_rate_hz": (int, False),
        "duration_hours": (float, False),
        "seed": (int, True),
        "bytes_per_sample": (int, False),
        "bytes_per_summary": (int, False),
        "window_1_min": (int, False),
        "window_10_min": (int, False),
        "price_per_mb": (float, True),
        "base_temperature_c": (float, True),
        "wave_amplitude_c": (float, True),
        "wave_period_s": (float, False),
        "noise_stddev_c": (float, True),
        "min_temperature_c": (float, True),
        "max_temperature_c": (float, False)
    }

    parameters = {}

    # Read the settings file without changing it.
    with open(filename, "r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            line = line.strip()

            # Skip blank lines and comments.
            if not line or line.startswith("#"):
                continue

            if "=" not in line:
                raise ValueError(
                    f"Invalid parameter line {line_number}: {line}"
                )

            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip()

            if not key or not value:
                raise ValueError(
                    f"Parameter name or value is empty on line {line_number}."
                )

            if key in parameters:
                raise ValueError("Duplicate parameter: " + key)

            if key not in parameter_rules:
                raise ValueError("Unknown parameter: " + key)

            try:
                number = float(value)
            except ValueError:
                raise ValueError("Non-numeric value for: " + key)

            if not math.isfinite(number):
                raise ValueError("Invalid number for: " + key)

            parameters[key] = number

    # Check for missing settings.
    for key in parameter_rules:
        if key not in parameters:
            raise ValueError("Missing required parameter: " + key)

    # Validate and convert settings.
    for key, (data_type, zero_allowed) in parameter_rules.items():
        value = parameters[key]

        if value < 0:
            raise ValueError("Negative value is not allowed for: " + key)

        if not zero_allowed and value == 0:
            raise ValueError(key + " must be greater than zero.")

        if data_type == int and not value.is_integer():
            raise ValueError(key + " must be a whole number.")

        parameters[key] = data_type(value)

    # Ensure the configured temperature range is logical.
    if parameters["min_temperature_c"] >= parameters["max_temperature_c"]:
        raise ValueError(
            "Minimum temperature must be less than maximum temperature."
        )

    return parameters


def calculate_sample_count(sample_rate_hz, duration_hours):
    """
    Calculate the number of sensor readings.

    Args:
        sample_rate_hz (int): Readings generated per second.
        duration_hours (float): Simulation duration in hours.

    Returns:
        int: Total number of readings.
    """

    return round(sample_rate_hz * duration_hours * SECONDS_PER_HOUR)


def generate_stream(
    sample_rate_hz,
    duration_hours,
    seed,
    base_temperature_c,
    wave_amplitude_c,
    wave_period_s,
    noise_stddev_c,
    filename
):
    """
    Generate simulated temperature readings and save them to a CSV file.

    The function calculates the required sample count, creates a repeatable
    random temperature stream, and writes time and temperature columns.

    Args:
        sample_rate_hz (int): Readings generated per second (Hz).
        duration_hours (float): Simulation duration in hours.
        seed (int): Random seed for repeatable readings.
        base_temperature_c (float): Average temperature in Celsius.
        wave_amplitude_c (float): Amplitude of the slow temperature change.
        wave_period_s (float): Period of the slow temperature change in seconds.
        noise_stddev_c (float): Standard deviation of random sensor noise.
        filename (str): Destination CSV filename.

    Returns:
        int: Number of sensor readings written.
    """

    if sample_rate_hz <= 0:
        raise ValueError("Sampling rate must be greater than zero.")

    if duration_hours <= 0:
        raise ValueError("Duration must be greater than zero.")

    total_samples = calculate_sample_count(
        sample_rate_hz,
        duration_hours
    )

    # Use a local random generator so the function is reproducible
    # without changing the random state used elsewhere in the program.
    rng = random.Random(seed)

    rows_written = 0

    # Create the output folder if necessary.
    folder = os.path.dirname(filename)
    if folder:
        os.makedirs(folder, exist_ok=True)

    # Write the generated readings.
    with open(filename, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["time_s", "temperature_c"])

        for i in range(total_samples):
            # Keep sufficient timestamp precision for the sample rate.
            time_s = i / sample_rate_hz

            slow_wave = wave_amplitude_c * math.sin(
                2 * math.pi * time_s / wave_period_s
            )

            noise = rng.gauss(0, noise_stddev_c)

            temperature_c = round(
                base_temperature_c + slow_wave + noise, 2
            )

            writer.writerow([time_s, temperature_c])
            rows_written += 1

    return rows_written


def read_sensor_data(filename, parameters):
    """
    Read sensor readings from a CSV file and separate valid and rejected rows.
    Each row is checked for two columns, numeric values, a valid temperature,
    and a time greater than the previous accepted reading.

    Args:
        filename (str): Name of the sensor CSV file.
        parameters (dict): Project settings, including sample rate and limits.

    Returns:
        tuple: clean_rows and rejected_rows lists.
    """

    clean_rows = []
    rejected_rows = []
    previous_time = None

    min_temp = parameters["min_temperature_c"]
    max_temp = parameters["max_temperature_c"]

    with open(filename, "r", newline="") as file:
        reader = csv.reader(file)

        # Check the CSV header.
        header = next(reader, None)
        if header != ["time_s", "temperature_c"]:
            raise ValueError(
                "Invalid or missing CSV header. "
                "Expected: time_s,temperature_c"
            )

        for row in reader:
            line_number = reader.line_num

            # Check that the row has two columns.
            if len(row) != 2:
                rejected_rows.append({
                    "line_number": line_number,
                    "row": row,
                    "reason": "Wrong number of columns"
                })
                continue

            # Convert the time and temperature to numbers.
            try:
                time_s = float(row[0])
                temperature_c = float(row[1])
            except ValueError:
                rejected_rows.append({
                    "line_number": line_number,
                    "row": row,
                    "reason": "Non-numeric value"
                })
                continue

            # Check the temperature range.
            if temperature_c < min_temp or temperature_c > max_temp:
                rejected_rows.append({
                    "line_number": line_number,
                    "row": row,
                    "reason": "Temperature outside allowed range"
                })
                continue

            # Check that time is greater than the previous accepted time.
            if previous_time is not None and time_s <= previous_time:
                rejected_rows.append({
                    "line_number": line_number,
                    "row": row,
                    "reason": "Time is duplicate or goes backwards"
                })
                continue

            clean_rows.append({
                "time_s": time_s,
                "temperature_c": temperature_c
            })
            previous_time = time_s

    return clean_rows, rejected_rows

def summarize_windows(clean_rows, sample_rate_hz, window_seconds):
    """
    Calculate minimum, maximum and mean temperature for each window.

    Args:
        clean_rows (list): Valid sensor readings.
        sample_rate_hz (int): Readings collected per second.
        window_seconds (int): Length of each window in seconds.

    Returns:
        list: Temperature summaries for each window.
    """

    if sample_rate_hz <= 0 or window_seconds <= 0:
        raise ValueError("Sample rate and window length must be positive.")

    # Calculate the number of readings in one window.
    readings_per_window = round(sample_rate_hz * window_seconds)

    summaries = []

    # Move through the clean readings one window at a time.
    for start in range(0, len(clean_rows), readings_per_window):

        window = clean_rows[start:start + readings_per_window]

        # Extract temperatures from the current window.
        temperatures = [
            row["temperature_c"] for row in window
        ]

        # Calculate the three required values.
        minimum = min(temperatures)
        maximum = max(temperatures)
        mean = sum(temperatures) / len(temperatures)

        # Store the results.
        summaries.append({
            "minimum": minimum,
            "maximum": maximum,
            "mean": mean
        })

    return summaries

def calculate_volume_and_cost(
        raw_reading_count,
        summaries_1_min,
        summaries_10_min,
        bytes_per_sample,
        bytes_per_summary,
        duration_hours,
        price_per_mb):
    """
    Calculate daily storage volume and cost for three methods.

    Args:
        raw_reading_count (int): Number of raw readings.
        summaries_1_min (list): One-minute summaries.
        summaries_10_min (list): Ten-minute summaries.
        bytes_per_sample (int): Bytes occupied by one raw reading.
        bytes_per_summary (int): Bytes occupied by one summary.
        duration_hours (float): Duration of the run in hours.
        price_per_mb (float): Storage cost per MB.

    Returns:
        dict: Storage volume and daily cost for each method.
    """

    if duration_hours <= 0:
        raise ValueError("Duration must be greater than zero.")

    # Get the number of records for each method.
    counts = {
        "raw": raw_reading_count,
        "1_min": len(summaries_1_min),
        "10_min": len(summaries_10_min)
    }

    results = {}

    # Calculate storage and cost for each method.
    for method, count in counts.items():

        if method == "raw":
            bytes_per_record = bytes_per_sample
        else:
            bytes_per_record = bytes_per_summary

        bytes_run = count * bytes_per_record

        # Convert the run's storage into a daily estimate.
        bytes_per_day = (bytes_run / duration_hours) * HOURS_PER_DAY

        mb_per_day = bytes_per_day / BYTES_PER_MB

        cost_per_day = mb_per_day * price_per_mb

        results[method] = {
            "bytes_run": bytes_run,
            "bytes_per_day": bytes_per_day,
            "mb_per_day": mb_per_day,
            "cost_per_day": cost_per_day
        }

    return results

def verify_summaries(clean_rows, summaries_1_min, summaries_10_min):
    """
    Check whether the window summaries agree with the raw sensor readings.

    Returns:
        list: Any differences found. An empty list means verification passed.
    """

    temperatures = [row["temperature_c"] for row in clean_rows]

    raw_minimum = min(temperatures)
    raw_maximum = max(temperatures)
    raw_mean = sum(temperatures) / len(temperatures)

    mismatches = []

    # Check both the one-minute and ten-minute summaries.
    summary_groups = {
        "1-minute": summaries_1_min,
        "10-minute": summaries_10_min
    }

    for name, summaries in summary_groups.items():

        summary_minimum = min(item["minimum"] for item in summaries)
        summary_maximum = max(item["maximum"] for item in summaries)

        # All windows have the same number of readings in this project.
        summary_mean = sum(item["mean"] for item in summaries) / len(summaries)

        if raw_minimum != summary_minimum:
            mismatches.append(name + " minimum does not match.")

        if raw_maximum != summary_maximum:
            mismatches.append(name + " maximum does not match.")

        if not math.isclose(raw_mean, summary_mean, rel_tol=1e-9):
            mismatches.append(name + " mean does not match.")

    return mismatches


def write_results_file(
        parameters,
        sample_count,
        clean_count,
        rejected_count,
        summaries_1_min,
        summaries_10_min,
        results,
        mismatches,
        filename):
    """
    Write the project settings, data counts, storage results, savings,
    and verification outcome to a text file.

    Args:
        parameters (dict): Settings read from parameters.txt.
        sample_count (int): Number of raw readings written to the CSV.
        clean_count (int): Number of valid readings.
        rejected_count (int): Number of rejected readings.
        summaries_1_min (list): One-minute summary records.
        summaries_10_min (list): Ten-minute summary records.
        results (dict): Storage volume and cost results.
        mismatches (list): Differences found during verification.
        filename (str): Name of the text file to create.
    """

    with open(filename, "w", encoding="utf-8") as file:

        # 1. Title and settings used.
        file.write("EDGE VS CLOUD DATA REDUCTION STUDY\n")
        file.write("===================================\n\n")
        file.write("SETTINGS USED\n")
        file.write(f"Sample rate: {parameters['sample_rate_hz']} Hz\n")
        file.write(f"Duration: {parameters['duration_hours']} hours\n")
        file.write(f"Bytes per sample: {parameters['bytes_per_sample']} bytes\n")
        file.write(f"Bytes per summary: {parameters['bytes_per_summary']} bytes\n")
        file.write(f"1-minute window: {parameters['window_1_min']} minutes\n")
        file.write(f"10-minute window: {parameters['window_10_min']} minutes\n")
        file.write(f"Price per MB: KSh {parameters['price_per_mb']:.2f}\n\n")

        # 2. Data counts.
        file.write("DATA COUNTS\n")
        file.write(f"Raw readings written: {sample_count:,}\n")
        file.write(f"Clean readings: {clean_count:,}\n")
        file.write(f"Rejected readings: {rejected_count:,}\n")
        file.write(f"1-minute summaries: {len(summaries_1_min):,}\n")
        file.write(f"10-minute summaries: {len(summaries_10_min):,}\n\n")

        # 3. Storage volume and daily cost table.
        file.write("STORAGE VOLUME AND DAILY COST\n")
        file.write(
            f"{'Method':<12}{'Bytes/run (B)':>15}{'Bytes/day (B)':>18}"
            f"{'MB/day (MB)':>14}{'Cost/day (KSh)':>20}\n"
        )
        file.write("-" * 79 + "\n")

        for method, values in results.items():
            file.write(
                f"{method:<12}"
                f"{values['bytes_run']:>15,.0f}"
                f"{values['bytes_per_day']:>18,.0f}"
                f"{values['mb_per_day']:>14.6f}"
                f"{values['cost_per_day']:>20.5f}\n"
            )

        # 4. Calculate savings compared with raw data.
        file.write("\nSAVINGS COMPARED WITH RAW DATA\n")
        raw_bytes_per_day = results["raw"]["bytes_per_day"]

        for method in ["1_min", "10_min"]:
            method_bytes_per_day = results[method]["bytes_per_day"]
            size_factor = raw_bytes_per_day / method_bytes_per_day
            percentage_saved = (
                (raw_bytes_per_day - method_bytes_per_day)
                / raw_bytes_per_day
            ) * 100

            if method == "1_min":
                method_name = "1-minute"
            else:
                method_name = "10-minute"

            file.write(f"\n{method_name} summaries:\n")
            file.write(f"Data is {size_factor:,.2f} times smaller.\n")
            file.write(f"Percentage saved: {percentage_saved:.2f}%\n")

        # 5. Verification result.
        file.write("\nVERIFICATION RESULT\n")
        if not mismatches:
            file.write("Verification passed.\n")
        else:
            file.write("Verification found mismatches:\n")
            for mismatch in mismatches:
                file.write(f"- {mismatch}\n")

        # Assumptions used in the calculations.
        file.write("\nASSUMPTIONS\n")
        file.write("- The measured run is scaled to 24 hours to estimate daily use.\n")
        file.write("- Decimal units are used: 1 KB = 1,000 bytes and 1 MB = 1,000,000 bytes.\n")
        file.write("- Protocol and network overhead are not included.\n")


def plot_daily_volume(results, filename):
    """
    Create and save a chart comparing daily data volume for each method.

    Args:
        results (dict): Storage results from calculate_volume_and_cost.
        filename (str): PNG filename for the chart.

    Returns:
        None
    """

    # Match readable labels with the corresponding result keys.
    method_labels = {
        "raw": "Raw",
        "1_min": "1-minute summaries",
        "10_min": "10-minute summaries"
    }

    labels = []
    values = []

    for method, result in results.items():
        labels.append(method_labels[method])
        values.append(result["mb_per_day"])

    # Draw the bars and use a logarithmic scale to show the size differences.
    bars = plt.bar(labels, values)
    plt.yscale("log")

    plt.title("Daily data volume by transmission method")
    plt.xlabel("Transmission method")
    plt.ylabel("Data per day (MB, log scale)")

    # Show each exact value so the smaller bars remain easy to read.
    value_labels = [f"{value:.6g}" for value in values]
    plt.bar_label(bars, labels=value_labels, padding=3)

    plt.tight_layout()
    plt.savefig(filename)
    plt.close()


def write_rejected_rows(rejected_rows, filename):
    """
    Write rejected sensor readings and their reasons to a CSV file.

    Args:
        rejected_rows (list): Rejected rows with their line numbers and reasons.
        filename (str): Path of the CSV file to create.
    """

    with open(filename, "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["line_number", "row", "reason"])

        for rejected in rejected_rows:
            writer.writerow([
                rejected["line_number"],
                rejected["row"],
                rejected["reason"]
            ])


def main():
    """Read settings, generate the sensor stream, and report the result."""

    try:
        parameters = read_parameters("parameters.txt")

        expected_count = calculate_sample_count(
            parameters["sample_rate_hz"],
            parameters["duration_hours"]
        )

        sample_count = generate_stream(
            sample_rate_hz=parameters["sample_rate_hz"],
            duration_hours=parameters["duration_hours"],
            seed=parameters["seed"],
            base_temperature_c=parameters["base_temperature_c"],
            wave_amplitude_c=parameters["wave_amplitude_c"],
            wave_period_s=parameters["wave_period_s"],
            noise_stddev_c=parameters["noise_stddev_c"],
            filename=SENSOR_DATA_FILE
        )

        print("Sensor stream generated successfully.")
        print("Total readings written:", sample_count)
        print("Expected readings:", expected_count)

        # Read the generated data and report valid and rejected readings.
        clean_rows, rejected_rows = read_sensor_data(
            SENSOR_DATA_FILE, parameters
        )

        print("Clean readings:", len(clean_rows))
        print("Rejected readings:", len(rejected_rows))

        # Save rejected readings in a separate CSV file.
        write_rejected_rows(rejected_rows, REJECTED_ROWS_FILE)

        # Create one-minute and ten-minute summaries.
        summaries_1_min = summarize_windows(
            clean_rows,
            parameters["sample_rate_hz"],
            parameters["window_1_min"] * 60
        )

        summaries_10_min = summarize_windows(
            clean_rows,
            parameters["sample_rate_hz"],
            parameters["window_10_min"] * 60
        )

        print("One-minute summaries:", len(summaries_1_min))
        print("Ten-minute summaries:", len(summaries_10_min))

        # Calculate storage volume and daily cost.
        results = calculate_volume_and_cost(
            len(clean_rows),
            summaries_1_min,
            summaries_10_min,
            parameters["bytes_per_sample"],
            parameters["bytes_per_summary"],
            parameters["duration_hours"],
            parameters["price_per_mb"]
        )

        # Print the storage and cost results for each method.
        for method, values in results.items():
            print("\nMethod:", method)
            print("Bytes for this run:", values["bytes_run"])
            print("Bytes per day:", values["bytes_per_day"])
            print("MB per day:", values["mb_per_day"])
            print("Cost per day:", values["cost_per_day"])

        # Check whether the summaries match the raw sensor data.
        mismatches = verify_summaries(
            clean_rows,
            summaries_1_min,
            summaries_10_min
        )

        if not mismatches:
            print("Verification passed.")
        else:
            print("Verification found mismatches:")
            for mismatch in mismatches:
                print("-", mismatch)

        # Write the project results to a text file.
        write_results_file(
            parameters,
            sample_count,
            len(clean_rows),
            len(rejected_rows),
            summaries_1_min,
            summaries_10_min,
            results,
            mismatches,
            "results.txt"
        )

        print("Results saved to results.txt.")

        # Save the daily data volume chart in the project folder.
        plot_daily_volume(results, "daily_data_volume.png")
        print("Plot saved to daily_data_volume.png")

    except (OSError, ValueError, csv.Error) as error:
        print("Program could not complete.")
        print("Error:", error)


if __name__ == "__main__":
    main()
