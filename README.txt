MP030: EDGE VS CLOUD DATA REDUCTION STUDY

AUTHOR: Makokha Timothy Nyangera
REGISTRATION NUMBER: FEE3/7062/2026


1. WHAT THE PROGRAM DOES
This program simulates temperature readings from a sensor operating at 10 readings per second for one hour.
It compares sending every raw reading with sending summaries containing the minimum, maximum and mean temperatures.
It calculates daily data volumes and costs, verifies the summaries against the original readings and produces a graph.


2. REQUIREMENTS
The program was developed and tested using:

    Python 3.15.2
    Matplotlib 3.11.2

Install Matplotlib using:

    pip install matplotlib

No other packages are required. The remaining functionality uses Python's standard library.


3. FILES IN THIS FOLDER
main.py - Contains the main program and project functions.
parameters.txt - Contains the settings used by the program.
test_main.py - Contains the automated tests for the program.
data - Stores generated sensor readings and rejected rows.


4. HOW TO RUN

(a.) Open the project folder.
(b.) Open a terminal in that folder.
(c.) Run the program using:

    python main.py

On Windows, if python is not recognised, use:
    py main.py

IMPORTANT: The parameters.txt file must be in the same folder as main.py.


5. WHAT YOU SHOULD SEE
With the default settings, the program should display:

    Total readings written: 36000
    Clean readings: 36000
    Rejected readings: 0
    One-minute summaries: 60
    Ten-minute summaries: 6
    Verification passed.

These results show that all generated readings were accepted and the summaries passed verification.


6. OUTPUT FILES AND WHERE THEY APPEAR
The program creates the following output files:

(a.) data\sensor_data.csv - Contains the generated sensor readings.

(b.) data\rejected_rows.csv - Contains rejected readings.
When no readings are rejected, it contains only the header line.

(c.) results.txt - Contains the calculated results and data-volume comparisons.
It is created in the main project folder, next to main.py.

(d.) daily_data_volume.png - Contains a graph comparing daily data volumes.
It is also created in the main project folder, next to main.py.


7. SETTINGS
All program settings are stored in parameters.txt using the name=value format.

sample_rate_hz - Number of sensor readings per second (Hz).
duration_hours - Simulation duration (hours).
seed - Random seed used to generate repeatable data (no unit).
bytes_per_sample - Storage size of one raw reading (bytes).
bytes_per_summary - Storage size of one summary record (bytes).
window_1_min - Length of the first summary window (minutes).
window_10_min - Length of the second summary window (minutes).
price_per_mb - Cost of transferring one megabyte (KSh per MB).
base_temperature_c - Average temperature around which readings vary (°C).
wave_amplitude_c - Size of the temperature variation (°C).
wave_period_s - Period of the temperature variation (seconds).
noise_stddev_c - Standard deviation of random temperature noise (°C).
min_temperature_c - Minimum accepted temperature (°C).
max_temperature_c - Maximum accepted temperature (°C).

Change the values in parameters.txt to adjust the simulation. 
The setting keys cannot be renamed because the program uses these exact names.


8. HOW TO RUN THE TESTS

Once test_main.py is in the project folder, open a terminal in that folder and run:

    python test_main.py

On Windows, if python is not recognised, use:

    py test_main.py


9. DATA SOURCE AND LIMITS
(a.) The sensor readings are synthetic and are generated using random seed 42.
No real people or personal data are involved.

(b.) The price of KSh 10 per MB is an assumed value, not a real network tariff.

(c.) The simulation runs for one hour and the results are multiplied by 24 
to estimate the data volume and cost for a whole day.

(d.) The calculations do not include the extra data that network protocols add when messages are sent,
known as protocol overhead.

(e.) Running the program again overwrites the previously generated output files.