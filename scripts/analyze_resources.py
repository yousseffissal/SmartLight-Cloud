
from pathlib import Path

import pandas as pd


# ==================================================
# PROJECT PATHS
# ==================================================

PROJECT_DIR = Path(__file__).resolve().parents[1]
RESULTS_DIR = PROJECT_DIR / "results"

RESOURCE_FILE = RESULTS_DIR / "resource_usage.csv"
PEOPLE_FILE = RESULTS_DIR / "people_count.csv"
SUMMARY_FILE = RESULTS_DIR / "resource_summary.csv"
SUMMARY_TEXT_FILE = RESULTS_DIR / "resource_summary.txt"


# ==================================================
# REQUIRED COLUMNS
# ==================================================

RESOURCE_COLUMNS = [
    "timestamp",
    "process_name",
    "pid",
    "process_cpu_percent",
    "process_ram_mb",
    "system_cpu_percent",
    "system_ram_mb",
    "system_ram_percent",
    "network_received_mb",
    "network_sent_mb",
    "download_speed_mbps",
    "upload_speed_mbps",
    "elapsed_seconds"
]

PEOPLE_COLUMNS = [
    "image_name",
    "capture_datetime",
    "people_count",
    "processing_time_seconds",
    "round_trip_time_seconds"
]


# ==================================================
# GENERAL HELPERS
# ==================================================

def load_csv(file_path, required_columns):

    if not file_path.exists():
        raise FileNotFoundError(
            f"Required file not found:\n{file_path}"
        )

    try:
        df = pd.read_csv(file_path)
    except pd.errors.EmptyDataError as error:
        raise ValueError(
            f"The file is empty:\n{file_path}"
        ) from error

    if df.empty:
        raise ValueError(
            f"The file is empty:\n{file_path}"
        )

    missing = [
        column for column in required_columns
        if column not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing columns in {file_path.name}: {missing}"
        )

    return df


def clean_numeric_columns(df, columns):

    for column in columns:

        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

    return df


def calculate_statistics(series):

    series = pd.to_numeric(
        series,
        errors="coerce"
    ).dropna()

    if series.empty:

        return {
            "average": None,
            "maximum": None,
            "minimum": None
        }

    return {
        "average": round(float(series.mean()), 3),
        "maximum": round(float(series.max()), 3),
        "minimum": round(float(series.min()), 3)
    }


def safe_value(value):

    if value is None:
        return "N/A"

    try:

        if pd.isna(value):
            return "N/A"

    except (TypeError, ValueError):
        pass

    if isinstance(value, (int, float)):
        return round(float(value), 3)

    return value


# ==================================================
# LOAD AND CLEAN RESOURCE DATA
# ==================================================

def prepare_resource_data():

    df = load_csv(
        RESOURCE_FILE,
        RESOURCE_COLUMNS
    )

    numeric_columns = [
        "pid",
        "process_cpu_percent",
        "process_ram_mb",
        "system_cpu_percent",
        "system_ram_mb",
        "system_ram_percent",
        "network_received_mb",
        "network_sent_mb",
        "download_speed_mbps",
        "upload_speed_mbps",
        "elapsed_seconds"
    ]

    df = clean_numeric_columns(
        df,
        numeric_columns
    )

    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        errors="coerce",
        utc=True
    )

    df = df.dropna(
        subset=[
            "timestamp",
            "process_cpu_percent",
            "process_ram_mb",
            "system_cpu_percent",
            "system_ram_mb"
        ]
    )

    if df.empty:
        raise ValueError(
            "No valid resource measurements were found."
        )

    return df.sort_values("timestamp").reset_index(drop=True)


# ==================================================
# LOAD AND CLEAN PEOPLE DATA
# ==================================================

def prepare_people_data():

    df = load_csv(
        PEOPLE_FILE,
        PEOPLE_COLUMNS
    )

    # Older single-camera records may not contain camera_id.
    # In that case, they belong to the only configured camera.

    if "camera_id" not in df.columns:

        df["camera_id"] = "camera_01"

    numeric_columns = [
        "people_count",
        "processing_time_seconds",
        "round_trip_time_seconds"
    ]

    df = clean_numeric_columns(
        df,
        numeric_columns
    )

    df["capture_datetime"] = pd.to_datetime(
        df["capture_datetime"],
        errors="coerce",
        utc=True
    )

    df = df.dropna(
        subset=[
            "camera_id",
            "capture_datetime",
            "people_count",
            "processing_time_seconds",
            "round_trip_time_seconds"
        ]
    )

    if df.empty:
        raise ValueError(
            "No valid image processing records were found."
        )

    df["camera_id"] = df["camera_id"].astype(str)

    return df.sort_values(
        "capture_datetime"
    ).reset_index(drop=True)


# ==================================================
# SUMMARY ROW HELPER
# ==================================================

def add_row(
    rows,
    section,
    camera_id,
    metric,
    value,
    unit="",
    note=""
):

    rows.append({

        "section": section,

        "camera_id": camera_id,

        "metric": metric,

        "value": safe_value(value),

        "unit": unit,

        "note": note

    })


def format_summary_value(row):

    value = safe_value(row["value"])
    unit = safe_value(row["unit"])
    note = safe_value(row["note"])

    if isinstance(value, (int, float)) and float(value).is_integer():
        formatted_value = str(int(value))
    else:
        formatted_value = str(value)

    if unit != "N/A" and str(unit):
        formatted_value += f" {unit}"

    if note != "N/A" and str(note):
        formatted_value += f" ({note})"

    return f"{row['metric']:<42} : {formatted_value}"


# ==================================================
# CAMERA PERFORMANCE ANALYSIS
# ==================================================

def analyze_camera(camera_id, group, rows):

    group = group.sort_values(
        "capture_datetime"
    ).copy()

    frame_count = len(group)

    people_stats = calculate_statistics(
        group["people_count"]
    )

    processing_stats = calculate_statistics(
        group["processing_time_seconds"]
    )

    round_trip_stats = calculate_statistics(
        group["round_trip_time_seconds"]
    )

    start_time = group["capture_datetime"].min()
    end_time = group["capture_datetime"].max()

    duration_seconds = (
        end_time - start_time
    ).total_seconds()

    if duration_seconds > 0:

        frames_per_minute = (
            frame_count / duration_seconds
        ) * 60

    else:
        frames_per_minute = None

    # ----------------------------------------------
    # GENERAL CAMERA INFORMATION
    # ----------------------------------------------

    add_row(
        rows,
        "CAMERA",
        camera_id,
        "Processed frames",
        frame_count,
        "frames"
    )

    add_row(
        rows,
        "CAMERA",
        camera_id,
        "Total detected person instances",
        group["people_count"].sum(),
        "detections",
        "Sum across processed frames; not unique individuals."
    )

    add_row(
        rows,
        "CAMERA",
        camera_id,
        "Average people per frame",
        people_stats["average"],
        "people"
    )

    add_row(
        rows,
        "CAMERA",
        camera_id,
        "Maximum people in one frame",
        people_stats["maximum"],
        "people"
    )

    add_row(
        rows,
        "CAMERA",
        camera_id,
        "Minimum people in one frame",
        people_stats["minimum"],
        "people"
    )

    # ----------------------------------------------
    # AZURE VISION PROCESSING TIME
    # ----------------------------------------------

    add_row(
        rows,
        "CAMERA",
        camera_id,
        "Average Azure Vision processing time",
        processing_stats["average"],
        "seconds"
    )

    add_row(
        rows,
        "CAMERA",
        camera_id,
        "Maximum Azure Vision processing time",
        processing_stats["maximum"],
        "seconds"
    )

    add_row(
        rows,
        "CAMERA",
        camera_id,
        "Minimum Azure Vision processing time",
        processing_stats["minimum"],
        "seconds"
    )

    # ----------------------------------------------
    # CLIENT-SERVER PERFORMANCE
    # ----------------------------------------------

    add_row(
        rows,
        "CAMERA",
        camera_id,
        "Average round trip time",
        round_trip_stats["average"],
        "seconds"
    )

    add_row(
        rows,
        "CAMERA",
        camera_id,
        "Maximum round trip time",
        round_trip_stats["maximum"],
        "seconds"
    )

    add_row(
        rows,
        "CAMERA",
        camera_id,
        "Minimum round trip time",
        round_trip_stats["minimum"],
        "seconds"
    )

    # ----------------------------------------------
    # CAMERA ACTIVITY
    # ----------------------------------------------

    add_row(
        rows,
        "CAMERA",
        camera_id,
        "Capture start",
        start_time.isoformat(),
        "datetime"
    )

    add_row(
        rows,
        "CAMERA",
        camera_id,
        "Capture end",
        end_time.isoformat(),
        "datetime"
    )

    add_row(
        rows,
        "CAMERA",
        camera_id,
        "Capture duration",
        duration_seconds,
        "seconds"
    )

    add_row(
        rows,
        "CAMERA",
        camera_id,
        "Processing throughput",
        frames_per_minute,
        "frames/minute"
    )


# ==================================================
# OVERALL PROCESSING ANALYSIS
# ==================================================

def analyze_overall_processing(df, rows):

    df = df.sort_values(
        "capture_datetime"
    ).copy()

    frame_count = len(df)

    camera_count = df["camera_id"].nunique()

    people_stats = calculate_statistics(
        df["people_count"]
    )

    processing_stats = calculate_statistics(
        df["processing_time_seconds"]
    )

    round_trip_stats = calculate_statistics(
        df["round_trip_time_seconds"]
    )

    start_time = df["capture_datetime"].min()
    end_time = df["capture_datetime"].max()

    duration_seconds = (
        end_time - start_time
    ).total_seconds()

    if duration_seconds > 0:

        frames_per_minute = (
            frame_count / duration_seconds
        ) * 60

    else:
        frames_per_minute = None

    # ----------------------------------------------
    # GENERAL INFORMATION
    # ----------------------------------------------

    add_row(
        rows,
        "OVERALL_PROCESSING",
        "ALL",
        "Number of active cameras with results",
        camera_count,
        "cameras"
    )

    add_row(
        rows,
        "OVERALL_PROCESSING",
        "ALL",
        "Total processed frames",
        frame_count,
        "frames"
    )

    add_row(
        rows,
        "OVERALL_PROCESSING",
        "ALL",
        "Total detected person instances",
        df["people_count"].sum(),
        "detections",
        "Sum across frames; not unique individuals."
    )

    add_row(
        rows,
        "OVERALL_PROCESSING",
        "ALL",
        "Average people per frame",
        people_stats["average"],
        "people"
    )

    add_row(
        rows,
        "OVERALL_PROCESSING",
        "ALL",
        "Maximum people in one frame",
        people_stats["maximum"],
        "people"
    )

    # ----------------------------------------------
    # PROCESSING TIME
    # ----------------------------------------------

    add_row(
        rows,
        "OVERALL_PROCESSING",
        "ALL",
        "Average Azure Vision processing time",
        processing_stats["average"],
        "seconds"
    )

    add_row(
        rows,
        "OVERALL_PROCESSING",
        "ALL",
        "Maximum Azure Vision processing time",
        processing_stats["maximum"],
        "seconds"
    )

    add_row(
        rows,
        "OVERALL_PROCESSING",
        "ALL",
        "Minimum Azure Vision processing time",
        processing_stats["minimum"],
        "seconds"
    )

    # ----------------------------------------------
    # ROUND TRIP TIME
    # ----------------------------------------------

    add_row(
        rows,
        "OVERALL_PROCESSING",
        "ALL",
        "Average round trip time",
        round_trip_stats["average"],
        "seconds"
    )

    add_row(
        rows,
        "OVERALL_PROCESSING",
        "ALL",
        "Maximum round trip time",
        round_trip_stats["maximum"],
        "seconds"
    )

    add_row(
        rows,
        "OVERALL_PROCESSING",
        "ALL",
        "Minimum round trip time",
        round_trip_stats["minimum"],
        "seconds"
    )

    # ----------------------------------------------
    # GLOBAL ACTIVITY
    # ----------------------------------------------

    add_row(
        rows,
        "OVERALL_PROCESSING",
        "ALL",
        "Processing start",
        start_time.isoformat(),
        "datetime"
    )

    add_row(
        rows,
        "OVERALL_PROCESSING",
        "ALL",
        "Processing end",
        end_time.isoformat(),
        "datetime"
    )

    add_row(
        rows,
        "OVERALL_PROCESSING",
        "ALL",
        "Total experiment duration",
        duration_seconds,
        "seconds"
    )

    add_row(
        rows,
        "OVERALL_PROCESSING",
        "ALL",
        "Overall processing throughput",
        frames_per_minute,
        "frames/minute"
    )


# ==================================================
# NETWORK ANALYSIS
# ==================================================

def calculate_network_total(series):

    values = pd.to_numeric(
        series,
        errors="coerce"
    ).dropna()

    if len(values) < 2:
        return None

    differences = values.diff().dropna()

    # Network counters are cumulative.
    # Ignore negative differences caused by counter resets.

    positive_differences = differences[
        differences >= 0
    ]

    return round(
        float(positive_differences.sum()),
        3
    )


# ==================================================
# OVERALL RESOURCE ANALYSIS
# ==================================================

def analyze_overall_resources(df, rows):

    df = df.sort_values(
        "timestamp"
    ).copy()

    # ----------------------------------------------
    # GENERAL MONITORING INFORMATION
    # ----------------------------------------------

    monitoring_duration = (
        df["timestamp"].max() - df["timestamp"].min()
    ).total_seconds()

    add_row(
        rows,
        "OVERALL_RESOURCES",
        "SERVER",
        "Total resource measurements",
        len(df),
        "samples"
    )

    add_row(
        rows,
        "OVERALL_RESOURCES",
        "SERVER",
        "Monitoring duration",
        monitoring_duration,
        "seconds"
    )

    # ----------------------------------------------
    # SLS PROCESS CPU
    # ----------------------------------------------

    process_cpu = calculate_statistics(
        df["process_cpu_percent"]
    )

    add_row(
        rows,
        "OVERALL_RESOURCES",
        "SERVER",
        "Average process CPU",
        process_cpu["average"],
        "%"
    )

    add_row(
        rows,
        "OVERALL_RESOURCES",
        "SERVER",
        "Maximum process CPU",
        process_cpu["maximum"],
        "%"
    )

    # ----------------------------------------------
    # SLS PROCESS RAM
    # ----------------------------------------------

    process_ram = calculate_statistics(
        df["process_ram_mb"]
    )

    add_row(
        rows,
        "OVERALL_RESOURCES",
        "SERVER",
        "Average process RAM",
        process_ram["average"],
        "MB"
    )

    add_row(
        rows,
        "OVERALL_RESOURCES",
        "SERVER",
        "Maximum process RAM",
        process_ram["maximum"],
        "MB"
    )

    add_row(
        rows,
        "OVERALL_RESOURCES",
        "SERVER",
        "Minimum process RAM",
        process_ram["minimum"],
        "MB"
    )

    # ----------------------------------------------
    # AZURE VM CPU
    # ----------------------------------------------

    system_cpu = calculate_statistics(
        df["system_cpu_percent"]
    )

    add_row(
        rows,
        "OVERALL_RESOURCES",
        "SERVER",
        "Average system CPU",
        system_cpu["average"],
        "%"
    )

    add_row(
        rows,
        "OVERALL_RESOURCES",
        "SERVER",
        "Maximum system CPU",
        system_cpu["maximum"],
        "%"
    )

    # ----------------------------------------------
    # AZURE VM RAM
    # ----------------------------------------------

    system_ram = calculate_statistics(
        df["system_ram_mb"]
    )

    system_ram_percent = calculate_statistics(
        df["system_ram_percent"]
    )

    add_row(
        rows,
        "OVERALL_RESOURCES",
        "SERVER",
        "Average system RAM",
        system_ram["average"],
        "MB"
    )

    add_row(
        rows,
        "OVERALL_RESOURCES",
        "SERVER",
        "Maximum system RAM",
        system_ram["maximum"],
        "MB"
    )

    add_row(
        rows,
        "OVERALL_RESOURCES",
        "SERVER",
        "Average system RAM usage",
        system_ram_percent["average"],
        "%"
    )

    add_row(
        rows,
        "OVERALL_RESOURCES",
        "SERVER",
        "Maximum system RAM usage",
        system_ram_percent["maximum"],
        "%"
    )

    # ----------------------------------------------
    # NETWORK TRAFFIC
    # ----------------------------------------------

    received_total = calculate_network_total(
        df["network_received_mb"]
    )

    sent_total = calculate_network_total(
        df["network_sent_mb"]
    )

    download_stats = calculate_statistics(
        df["download_speed_mbps"]
    )

    upload_stats = calculate_statistics(
        df["upload_speed_mbps"]
    )

    add_row(
        rows,
        "OVERALL_RESOURCES",
        "SERVER",
        "Total network received",
        received_total,
        "MB"
    )

    add_row(
        rows,
        "OVERALL_RESOURCES",
        "SERVER",
        "Total network sent",
        sent_total,
        "MB"
    )

    add_row(
        rows,
        "OVERALL_RESOURCES",
        "SERVER",
        "Average download speed",
        download_stats["average"],
        "Mbps"
    )

    add_row(
        rows,
        "OVERALL_RESOURCES",
        "SERVER",
        "Maximum download speed",
        download_stats["maximum"],
        "Mbps"
    )

    add_row(
        rows,
        "OVERALL_RESOURCES",
        "SERVER",
        "Average upload speed",
        upload_stats["average"],
        "Mbps"
    )

    add_row(
        rows,
        "OVERALL_RESOURCES",
        "SERVER",
        "Maximum upload speed",
        upload_stats["maximum"],
        "Mbps"
    )


# ==================================================
# SAVE SUMMARY
# ==================================================

def save_summary(rows):

    RESULTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    summary_df = pd.DataFrame(
        rows,
        columns=[
            "section",
            "camera_id",
            "metric",
            "value",
            "unit",
            "note"
        ]
    )

    summary_df.to_csv(
        SUMMARY_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    with open(
        SUMMARY_TEXT_FILE,
        "w",
        encoding="utf-8",
        newline="\n"
    ) as report_file:
        report_file.write(format_summary(summary_df))
        report_file.write("\n")

    return summary_df


# ==================================================
# DISPLAY SUMMARY
# ==================================================

def format_summary(summary_df):

    lines = [
        "=" * 75,
        "                    SMART LIGHTING SYSTEM",
        "                     MULTI-CAMERA SUMMARY",
        "=" * 75,
    ]

    sections = [
        ("CAMERA", "PER-CAMERA PERFORMANCE"),
        ("OVERALL_PROCESSING", "OVERALL PROCESSING PERFORMANCE"),
        ("OVERALL_RESOURCES", "OVERALL SERVER RESOURCES")
    ]

    for section_key, section_title in sections:

        section_df = summary_df[
            summary_df["section"] == section_key
        ]

        if section_df.empty:
            continue

        lines.extend([
            "",
            "-" * 75,
            section_title,
            "-" * 75,
        ])

        if section_key == "CAMERA":

            for camera_id in section_df["camera_id"].unique():

                camera_df = section_df[
                    section_df["camera_id"] == camera_id
                ]

                lines.extend(["", f"[{camera_id}]"])

                for _, row in camera_df.iterrows():
                    lines.append(format_summary_value(row))

        else:

            for _, row in section_df.iterrows():
                lines.append(format_summary_value(row))

    lines.append("")
    lines.append("=" * 75)
    return "\n".join(lines)


def display_summary(summary_df):

    print()
    print(format_summary(summary_df))
    print(f"[SAVED] CSV summary: {SUMMARY_FILE}")
    print(f"[SAVED] Readable report: {SUMMARY_TEXT_FILE}")
    print("=" * 75 + "\n")


# ==================================================
# MAIN
# ==================================================

def main():

    print("\n[INFO] Starting multi-camera analysis...")

    try:

        resource_df = prepare_resource_data()

        people_df = prepare_people_data()

        summary_rows = []

        # ------------------------------------------
        # PER-CAMERA ANALYSIS
        # ------------------------------------------

        for camera_id, group in people_df.groupby("camera_id"):

            analyze_camera(
                camera_id,
                group,
                summary_rows
            )

        # ------------------------------------------
        # OVERALL PROCESSING ANALYSIS
        # ------------------------------------------

        analyze_overall_processing(
            people_df,
            summary_rows
        )

        # ------------------------------------------
        # OVERALL RESOURCE ANALYSIS
        # ------------------------------------------

        analyze_overall_resources(
            resource_df,
            summary_rows
        )

        # ------------------------------------------
        # SAVE AND DISPLAY
        # ------------------------------------------

        summary_df = save_summary(
            summary_rows
        )

        display_summary(summary_df)

    except FileNotFoundError as error:

        print(f"\n[ERROR] {error}")

    except ValueError as error:

        print(f"\n[ERROR] {error}")

    except Exception as error:

        print(f"\n[UNEXPECTED ERROR] {error}")
        raise


# ==================================================
# ENTRY POINT
# ==================================================

if __name__ == "__main__":
    main()
