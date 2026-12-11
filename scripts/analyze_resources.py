from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox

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
# COLORS
# ==================================================

BG = "#0D1117"
PANEL = "#161B22"
PANEL_LIGHT = "#21262D"

TEXT = "#E6EDF3"
MUTED = "#8B949E"

ORANGE = "#F59E0B"
GREEN = "#3FB950"
BLUE = "#58A6FF"

FONT = "Segoe UI"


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
# LOAD DATA
# ==================================================

def load_csv(file_path, required_columns):

    if not file_path.exists():
        raise FileNotFoundError(
            f"Required file not found:\n{file_path}"
        )

    df = pd.read_csv(file_path)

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
            f"Missing columns in {file_path.name}:\n{missing}"
        )

    return df


def load_data():

    resource_df = load_csv(
        RESOURCE_FILE,
        RESOURCE_COLUMNS
    )

    people_df = load_csv(
        PEOPLE_FILE,
        PEOPLE_COLUMNS
    )

    return resource_df, people_df


# ==================================================
# CLEAN DATA
# ==================================================

def clean_resource_data(df):

    df = df.copy()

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

    for column in numeric_columns:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        errors="coerce"
    )

    df = df.dropna(
        subset=[
            "timestamp",
            "process_name",
            "process_cpu_percent",
            "process_ram_mb"
        ]
    )

    if df.empty:
        raise ValueError(
            "No valid resource measurements were found."
        )

    return df


def clean_people_data(df):

    df = df.copy()

    numeric_columns = [
        "people_count",
        "processing_time_seconds",
        "round_trip_time_seconds"
    ]

    for column in numeric_columns:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

    df["capture_datetime"] = pd.to_datetime(
        df["capture_datetime"],
        errors="coerce"
    )

    df = df.dropna(
        subset=[
            "people_count",
            "processing_time_seconds",
            "round_trip_time_seconds"
        ]
    )

    return df


# ==================================================
# STATISTICS HELPER
# ==================================================

def calculate_statistics(series):

    series = series.dropna()

    if series.empty:
        return {
            "average": None,
            "maximum": None,
            "minimum": None
        }

    return {
        "average": round(series.mean(), 2),
        "maximum": round(series.max(), 2),
        "minimum": round(series.min(), 2)
    }


# ==================================================
# PROCESS ANALYSIS
# ==================================================

def analyze_processes(df):

    summaries = []

    for process_name, group in df.groupby("process_name"):

        cpu = calculate_statistics(
            group["process_cpu_percent"]
        )

        ram = calculate_statistics(
            group["process_ram_mb"]
        )

        summaries.append({
            "process_name": process_name,
            "number_of_samples": len(group),

            "average_cpu_percent": cpu["average"],
            "maximum_cpu_percent": cpu["maximum"],

            "average_ram_mb": ram["average"],
            "maximum_ram_mb": ram["maximum"],
            "minimum_ram_mb": ram["minimum"],

            "duration_seconds": round(
                group["elapsed_seconds"].max(), 2
            )
        })

    return pd.DataFrame(summaries)


# ==================================================
# SYSTEM ANALYSIS
# ==================================================

def analyze_system(df):

    cpu = calculate_statistics(
        df["system_cpu_percent"]
    )

    ram_percent = calculate_statistics(
        df["system_ram_percent"]
    )

    ram_mb = calculate_statistics(
        df["system_ram_mb"]
    )

    return {
        "average_system_cpu_percent": cpu["average"],
        "maximum_system_cpu_percent": cpu["maximum"],

        "average_system_ram_percent": ram_percent["average"],
        "maximum_system_ram_percent": ram_percent["maximum"],

        "average_system_ram_mb": ram_mb["average"],
        "maximum_system_ram_mb": ram_mb["maximum"]
    }


# ==================================================
# NETWORK ANALYSIS
# ==================================================

def analyze_network(df):

    received = df["network_received_mb"].dropna()
    sent = df["network_sent_mb"].dropna()

    # These are cumulative VM network counters.
    # Calculate the difference, not the sum of all samples.

    received_total = None
    sent_total = None

    if len(received) >= 2:
        difference = received.iloc[-1] - received.iloc[0]

        if difference >= 0:
            received_total = round(difference, 2)

    if len(sent) >= 2:
        difference = sent.iloc[-1] - sent.iloc[0]

        if difference >= 0:
            sent_total = round(difference, 2)

    download = calculate_statistics(
        df["download_speed_mbps"]
    )

    upload = calculate_statistics(
        df["upload_speed_mbps"]
    )

    return {
        "received_total_mb": received_total,
        "sent_total_mb": sent_total,

        "average_download_mbps": download["average"],
        "maximum_download_mbps": download["maximum"],

        "average_upload_mbps": upload["average"],
        "maximum_upload_mbps": upload["maximum"]
    }


# ==================================================
# PEOPLE PROCESSING ANALYSIS
# ==================================================

def analyze_people(df):

    if df.empty:
        return {
            "successful_requests": 0,
            "average_people_count": None,
            "average_processing_time": None,
            "maximum_processing_time": None,
            "minimum_processing_time": None,
            "average_round_trip_time": None,
            "maximum_round_trip_time": None,
            "minimum_round_trip_time": None
        }

    processing = calculate_statistics(
        df["processing_time_seconds"]
    )

    round_trip = calculate_statistics(
        df["round_trip_time_seconds"]
    )

    return {
        "successful_requests": len(df),

        "average_people_count": round(
            df["people_count"].mean(), 2
        ),

        "average_processing_time": processing["average"],
        "maximum_processing_time": processing["maximum"],
        "minimum_processing_time": processing["minimum"],

        "average_round_trip_time": round_trip["average"],
        "maximum_round_trip_time": round_trip["maximum"],
        "minimum_round_trip_time": round_trip["minimum"]
    }


# ==================================================
# BUILD COMBINED SUMMARY
# ==================================================

def build_summary(
    resource_df,
    people_df,
    process_summary,
    system_summary,
    network_summary,
    people_summary
):

    rows = []

    def add(metric, value, unit="", note=""):

        if value is None or pd.isna(value):
            value = "N/A"

        rows.append({
            "metric": metric,
            "value": value,
            "unit": unit,
            "note": note
        })

    # Resource measurements

    add(
        "Total resource measurements",
        len(resource_df),
        "samples"
    )

    add(
        "Resource monitoring duration",
        round(resource_df["elapsed_seconds"].max(), 2),
        "seconds"
    )

    # Process statistics

    for _, process in process_summary.iterrows():

        prefix = str(process["process_name"])

        add(
            f"{prefix} average CPU",
            process["average_cpu_percent"],
            "%"
        )

        add(
            f"{prefix} maximum CPU",
            process["maximum_cpu_percent"],
            "%"
        )

        add(
            f"{prefix} average RAM",
            process["average_ram_mb"],
            "MB"
        )

        add(
            f"{prefix} maximum RAM",
            process["maximum_ram_mb"],
            "MB"
        )

        add(
            f"{prefix} minimum RAM",
            process["minimum_ram_mb"],
            "MB"
        )

    # System statistics

    for metric, value in system_summary.items():

        unit = "%" if "percent" in metric else "MB"

        add(metric, value, unit)

    # Network statistics

    add(
        "Total network received",
        network_summary["received_total_mb"],
        "MB",
        "Difference between first and last cumulative VM counter."
    )

    add(
        "Total network sent",
        network_summary["sent_total_mb"],
        "MB",
        "Difference between first and last cumulative VM counter."
    )

    add(
        "Average download speed",
        network_summary["average_download_mbps"],
        "Mbps"
    )

    add(
        "Maximum download speed",
        network_summary["maximum_download_mbps"],
        "Mbps"
    )

    add(
        "Average upload speed",
        network_summary["average_upload_mbps"],
        "Mbps"
    )

    add(
        "Maximum upload speed",
        network_summary["maximum_upload_mbps"],
        "Mbps"
    )

    # YOLO and client-server performance

    add(
        "Successful processing requests",
        people_summary["successful_requests"],
        "requests"
    )

    add(
        "Average detected people",
        people_summary["average_people_count"],
        "people"
    )

    add(
        "Average YOLO processing time",
        people_summary["average_processing_time"],
        "seconds"
    )

    add(
        "Maximum YOLO processing time",
        people_summary["maximum_processing_time"],
        "seconds"
    )

    add(
        "Minimum YOLO processing time",
        people_summary["minimum_processing_time"],
        "seconds"
    )

    add(
        "Average round trip time",
        people_summary["average_round_trip_time"],
        "seconds"
    )

    add(
        "Maximum round trip time",
        people_summary["maximum_round_trip_time"],
        "seconds"
    )

    add(
        "Minimum round trip time",
        people_summary["minimum_round_trip_time"],
        "seconds"
    )

    # Metrics requiring additional data

    add(
        "Detection efficiency",
        None,
        "%",
        "Cannot be calculated without the total number of attempted requests."
    )

    add(
        "Azure monetary cost",
        None,
        "USD",
        "Must be obtained from Azure Cost Management."
    )

    add(
        "Detection accuracy",
        None,
        "%",
        "Requires ground-truth annotations for comparison."
    )

    return pd.DataFrame(rows)


# ==================================================
# SAVE SUMMARY
# ==================================================

def format_summary(summary_df):

    section_names = [
        "MONITORING OVERVIEW",
        "AZURE PROCESS PERFORMANCE",
        "SYSTEM RESOURCES",
        "NETWORK PERFORMANCE",
        "IMAGE PROCESSING PERFORMANCE",
        "ADDITIONAL METRICS"
    ]
    sections = {section: [] for section in section_names}

    system_metrics = {
        "average_system_cpu_percent": "Average system CPU",
        "maximum_system_cpu_percent": "Maximum system CPU",
        "average_system_ram_percent": "Average system RAM usage",
        "maximum_system_ram_percent": "Maximum system RAM usage",
        "average_system_ram_mb": "Average system RAM",
        "maximum_system_ram_mb": "Maximum system RAM"
    }

    network_metrics = {
        "Total network received",
        "Total network sent",
        "Average download speed",
        "Maximum download speed",
        "Average upload speed",
        "Maximum upload speed"
    }

    processing_metrics = {
        "Successful processing requests",
        "Average detected people",
        "Average YOLO processing time",
        "Maximum YOLO processing time",
        "Minimum YOLO processing time",
        "Average round trip time",
        "Maximum round trip time",
        "Minimum round trip time"
    }

    for row in summary_df.itertuples(index=False):
        metric = str(row.metric)

        if metric in {"Total resource measurements", "Resource monitoring duration"}:
            section = "MONITORING OVERVIEW"
        elif metric.endswith((
            " average CPU",
            " maximum CPU",
            " average RAM",
            " maximum RAM",
            " minimum RAM"
        )):
            section = "AZURE PROCESS PERFORMANCE"
        elif metric in system_metrics:
            section = "SYSTEM RESOURCES"
            metric = system_metrics[metric]
        elif metric in network_metrics:
            section = "NETWORK PERFORMANCE"
        elif metric in processing_metrics:
            section = "IMAGE PROCESSING PERFORMANCE"
        else:
            section = "ADDITIONAL METRICS"

        if pd.isna(row.value):
            formatted_value = "N/A"
        else:
            try:
                numeric_value = float(row.value)
            except (TypeError, ValueError):
                formatted_value = str(row.value)
            else:
                if numeric_value.is_integer():
                    formatted_value = str(int(numeric_value))
                else:
                    formatted_value = f"{numeric_value:.3f}".rstrip("0").rstrip(".")

        unit = "" if pd.isna(row.unit) else str(row.unit).strip()
        line = f"  {metric:<42} {formatted_value}"
        if unit:
            line += f" {unit}"

        sections[section].append(line)

        if not pd.isna(row.note) and str(row.note).strip():
            sections[section].append(f"    Note: {str(row.note).strip()}")

    report_lines = [
        "=" * 79,
        "SMART LIGHTING SYSTEM - RESOURCE SUMMARY",
        "=" * 79
    ]

    for section in section_names:
        if not sections[section]:
            continue

        report_lines.extend([
            "",
            "-" * 79,
            section,
            "-" * 79,
            *sections[section]
        ])

    report_lines.extend(["", "=" * 79])
    return "\n".join(report_lines)


def save_summary(summary_df):

    RESULTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    summary_df.to_csv(
        SUMMARY_FILE,
        index=False,
        encoding="utf-8"
    )

    report = format_summary(summary_df)
    SUMMARY_TEXT_FILE.write_text(
        report + "\n",
        encoding="utf-8"
    )

    print("\n[SUMMARY] Resource analysis summary:")
    print(report)
    print(f"\n[SAVED] Summary CSV: {SUMMARY_FILE}")
    print(f"[SAVED] Summary TXT: {SUMMARY_TEXT_FILE}")


# ==================================================
# CHART
# ==================================================

def draw_bar_chart(canvas, title, labels, values, color):

    canvas.delete("all")

    width = canvas.winfo_width()
    height = canvas.winfo_height()

    if width < 100 or height < 100 or not values:
        return

    left, right, top, bottom = 48, 15, 35, 35

    canvas.create_text(
        left,
        15,
        text=title,
        fill=TEXT,
        font=(FONT, 10, "bold"),
        anchor="w"
    )

    ymax = max(max(values) * 1.2, 1)

    plot_width = width - left - right
    plot_height = height - top - bottom

    for i in range(5):

        y = top + plot_height * i / 4
        value = ymax * (1 - i / 4)

        canvas.create_line(
            left,
            y,
            width - right,
            y,
            fill=PANEL_LIGHT
        )

        canvas.create_text(
            left - 6,
            y,
            text=f"{value:.1f}",
            fill=MUTED,
            font=(FONT, 8),
            anchor="e"
        )

    slot = plot_width / len(values)
    bar_width = min(slot * 0.5, 90)

    for i, (name, value) in enumerate(zip(labels, values)):

        center = left + slot * (i + 0.5)
        y = top + plot_height * (1 - value / ymax)

        canvas.create_rectangle(
            center - bar_width / 2,
            y,
            center + bar_width / 2,
            top + plot_height,
            fill=color,
            outline=""
        )

        canvas.create_text(
            center,
            y - 9,
            text=f"{value:.2f}",
            fill=TEXT,
            font=(FONT, 8, "bold")
        )

        canvas.create_text(
            center,
            top + plot_height + 15,
            text=name,
            fill=MUTED,
            font=(FONT, 8)
        )


class DarkScrollbar(tk.Canvas):

    def __init__(self, master, command):
        super().__init__(
            master,
            width=18,
            bg=BG,
            highlightthickness=0,
            borderwidth=0
        )
        self.command = command
        self.first = 0.0
        self.last = 1.0
        self.thumb_top = 0.0
        self.thumb_bottom = 0.0
        self.drag_offset = None
        self.thumb_color = "#6E7681"

        self.bind("<Configure>", self._draw)
        self.bind("<Button-1>", self._on_click)
        self.bind("<B1-Motion>", self._on_drag)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)

    def set(self, first, last):
        self.first = float(first)
        self.last = float(last)
        self._draw()

    def _draw_pill(self, x, top, bottom, width, color):
        radius = min(width / 2, (bottom - top) / 2)
        self.create_oval(
            x,
            top,
            x + width,
            top + radius * 2,
            fill=color,
            outline=""
        )
        self.create_rectangle(
            x,
            top + radius,
            x + width,
            bottom - radius,
            fill=color,
            outline=""
        )
        self.create_oval(
            x,
            bottom - radius * 2,
            x + width,
            bottom,
            fill=color,
            outline=""
        )

    def _draw(self, _event=None):
        self.delete("all")

        height = self.winfo_height()
        width = self.winfo_width()
        if height <= 2 or width <= 2:
            return

        track_top = 5
        track_bottom = height - 5
        track_height = max(track_bottom - track_top, 1)
        thumb_height = max(
            track_height * (self.last - self.first),
            34
        )
        thumb_height = min(thumb_height, track_height)
        max_thumb_top = track_bottom - thumb_height
        self.thumb_top = min(
            max(track_top + self.first * track_height, track_top),
            max_thumb_top
        )
        self.thumb_bottom = self.thumb_top + thumb_height

        track_width = 4
        track_x = (width - track_width) / 2
        thumb_width = 10
        thumb_x = (width - thumb_width) / 2
        self._draw_pill(
            track_x,
            track_top,
            track_bottom,
            track_width,
            PANEL
        )
        self._draw_pill(
            thumb_x,
            self.thumb_top,
            self.thumb_bottom,
            thumb_width,
            self.thumb_color
        )

    def _scroll_to(self, y):
        height = self.winfo_height()
        track_top = 5
        track_height = max(height - 10, 1)
        available = max(track_height - (self.thumb_bottom - self.thumb_top), 1)
        top = min(max(y - self.drag_offset - track_top, 0), available)
        self.command("moveto", top / available)

    def _on_click(self, event):
        if self.thumb_top <= event.y <= self.thumb_bottom:
            self.drag_offset = event.y - self.thumb_top
        else:
            self.drag_offset = (self.thumb_bottom - self.thumb_top) / 2
            self._scroll_to(event.y)

    def _on_drag(self, event):
        if self.drag_offset is not None:
            self._scroll_to(event.y)

    def _on_release(self, _event):
        self.drag_offset = None

    def _on_enter(self, _event):
        self.thumb_color = MUTED
        self._draw()

    def _on_leave(self, _event):
        if self.drag_offset is None:
            self.thumb_color = "#6E7681"
            self._draw()


# ==================================================
# DASHBOARD
# ==================================================

class ResourceAnalysis:

    def __init__(
        self,
        root,
        process_summary,
        system_summary,
        network_summary,
        people_summary,
        total_samples
    ):

        self.root = root
        self.process_summary = process_summary
        self.system_summary = system_summary
        self.network_summary = network_summary
        self.people_summary = people_summary
        self.total_samples = total_samples

        self.root.title("SLS | Cloud Performance Analysis")
        self.root.geometry("1150x850")
        self.root.minsize(950, 700)
        self.root.configure(bg=BG)

        self.build_interface()

    # ----------------------------------------------
    # MAIN INTERFACE
    # ----------------------------------------------

    def build_interface(self):

        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure(
            "SLS.Treeview",
            background=BG,
            foreground=TEXT,
            fieldbackground=BG,
            rowheight=36,
            borderwidth=0,
            bordercolor=BG,
            lightcolor=BG,
            darkcolor=BG,
            relief="flat",
            font=(FONT, 10)
        )
        style.map(
            "SLS.Treeview",
            background=[("selected", BLUE)],
            foreground=[("selected", BG)]
        )
        style.configure(
            "SLS.Treeview.Heading",
            background=PANEL_LIGHT,
            foreground=ORANGE,
            font=(FONT, 9, "bold"),
            padding=(10, 9),
            relief="flat",
            borderwidth=0,
            bordercolor=PANEL_LIGHT,
            lightcolor=PANEL_LIGHT,
            darkcolor=PANEL_LIGHT
        )
        style.map(
            "SLS.Treeview.Heading",
            background=[("active", PANEL)],
            foreground=[("active", TEXT)]
        )

        container = tk.Frame(self.root, bg=BG)
        container.pack(fill="both", expand=True)

        canvas = tk.Canvas(
            container,
            bg=BG,
            highlightthickness=0
        )
        scrollbar = DarkScrollbar(container, command=canvas.yview)
        scrollbar.pack(side="right", fill="y")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)

        self.content = tk.Frame(canvas, bg=BG)

        window_id = canvas.create_window(
            (0, 0),
            window=self.content,
            anchor="nw"
        )

        self.content.bind(
            "<Configure>",
            lambda event: canvas.configure(
                scrollregion=canvas.bbox("all")
            )
        )

        canvas.bind(
            "<Configure>",
            lambda event: canvas.itemconfigure(
                window_id,
                width=event.width
            )
        )

        self.build_header()
        self.build_overview()
        self.build_performance()
        self.build_network()
        self.build_process_table()
        self.build_charts()
        self.build_footer()

    # ----------------------------------------------
    # HEADER
    # ----------------------------------------------

    def build_header(self):

        header = tk.Frame(self.content, bg=BG)
        header.pack(fill="x", padx=25, pady=(22, 12))

        tk.Label(
            header,
            text="SMART LIGHTING SYSTEM",
            bg=BG,
            fg=ORANGE,
            font=(FONT, 11, "bold")
        ).pack(anchor="w")

        tk.Label(
            header,
            text="Cloud Performance Analysis",
            bg=BG,
            fg=TEXT,
            font=(FONT, 23, "bold")
        ).pack(anchor="w", pady=(4, 0))

        tk.Label(
            header,
            text="Azure VM resource consumption and SLS processing performance",
            bg=BG,
            fg=MUTED,
            font=(FONT, 10)
        ).pack(anchor="w", pady=(4, 0))

    # ----------------------------------------------
    # OVERVIEW CARDS
    # ----------------------------------------------

    def build_overview(self):

        panel = tk.Frame(self.content, bg=BG)
        panel.pack(fill="x", padx=25, pady=8)

        self.create_card(
            panel,
            "RESOURCE MEASUREMENTS",
            str(self.total_samples),
            BLUE
        )

        self.create_card(
            panel,
            "AVG SYSTEM CPU",
            f"{self.system_summary['average_system_cpu_percent']:.2f}%",
            GREEN
        )

        self.create_card(
            panel,
            "AVG SYSTEM RAM",
            f"{self.system_summary['average_system_ram_percent']:.2f}%",
            ORANGE
        )

    # ----------------------------------------------
    # PROCESSING PERFORMANCE
    # ----------------------------------------------

    def build_performance(self):

        panel = tk.Frame(
            self.content,
            bg=PANEL,
            padx=15,
            pady=14
        )
        panel.pack(fill="x", padx=25, pady=8)

        tk.Label(
            panel,
            text="SLS Processing Performance",
            bg=PANEL,
            fg=TEXT,
            font=(FONT, 12, "bold")
        ).pack(anchor="w", pady=(0, 12))

        details = tk.Frame(panel, bg=PANEL)
        details.pack(fill="x")

        self.create_detail(
            details,
            "Successful Requests",
            str(self.people_summary["successful_requests"])
        )

        self.create_detail(
            details,
            "Average YOLO Time",
            self.format_value(
                self.people_summary["average_processing_time"],
                "s"
            )
        )

        self.create_detail(
            details,
            "Average Round Trip",
            self.format_value(
                self.people_summary["average_round_trip_time"],
                "s"
            )
        )

        self.create_detail(
            details,
            "Average People Count",
            self.format_value(
                self.people_summary["average_people_count"],
                ""
            )
        )

    # ----------------------------------------------
    # NETWORK
    # ----------------------------------------------

    def build_network(self):

        panel = tk.Frame(
            self.content,
            bg=PANEL,
            padx=15,
            pady=14
        )
        panel.pack(fill="x", padx=25, pady=8)

        tk.Label(
            panel,
            text="VM Network Performance",
            bg=PANEL,
            fg=TEXT,
            font=(FONT, 12, "bold")
        ).pack(anchor="w", pady=(0, 12))

        details = tk.Frame(panel, bg=PANEL)
        details.pack(fill="x")

        self.create_detail(
            details,
            "Total Received",
            self.format_value(
                self.network_summary["received_total_mb"],
                "MB"
            )
        )

        self.create_detail(
            details,
            "Total Sent",
            self.format_value(
                self.network_summary["sent_total_mb"],
                "MB"
            )
        )

        self.create_detail(
            details,
            "Average Download",
            self.format_value(
                self.network_summary["average_download_mbps"],
                "Mbps"
            )
        )

        self.create_detail(
            details,
            "Average Upload",
            self.format_value(
                self.network_summary["average_upload_mbps"],
                "Mbps"
            )
        )

    # ----------------------------------------------
    # PROCESS TABLE
    # ----------------------------------------------

    def build_process_table(self):

        panel = tk.Frame(
            self.content,
            bg=PANEL,
            padx=15,
            pady=14
        )
        panel.pack(fill="x", padx=25, pady=8)

        tk.Label(
            panel,
            text="Server Process Resource Summary",
            bg=PANEL,
            fg=TEXT,
            font=(FONT, 12, "bold")
        ).pack(anchor="w", pady=(0, 12))

        columns = (
            "process",
            "samples",
            "avg_cpu",
            "max_cpu",
            "avg_ram",
            "max_ram",
            "duration"
        )

        table_shell = tk.Frame(
            panel,
            bg=PANEL_LIGHT,
            padx=1,
            pady=1
        )
        table_shell.pack(fill="x")

        table = ttk.Treeview(
            table_shell,
            columns=columns,
            show="headings",
            height=max(2, min(len(self.process_summary), 6)),
            style="SLS.Treeview"
        )
        table.tag_configure("odd", background=PANEL)
        table.tag_configure("even", background=BG)

        headings = {
            "process": ("Process", 160),
            "samples": ("Samples", 80),
            "avg_cpu": ("Avg CPU %", 100),
            "max_cpu": ("Max CPU %", 100),
            "avg_ram": ("Avg RAM MB", 110),
            "max_ram": ("Max RAM MB", 110),
            "duration": ("Duration (s)", 110)
        }

        for column, (heading, width) in headings.items():

            table.heading(column, text=heading)

            table.column(
                column,
                width=width,
                anchor="w" if column == "process" else "center"
            )

        for index, (_, row) in enumerate(self.process_summary.iterrows()):

            table.insert(
                "",
                "end",
                values=(
                    row["process_name"],
                    row["number_of_samples"],
                    f"{row['average_cpu_percent']:.2f}",
                    f"{row['maximum_cpu_percent']:.2f}",
                    f"{row['average_ram_mb']:.2f}",
                    f"{row['maximum_ram_mb']:.2f}",
                    f"{row['duration_seconds']:.2f}"
                ),
                tags=("odd" if index % 2 == 0 else "even",)
            )

        table.pack(fill="x")

    # ----------------------------------------------
    # CHARTS
    # ----------------------------------------------

    def build_charts(self):

        panel = tk.Frame(
            self.content,
            bg=PANEL,
            padx=12,
            pady=12
        )
        panel.pack(fill="both", expand=True, padx=25, pady=8)

        tk.Label(
            panel,
            text="Average Resource Consumption",
            bg=PANEL,
            fg=TEXT,
            font=(FONT, 12, "bold")
        ).pack(anchor="w", padx=5, pady=(0, 8))

        charts = tk.Frame(panel, bg=PANEL)
        charts.pack(fill="both", expand=True)

        self.cpu_canvas = tk.Canvas(
            charts,
            bg=PANEL,
            height=260,
            highlightthickness=0
        )
        self.cpu_canvas.pack(
            side="left",
            fill="both",
            expand=True
        )

        self.ram_canvas = tk.Canvas(
            charts,
            bg=PANEL,
            height=260,
            highlightthickness=0
        )
        self.ram_canvas.pack(
            side="left",
            fill="both",
            expand=True
        )

        self.cpu_canvas.bind(
            "<Configure>",
            lambda event: self.draw_charts()
        )

        self.ram_canvas.bind(
            "<Configure>",
            lambda event: self.draw_charts()
        )

    # ----------------------------------------------
    # FOOTER
    # ----------------------------------------------

    def build_footer(self):

        footer = tk.Frame(self.content, bg=BG)
        footer.pack(fill="x", padx=25, pady=(8, 18))

        tk.Label(
            footer,
            text="Detection efficiency: N/A (attempt counter required)",
            bg=BG,
            fg=ORANGE,
            font=(FONT, 9)
        ).pack(anchor="w")

        tk.Label(
            footer,
            text="Azure monetary cost: Not included (see Azure Cost Management)",
            bg=BG,
            fg=MUTED,
            font=(FONT, 9)
        ).pack(anchor="w", pady=(4, 0))

        tk.Label(
            footer,
            text=(
                f"Summary CSV: {SUMMARY_FILE}\n"
                f"Readable TXT: {SUMMARY_TEXT_FILE}"
            ),
            bg=BG,
            fg=MUTED,
            font=(FONT, 8)
        ).pack(anchor="w", pady=(8, 0))

    # ----------------------------------------------
    # UI HELPERS
    # ----------------------------------------------

    def create_card(self, parent, title, value, color):

        card = tk.Frame(
            parent,
            bg=PANEL,
            padx=18,
            pady=14
        )
        card.pack(
            side="left",
            fill="both",
            expand=True,
            padx=(0, 10)
        )

        tk.Label(
            card,
            text=title,
            bg=PANEL,
            fg=MUTED,
            font=(FONT, 9, "bold")
        ).pack(anchor="w")

        tk.Label(
            card,
            text=value,
            bg=PANEL,
            fg=color,
            font=(FONT, 21, "bold")
        ).pack(anchor="w", pady=(5, 0))

    def create_detail(self, parent, title, value):

        item = tk.Frame(
            parent,
            bg=PANEL_LIGHT,
            padx=12,
            pady=10
        )
        item.pack(
            side="left",
            fill="both",
            expand=True,
            padx=(0, 8)
        )

        tk.Label(
            item,
            text=title,
            bg=PANEL_LIGHT,
            fg=MUTED,
            font=(FONT, 9)
        ).pack(anchor="w")

        tk.Label(
            item,
            text=value,
            bg=PANEL_LIGHT,
            fg=TEXT,
            font=(FONT, 13, "bold")
        ).pack(anchor="w", pady=(4, 0))

    @staticmethod
    def format_value(value, unit):

        if value is None or pd.isna(value):
            return "N/A"

        return f"{value:.2f} {unit}".strip()

    # ----------------------------------------------
    # CHART DRAWING
    # ----------------------------------------------

    def draw_charts(self):

        processes = self.process_summary[
            "process_name"
        ].tolist()

        cpu_values = self.process_summary[
            "average_cpu_percent"
        ].tolist()

        ram_values = self.process_summary[
            "average_ram_mb"
        ].tolist()

        draw_bar_chart(
            self.cpu_canvas,
            "Average Process CPU Usage (%)",
            processes,
            cpu_values,
            BLUE
        )

        draw_bar_chart(
            self.ram_canvas,
            "Average Process RAM Usage (MB)",
            processes,
            ram_values,
            ORANGE
        )


# ==================================================
# ENTRY POINT
# ==================================================

def main():

    try:

        resource_df, people_df = load_data()

        resource_df = clean_resource_data(resource_df)
        people_df = clean_people_data(people_df)

        process_summary = analyze_processes(resource_df)

        system_summary = analyze_system(resource_df)

        network_summary = analyze_network(resource_df)

        people_summary = analyze_people(people_df)

        summary_df = build_summary(
            resource_df,
            people_df,
            process_summary,
            system_summary,
            network_summary,
            people_summary
        )

        save_summary(summary_df)

        root = tk.Tk()

        ResourceAnalysis(
            root,
            process_summary,
            system_summary,
            network_summary,
            people_summary,
            len(resource_df)
        )

        root.mainloop()

    except Exception as error:

        root = tk.Tk()
        root.withdraw()

        messagebox.showerror(
            "SLS Analysis Error",
            str(error)
        )

        root.destroy()


if __name__ == "__main__":
    main()