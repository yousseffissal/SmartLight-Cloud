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

        container = tk.Frame(self.root, bg=BG)
        container.pack(fill="both", expand=True)

        scrollbar = ttk.Scrollbar(
            container,
            orient="vertical"
        )
        scrollbar.pack(side="right", fill="y")

        canvas = tk.Canvas(
            container,
            bg=BG,
            highlightthickness=0,
            yscrollcommand=scrollbar.set
        )
        canvas.pack(side="left", fill="both", expand=True)

        scrollbar.config(command=canvas.yview)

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

        table = ttk.Treeview(
            panel,
            columns=columns,
            show="headings",
            height=max(2, len(self.process_summary))
        )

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
                anchor="center"
            )

        for _, row in self.process_summary.iterrows():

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
                )
            )

        table.pack(fill="x")

        style = ttk.Style()

        style.configure(
            "Treeview",
            background=PANEL,
            foreground=TEXT,
            fieldbackground=PANEL,
            rowheight=30,
            font=(FONT, 9)
        )

        style.configure(
            "Treeview.Heading",
            background=PANEL_LIGHT,
            foreground=TEXT,
            font=(FONT, 9, "bold")
        )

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
            text=f"Combined summary saved to: {SUMMARY_FILE}",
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