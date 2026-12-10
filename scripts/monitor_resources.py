
import json
import os
import socket
import threading
import time

from datetime import datetime

import psutil


# ==========================================
# MONITOR CONFIGURATION
# ==========================================

MONITOR_INTERVAL = 3.0

PROCESS_NAME = "SLS Cloud Server"

BYTES_TO_MB = 1024 ** 2
BYTES_TO_MBPS = 1_000_000 / 8


# ==========================================
# RESOURCE MONITOR
# ==========================================

class ResourceMonitor:

    def __init__(self, connection, interval=MONITOR_INTERVAL):

        self.connection = connection
        self.interval = 3.0

        self.process = psutil.Process(os.getpid())

        self.running = False
        self.thread = None

        self.stop_event = threading.Event()

        self.start_time = time.monotonic()

        self.previous_network = psutil.net_io_counters()
        self.previous_sample_time = time.monotonic()

        self.sample_count = 0

        # Initialize CPU measurements.
        self.process.cpu_percent(interval=None)
        psutil.cpu_percent(interval=None)

    # ======================================
    # NETWORK MEASUREMENTS
    # ======================================

    def measure_network(self):

        current_network = psutil.net_io_counters()
        current_time = time.monotonic()

        elapsed = current_time - self.previous_sample_time

        if elapsed <= 0:
            elapsed = self.interval

        received_bytes = max(
            0,
            current_network.bytes_recv - self.previous_network.bytes_recv
        )

        sent_bytes = max(
            0,
            current_network.bytes_sent - self.previous_network.bytes_sent
        )

        received_mb = current_network.bytes_recv / BYTES_TO_MB
        sent_mb = current_network.bytes_sent / BYTES_TO_MB

        download_speed = received_bytes / elapsed / BYTES_TO_MBPS
        upload_speed = sent_bytes / elapsed / BYTES_TO_MBPS

        self.previous_network = current_network
        self.previous_sample_time = current_time

        return {
            "network_received_mb": round(received_mb, 3),
            "network_sent_mb": round(sent_mb, 3),
            "download_speed_mbps": round(download_speed, 3),
            "upload_speed_mbps": round(upload_speed, 3)
        }

    # ======================================
    # COLLECT RESOURCE MEASUREMENTS
    # ======================================

    def collect_measurement(self):

        # Cloud server process.
        process_cpu = self.process.cpu_percent(interval=None)

        process_memory = self.process.memory_info()

        process_ram_mb = process_memory.rss / BYTES_TO_MB

        # Entire Azure VM.
        system_cpu = psutil.cpu_percent(interval=None)

        system_memory = psutil.virtual_memory()

        system_ram_mb = system_memory.used / BYTES_TO_MB

        # Network.
        network_data = self.measure_network()

        elapsed = time.monotonic() - self.start_time

        measurement = {
            "timestamp": datetime.now().astimezone().isoformat(
                timespec="seconds"
            ),

            "process_name": PROCESS_NAME,
            "pid": self.process.pid,

            "process_cpu_percent": round(process_cpu, 2),
            "process_ram_mb": round(process_ram_mb, 2),

            "system_cpu_percent": round(system_cpu, 2),
            "system_ram_mb": round(system_ram_mb, 2),
            "system_ram_percent": round(system_memory.percent, 2),

            **network_data,

            "elapsed_seconds": round(elapsed, 2)
        }

        return measurement

    # ======================================
    # SEND MEASUREMENTS TO CLIENT
    # ======================================

    def send_measurement(self, measurement):

        message = json.dumps(measurement).encode("utf-8") + b"\n"

        self.connection.sendall(message)

    
    # ======================================
    # MONITORING LOOP
    # ======================================

    def monitor_loop(self):

        # Wait 3 seconds before the first measurement.
        next_sample_time = time.monotonic() + self.interval

        try:

            while self.running:

                wait_duration = max(
                    0,
                    next_sample_time - time.monotonic()
                )

                if self.stop_event.wait(wait_duration):
                    break

                if not self.running:
                    break

                measurement = self.collect_measurement()

                self.send_measurement(measurement)

                self.sample_count += 1

                next_sample_time += self.interval

                current_time = time.monotonic()

                if next_sample_time <= current_time:
                    next_sample_time = current_time + self.interval

        except (ConnectionError, OSError):
            pass

        except psutil.Error:
            pass

        except Exception:
            pass

        finally:
            self.running = False
            self.stop_event.set()

    # ======================================
    # START MONITORING
    # ======================================

    def start(self):

        if self.running:
            return

        self.running = True
        self.stop_event.clear()

        self.thread = threading.Thread(
            target=self.monitor_loop,
            daemon=True,
            name="SLS-Resource-Monitor"
        )

        self.thread.start()

    # ======================================
    # STOP MONITORING
    # ======================================

    def stop(self):

        self.running = False
        self.stop_event.set()

        if self.thread is not None:

            if self.thread is not threading.current_thread():
                self.thread.join(timeout=4)
