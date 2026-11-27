
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates


# ==========================================
# PROJECT CONFIGURATION
# ==========================================

PROJECT_DIR = Path(__file__).resolve().parents[1]

CSV_PATH = PROJECT_DIR / "results" / "people_count.csv"
OUTPUT_PATH = PROJECT_DIR / "results" / "people_count_over_time.png"


# ==========================================
# MAIN
# ==========================================

def main():

    if not CSV_PATH.exists():
        print("CSV file not found.")
        return

    # Load all processed image records
    df = pd.read_csv(CSV_PATH)

    if df.empty:
        print("No data available.")
        return

    # Check required columns
    required_columns = [
        "capture_datetime",
        "people_count"
    ]

    missing_columns = [
        column for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        print(f"Missing CSV columns: {missing_columns}")
        return

    # Convert timestamps
    df["capture_datetime"] = pd.to_datetime(
        df["capture_datetime"],
        errors="coerce"
    )

    # Convert people count to numeric
    df["people_count"] = pd.to_numeric(
        df["people_count"],
        errors="coerce"
    )

    # Remove invalid records
    df = df.dropna(
        subset=["capture_datetime", "people_count"]
    ).copy()

    if df.empty:
        print("No valid data available.")
        return

    # Sort chronologically
    df = df.sort_values("capture_datetime")

    # ======================================
    # RAW DATA INFORMATION
    # ======================================

    total_images = len(df)

    start_date = df["capture_datetime"].min()
    end_date = df["capture_datetime"].max()

    # ======================================
    # AGGREGATION: AVERAGE PER MINUTE
    # ======================================

    df = df.set_index("capture_datetime")

    # Calculate average people count for each minute
    minute_data = df["people_count"].resample("1min").mean()

    # Remove empty minutes
    minute_data = minute_data.dropna()

    if minute_data.empty:
        print("No aggregated data available.")
        return

    average_people = df["people_count"].mean()
    max_people = df["people_count"].max()
    min_people = df["people_count"].min()

    # ======================================
    # CREATE GRAPH
    # ======================================

    fig, ax = plt.subplots(figsize=(15, 7))

    ax.plot(
        minute_data.index,
        minute_data.values,
        marker="o",
        markersize=5,
        linewidth=2,
        label="Average People per Minute"
    )

    # ======================================
    # DATE AND TIME AXIS
    # ======================================

    ax.xaxis.set_major_formatter(
        mdates.DateFormatter("%Y-%m-%d\n%H:%M")
    )

    ax.xaxis.set_major_locator(
        mdates.AutoDateLocator(
            minticks=5,
            maxticks=12
        )
    )

    # ======================================
    # TITLES AND LABELS
    # ======================================

    ax.set_title(
        "Smart Lighting System - Average People Count per Minute",
        fontsize=14,
        fontweight="bold",
        pad=20
    )

    ax.set_xlabel(
        "Capture Date and Time",
        fontsize=11
    )

    ax.set_ylabel(
        "Average Number of Detected People",
        fontsize=11
    )

    ax.grid(
        True,
        linestyle="--",
        alpha=0.4
    )

    ax.legend()

    ax.set_ylim(bottom=0)

    # ======================================
    # STATISTICAL INFORMATION
    # ======================================

    information = (
        f"Processed images: {total_images}\n"
        f"Time range: {start_date:%Y-%m-%d %H:%M:%S} "
        f"to {end_date:%Y-%m-%d %H:%M:%S}\n"
        f"Average people/image: {average_people:.2f}\n"
        f"Maximum people detected: {int(max_people)}\n"
        f"Minimum people detected: {int(min_people)}\n"
        f"Minutes represented: {len(minute_data)}"
    )

    fig.text(
        0.12,
        0.02,
        information,
        fontsize=9,
        verticalalignment="bottom"
    )

    plt.xticks(
        rotation=35,
        ha="right"
    )

    plt.tight_layout(
        rect=[0, 0.19, 1, 1]
    )

    # ======================================
    # SAVE GRAPH
    # ======================================

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    fig.savefig(
        OUTPUT_PATH,
        dpi=300,
        bbox_inches="tight"
    )

    # ======================================
    # TERMINAL SUMMARY
    # ======================================

    print("\n========== VISUALIZATION SUMMARY ==========")
    print(f"Processed images: {total_images}")
    print(f"Aggregated time intervals: {len(minute_data)}")
    print(f"Start date: {start_date:%Y-%m-%d %H:%M:%S}")
    print(f"End date: {end_date:%Y-%m-%d %H:%M:%S}")
    print(f"Average people/image: {average_people:.2f}")
    print(f"Maximum people detected: {int(max_people)}")
    print(f"Minimum people detected: {int(min_people)}")
    print(f"Graph saved at: {OUTPUT_PATH}")
    print("===========================================\n")

    plt.show()
    plt.close(fig)


# ==========================================
# ENTRY POINT
# ==========================================

if __name__ == "__main__":
    main()
