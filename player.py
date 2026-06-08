import csv
import sys
import tkinter as tk
from tkinter import filedialog, messagebox

import numpy as np
import matplotlib
import matplotlib.pyplot as plt
from matplotlib.widgets import Button as MplButton
from matplotlib.ticker import MultipleLocator

matplotlib.rcParams["toolbar"] = "None"


# ══════════════════════════════════════════════════════════════════════════════
#  PALETTE
# ══════════════════════════════════════════════════════════════════════════════

C = {
    "bg":           "#F0F2F5",
    "card":         "#FFFFFF",
    "header_bg":    "#0F1923",
    "header_fg":    "#FFFFFF",
    "accent":       "#1A6FEF",
    "label_fg":     "#3D4A5C",
    "entry_bg":     "#F7F9FC",
    "entry_border": "#CBD3DF",
    "entry_focus":  "#1A6FEF",
    "success":      "#1DBF73",
    "muted":        "#6B7280",
    "sep":          "#D7DDE5",
    "danger":       "#E53E3E",

    "plot_bg":      "#FFFFFF",
    "grid_major":   "#CDD5DF",
    "grid_minor":   "#E1E6EC",

    "target_c":     "#111827",
    "track_c":      "#1A6FEF",
    "fitted_c":     "#E07B00",
    "point_c":      "#E53E3E",

    "panel_bg":     "#FFFFFF",
    "panel_border": "#CBD3DF",
}

THETA = np.linspace(0, 2 * np.pi, 720)

PLOT_DELAY = 0.1

XLIM = (-1, 2.5)
YLIM = (-1, 2.5)

FIT_MIN_PTS = 10


# ══════════════════════════════════════════════════════════════════════════════
#  CSV DATA
# ══════════════════════════════════════════════════════════════════════════════

def read_csv(filename):

    data = []

    try:

        with open(filename, "r", newline="") as f:

            for row in csv.DictReader(f):

                data.append(
                    (
                        float(row["x"]),
                        float(row["y"])
                    )
                )

    except Exception as e:

        print(f"[CSV ERROR] {e}")

    return data


# ══════════════════════════════════════════════════════════════════════════════
#  CIRCLE FIT
# ══════════════════════════════════════════════════════════════════════════════

def fit_circle(xs, ys):

    if len(xs) < 3:
        return None

    x = np.asarray(xs, float)
    y = np.asarray(ys, float)

    A = np.column_stack(
        [
            2 * x,
            2 * y,
            np.ones(len(x))
        ]
    )

    b = x ** 2 + y ** 2

    try:

        c, *_ = np.linalg.lstsq(A, b, rcond=None)

        cx = c[0]
        cy = c[1]

        r2 = c[2] + cx ** 2 + cy ** 2

        if r2 <= 0:
            return None

        return (
            float(cx),
            float(cy),
            float(np.sqrt(r2))
        )

    except Exception:

        return None


# ══════════════════════════════════════════════════════════════════════════════
#  REPORT
# ══════════════════════════════════════════════════════════════════════════════

def compute_and_print_report(xs, ys, tcx, tcy, tr):

    x = np.asarray(xs, float)
    y = np.asarray(ys, float)

    d = np.hypot(x - tcx, y - tcy)

    r_err = d - tr

    abs_err = np.abs(r_err)

    fit = fit_circle(xs, ys)

    W = 48

    def row(lbl, val):

        line = f"  {lbl:<28}{val}"

        print(f"│{line:<{W}}│")

    print(f"\n┌{'─'*W}┐")
    print(f"│{'  Turning Radius REPORT':<{W}}│")
    print(f"├{'─'*W}┤")

    row("Samples",           f"{len(xs)}")
    row("Target centre",     f"({tcx:.4f}, {tcy:.4f}) m")
    row("Target radius",     f"{tr:.4f} m")

    print(f"├{'─'*W}┤")

    row("Mean radius error",  f"{np.mean(abs_err)*100:.2f} cm")
    row("RMS radius error",   f"{np.sqrt(np.mean(r_err**2))*100:.2f} cm")
    row("Max radius error",   f"{np.max(abs_err)*100:.2f} cm")
    row("Stability (σ)",      f"{np.std(r_err)*100:.2f} cm")
    row("Within ±5 cm",       f"{np.mean(abs_err < 0.05)*100:.1f} %")
    row("Within ±10 cm",      f"{np.mean(abs_err < 0.10)*100:.1f} %")

    if fit:

        fcx, fcy, fr = fit

        print(f"├{'─'*W}┤")

        row("Fitted centre",      f"({fcx:.4f}, {fcy:.4f}) m")
        row("Fitted radius",      f"{fr:.4f} m")
        row("Circularity error",  f"{abs(fr - tr)*100:.2f} cm")
        row("Centre offset",      f"{np.hypot(fcx-tcx, fcy-tcy)*100:.2f} cm")

    print(f"└{'─'*W}┘\n")


# ══════════════════════════════════════════════════════════════════════════════
#  SETUP GUI
# ══════════════════════════════════════════════════════════════════════════════

class SetupGUI:

    def __init__(self):

        self.root = tk.Tk()

        self.root.title("UWB Turning  Radius Tracker")

        self.root.resizable(False, False)

        self.root.configure(bg=C["bg"])

        self.values = None

        self.csv_path = ""

        self.build()

        self.root.mainloop()

    def build(self):

        root = self.root

        header = tk.Frame(
            root,
            bg=C["header_bg"],
            height=64
        )

        header.pack(fill="x")

        header.pack_propagate(False)

        tk.Label(
            header,
            text="◎  UWB Turning Radius TRACKER",
            bg=C["header_bg"],
            fg=C["header_fg"],
            font=("Courier New", 13, "bold"),
        ).place(relx=0.5, rely=0.5, anchor="center")

        card = tk.Frame(
            root,
            bg=C["card"],
            padx=28,
            pady=22
        )

        card.pack(
            fill="both",
            expand=True,
            padx=16,
            pady=16
        )

        self.section(card, "TARGET PARAMETERS")

        params = tk.Frame(card, bg=C["card"])

        params.pack(fill="x", pady=(8, 0))

        self.cx_var = tk.StringVar(value="0.8")
        self.cy_var = tk.StringVar(value="0.8")
        self.r_var  = tk.StringVar(value="1.0")

        self.field(params, "Centre X", self.cx_var, 0)
        self.field(params, "Centre Y", self.cy_var, 1)
        self.field(params, "Radius", self.r_var, 2)

        tk.Frame(card, bg=C["sep"], height=1).pack(fill="x", pady=18)

        self.section(card, "DATA SOURCE")

        row = tk.Frame(card, bg=C["card"])

        row.pack(fill="x", pady=(8, 0))

        self.file_display = tk.Label(
            row,
            text="No file selected",
            bg=C["entry_bg"],
            fg=C["muted"],
            font=("Courier New", 8),
            anchor="w",
            padx=8,
            pady=7,
        )

        self.file_display.pack(side="left", fill="x", expand=True)

        browse = tk.Button(
            row,
            text="Browse",
            command=self.select_file,
            bg=C["header_bg"],
            fg="white",
            font=("Courier New", 9, "bold"),
            relief="flat",
            padx=14,
            pady=7,
            cursor="hand2",
        )

        browse.pack(side="right", padx=(8, 0))

        tk.Frame(card, bg=C["sep"], height=1).pack(fill="x", pady=18)

        play = tk.Button(
            card,
            text="▶  PLAY",
            command=self.start,
            bg=C["success"],
            fg="white",
            font=("Courier New", 11, "bold"),
            relief="flat",
            pady=11,
            cursor="hand2",
        )

        play.pack(fill="x")

    def section(self, parent, text):

        tk.Label(
            parent,
            text=text,
            bg=C["card"],
            fg=C["muted"],
            font=("Courier New", 8, "bold"),
            anchor="w",
        ).pack(fill="x")

    def field(self, parent, label, var, col):

        wrap = tk.Frame(parent, bg=C["card"])

        wrap.grid(
            row=0,
            column=col,
            padx=(0, 14 if col < 2 else 0),
            sticky="ew"
        )

        parent.columnconfigure(col, weight=1)

        tk.Label(
            wrap,
            text=label,
            bg=C["card"],
            fg=C["label_fg"],
            font=("Courier New", 8),
            anchor="w",
        ).pack(fill="x", pady=(0, 3))

        entry = tk.Entry(
            wrap,
            textvariable=var,
            bg=C["entry_bg"],
            fg=C["header_bg"],
            font=("Courier New", 11),
            relief="flat",
            insertbackground=C["accent"],
            highlightthickness=1,
            highlightbackground=C["entry_border"],
            highlightcolor=C["entry_focus"],
        )

        entry.pack(fill="x", ipady=6)

    def select_file(self):

        path = filedialog.askopenfilename(
            filetypes=[("CSV Files", "*.csv")]
        )

        if path:

            self.csv_path = path

            short = path if len(path) <= 45 else "…" + path[-43:]

            self.file_display.config(
                text=short,
                fg=C["label_fg"]
            )

    def start(self):

        if not self.csv_path:

            messagebox.showerror(
                "Missing File",
                "Please select a CSV data file."
            )

            return

        try:

            cx = float(self.cx_var.get())
            cy = float(self.cy_var.get())
            r  = float(self.r_var.get())

            if r <= 0:
                raise ValueError

        except ValueError:

            messagebox.showerror(
                "Invalid Input",
                "Enter valid numeric values."
            )

            return

        self.values = (
            self.csv_path,
            cx,
            cy,
            r
        )

        self.root.destroy()


# ══════════════════════════════════════════════════════════════════════════════
#  BUTTON STYLE
# ══════════════════════════════════════════════════════════════════════════════

def style_btn(ax_btn, btn_obj, face, text_c="#0F1923"):

    btn_obj.color = face
    btn_obj.hovercolor = face

    btn_obj.label.set_fontfamily("monospace")
    btn_obj.label.set_fontsize(9)
    btn_obj.label.set_fontweight("bold")
    btn_obj.label.set_color(text_c)

    ax_btn.set_facecolor(face)

    for spine in ax_btn.spines.values():

        spine.set_edgecolor(C["sep"])
        spine.set_linewidth(1)


# ══════════════════════════════════════════════════════════════════════════════
#  PLAYER
# ══════════════════════════════════════════════════════════════════════════════

def play(csv_file, tcx, tcy, tr):

    fig = plt.figure(
        figsize=(9, 9),
        facecolor=C["plot_bg"]
    )

    fig.canvas.manager.set_window_title("UWB Turning Radius Tracker")

    ax = fig.add_axes([0.10, 0.16, 0.86, 0.76])

    btn_positions = {
        "replay": [0.18, 0.04, 0.18, 0.055],
        "home":   [0.41, 0.04, 0.18, 0.055],
        "exit":   [0.64, 0.04, 0.18, 0.055],
    }

    btn_axes = {
        k: fig.add_axes(v)
        for k, v in btn_positions.items()
    }

    btn_replay = MplButton(btn_axes["replay"], "↺  REPLAY")
    btn_home   = MplButton(btn_axes["home"],   "⌂  HOME")
    btn_exit   = MplButton(btn_axes["exit"],   "✕  EXIT")

    style_btn(btn_axes["replay"], btn_replay, "#EBF2FF")
    style_btn(btn_axes["home"],   btn_home,   "#F0F2F5")
    style_btn(btn_axes["exit"],   btn_exit,   "#FFF0F0", text_c=C["danger"])

    xs = []
    ys = []

    idx = [0]

    report_printed = [False]

    state = {
        "replay": False,
        "home": False,
        "exit": False,
    }

    data = read_csv(csv_file)

    def print_report_once():

        if not report_printed[0] and xs:

            compute_and_print_report(
                xs,
                ys,
                tcx,
                tcy,
                tr
            )

            report_printed[0] = True

    def on_close(event):

        print_report_once()

        plt.close("all")

        sys.exit()

    fig.canvas.mpl_connect("close_event", on_close)

    def on_replay(_):

        state["replay"] = True

    def on_home(_):

        state["home"] = True

    def on_exit(_):

        state["exit"] = True

    btn_replay.on_clicked(on_replay)
    btn_home.on_clicked(on_home)
    btn_exit.on_clicked(on_exit)

    def draw_axes():

        ax.set_facecolor(C["plot_bg"])

        ax.set_xlim(XLIM)
        ax.set_ylim(YLIM)

        ax.set_aspect("equal", adjustable="box")

        ax.set_xlabel(
            "X  (m)",
            fontfamily="monospace",
            fontsize=12,
            fontweight="bold",
            color="#1A1A1A"
        )

        ax.set_ylabel(
            "Y  (m)",
            fontfamily="monospace",
            fontsize=12,
            fontweight="bold",
            color="#1A1A1A"
        )

        ax.tick_params(
            labelsize=10,
            colors="#222222",
            width=1.2
        )

        for sp in ax.spines.values():

            sp.set_edgecolor("#AEB7C2")
            sp.set_linewidth(1.2)

        ax.xaxis.set_minor_locator(MultipleLocator(0.1))
        ax.yaxis.set_minor_locator(MultipleLocator(0.1))

        ax.grid(
            True,
            which="major",
            color=C["grid_major"],
            lw=1.0
        )

        ax.grid(
            True,
            which="minor",
            color=C["grid_minor"],
            lw=0.6
        )

    def draw_target():

        ax.plot(
            tcx + tr * np.cos(THETA),
            tcy + tr * np.sin(THETA),
            color=C["target_c"],
            linestyle=(0, (5, 4)),
            linewidth=1.8,
            alpha=0.7,
            zorder=2,
        )

        ax.plot(
            tcx,
            tcy,
            "+",
            color=C["target_c"],
            markersize=14,
            markeredgewidth=1.6,
            zorder=3
        )

    def draw_track():

        if len(xs) > 1:

            ax.plot(
                xs,
                ys,
                color=C["track_c"],
                linewidth=2.4,
                alpha=0.90,
                solid_capstyle="round",
                solid_joinstyle="round",
                zorder=4,
            )

        if xs:

            ax.scatter(
                xs[-1],
                ys[-1],
                s=90,
                color=C["point_c"],
                edgecolors="white",
                linewidths=1.2,
                zorder=6
            )

    def draw_fitted():

        if len(xs) < FIT_MIN_PTS:
            return None

        fit = fit_circle(xs, ys)

        if fit:

            fcx, fcy, fr = fit

            ax.plot(
                fcx + fr * np.cos(THETA),
                fcy + fr * np.sin(THETA),
                color=C["fitted_c"],
                linestyle=(0, (8, 3, 2, 3)),
                linewidth=2.0,
                alpha=0.85,
                zorder=5,
            )

            ax.plot(
                fcx,
                fcy,
                "x",
                color=C["fitted_c"],
                markersize=10,
                markeredgewidth=2,
                zorder=5
            )

        return fit

    def draw_info(fit):

        if not xs:
            return

        trn_r = fit[2] if fit else tr

        lines = [
            ("X",         f"{xs[-1]:+.4f} m"),
            ("Y",         f"{ys[-1]:+.4f} m"),
            ("Turning r", f"{trn_r:.4f} m"),
            ("Samples",   f"{len(xs)}"),
        ]

        panel_txt = "\n".join(
            f"{k:<13}{v}"
            for k, v in lines
        )

        ax.text(
            0.015,
            0.985,
            panel_txt,
            transform=ax.transAxes,
            fontsize=9,
            fontfamily="monospace",
            verticalalignment="top",
            color=C["label_fg"],
            bbox=dict(
                facecolor=C["panel_bg"],
                edgecolor=C["panel_border"],
                boxstyle="round,pad=0.55",
                linewidth=1.0,
                alpha=0.96,
            ),
            zorder=10,
        )

    def draw_title():

        fig.suptitle(
            "UWB  CIRCLE  TRACKER",
            fontfamily="monospace",
            fontsize=12,
            fontweight="bold",
            color=C["header_bg"],
            y=0.96,
        )

    while True:

        if state["exit"]:

            print_report_once()

            plt.close("all")

            sys.exit()

        if state["home"]:

            plt.close(fig)

            main()

            return

        if state["replay"]:

            state["replay"] = False

            xs.clear()
            ys.clear()

            idx[0] = 0

            report_printed[0] = False

        if idx[0] < len(data):

            xs.append(data[idx[0]][0])
            ys.append(data[idx[0]][1])

            idx[0] += 1

        else:

            print_report_once()

            plt.pause(0.08)

            continue

        ax.clear()

        draw_axes()

        draw_title()

        draw_target()

        draw_track()

        fit = draw_fitted()

        draw_info(fit)

        plt.pause(PLOT_DELAY)


# ══════════════════════════════════════════════════════════════════════════════
#  MAIN
# ══════════════════════════════════════════════════════════════════════════════

def main():

    gui = SetupGUI()

    if gui.values:

        csv_file, tcx, tcy, tr = gui.values

        play(
            csv_file,
            tcx,
            tcy,
            tr
        )


if __name__ == "__main__":

    main()