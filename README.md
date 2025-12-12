# Solis Data Tools

This project contains a set of tools designed to scrape, store, and aggregate solar energy data from the Solis Cloud platform.

## Project Structure

- `chrome-scraper/`: A Chrome Extension to intercept and download raw data from the Solis Cloud web interface.
- `convert.py`: A Python script to process, aggregate, and convert the raw data into CSV format.
- `raw/`: Directory where raw data files are stored (managed by the Python script).

## Chrome Scraper Extension

The Chrome extension attaches a debugger to the Solis Cloud tab to intercept network requests specifically for inverter chart data.

### Installation

1.  Open Google Chrome and navigate to `chrome://extensions/`.
2.  Enable **Developer mode** in the top right corner.
3.  Click **Load unpacked**.
4.  Select the `chrome-scraper` folder from this project.

### Usage

1.  Navigate to Solis Cloud and log in.
2.  Open the specific plant or inverter view you wish to scrape.
3.  Click the **Solar Data Grabber** extension icon in the toolbar.
4.  Click the **Attach** button.
    -   *Status should change to "Attached to tab..."*
5.  Interact with the Solis Cloud page (e.g., select a specific day on the chart).
6.  When the chart data loads, the extension detects the `inverterChartCompare` network request.
7.  The response body is automatically downloaded as a `.json` file (e.g., `2023-10-27.json`).

## Data Converter (Python)

The `convert.py` script helps manage the raw data files and aggregates them into a readable CSV format.

### Prerequisites

-   Python 3

### Workflow

1.  **Prepare Data**:
    -   Move the downloaded JSON files from the Chrome extension to the `raw/` directory.
    -   *Note: The aggregation logic in `convert.py` currently reads files using `gzip.open`. Ensure your files are compressed (e.g., `.json.gz`) or modify the script to read plain text.*

2.  **Run the Script**:
    ```bash
    python3 convert.py
    ```

3.  **Menu Options**:
    -   **(1) Create placeholder files**: Generates empty placeholder files for a specified date range in the `raw/` directory.
    -   **(2) Aggregate data**:
        -   Prompts for a file pattern (glob), e.g., `*.json.gz`.
        -   Processes the data to calculate hourly kWh metrics for generation, grid usage, and battery activity.
        -   Outputs the result to `aggregated.csv`.

## Output Format

The `aggregated.csv` file contains hourly summaries including:
-   Power Usage and Generation (kWh)
-   Grid Import/Export (kWh)
-   Battery Charging/Discharging (kWh) and Average SoC %