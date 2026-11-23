from pathlib import Path
from datetime import datetime
import csv
import time
import tkinter as tk
from tkinter import ttk, messagebox

import psutil


# ==========================================
# PROJECT CONFIGURATION
# ==========================================

PROJECT_DIR = Path(__file__).resolve().parents[1]
RESULTS_DIR = PROJECT_DIR / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

CSV_FILE = RESULTS_DIR / "resource_usage.csv"

MONITOR_INTERVAL = 1000

CPU_CORES = psutil.cpu_count(logical=True) or 1

CSV_COLUMNS = [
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
RED = "#F85149"

FONT = "Segoe UI"


# ==========================================
# CSV FUNCTIONS
# ==========================================

def initialize_csv():

    if not CSV_FILE.exists() or CSV_FILE.stat().st_size == 0:

        with open(CSV_FILE, "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=CSV_COLUMNS)
            writer.writeheader()


def save_measurement(data):

    with open(CSV_FILE, "a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=CSV_COLUMNS)
        writer.writerow(data)


# ==========================================
# PROCESS IDENTIFICATION
# ==========================================

def identify_process(process):

    try:

        command_line = process.info.get("cmdline") or []
        script_name = None

        for argument in command_line:

            name = Path(argument).name.lower()

            if name == "capture_frames.py":
                script_name = "Capture"

            elif name == "process_frames.py":
                script_name = "YOLO Processing"

        if script_name is None:
            return None

        memory_mb = process.memory_info().rss / (1024 ** 2)

        if memory_mb < 20:
            return None

        return script_name

    except (
        psutil.NoSuchProcess,
        psutil.AccessDenied,
        psutil.ZombieProcess
    ):
        return None


# ==========================================
# LIGHTWEIGHT CHART (native tk.Canvas)
# ==========================================

def draw_line_chart(canvas, title, series):
    """series = [(name, color, values), ...]"""

    canvas.delete("all")

    w = canvas.winfo_width()
    h = canvas.winfo_height()

    if w < 80 or h < 80:
        return

    left, right, top, bottom = 48, 14, 34, 16

    canvas.create_text(
        left, 14, text=title, fill=TEXT,
        font=(FONT, 10, "bold"), anchor="w"
    )

    all_values = [v for _, _, vals in series for v in vals]
    ymax = max(all_values) * 1.15 if all_values else 1
    ymax = max(ymax, 1)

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

    # Lines + legend
    legend_x = w - right

    for name, color, values in reversed(series):

        canvas.create_text(
            legend_x, 14, text=f"● {name}", fill=color,
            font=(FONT, 8), anchor="e"
        )
        legend_x -= 115

        if len(values) < 2:
            continue

        step = plot_w / max(len(values) - 1, 1)
        points = []

        for i, value in enumerate(values):
            points.append(left + step * i)
            points.append(top + plot_h * (1 - value / ymax))

        canvas.create_line(*points, fill=color, width=2)


# ==========================================
# RESOURCE MONITOR
# ==========================================

class ResourceMonitor:

    def __init__(self, root):

        self.root = root

        self.root.title("SLS | Resource Monitor")
        self.root.geometry("1100x760")
        self.root.minsize(850, 550)
        self.root.configure(bg=BG)

        self.tracked_processes = {}

        self.found_process = False
        self.inactive_seconds = 0

        self.running = False
        self.after_id = None

        self.sample_count = 0

        self.system_cpu = 0
        self.system_ram = 0

        self.history = {
            "Capture": {"cpu": [], "ram": []},
            "YOLO Processing": {"cpu": [], "ram": []}
        }

        initialize_csv()
        psutil.cpu_percent(interval=None)

        self.build_interface()

        self.root.protocol(
            "WM_DELETE_WINDOW",
            self.close_window
        )

    # ======================================
    # SCROLLABLE INTERFACE
    # ======================================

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
        self.build_controls()
        self.build_system_cards()
        self.build_process_cards()
        self.build_charts()

    # ======================================
    # SCROLL EVENTS
    # ======================================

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

    # ======================================
    # HEADER
    # ======================================

    def build_header(self):

        header = tk.Frame(self.content, bg=BG)
        header.pack(fill="x", padx=25, pady=(20, 12))

        tk.Label(
            header, text="SMART LIGHTING SYSTEM",
            bg=BG, fg=ORANGE, font=(FONT, 11, "bold")
        ).pack(anchor="w")

        tk.Label(
            header, text="Resource Monitoring",
            bg=BG, fg=TEXT, font=(FONT, 23, "bold")
        ).pack(anchor="w", pady=(4, 0))

        tk.Label(
            header, text="Real-time CPU and memory usage of SLS processes",
            bg=BG, fg=MUTED, font=(FONT, 10)
        ).pack(anchor="w", pady=(4, 0))

    # ======================================
    # CONTROLS
    # ======================================

    def build_controls(self):

        control = tk.Frame(self.content, bg=PANEL, padx=16, pady=12)
        control.pack(fill="x", padx=25, pady=8)

        self.status_label = tk.Label(
            control, text="● Waiting for SLS processes",
            bg=PANEL, fg=ORANGE, font=(FONT, 11, "bold")
        )
        self.status_label.pack(side="left")

        self.stop_button = tk.Button(
            control,
            text="Stop Monitoring",
            command=self.stop_monitoring,
            bg=RED,
            fg="white",
            activebackground="#DA3633",
            activeforeground="white",
            relief="flat",
            padx=16,
            pady=8,
            font=(FONT, 9, "bold"),
            state="disabled",
            cursor="hand2"
        )
        self.stop_button.pack(side="right")

    # ======================================
    # CARD CREATION
    # ======================================

    def create_card(self, parent, title, value, color):

        card = tk.Frame(parent, bg=PANEL, padx=18, pady=14)
        card.pack(side="left", fill="both", expand=True, padx=(0, 10))

        tk.Label(
            card, text=title, bg=PANEL, fg=MUTED,
            font=(FONT, 9, "bold")
        ).pack(anchor="w")

        label = tk.Label(
            card, text=value, bg=PANEL, fg=color,
            font=(FONT, 21, "bold")
        )
        label.pack(anchor="w", pady=(5, 0))

        return label

    # ======================================
    # SYSTEM CARDS
    # ======================================

    def build_system_cards(self):

        cards = tk.Frame(self.content, bg=BG)
        cards.pack(fill="x", padx=25, pady=10)

        self.system_cpu_value = self.create_card(
            cards, "SYSTEM CPU", "0.00%", BLUE
        )
        self.system_ram_value = self.create_card(
            cards, "SYSTEM RAM", "0.00%", ORANGE
        )
        self.samples_value = self.create_card(
            cards, "SAMPLES", "0", GREEN
        )

    # ======================================
    # PROCESS CARDS
    # ======================================

    def build_process_cards(self):

        processes = tk.Frame(self.content, bg=BG)
        processes.pack(fill="x", padx=25, pady=8)

        self.capture_cpu = self.create_card(
            processes, "CAPTURE", "Waiting...", BLUE
        )
        self.yolo_cpu = self.create_card(
            processes, "YOLO PROCESSING", "Waiting...", ORANGE
        )

    # ======================================
    # CHARTS
    # ======================================

    def build_charts(self):

        chart_panel = tk.Frame(self.content, bg=PANEL, padx=12, pady=12)
        chart_panel.pack(fill="both", expand=True, padx=25, pady=(8, 20))

        tk.Label(
            chart_panel, text="Live Resource Usage",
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

    # ======================================
    # PROCESS DISCOVERY
    # ======================================

    def discover_processes(self):

        active_pids = set()

        for process in psutil.process_iter(["pid", "cmdline"]):

            process_name = identify_process(process)

            if process_name is None:
                continue

            pid = process.pid
            active_pids.add(pid)
            self.found_process = True

            if pid not in self.tracked_processes:

                process.cpu_percent(interval=None)

                self.tracked_processes[pid] = {
                    "process": process,
                    "name": process_name,
                    "start_time": time.monotonic(),
                    "first_sample": True
                }

        return active_pids

    # ======================================
    # MEASURE RESOURCES
    # ======================================

    def measure_processes(self, active_pids):

        system_cpu = psutil.cpu_percent(interval=None)
        system_ram = psutil.virtual_memory().percent

        self.system_cpu = system_cpu
        self.system_ram = system_ram

        for pid, information in list(self.tracked_processes.items()):

            if pid not in active_pids:
                del self.tracked_processes[pid]
                continue

            process = information["process"]

            try:

                if information["first_sample"]:
                    information["first_sample"] = False
                    continue

                cpu_raw = process.cpu_percent(interval=None)
                cpu_normalized = cpu_raw / CPU_CORES

                memory = process.memory_info()
                ram_mb = memory.rss / (1024 ** 2)
                ram_percent = process.memory_percent()

                elapsed = time.monotonic() - information["start_time"]

                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                data = {
                    "timestamp": timestamp,
                    "process_name": information["name"],
                    "pid": pid,
                    "cpu_percent": round(cpu_normalized, 2),
                    "cpu_percent_one_core": round(cpu_raw, 2),
                    "ram_mb": round(ram_mb, 2),
                    "ram_percent": round(ram_percent, 2),
                    "system_cpu_percent": round(system_cpu, 2),
                    "system_ram_percent": round(system_ram, 2),
                    "elapsed_seconds": round(elapsed, 2)
                }

                save_measurement(data)

                name = information["name"]

                self.history[name]["cpu"].append(cpu_normalized)
                self.history[name]["ram"].append(ram_mb)

                self.history[name]["cpu"] = self.history[name]["cpu"][-60:]
                self.history[name]["ram"] = self.history[name]["ram"][-60:]

                self.sample_count += 1

            except (
                psutil.NoSuchProcess,
                psutil.AccessDenied,
                psutil.ZombieProcess
            ):

                self.tracked_processes.pop(pid, None)

    # ======================================
    # UPDATE INTERFACE
    # ======================================

    def update_interface(self):

        self.system_cpu_value.config(text=f"{self.system_cpu:.2f}%")
        self.system_ram_value.config(text=f"{self.system_ram:.2f}%")
        self.samples_value.config(text=str(self.sample_count))

        for name, label in [
            ("Capture", self.capture_cpu),
            ("YOLO Processing", self.yolo_cpu)
        ]:

            values = self.history[name]

            if values["cpu"]:

                label.config(
                    text=(
                        f"CPU: {values['cpu'][-1]:.2f}%"
                        f" | RAM: {values['ram'][-1]:.2f} MB"
                    )
                )

            else:

                label.config(text="Waiting for first measurement...")

        self.draw_charts()

    # ======================================
    # DRAW CHARTS
    # ======================================

    def draw_charts(self):

        colors = {"Capture": BLUE, "YOLO Processing": ORANGE}

        cpu_series = [
            (name, colors[name], self.history[name]["cpu"])
            for name in colors
        ]

        ram_series = [
            (name, colors[name], self.history[name]["ram"])
            for name in colors
        ]

        draw_line_chart(self.cpu_canvas, "CPU Usage (%)", cpu_series)
        draw_line_chart(self.ram_canvas, "RAM Usage (MB)", ram_series)

    # ======================================
    # MONITOR LOOP
    # ======================================

    def start(self):

        if self.running:
            return

        self.running = True

        self.stop_button.config(state="normal")

        self.status_label.config(text="● Monitoring active", fg=GREEN)

        self.monitor_tick()

    def monitor_tick(self):

        if not self.running:
            return

        try:

            active_pids = self.discover_processes()

            self.measure_processes(active_pids)

            self.update_interface()

            if self.found_process and not active_pids:

                self.inactive_seconds += 1

                if self.inactive_seconds >= 5:
                    self.stop_monitoring(automatic=True)
                    return

            else:
                self.inactive_seconds = 0

        except Exception as error:

            self.stop_monitoring()

            messagebox.showerror("Monitoring Error", str(error))

            return

        self.after_id = self.root.after(MONITOR_INTERVAL, self.monitor_tick)

    # ======================================
    # STOP MONITORING
    # ======================================

    def stop_monitoring(self, automatic=False):

        self.running = False

        if self.after_id is not None:

            self.root.after_cancel(self.after_id)
            self.after_id = None

        self.stop_button.config(state="disabled")

        if automatic:

            self.status_label.config(
                text="● SLS processes finished",
                fg=ORANGE
            )

        else:

            self.status_label.config(
                text="● Monitoring stopped",
                fg=RED
            )

    # ======================================
    # CLOSE WINDOW
    # ======================================

    def close_window(self):

        self.stop_monitoring()
        self.root.destroy()


# ==========================================
# MAIN
# ==========================================

if __name__ == "__main__":

    root = tk.Tk()

    app = ResourceMonitor(root)

    root.after(300, app.start)

    root.mainloop()