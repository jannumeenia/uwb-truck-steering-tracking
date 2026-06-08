import socket
import threading
import time
import csv
import os
import sys
from collections import deque
from datetime import datetime

import numpy as np
import matplotlib
import matplotlib.pyplot as plt
from matplotlib.widgets import Button as MplButton
from matplotlib.ticker import MultipleLocator

matplotlib.rcParams["toolbar"] = "None"

# =========================================================
# CONFIG
# =========================================================

HOST = "0.0.0.0"
PORT = 5000

A = (0, 0)
B = (0, 1.8)
C = (1.8, 0)

TARGET_CX = 0.8
TARGET_CY = 0.8
TARGET_R = 1.0

XLIM = (-1, 2.5)
YLIM = (-1, 2.5)

PLOT_DELAY = 0.03
FIT_MIN_PTS = 10

THETA = np.linspace(0, 2 * np.pi, 720)

# =========================================================
# GLOBAL STATES
# =========================================================

esp_connected = False
capture_started = False
program_running = True

csv_logger = None
current_csv_file = None

# =========================================================
# COLORS
# =========================================================

COL = {
    "bg": "#FFFFFF",
    "grid_major": "#C5CED8",
    "grid_minor": "#E0E5EB",

    "track": "#1A6FEF",
    "point": "#E53E3E",

    "target": "#111827",
    "fit": "#E07B00",
}

# =========================================================
# GET LOCAL IP
# =========================================================

def get_local_ip():

    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    try:

        s.connect(("8.8.8.8", 80))

        ip = s.getsockname()[0]

    except:

        ip = "127.0.0.1"

    finally:

        s.close()

    return ip

# =========================================================
# SAFE CSV
# =========================================================

class SafeCSV:

    def __init__(self, filename):

        self.filename = filename

        self.lock = threading.Lock()

        with open(self.filename, "w", newline="") as f:

            writer = csv.writer(f)

            writer.writerow([
                "time",
                "msg_id",
                "rA",
                "rB",
                "rC",
                "x",
                "y"
            ])

    def write(self, row):

        with self.lock:

            with open(self.filename, "a", newline="") as f:

                writer = csv.writer(f)

                writer.writerow(row)

                f.flush()

                os.fsync(f.fileno())

# =========================================================
# TRILATERATION
# =========================================================

def trilaterate(rA, rB, rC):

    x1, y1 = A
    x2, y2 = B
    x3, y3 = C

    A1 = -2*x1 + 2*x2
    B1 = -2*y1 + 2*y2
    C1 = rA*rA - rB*rB - x1*x1 + x2*x2 - y1*y1 + y2*y2

    D = -2*x2 + 2*x3
    E = -2*y2 + 2*y3
    F = rB*rB - rC*rC - x2*x2 + x3*x3 - y2*y2 + y3*y3

    denom = (E*A1 - B1*D)

    if abs(denom) < 1e-6:
        return None

    x = (C1*E - F*B1) / denom

    denom2 = (B1*D - A1*E)

    if abs(denom2) < 1e-6:
        return None

    y = (C1*D - A1*F) / denom2

    return x, y

# =========================================================
# SIMPLE KALMAN
# =========================================================

class Kalman1D:

    def __init__(self):

        self.x = 0
        self.P = 1
        self.Q = 0.02
        self.R = 0.2

    def update(self, z):

        self.P += self.Q

        K = self.P / (self.P + self.R)

        self.x += K * (z - self.x)

        self.P *= (1 - K)

        return self.x

kx = Kalman1D()
ky = Kalman1D()

# =========================================================
# DATA
# =========================================================

points = deque(maxlen=5000)

lock = threading.Lock()

# =========================================================
# CIRCLE FIT
# =========================================================

def fit_circle(xs, ys):

    if len(xs) < 3:
        return None

    x = np.asarray(xs, float)
    y = np.asarray(ys, float)

    A = np.column_stack([
        2*x,
        2*y,
        np.ones(len(x))
    ])

    b = x**2 + y**2

    try:

        c, *_ = np.linalg.lstsq(
            A,
            b,
            rcond=None
        )

        cx = c[0]
        cy = c[1]

        r2 = c[2] + cx**2 + cy**2

        if r2 <= 0:
            return None

        return (
            float(cx),
            float(cy),
            float(np.sqrt(r2))
        )

    except:

        return None

# =========================================================
# REPORT
# =========================================================

def compute_and_print_report(xs, ys):

    if len(xs) < 3:
        return

    x = np.asarray(xs, float)
    y = np.asarray(ys, float)

    d = np.hypot(
        x - TARGET_CX,
        y - TARGET_CY
    )

    r_err = d - TARGET_R

    abs_err = np.abs(r_err)

    fit = fit_circle(xs, ys)

    W = 52

    def row(lbl, val):

        line = f"  {lbl:<30}{val}"

        print(f"│{line:<{W}}│")

    print(f"\n┌{'─'*W}┐")
    print(f"│{'  TURNING RADIUS REPORT':<{W}}│")
    print(f"├{'─'*W}┤")

    row("Samples", f"{len(xs)}")

    print(f"├{'─'*W}┤")

    row(
        "Mean radius error",
        f"{np.mean(abs_err)*100:.2f} cm"
    )

    row(
        "RMS radius error",
        f"{np.sqrt(np.mean(r_err**2))*100:.2f} cm"
    )

    row(
        "Max radius error",
        f"{np.max(abs_err)*100:.2f} cm"
    )

    row(
        "Stability (σ)",
        f"{np.std(r_err)*100:.2f} cm"
    )

    if fit:

        fcx, fcy, fr = fit

        print(f"├{'─'*W}┤")

        row(
            "Fitted centre",
            f"({fcx:.4f}, {fcy:.4f})"
        )

        row(
            "Fitted radius",
            f"{fr:.4f} m"
        )

        row(
            "Circularity error",
            f"{abs(fr-TARGET_R)*100:.2f} cm"
        )

    print(f"└{'─'*W}┘\n")

# =========================================================
# CLIENT HANDLER
# =========================================================

def handle_client(conn, addr):

    global esp_connected
    global capture_started
    global csv_logger

    esp_connected = True

    print(f"\n[+] Connected : {addr}\n")

    buffer = ""

    try:

        while True:

            data = conn.recv(1024)

            if not data:
                break

            buffer += data.decode()

            while "\n" in buffer:

                line, buffer = buffer.split("\n", 1)

                line = line.strip()

                if not line:
                    continue

                try:

                    parts = line.split(",")

                    if len(parts) != 4:
                        continue

                    msg_id = int(parts[0])

                    rA = float(parts[1])
                    rB = float(parts[2])
                    rC = float(parts[3])

                    result = trilaterate(
                        rA,
                        rB,
                        rC
                    )

                    if result is None:
                        continue

                    x, y = result

                    x = kx.update(x)
                    y = ky.update(y)

                    if capture_started:

                        with lock:

                            points.append((x, y))

                        if csv_logger is not None:

                            csv_logger.write([
                                time.time(),
                                msg_id,
                                rA,
                                rB,
                                rC,
                                x,
                                y
                            ])

                    print(
                        f"ID:{msg_id:5d} | "
                        f"X:{x:.3f} "
                        f"Y:{y:.3f}"
                    )

                except Exception as e:

                    print("Parse error:", e)

    except Exception as e:

        print("Connection error:", e)

    finally:

        esp_connected = False

        conn.close()

        print(f"\n[-] Disconnected : {addr}\n")

# =========================================================
# SERVER
# =========================================================

def start_server():

    server = socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM
    )

    server.setsockopt(
        socket.SOL_SOCKET,
        socket.SO_REUSEADDR,
        1
    )

    server.bind((HOST, PORT))

    server.listen()

    hostname = socket.gethostname()

    try:

        host_ip = socket.gethostbyname(hostname)

    except:

        host_ip = "Unavailable"

    local_ip = get_local_ip()

    print("\n========================================")
    print("         UWB SERVER STARTED")
    print("========================================")
    print(f"HOST NAME : {hostname}")
    print(f"HOST IP   : {host_ip}")
    print(f"LOCAL IP  : {local_ip}")
    print(f"PORT      : {PORT}")
    print("========================================\n")

    while True:

        conn, addr = server.accept()

        threading.Thread(
            target=handle_client,
            args=(conn, addr),
            daemon=True
        ).start()

# =========================================================
# VISUALIZATION
# =========================================================

def visualization_loop():

    global capture_started
    global program_running
    global csv_logger
    global current_csv_file

    fig = plt.figure(
        figsize=(10, 9),
        facecolor="white"
    )

    fig.canvas.manager.set_window_title(
        "UWB REAL TIME TRACKER"
    )

    ax = fig.add_axes([0.08, 0.17, 0.88, 0.74])

    # =====================================================
    # BUTTONS
    # =====================================================

    btn_start_ax = fig.add_axes([0.15, 0.05, 0.20, 0.06])
    btn_stop_ax  = fig.add_axes([0.40, 0.05, 0.20, 0.06])
    btn_exit_ax  = fig.add_axes([0.65, 0.05, 0.20, 0.06])

    btn_start = MplButton(
        btn_start_ax,
        "START CAPTURE"
    )

    btn_stop = MplButton(
        btn_stop_ax,
        "STOP"
    )

    btn_exit = MplButton(
        btn_exit_ax,
        "EXIT"
    )

    # =====================================================
    # BUTTON STYLE
    # =====================================================

    def style_button(btn, axb, color):

        btn.color = color
        btn.hovercolor = color

        btn.label.set_fontsize(10)
        btn.label.set_fontweight("bold")

        axb.set_facecolor(color)

    style_button(btn_start, btn_start_ax, "#DFF5E3")
    style_button(btn_stop, btn_stop_ax, "#FFF4D6")
    style_button(btn_exit, btn_exit_ax, "#FFE5E5")

    # =====================================================
    # START CAPTURE
    # =====================================================

    def start_capture(event):

        global capture_started
        global csv_logger
        global current_csv_file

        with lock:
            points.clear()

        current_csv_file = datetime.now().strftime(
            "uwb_capture_%Y%m%d_%H%M%S.csv"
        )

        csv_logger = SafeCSV(current_csv_file)

        capture_started = True

        print("\n===================================")
        print("CAPTURE STARTED")
        print(f"CSV : {current_csv_file}")
        print("===================================\n")

    # =====================================================
    # STOP CAPTURE
    # =====================================================

    def stop_capture(event):

        global capture_started
        global csv_logger
        global current_csv_file

        if capture_started:

            with lock:
                final_points = list(points)

            xs = [p[0] for p in final_points]
            ys = [p[1] for p in final_points]

            compute_and_print_report(xs, ys)

            if current_csv_file:

                print(f"\nCSV SAVED : {current_csv_file}\n")

        capture_started = False

        csv_logger = None
        current_csv_file = None

        print("\n===================================")
        print("CAPTURE STOPPED")
        print("===================================\n")

    # =====================================================
    # EXIT PROGRAM
    # =====================================================

    def exit_program(event):

        global program_running

        if capture_started:

            stop_capture(None)

        program_running = False

    btn_start.on_clicked(start_capture)
    btn_stop.on_clicked(stop_capture)
    btn_exit.on_clicked(exit_program)

    # =====================================================
    # WINDOW CLOSE
    # =====================================================

    def on_close(event):

        global program_running

        if capture_started:

            stop_capture(None)

        program_running = False

    fig.canvas.mpl_connect(
        "close_event",
        on_close
    )

    # =====================================================
    # MAIN LOOP
    # =====================================================

    while program_running:

        ax.clear()

        ax.set_xlim(XLIM)
        ax.set_ylim(YLIM)

        ax.set_aspect("equal")

        ax.set_facecolor("white")

        ax.set_xlabel(
            "X (m)",
            fontsize=13,
            fontweight="bold"
        )

        ax.set_ylabel(
            "Y (m)",
            fontsize=13,
            fontweight="bold"
        )

        ax.tick_params(
            labelsize=11,
            colors="#111111",
            width=1.2
        )

        ax.xaxis.set_minor_locator(
            MultipleLocator(0.1)
        )

        ax.yaxis.set_minor_locator(
            MultipleLocator(0.1)
        )

        ax.grid(
            True,
            which="major",
            color="#C8D0D8",
            linewidth=1.0
        )

        ax.grid(
            True,
            which="minor",
            color="#E4E9EE",
            linewidth=0.7
        )

        # =================================================
        # STATUS PANEL
        # =================================================

        esp_status = (
            "CONNECTED"
            if esp_connected
            else "WAITING"
        )

        capture_status = (
            "RUNNING"
            if capture_started
            else "STOPPED"
        )

        csv_name = (
            current_csv_file
            if current_csv_file
            else "None"
        )

        status_text = (
            f"ESP32   : {esp_status}\n"
            f"CAPTURE : {capture_status}\n"
            f"SAMPLES : {len(points)}\n"
            f"CSV     : {csv_name}"
        )

        ax.text(
            0.015,
            0.985,
            status_text,
            transform=ax.transAxes,
            fontsize=10,
            family="monospace",
            verticalalignment="top",
            bbox=dict(
                facecolor="white",
                edgecolor="#C7D0DA",
                boxstyle="round,pad=0.6"
            )
        )

        # =================================================
        # TARGET CIRCLE
        # =================================================

        ax.plot(
            TARGET_CX + TARGET_R*np.cos(THETA),
            TARGET_CY + TARGET_R*np.sin(THETA),
            linestyle=(0, (5, 4)),
            linewidth=2,
            color="#111827"
        )

        ax.plot(
            TARGET_CX,
            TARGET_CY,
            "+",
            markersize=15,
            markeredgewidth=2,
            color="#111827"
        )

        # =================================================
        # TRACK
        # =================================================

        with lock:

            current_points = list(points)

        xs = [p[0] for p in current_points]
        ys = [p[1] for p in current_points]

        if len(xs) > 1:

            ax.plot(
                xs,
                ys,
                color="#1A6FEF",
                linewidth=2.5
            )

        if xs:

            ax.scatter(
                xs[-1],
                ys[-1],
                s=90,
                color="#E53E3E",
                edgecolors="white",
                linewidths=1.2,
                zorder=5
            )

        # =================================================
        # FITTED CIRCLE + LIVE INFO
        # =================================================

        estimated_radius = TARGET_R

        if len(xs) >= FIT_MIN_PTS:

            fit = fit_circle(xs, ys)

            if fit:

                fcx, fcy, fr = fit

                estimated_radius = fr

                ax.plot(
                    fcx + fr*np.cos(THETA),
                    fcy + fr*np.sin(THETA),
                    color="#E07B00",
                    linestyle=(0, (8, 3, 2, 3)),
                    linewidth=2
                )

                ax.plot(
                    fcx,
                    fcy,
                    "x",
                    color="#E07B00",
                    markersize=10,
                    markeredgewidth=2
                )

        # =================================================
        # LIVE COORD PANEL
        # =================================================

        if xs:

            info_text = (
                f"X           {xs[-1]:+.4f} m\n"
                f"Y           {ys[-1]:+.4f} m\n"
                f"Est Radius  {estimated_radius:.4f} m\n"
            )

            ax.text(
                0.68,
                0.985,
                info_text,
                transform=ax.transAxes,
                fontsize=10,
                family="monospace",
                verticalalignment="top",
                bbox=dict(
                    facecolor="white",
                    edgecolor="#C7D0DA",
                    boxstyle="round,pad=0.6"
                )
            )

        # =================================================
        # TITLE
        # =================================================

        fig.suptitle(
            "UWB REAL TIME Turning Radius TRACKER",
            fontsize=14,
            fontweight="bold"
        )

        plt.pause(PLOT_DELAY)

    plt.close("all")

    os._exit(0)

# =========================================================
# MAIN
# =========================================================

if __name__ == "__main__":

    threading.Thread(
        target=start_server,
        daemon=True
    ).start()

    visualization_loop()