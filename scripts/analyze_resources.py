from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox

import pandas as pd


# ==========================================
# PROJECT PATHS
# ==========================================

PROJECT_DIR = Path(__file__).resolve().parents[1]
RESULTS_DIR = PROJECT_DIR / "results"

CSV_FILE = RESULTS_DIR / "resource_usage.csv"
SUMMARY_FILE = RESULTS_DIR / "resource_summary.csv"


# ==========================================
# COLORS
# ==========================================

BG = "#0D1117"
PANEL = "#161B22"
PANEL_LIGHT = "#21262D"

TEXT = "#E6EDF3"
MUTED = "#8B949E"

ORANGE = "#F59E0B"
GREEN = "#3FB950"
BLUE = "#58A6FF"

FONT = "Segoe UI"


# ==========================================
# LOAD DATA
# ==========================================

def load_data():

    if not CSV_FILE.exists():
        raise FileNotFoundError(
            f"Resource file not found:\n{CSV_FILE}"
        )

    df = pd.read_csv(CSV_FILE)

    if df.empty:
        raise ValueError("The resource_usage.csv file is empty.")

    required_columns = [
        "timestamp",
        "process_name",
        "pid",
        "cpu_percent",
        "cpu_percent_one_core",
        "ram_mb",
        "ram_percent",
        "system_cpu_percent",
        "system_ram_percent",
        "elapsed_seconds"
    ]

    missing_columns = [
        column for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(f"Missing columns: {missing_columns}")

    return df


# ==========================================
# CLEAN DATA
# ==========================================

def clean_data(df):

    numeric_columns = [
        "cpu_percent",
        "cpu_percent_one_core",
        "ram_mb",
        "ram_percent",
        "system_cpu_percent",
        "system_ram_percent",
        "elapsed_seconds"
    ]

    for column in numeric_columns:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")

    df = df.dropna(
        subset=[
            "timestamp",
            "process_name",
            "cpu_percent",
            "ram_mb"
        ]
    )

    return df


# ==========================================
# PROCESS ANALYSIS
# ==========================================

def analyze_processes(df):

    summary = []

    for process_name, group in df.groupby("process_name"):

        cpu = group["cpu_percent"]
        cpu_one_core = group["cpu_percent_one_core"]
        ram = group["ram_mb"]

        summary.append({
            "process_name": process_name,
            "number_of_samples": len(group),
            "average_cpu_percent": round(cpu.mean(), 2),
            "maximum_cpu_percent": round(cpu.max(), 2),
            "average_cpu_one_core_percent": round(cpu_one_core.mean(), 2),
            "maximum_cpu_one_core_percent": round(cpu_one_core.max(), 2),
            "average_ram_mb": round(ram.mean(), 2),
            "maximum_ram_mb": round(ram.max(), 2),
            "minimum_ram_mb": round(ram.min(), 2),
            "duration_seconds": round(group["elapsed_seconds"].max(), 2)
        })

    return pd.DataFrame(summary)


# ==========================================
# SYSTEM ANALYSIS
# ==========================================

def analyze_system(df):

    return {
        "average_system_cpu_percent": round(
            df["system_cpu_percent"].mean(), 2
        ),
        "maximum_system_cpu_percent": round(
            df["system_cpu_percent"].max(), 2
        ),
        "average_system_ram_percent": round(
            df["system_ram_percent"].mean(), 2
        ),
        "maximum_system_ram_percent": round(
            df["system_ram_percent"].max(), 2
        )
    }


# ==========================================
# SAVE SUMMARY
# ==========================================

def save_summary(process_summary):

    process_summary.to_csv(SUMMARY_FILE, index=False)


# ==========================================
# LIGHTWEIGHT CHART (native tk.Canvas)
# ==========================================

def draw_bar_chart(canvas, title, labels, values, colors):

    canvas.delete("all")

    w = canvas.winfo_width()
    h = canvas.winfo_height()

    if w < 80 or h < 80 or not values:
        return

    left, right, top, bottom = 48, 14, 34, 30

    canvas.create_text(
        left, 14, text=title, fill=TEXT,
        font=(FONT, 10, "bold"), anchor="w"
    )

    ymax = max(max(values) * 1.2, 1)

    plot_w = w - left - right
    plot_h = h - top - bottom

    # Grid + Y labels
    for i in range(5):

        y = top + plot_h * i / 4
        value = ymax * (1 - i / 4)

        canvas.create_line(left, y, w - right, y, fill=PANEL_LIGHT)

        label = f"{value:.1f}" if ymax < 10 else f"{value:.0f}"

        canvas.create_text(
            left - 6, y, text=label, fill=MUTED,
            font=(FONT, 8), anchor="e"
        )

    # Bars
    slot = plot_w / len(values)
    bar_w = min(slot * 0.5, 90)

    for i, (name, value) in enumerate(zip(labels, values)):

        cx = left + slot * (i + 0.5)
        y = top + plot_h * (1 - value / ymax)

        canvas.create_rectangle(
            cx - bar_w / 2, y, cx + bar_w / 2, top + plot_h,
            fill=colors[i % len(colors)], outline=""
        )

        canvas.create_text(
            cx, y - 8, text=f"{value:.2f}", fill=TEXT,
            font=(FONT, 8, "bold")
        )

        canvas.create_text(
            cx, top + plot_h + 14, text=name, fill=MUTED,
            font=(FONT, 8)
        )


# ==========================================
# ANALYSIS GUI
# ==========================================

class ResourceAnalysis:

    def __init__(
        self,
        root,
        process_summary,
        system_summary,
        total_samples
    ):

        self.root = root
        self.process_summary = process_summary
        self.system_summary = system_summary
        self.total_samples = total_samples

        self.root.title("SLS | Resource Analysis")
        self.root.geometry("1150x800")
        self.root.minsize(950, 680)
        self.root.configure(bg=BG)

        self.build_interface()

    # --------------------------------------
    # MAIN INTERFACE
    # --------------------------------------

    def build_interface(self):

        container = tk.Frame(self.root, bg=BG)
        container.pack(fill="both", expand=True)

        scrollbar = ttk.Scrollbar(container, orient="vertical")
        scrollbar.pack(side="right", fill="y")

        self.main_canvas = tk.Canvas(
            container,
            bg=BG,
            highlightthickness=0,
            yscrollcommand=scrollbar.set
        )
        self.main_canvas.pack(side="left", fill="both", expand=True)

        scrollbar.config(command=self.main_canvas.yview)

        self.content = tk.Frame(self.main_canvas, bg=BG)

        self.window_id = self.main_canvas.create_window(
            (0, 0),
            window=self.content,
            anchor="nw"
        )

        self.content.bind("<Configure>", self.update_scroll_region)
        self.main_canvas.bind("<Configure>", self.update_content_width)
        self.main_canvas.bind("<Enter>", self.bind_mousewheel)
        self.main_canvas.bind("<Leave>", self.unbind_mousewheel)

        self.build_header()
        self.build_overview_cards()
        self.build_process_table()
        self.build_system_details()
        self.build_charts()
        self.build_footer()

    # --------------------------------------
    # SCROLL EVENTS
    # --------------------------------------

    def update_scroll_region(self, event=None):

        self.main_canvas.configure(
            scrollregion=self.main_canvas.bbox("all")
        )

    def update_content_width(self, event):

        self.main_canvas.itemconfigure(self.window_id, width=event.width)

    def bind_mousewheel(self, event):

        self.root.bind_all("<MouseWheel>", self.on_mousewheel)

    def unbind_mousewheel(self, event):

        self.root.unbind_all("<MouseWheel>")

    def on_mousewheel(self, event):

        self.main_canvas.yview_scroll(int(-event.delta / 120), "units")

    # --------------------------------------
    # HEADER
    # --------------------------------------

    def build_header(self):

        header = tk.Frame(self.content, bg=BG)
        header.pack(fill="x", padx=25, pady=(20, 12))

        tk.Label(
            header, text="SMART LIGHTING SYSTEM",
            bg=BG, fg=ORANGE, font=(FONT, 11, "bold")
        ).pack(anchor="w")

        tk.Label(
            header, text="Resource Analysis Dashboard",
            bg=BG, fg=TEXT, font=(FONT, 23, "bold")
        ).pack(anchor="w", pady=(4, 0))

        tk.Label(
            header,
            text="Statistical analysis of SLS Pipeline resource consumption",
            bg=BG, fg=MUTED, font=(FONT, 10)
        ).pack(anchor="w", pady=(4, 0))

    # --------------------------------------
    # OVERVIEW CARDS
    # --------------------------------------

    def build_overview_cards(self):

        cards = tk.Frame(self.content, bg=BG)
        cards.pack(fill="x", padx=25, pady=10)

        self.create_card(
            cards, "TOTAL MEASUREMENTS", str(self.total_samples), BLUE
        )

        self.create_card(
            cards, "AVG SYSTEM CPU",
            f"{self.system_summary['average_system_cpu_percent']:.2f}%",
            GREEN
        )

        self.create_card(
            cards, "AVG SYSTEM RAM",
            f"{self.system_summary['average_system_ram_percent']:.2f}%",
            ORANGE
        )

    # --------------------------------------
    # PROCESS TABLE
    # --------------------------------------

    def build_process_table(self):

        table_panel = tk.Frame(
            self.content, bg=PANEL, padx=15, pady=14
        )
        table_panel.pack(fill="x", padx=25, pady=8)

        tk.Label(
            table_panel, text="Process Performance Summary",
            bg=PANEL, fg=TEXT, font=(FONT, 12, "bold")
        ).pack(anchor="w", pady=(0, 12))

        headings = [
            ("Process", 190), ("Samples", 90), ("Avg CPU %", 110),
            ("Max CPU %", 110), ("Avg RAM MB", 120),
            ("Max RAM MB", 120), ("Duration (s)", 120)
        ]

        # Simple grid table (no global ttk theme change, so the
        # scrollbar keeps exactly the same look as in Monitoring)
        table = tk.Frame(table_panel, bg=PANEL)
        table.pack(fill="x")

        for col, (_, width) in enumerate(headings):
            table.grid_columnconfigure(col, weight=width, uniform="col")

        for col, (text, _) in enumerate(headings):
            tk.Label(
                table, text=text, bg=PANEL_LIGHT, fg=TEXT,
                font=(FONT, 9, "bold"), pady=8
            ).grid(row=0, column=col, sticky="nsew")

        for r, (_, row) in enumerate(self.process_summary.iterrows(), start=1):

            values = (
                row["process_name"],
                row["number_of_samples"],
                f"{row['average_cpu_percent']:.2f}",
                f"{row['maximum_cpu_percent']:.2f}",
                f"{row['average_ram_mb']:.2f}",
                f"{row['maximum_ram_mb']:.2f}",
                f"{row['duration_seconds']:.2f}"
            )

            for col, value in enumerate(values):
                tk.Label(
                    table, text=str(value), bg=PANEL, fg=TEXT,
                    font=(FONT, 9), pady=8
                ).grid(row=r, column=col, sticky="nsew")


    # --------------------------------------
    # SYSTEM DETAILS
    # --------------------------------------

    def build_system_details(self):

        system_panel = tk.Frame(
            self.content, bg=PANEL, padx=15, pady=12
        )
        system_panel.pack(fill="x", padx=25, pady=8)

        tk.Label(
            system_panel, text="System Resource Overview",
            bg=PANEL, fg=TEXT, font=(FONT, 11, "bold")
        ).pack(anchor="w", pady=(0, 8))

        details = tk.Frame(system_panel, bg=PANEL)
        details.pack(fill="x")

        self.create_detail(
            details, "Maximum System CPU",
            f"{self.system_summary['maximum_system_cpu_percent']:.2f}%"
        )

        self.create_detail(
            details, "Maximum System RAM",
            f"{self.system_summary['maximum_system_ram_percent']:.2f}%"
        )

    # --------------------------------------
    # CHARTS
    # --------------------------------------

    def build_charts(self):

        chart_panel = tk.Frame(self.content, bg=PANEL, padx=12, pady=12)
        chart_panel.pack(fill="both", expand=True, padx=25, pady=(8, 20))

        tk.Label(
            chart_panel, text="Average Resource Consumption",
            bg=PANEL, fg=TEXT, font=(FONT, 12, "bold")
        ).pack(anchor="w", padx=5, pady=(0, 8))

        charts = tk.Frame(chart_panel, bg=PANEL)
        charts.pack(fill="both", expand=True)

        self.cpu_canvas = tk.Canvas(
            charts, bg=PANEL, height=280, highlightthickness=0
        )
        self.cpu_canvas.pack(side="left", fill="both", expand=True)

        self.ram_canvas = tk.Canvas(
            charts, bg=PANEL, height=280, highlightthickness=0
        )
        self.ram_canvas.pack(side="left", fill="both", expand=True)

        self.cpu_canvas.bind("<Configure>", lambda e: self.draw_charts())
        self.ram_canvas.bind("<Configure>", lambda e: self.draw_charts())

    # --------------------------------------
    # FOOTER
    # --------------------------------------

    def build_footer(self):

        footer = tk.Frame(self.content, bg=BG)
        footer.pack(fill="x", padx=25, pady=(0, 12))

        tk.Label(
            footer, text=f"Summary saved to: {SUMMARY_FILE}",
            bg=BG, fg=MUTED, font=(FONT, 8)
        ).pack(anchor="w")

    # --------------------------------------
    # CARDS
    # --------------------------------------

    def create_card(self, parent, title, value, color):

        card = tk.Frame(parent, bg=PANEL, padx=18, pady=14)
        card.pack(side="left", fill="both", expand=True, padx=(0, 10))

        tk.Label(
            card, text=title, bg=PANEL, fg=MUTED,
            font=(FONT, 9, "bold")
        ).pack(anchor="w")

        tk.Label(
            card, text=value, bg=PANEL, fg=color,
            font=(FONT, 21, "bold")
        ).pack(anchor="w", pady=(5, 0))

    def create_detail(self, parent, title, value):

        item = tk.Frame(parent, bg=PANEL_LIGHT, padx=12, pady=10)
        item.pack(side="left", fill="x", expand=True, padx=(0, 10))

        tk.Label(
            item, text=title, bg=PANEL_LIGHT, fg=MUTED,
            font=(FONT, 9)
        ).pack(anchor="w")

        tk.Label(
            item, text=value, bg=PANEL_LIGHT, fg=TEXT,
            font=(FONT, 13, "bold")
        ).pack(anchor="w", pady=(4, 0))

    # --------------------------------------
    # CHART DRAWING
    # --------------------------------------

    def draw_charts(self):

        processes = self.process_summary["process_name"].tolist()
        cpu_values = self.process_summary["average_cpu_percent"].tolist()
        ram_values = self.process_summary["average_ram_mb"].tolist()

        colors = [BLUE, ORANGE]

        draw_bar_chart(
            self.cpu_canvas, "Average CPU Usage (%)",
            processes, cpu_values, colors
        )

        draw_bar_chart(
            self.ram_canvas, "Average RAM Usage (MB)",
            processes, ram_values, colors
        )


# ==========================================
# ENTRY POINT
# ==========================================

def main():

    try:

        df = load_data()
        df = clean_data(df)

        if df.empty:
            raise ValueError("No valid measurements were found.")

        process_summary = analyze_processes(df)
        system_summary = analyze_system(df)

        save_summary(process_summary)

        root = tk.Tk()

        ResourceAnalysis(
            root,
            process_summary,
            system_summary,
            len(df)
        )

        root.mainloop()

    except Exception as error:

        root = tk.Tk()
        root.withdraw()

        messagebox.showerror("SLS Analysis Error", str(error))

        root.destroy()


if __name__ == "__main__":
    main()