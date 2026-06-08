"""
Generate comprehensive UWB Truck Steering Tracking technical report (DOCX).
Run: python generate_report.py
"""

import os
from datetime import datetime

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

BASE = os.path.dirname(os.path.abspath(__file__))
REPORT_DIR = os.path.join(BASE, "report_assets")
OUTPUT = os.path.join(BASE, "UWB_Truck_Steering_Tracking_Report.docx")
CIRCUIT_IMG = os.path.join(BASE, "circuit_image.png")


def ensure_dir():
    os.makedirs(REPORT_DIR, exist_ok=True)


# ── Diagram style palette ───────────────────────────────────────────────────

PALETTE = {
    "title": "#0F2744",
    "primary": "#1A6FEF",
    "success": "#0D9B6A",
    "warning": "#E07B00",
    "danger": "#D93B3B",
    "purple": "#5B4FCF",
    "gray": "#64748B",
    "light_blue": "#EBF3FF",
    "light_green": "#E6F7F0",
    "light_orange": "#FFF5E6",
    "light_red": "#FFEBEB",
    "light_purple": "#EEEDFC",
    "shadow": "#CBD5E1",
    "arrow": "#334155",
    "bg_zone": "#F8FAFC",
}


def _setup_figure(w, h, title, subtitle=None):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")
    ax.set_facecolor("white")
    fig.patch.set_facecolor("white")
    ax.text(50, 97, title, ha="center", va="top", fontsize=16, fontweight="bold",
            color=PALETTE["title"], family="sans-serif")
    if subtitle:
        ax.text(50, 93.5, subtitle, ha="center", va="top", fontsize=10,
                color=PALETTE["gray"], style="italic")
    return fig, ax


def _shadow_box(ax, x, y, w, h, dx=0.35, dy=-0.35):
    s = FancyBboxPatch((x + dx, y + dy), w, h, boxstyle="round,pad=0.02,rounding_size=0.8",
                       facecolor=PALETTE["shadow"], edgecolor="none", alpha=0.55, zorder=1)
    ax.add_patch(s)


def _rounded_box(ax, x, y, w, h, text, fc, ec, fs=8.5, bold=False, zorder=3, title_line=None):
    _shadow_box(ax, x, y, w, h)
    b = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.8",
                       facecolor=fc, edgecolor=ec, linewidth=2.2, zorder=zorder)
    ax.add_patch(b)
    if title_line:
        ax.text(x + w / 2, y + h - 0.9, title_line, ha="center", va="top",
                fontsize=fs + 0.3, fontweight="bold", color=ec, zorder=zorder + 1)
        ax.text(x + w / 2, y + h / 2 - 0.8, text, ha="center", va="center",
                fontsize=fs - 0.3, color="#1E293B", zorder=zorder + 1, linespacing=1.25)
    else:
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
                fontsize=fs, fontweight="bold" if bold else "normal",
                color="#1E293B", zorder=zorder + 1, linespacing=1.35)


def _straight_arrow(ax, x1, y1, x2, y2, color, lw=2.0, style="-|>", ls="-"):
    """Straight-line arrow only (no curves)."""
    a = FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style, color=color,
                        linewidth=lw, linestyle=ls, mutation_scale=13, zorder=2)
    ax.add_patch(a)


def _label(ax, x, y, text, color="#334155", fs=7.5, ha="center", va="center"):
    ax.text(x, y, text, ha=ha, va=va, fontsize=fs, color=color, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.28", fc="white", ec="#CBD5E1", alpha=0.98, lw=0.7),
            zorder=5)


def _orth_arrow(ax, points, color, lw=2.0, style="-|>", ls="-"):
    """Right-angle path through (x,y) waypoints; arrowhead on last segment."""
    for i in range(len(points) - 2):
        _straight_arrow(ax, *points[i], *points[i + 1], color, lw, style="-", ls=ls)
    _straight_arrow(ax, *points[-2], *points[-1], color, lw, style=style, ls=ls)


def _save_fig(fig, filename):
    path = os.path.join(REPORT_DIR, filename)
    fig.savefig(path, dpi=200, bbox_inches="tight", facecolor="white", pad_inches=0.15)
    plt.close(fig)
    return path


# ── Diagram generators ──────────────────────────────────────────────────────

def draw_system_architecture():
    fig, ax = _setup_figure(14, 10, "System Architecture",
                            "UWB RTLS with 3 Anchors, 1 Mobile Tag, and PC Data Logger")

    # Zone backgrounds (more vertical room, no overlap at bottom)
    for zx, zy, zw, zh, zc, zlabel in [
        (2, 14, 26, 78, "#E6F7F0", "UWB FIELD NODES"),
        (33, 14, 28, 78, "#FFEBEB", "MOBILE TARGET"),
        (66, 14, 30, 78, "#EEEDFC", "HOST SYSTEM"),
    ]:
        z = FancyBboxPatch((zx, zy), zw, zh, boxstyle="round,pad=0.01,rounding_size=1.2",
                           facecolor=zc, edgecolor="#CBD5E1", linewidth=1.2, alpha=0.45, zorder=0)
        ax.add_patch(z)
        ax.text(zx + zw / 2, zy + zh - 1.5, zlabel, ha="center", va="top", fontsize=7.5,
                fontweight="bold", color=PALETTE["gray"], zorder=6,
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))

    aw, ah = 20, 16
    anchor_x = 5
    # Anchor centres: (right_edge_x, mid_y)
    anchor_pts = [
        (anchor_x, 70, "ANCHOR A", "Main Gateway\nESP32 + DW1000\nAddr: 0x0001\nWiFi + UWB",
         PALETTE["light_green"], PALETTE["success"]),
        (anchor_x, 47, "ANCHOR B", "Slave Node\nESP32 + DW1000\nAddr: 0x0002\nUWB only",
         PALETTE["light_orange"], PALETTE["warning"]),
        (anchor_x, 24, "ANCHOR C", "Slave Node\nESP32 + DW1000\nAddr: 0x0003\nUWB only",
         PALETTE["light_orange"], PALETTE["warning"]),
    ]
    for x, y, title, body, fc, ec in anchor_pts:
        _rounded_box(ax, x, y, aw, ah, body, fc, ec, fs=7.5, title_line=title)

    tag_x, tag_y = 40, 46
    tag_w, tag_h = 20, 18
    _rounded_box(ax, tag_x, tag_y, tag_w, tag_h,
                 "On Truck / Test Rig\nESP32 + DW1000\nAddr: 0x0005\nInitiates BLINK",
                 PALETTE["light_red"], PALETTE["danger"], fs=7.5, title_line="MOBILE TAG")
    tag_mid = (tag_x + tag_w / 2, tag_y + tag_h / 2)

    pc_x, pc_y = 72, 44
    _rounded_box(ax, pc_x, pc_y, 20, 20,
                 "Python Server\ndata_share.py\nTCP : 5000\nTrilaterate + Kalman\nPlot + CSV",
                 PALETTE["light_purple"], PALETTE["purple"], fs=7.5, title_line="PC / LAPTOP")

    anchor_right = anchor_x + aw
    tag_left = tag_x

    # UWB: three separate straight horizontal arrows (staggered y, no curves)
    uwb_ys = [78, 55, 32]  # mid-y of each anchor box
    for ay in uwb_ys:
        _straight_arrow(ax, anchor_right, ay, tag_left, ay, PALETTE["gray"], lw=1.6, style="<|-|>")
    _label(ax, 31, 50, "UWB TWR", PALETTE["primary"], fs=8)

    # Slave reports: straight vertical bus on far left (outside boxes)
    bus_x = 3
    _straight_arrow(ax, bus_x, 55, bus_x, 78, PALETTE["warning"], lw=1.4, ls="--")
    _straight_arrow(ax, bus_x, 32, bus_x, 78, PALETTE["warning"], lw=1.4, ls="--")
    _straight_arrow(ax, bus_x, 55, anchor_x, 55, PALETTE["warning"], lw=1.2, ls="--", style="-")
    _straight_arrow(ax, bus_x, 32, anchor_x, 32, PALETTE["warning"], lw=1.2, ls="--", style="-")
    _label(ax, 3, 66, "0x60", PALETTE["warning"], fs=7)

    # WiFi TCP: orthogonal path above boxes, below title area
    wifi_y = 86
    _orth_arrow(ax, [
        (anchor_right, 78), (anchor_right, wifi_y), (pc_x, wifi_y), (pc_x, 64),
    ], PALETTE["primary"], lw=2.2)
    _label(ax, 50, wifi_y + 2, "WiFi TCP: msg_id, rA, rB, rC", PALETTE["primary"], fs=7.5)

    # Physical layout inset (bottom-right, clear of PC box)
    ix, iy, iw, ih = 68, 16, 26, 24
    inset = FancyBboxPatch((ix, iy), iw, ih, boxstyle="round,pad=0.02,rounding_size=0.8",
                           facecolor="white", edgecolor="#94A3B8", linewidth=1.5, zorder=2)
    ax.add_patch(inset)
    ax.text(ix + iw / 2, iy + ih - 2, "Physical Layout (m)", ha="center", fontsize=8,
            fontweight="bold", color=PALETTE["title"])
    pts = {"A": (ix + 4, iy + 5), "B": (ix + 4, iy + 15), "C": (ix + 18, iy + 5)}
    for name, (px, py) in pts.items():
        c = PALETTE["success"] if name == "A" else PALETTE["warning"]
        ax.plot(px, py, "s", markersize=10, color=c, zorder=3)
        ax.text(px, py - 2, name, ha="center", fontsize=7.5, fontweight="bold", color=c)
    ax.plot([ix + 4, ix + 4, ix + 18], [iy + 5, iy + 15, iy + 5], "--", color="#94A3B8", lw=1)
    tcx, tcy = ix + 11, iy + 10
    ax.plot(tcx, tcy, "o", markersize=8, color=PALETTE["danger"], zorder=3)
    circle = plt.Circle((tcx, tcy), 4.5, fill=False, linestyle=":", color=PALETTE["title"], lw=1)
    ax.add_patch(circle)
    ax.text(ix + iw / 2, iy + 2, "Target R = 1.0 m", ha="center", fontsize=7, color=PALETTE["gray"])

    # Legend (bottom-left, single row)
    leg_y = 17
    for i, (c, lbl) in enumerate([
        (PALETTE["success"], "Main Anchor"),
        (PALETTE["warning"], "Slave Anchor"),
        (PALETTE["danger"], "Mobile Tag"),
        (PALETTE["purple"], "PC Logger"),
    ]):
        lx = 6 + i * 23
        ax.plot(lx, leg_y, "s", markersize=9, color=c)
        ax.text(lx + 1.5, leg_y, lbl, va="center", fontsize=7, color="#334155")

    return _save_fig(fig, "system_architecture.png")


def draw_protocol_diagram():
    fig, ax = _setup_figure(14, 12, "UWB Ranging Protocol & Network Stack",
                            "Sequence diagram + layered communication model")

    seq_top, seq_bot = 40, 89
    actors = [
        (8, "TAG\n0x0005"),
        (26, "ANCHOR A\n(Main)"),
        (46, "ANCHOR B\n0x0002"),
        (66, "ANCHOR C\n0x0003"),
        (88, "PC\n:5000"),
    ]
    actor_colors = [PALETTE["danger"], PALETTE["success"], PALETTE["warning"],
                    PALETTE["warning"], PALETTE["purple"]]

    ax.text(50, 91.5, "RANGING SEQUENCE (per cycle)", ha="center", fontsize=10,
            fontweight="bold", color=PALETTE["title"])

    for (x, name), col in zip(actors, actor_colors):
        _rounded_box(ax, x - 5, seq_bot - 3.5, 10, 5.5, name, "white", col, fs=7, bold=True)
        ax.plot([x, x], [seq_top, seq_bot - 3.5], color=col, lw=1.2, ls="--", alpha=0.6, zorder=1)

    # Messages: straight horizontal arrows; labels alternate above/below
    messages = [
        (8, 84, 26, "1. BLINK", PALETTE["danger"], "-", 1),
        (26, 79, 8, "2. RANGING_INIT", PALETTE["success"], "-", -1),
        (26, 74, 8, "3. TWR exchange", PALETTE["success"], "-", 1),
        (46, 69, 8, "4. TWR with Tag", PALETTE["warning"], "-", -1),
        (46, 64, 26, "5. Report rB (0x60)", PALETTE["warning"], "--", 1),
        (66, 59, 8, "6. TWR with Tag", PALETTE["warning"], "-", -1),
        (66, 54, 26, "7. Report rC (0x60)", PALETTE["warning"], "--", 1),
        (26, 48, 88, "8. TCP: msg_id,rA,rB,rC", PALETTE["primary"], "-", -1),
    ]
    for x1, y, x2, lbl, col, ls, yoff in messages:
        style = "-|>" if ls == "-" else "->"
        _straight_arrow(ax, x1, y, x2, y, col, lw=1.6, style=style, ls=ls)
        mx = (x1 + x2) / 2
        ty = y + (2.5 if yoff > 0 else -2.5)
        ax.text(mx, ty, lbl, ha="center", va="center", fontsize=6.8, color=col, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="#E2E8F0", alpha=0.95, lw=0.5), zorder=5)

    # range_A note on Anchor A lifeline (no extra arrow)
    _rounded_box(ax, 22, 70.5, 9, 3.2, "range_A done", "#E6F7F0", PALETTE["success"], fs=6.5, bold=True)

    # Step 9-10: processing box under PC
    _rounded_box(ax, 78, 41, 20, 5.5,
                 "9. Trilaterate\nKalman · Plot · CSV",
                 PALETTE["light_purple"], PALETTE["purple"], fs=7, bold=True)
    _straight_arrow(ax, 88, seq_top, 88, 46.5, PALETTE["purple"], lw=1.2, ls="--", style="-")

    # ── OSI-style stack (bottom) ──
    ax.text(50, 36, "COMMUNICATION STACK", ha="center", fontsize=10,
            fontweight="bold", color=PALETTE["title"])

    layers = [
        ("Application", "BLINK, RANGING_INIT, Range Report 0x60, CSV payload", "#DBEAFE", "#1A6FEF"),
        ("Transport", "WiFi 802.11 TCP/IP, port 5000, persistent socket", "#E0E7FF", "#5B4FCF"),
        ("Link / MAC", "DW1000Ng RTLS, ISO/IEC 24730-62 TWR, frame filtering", "#D1FAE5", "#0D9B6A"),
        ("Physical", "UWB Ch.5, 850 kbps, 16 MHz PRF, Preamble 256, Code 3", "#FEF3C7", "#D97706"),
    ]
    ly = 30
    for name, desc, fc, ec in layers:
        b = FancyBboxPatch((8, ly), 84, 5, boxstyle="round,pad=0.02,rounding_size=0.5",
                           facecolor=fc, edgecolor=ec, linewidth=1.8, zorder=2)
        ax.add_patch(b)
        ax.text(12, ly + 2.5, name, ha="left", va="center", fontsize=8.5, fontweight="bold", color=ec)
        ax.text(32, ly + 2.5, desc, ha="left", va="center", fontsize=7.5, color="#334155")
        ly -= 6

    pkt = FancyBboxPatch((8, 3), 84, 4.5, boxstyle="round,pad=0.02,rounding_size=0.5",
                         facecolor="#F8FAFC", edgecolor="#64748B", linewidth=1.5, zorder=2)
    ax.add_patch(pkt)
    ax.text(50, 6.2, "TCP Payload:  msg_id , rA , rB , rC", ha="center", fontsize=8,
            fontweight="bold", color=PALETTE["title"])
    ax.text(50, 4.3, "Example:  42, 1.234, 2.105, 1.876", ha="center", fontsize=7.5,
            family="monospace", color="#1E293B")

    return _save_fig(fig, "protocol_diagram.png")


def _diamond(ax, cx, cy, w, h, text, fc, ec, fs=8):
    verts = [(cx, cy + h / 2), (cx + w / 2, cy), (cx, cy - h / 2), (cx - w / 2, cy), (cx, cy + h / 2)]
    d = mpatches.Polygon(verts, closed=True, facecolor=fc, edgecolor=ec, linewidth=2, zorder=3)
    ax.add_patch(d)
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fs, color="#1E293B",
            fontweight="bold", zorder=4, linespacing=1.2)


def _terminator(ax, cx, cy, w, h, text, fc, ec, fs=8.5):
    _shadow_box(ax, cx - w / 2, cy - h / 2, w, h)
    b = FancyBboxPatch((cx - w / 2, cy - h / 2), w, h,
                       boxstyle="round,pad=0.12,rounding_size=2.5",
                       facecolor=fc, edgecolor=ec, linewidth=2.2, zorder=3)
    ax.add_patch(b)
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fs, fontweight="bold",
            color=ec, zorder=4)


def _process(ax, cx, cy, w, h, text, fc, ec, fs=8):
    _shadow_box(ax, cx - w / 2, cy - h / 2, w, h)
    b = FancyBboxPatch((cx - w / 2, cy - h / 2), w, h,
                       boxstyle="round,pad=0.02,rounding_size=0.6",
                       facecolor=fc, edgecolor=ec, linewidth=2, zorder=3)
    ax.add_patch(b)
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fs, color="#1E293B", zorder=4, linespacing=1.3)


def _flow_arrow(ax, x1, y1, x2, y2):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="-|>", color=PALETTE["arrow"], lw=2.0,
                                mutation_scale=16), zorder=2)


def draw_flowchart(title, steps, filename):
    """
    Professional flowchart.
    Prefix conventions:
      [text]  = terminator (START/END/phase label)
      ?text   = decision diamond
      >text   = I/O or important output
      @text   = subprocess / library call
      default = process rectangle
    """
    n = len(steps)
    row_h = 8.5
    top_margin = 11
    fig_h = max(10, n * row_h * 0.14 + 2.8)
    fig, ax = plt.subplots(figsize=(9, fig_h))
    y_max = (n - 1) * row_h + top_margin + 8
    ax.set_xlim(0, 100)
    ax.set_ylim(0, y_max)
    ax.axis("off")
    fig.patch.set_facecolor("white")

    ax.text(50, y_max - 1.5, title, ha="center", va="top", fontsize=13,
            fontweight="bold", color=PALETTE["title"])
    ax.plot([3, 97], [y_max - 5, y_max - 5], color="#E2E8F0", lw=1)

    cx = 50
    bw, bh = 50, 5.0
    dw, dh = 28, 6.0

    # Top-to-bottom flow: step 0 (START) at top
    positions = []
    for i, step in enumerate(steps):
        positions.append((cx, y_max - top_margin - i * row_h))

    for i, (step, (px, py)) in enumerate(zip(steps, positions)):
        if step.startswith("["):
            txt = step[1:-1]
            is_phase = "LOOP" in txt or "START" in txt
            if is_phase:
                fc = "#DBEAFE" if "START" in txt else "#FEF3C7"
                ec = PALETTE["primary"] if "START" in txt else PALETTE["warning"]
            else:
                fc, ec = "#F1F5F9", PALETTE["gray"]
            _terminator(ax, px, py, bw if is_phase else 44, 5.5, txt, fc, ec, fs=9 if is_phase else 8)
        elif step.startswith("?"):
            _diamond(ax, px, py, dw, dh, step[1:], "#FFF7ED", PALETTE["warning"], fs=7.8)
        elif step.startswith(">"):
            _process(ax, px, py, bw, bh, step[1:], "#F0FDF4", PALETTE["success"], fs=8)
        elif step.startswith("@"):
            _process(ax, px, py, bw, bh, step[1:], "#EDE9FE", PALETTE["purple"], fs=7.8)
        else:
            _process(ax, px, py, bw, bh, step, "#F8FAFC", "#64748B", fs=8)

        if i < n - 1:
            _, py_next = positions[i + 1]
            gap_top = dh / 2 + 0.6 if step.startswith("?") else 3.2
            gap_bot = 3.6 if steps[i + 1].startswith("?") else 3.2
            _flow_arrow(ax, px, py - gap_top, px, py_next + gap_bot)

    # Legend strip
    leg_items = [
        ("#DBEAFE", PALETTE["primary"], "Start / Phase"),
        ("#F8FAFC", "#64748B", "Process"),
        ("#FFF7ED", PALETTE["warning"], "Decision"),
        ("#F0FDF4", PALETTE["success"], "Output / Action"),
        ("#EDE9FE", PALETTE["purple"], "Library / API"),
    ]
    lx = 8
    for fc, ec, lbl in leg_items:
        b = FancyBboxPatch((lx, 0.8), 3, 1.8, boxstyle="round,pad=0.05",
                           facecolor=fc, edgecolor=ec, linewidth=1.2)
        ax.add_patch(b)
        ax.text(lx + 4, 1.7, lbl, va="center", fontsize=7, color="#475569")
        lx += 18

    return _save_fig(fig, filename)


def generate_all_flowcharts():
    charts = {}
    charts["tag"] = draw_flowchart("Tag Firmware Flowchart — tag_uwb.ino", [
        "[START — setup()]",
        "@Serial.begin(115200)",
        "@DW1000Ng::initializeNoInterrupt(SS, RST=27)",
        "@applyConfiguration(DEFAULT_CONFIG)",
        "@enableFrameFiltering(TAG_FILTER)",
        "Configure EUI, NetworkId, AntennaDelay",
        "@applySleepConfiguration(SLEEP_CONFIG)",
        "Set preamble / SFD / RX timeouts",
        "[MAIN LOOP — loop()]",
        "@deepSleep() → delay → spiWakeup()",
        "@tagTwrLocalize(1500)",
        "?TWR\nsuccessful?",
        ">Broadcast BLINK & participate in ranging",
        "Update adaptive blink_rate",
    ], "flow_tag.png")

    charts["main_anchor"] = draw_flowchart("Main Anchor Flowchart — main_anchor.ino", [
        "[START — setup()]",
        "@connectWiFi() — join access point",
        "@connectServer() — TCP to PC :5000",
        "@DW1000Ng init — device address = 1",
        "[MAIN LOOP — loop()]",
        "?WiFi\nconnected?",
        ">Reconnect WiFi if dropped",
        "?TCP\nconnected?",
        ">Reconnect TCP if dropped",
        "@DW1000NgRTLS::receiveFrame()",
        "?Received\nBLINK frame?",
        "@transmitRangingInitiation()\n@anchorRangeAccept() → range_A",
        "?Received\n0x60 report?",
        "Parse range_B or range_C from frame",
        "?got_B AND\ngot_C ready?",
        ">Send TCP: msg_id,rA,rB,rC",
        "Reset got_B, got_C flags",
    ], "flow_main_anchor.png")

    charts["anchor_b"] = draw_flowchart("Anchor B Flowchart — anchor_b.ino", [
        "[START — setup()]",
        "@DW1000Ng init — device address = 2",
        "@setPreambleDetectionTimeout(64)",
        "Set SFD timeout & RX wait period",
        "[MAIN LOOP — loop()]",
        "@anchorRangeAccept(RANGING_CONFIRM)",
        "?Ranging\nsuccessful?",
        "Store range_self = result.range",
        ">transmitRangeReport() → Anchor A",
        ">Serial: range (m) + RX power (dBm)",
    ], "flow_anchor_b.png")

    charts["anchor_c"] = draw_flowchart("Anchor C Flowchart — anchor_c.ino", [
        "[START — setup()]",
        "@DW1000Ng init — device address = 3",
        "Set preamble / SFD / RX timeouts",
        "[MAIN LOOP — loop()]",
        "@anchorRangeAccept(ACTIVITY_FINISHED)",
        "?Ranging\nsuccessful?",
        "Store range_self = result.range",
        ">transmitRangeReport() → Anchor A",
        ">Serial: range (m) + RX power (dBm)",
    ], "flow_anchor_c.png")

    charts["python"] = draw_flowchart("Python Server Flowchart — data_share.py", [
        "[MAIN — __main__]",
        "@Start TCP server thread (port 5000)",
        "@Start visualization_loop() — Matplotlib GUI",
        "[SERVER THREAD]",
        "@server.accept() — wait for ESP32",
        "@handle_client() — read TCP stream",
        "Parse CSV line: msg_id, rA, rB, rC",
        "@trilaterate(rA, rB, rC) → (x, y)",
        "@Kalman1D.update(x) & Kalman1D.update(y)",
        "?capture_started\nflag set?",
        ">Append (x,y) to track deque",
        ">SafeCSV.write() — log to file",
        "[GUI LOOP — 30 ms refresh]",
        "Draw target circle + live track",
        "@fit_circle() if ≥ 10 points",
        "Handle START / STOP / EXIT buttons",
    ], "flow_python.png")

    return charts


# ── DOCX helpers ──────────────────────────────────────────────────────────────

def set_doc_styles(doc):
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)
    for level in range(1, 4):
        hs = doc.styles[f"Heading {level}"]
        hs.font.name = "Calibri"
        hs.font.color.rgb = RGBColor(0x1A, 0x47, 0x8A)


def add_toc(doc):
  p = doc.add_paragraph()
  run = p.add_run()
  fldChar = OxmlElement("w:fldChar")
  fldChar.set(qn("w:fldCharType"), "begin")
  run._r.append(fldChar)
  run = p.add_run()
  instrText = OxmlElement("w:instrText")
  instrText.set(qn("xml:space"), "preserve")
  instrText.text = 'TOC \\o "1-3" \\h \\z \\u'
  run._r.append(instrText)
  run = p.add_run()
  fldChar = OxmlElement("w:fldChar")
  fldChar.set(qn("w:fldCharType"), "separate")
  run._r.append(fldChar)
  run = p.add_run("Right-click and select 'Update Field' to refresh Table of Contents.")
  run.font.italic = True
  run.font.size = Pt(10)
  run.font.color.rgb = RGBColor(0x88, 0x88, 0x88)
  run = p.add_run()
  fldChar = OxmlElement("w:fldChar")
  fldChar.set(qn("w:fldCharType"), "end")
  run._r.append(fldChar)


def add_heading(doc, text, level=1):
    return doc.add_heading(text, level=level)


def add_para(doc, text, bold=False):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold = bold
    return p


def add_bullets(doc, items):
    for item in items:
        doc.add_paragraph(item, style="List Bullet")


def add_numbered(doc, items):
    for item in items:
        doc.add_paragraph(item, style="List Number")


def add_image(doc, path, width=Inches(6.2), caption=None):
    if os.path.exists(path):
        doc.add_picture(path, width=width)
        last = doc.paragraphs[-1]
        last.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if caption:
            cp = doc.add_paragraph(caption)
            cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            cp.runs[0].italic = True
            cp.runs[0].font.size = Pt(10)
    else:
        add_para(doc, f"[Image not found: {path}]")


def add_code_block(doc, code):
    p = doc.add_paragraph()
    run = p.add_run(code)
    run.font.name = "Consolas"
    run.font.size = Pt(8.5)
    p.paragraph_format.left_indent = Cm(0.5)
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), "F5F5F5")
    p._p.get_or_add_pPr().append(shading)


def add_table(doc, headers, rows):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    hdr = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = h
        for p in hdr[i].paragraphs:
            for r in p.runs:
                r.bold = True
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            table.rows[ri + 1].cells[ci].text = str(val)
    doc.add_paragraph()


# ── Main report builder ───────────────────────────────────────────────────────

def build_report():
    ensure_dir()
    arch_img = draw_system_architecture()
    proto_img = draw_protocol_diagram()
    charts = generate_all_flowcharts()

    doc = Document()
    set_doc_styles(doc)

    # ── Cover page ──
    for _ in range(6):
        doc.add_paragraph()
    t = doc.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = t.add_run("UWB-Based Truck Steering\nand Turning-Radius Tracking System")
    r.bold = True
    r.font.size = Pt(26)
    r.font.color.rgb = RGBColor(0x1A, 0x47, 0x8A)

    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sr = sub.add_run("Comprehensive Technical Report\nHardware, Firmware & Software")
    sr.font.size = Pt(14)
    sr.italic = True

    doc.add_paragraph()
    meta = doc.add_paragraph()
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for line in [
        f"Date: {datetime.now().strftime('%B %d, %Y')}",
        "Project: uwb-truck-steering-tracking",
        "Platform: ESP32 + DW1000 (DWM1000) + Python",
    ]:
        mr = meta.add_run(line + "\n")
        mr.font.size = Pt(12)

    doc.add_page_break()

    # ── TOC ──
    add_heading(doc, "Table of Contents", 1)
    add_toc(doc)
    doc.add_page_break()

    # ── 1. Problem Statement ──
    add_heading(doc, "1. Problem Statement", 1)
    add_para(doc,
        "Accurate measurement of a heavy truck's steering geometry and turning radius is critical "
        "for vehicle validation, safety certification, and autonomous driving research. Traditional "
        "methods — such as chalk-line ground marking, GPS-based path logging, or mechanical angle "
        "sensors — suffer from limited precision at low speeds, susceptibility to multipath in "
        "indoor test bays, and difficulty capturing real-time trajectory data during dynamic manoeuvres.")
    add_para(doc,
        "This project addresses the need for a portable, high-precision local positioning system "
        "capable of tracking a truck-mounted tag in real time as it follows a prescribed circular "
        "path. The goal is to:")
    add_bullets(doc, [
        "Measure the instantaneous (x, y) position of a vehicle tag using Ultra-Wideband (UWB) "
        "two-way ranging with three fixed anchors.",
        "Compute the effective turning radius by fitting a circle to the recorded trajectory.",
        "Compare the measured path against a known target circle (centre 0.8 m, 0.8 m; radius 1.0 m).",
        "Stream range data from the field to a PC for live visualization, Kalman-filtered "
        "positioning, and CSV logging for offline analysis.",
        "Support MAN truck steering validation use cases in controlled test environments.",
    ])
    add_para(doc,
        "The system must operate reliably without external positioning infrastructure (no GPS RTK), "
        "provide sub-decimetre positioning at the test scale (~2 m × 2 m), and deliver data at "
        "sufficient rate (~28 Hz aggregated) for dynamic steering analysis.")

    # ── 2. System Architecture ──
    add_heading(doc, "2. Proposed System Architecture", 1)
    add_heading(doc, "2.1 Overview", 2)
    add_para(doc,
        "The proposed architecture follows a three-anchor Real-Time Locating System (RTLS) topology "
        "with one mobile tag. Anchor A serves dual roles: UWB ranging node and WiFi gateway to the PC. "
        "Anchors B and C are slave ranging nodes that report their measured distances back to Anchor A. "
        "The PC runs a Python TCP server that receives synchronized range triplets, computes position "
        "via trilateration, applies filtering, and displays the live track.")
    add_image(doc, arch_img, Inches(6.8),
              "Figure 2.1 — System architecture showing three anchors, one mobile tag, and PC data logging path")

    add_heading(doc, "2.2 Component Roles", 2)
    add_table(doc, ["Component", "Role", "Address / ID"], [
        ["Anchor A (Main)", "UWB ranging + WiFi TCP gateway to PC", "Device Addr: 0x0001"],
        ["Anchor B (Slave)", "UWB ranging with tag; reports range to A", "Device Addr: 0x0002"],
        ["Anchor C (Slave)", "UWB ranging with tag; reports range to A", "Device Addr: 0x0003"],
        ["Mobile Tag", "Initiates BLINK; participates in TWR with all anchors", "Short Addr: 0x0005"],
        ["PC (Python)", "TCP server, trilateration, filtering, visualization, CSV log", "TCP Port 5000"],
    ])

    add_heading(doc, "2.3 Physical Anchor Layout", 2)
    add_table(doc, ["Anchor", "X (m)", "Y (m)"], [
        ["A (Main)", "0.0", "0.0"],
        ["B", "0.0", "1.8"],
        ["C", "1.8", "0.0"],
        ["Target circle centre", "0.8", "0.8"],
        ["Target circle radius", "1.0 m", "—"],
    ])

    add_heading(doc, "2.4 Data Flow Summary", 2)
    add_numbered(doc, [
        "Tag broadcasts BLINK frame to initiate a ranging cycle.",
        "Anchor A performs Two-Way Ranging (TWR) with the tag → obtains range_A.",
        "Anchor B performs TWR with the tag → sends range report frame (0x60) to Anchor A.",
        "Anchor C performs TWR with the tag → sends range report frame (0x60) to Anchor A.",
        "Anchor A aggregates (rA, rB, rC) and transmits via WiFi TCP: msg_id,rA,rB,rC.",
        "PC parses the CSV line, trilaterates position, applies Kalman filter, plots and logs.",
    ])

    doc.add_page_break()

    # ── 3. Protocols & Network ──
    add_heading(doc, "3. Protocols and Network Communication", 1)
    add_heading(doc, "3.1 UWB Physical Layer", 2)
    add_table(doc, ["Parameter", "Value", "Description"], [
        ["Channel", "CHANNEL_5", "IEEE 802.15.4a Channel 5 (~6.5 GHz)"],
        ["Data Rate", "RATE_850KBPS", "850 kbps — balance of range and accuracy"],
        ["Pulse Repetition Frequency", "FREQ_16MHZ", "16 MHz PRF"],
        ["Preamble Length", "LEN_256", "256-symbol preamble for reliable detection"],
        ["Preamble Code", "CODE_3", "Must match across all nodes"],
        ["SFD Mode", "STANDARD_SFD", "Standard start-frame delimiter"],
        ["Antenna Delay", "16436", "Calibrated time-of-flight offset (same on all nodes)"],
    ])

    add_heading(doc, "3.2 RTLS Messaging (ISO/IEC 24730-62:2013 TWR)", 2)
    add_para(doc,
        "The DW1000Ng RTLS library implements Two-Way Ranging (TWR) using a BLINK-initiated "
        "exchange. The tag periodically wakes from deep sleep, sends a BLINK broadcast, and "
        "participates in a multi-anchor ranging sequence coordinated by the RTLS state machine.")
    add_bullets(doc, [
        "BLINK (0xEF): Tag broadcast to announce presence and start a ranging round.",
        "RANGING_INIT: Anchor A responds to BLINK and initiates TWR handshake with the tag.",
        "POLL / RESPONSE / FINAL: Standard three-message TWR exchange for time-of-flight measurement.",
        "Range Report (0x60): Slave anchors send measured range (mm, 2 bytes) to the main anchor.",
    ])

    add_heading(doc, "3.3 TCP Application Protocol (Gateway → PC)", 2)
    add_para(doc, "Anchor A opens a WiFi TCP client connection to the PC server on port 5000.")
    add_code_block(doc, "msg_id,rA,rB,rC\nExample: 42,1.234,2.105,1.876")
    add_table(doc, ["Field", "Type", "Description"], [
        ["msg_id", "uint32", "Monotonically incrementing message counter"],
        ["rA", "float (m)", "Range from Anchor A to tag"],
        ["rB", "float (m)", "Range from Anchor B to tag"],
        ["rC", "float (m)", "Range from Anchor C to tag"],
    ])
    add_para(doc,
        "Transmission rate is gated to ≥35 ms between sends and requires both slave range reports "
        "to be received before publishing a complete triplet.")

    add_image(doc, proto_img, Inches(6.8),
              "Figure 3.1 — UWB ranging sequence and network layer stack")

    add_heading(doc, "3.4 WiFi Network", 2)
    add_para(doc,
        "All ESP32 nodes (at minimum Anchor A) connect to a local WiFi access point. The PC running "
        "data_share.py must be on the same network. Anchor A resolves the PC hostname via DNS "
        "(WiFi.hostByName) and maintains a persistent TCP connection with automatic reconnection on drop.")

    doc.add_page_break()

    # ── 4. Hardware ──
    add_heading(doc, "4. Hardware Design and Wiring", 1)
    add_heading(doc, "4.1 Bill of Materials", 2)
    add_table(doc, ["Component", "Description", "Quantity"], [
        ["ESP32 38-pin (CP2102 USB)", "Microcontroller with WiFi/BLE", "4 (1 per node)"],
        ["DWM1000 Module", "Decawave UWB transceiver (DW1000)", "4"],
        ["IP5306 Charging Module", "Li-ion charge/discharge management", "4"],
        ["Li-ion 18650 Battery", "3.7 V, 2000 mAh", "4"],
        ["Slide Switch", "Power on/off control", "4"],
        ["Jumper wires / PCB", "Interconnections per pin map", "—"],
    ])

    add_heading(doc, "4.2 Circuit Overview", 2)
    add_para(doc,
        "Each node uses an identical hardware design: a Li-ion battery feeds an IP5306 power-management "
        "module, which supplies the ESP32 via a slide switch. The DWM1000 UWB module connects to the "
        "ESP32 over SPI with an interrupt line for frame reception. This compact, battery-powered design "
        "allows anchors to be placed freely around the test area without tethered power.")
    if os.path.exists(CIRCUIT_IMG):
        add_image(doc, CIRCUIT_IMG, Inches(5.8),
                  "Figure 4.1 — Complete circuit schematic (ESP32 + DWM1000 + power management)")

    add_heading(doc, "4.3 Pin Connections (ESP32 ↔ DWM1000)", 2)
    add_para(doc, "The following pin mapping is used consistently across all four nodes (from TCD PIN CONNECTIONS documentation):")
    add_table(doc, ["DWM1000 Pin", "ESP32 Pin", "Function"], [
        ["VDD3V3", "3V3", "3.3 V power supply"],
        ["VSS", "GND", "Ground"],
        ["RSTn", "GPIO 27", "Hardware reset (PIN_RST in firmware)"],
        ["SPICLK", "GPIO 18", "SPI clock"],
        ["SPIMOSI", "GPIO 23", "SPI master out"],
        ["SPIMISO", "GPIO 19", "SPI master in"],
        ["SPICSn", "GPIO 5", "SPI chip select (PIN_SS)"],
        ["IRQ / GPIO8", "GPIO 4", "Interrupt / GPIO"],
    ])

    add_heading(doc, "4.4 Power Wiring", 2)
    add_table(doc, ["From", "To", "Notes"], [
        ["Battery (+)", "Slide Switch COM + IP5306 Batt+", "Positive rail"],
        ["Battery (−)", "IP5306 Batt− + ESP32 GND", "Common ground"],
        ["Slide Switch Pin 1", "ESP32 5V", "Switched power input"],
        ["IP5306 Batt+", "Slide Switch COM", "Charge path"],
        ["ESP32 3V3", "DWM1000 VDD3V3", "Logic supply for UWB module"],
    ])

    add_heading(doc, "4.5 Node Deployment", 2)
    add_bullets(doc, [
        "Mount Anchor A at origin (0, 0) with clear line-of-sight to the test area.",
        "Place Anchor B at (0, 1.8 m) and Anchor C at (1.8 m, 0) forming an L-shaped baseline.",
        "Attach the mobile tag rigidly to the truck steering test rig or vehicle body.",
        "Ensure all UWB antennas face the test area; avoid metal obstructions between nodes.",
        "Connect the PC to the same WiFi network; note the PC IP/hostname for main_anchor.ino.",
    ])

    doc.add_page_break()

    # ── 5. UWB Configuration ──
    add_heading(doc, "5. UWB Configuration Settings", 1)
    add_para(doc,
        "All nodes share an identical device_configuration_t structure. Mismatched settings "
        "between nodes will prevent ranging. Refer to DW1000Ng_config_settings.pdf for register-level detail.")
    add_code_block(doc, """device_configuration_t DEFAULT_CONFIG = {
    false,                        // smartTxPowerControl
    true,                         // frameCheck
    true,                         // nlosCompensation
    true,                         // autoReconfigure
    false,                        // receiveAutoReenable
    SFDMode::STANDARD_SFD,
    Channel::CHANNEL_5,
    DataRate::RATE_850KBPS,
    PulseFrequency::FREQ_16MHZ,
    PreambleLength::LEN_256,
    PreambleCode::CODE_3
};""")
    add_table(doc, ["Setting", "Tag", "Anchor A", "Anchor B/C"], [
        ["Device Address", "— (short 0x0005)", "1", "2 / 3"],
        ["EUI", "…FF:00:00", "…FF:00:01", "…FF:00:02 / …00:03"],
        ["Antenna Delay", "16436", "16436", "16436"],
        ["Preamble Detection Timeout", "15", "default", "64"],
        ["SFD Detection Timeout", "273", "default", "273"],
        ["RX Frame Wait Timeout", "2000", "default", "5000"],
        ["Deep Sleep", "Enabled", "No", "No"],
    ])

    doc.add_page_break()

    # ── 6. Tag firmware ──
    add_heading(doc, "6. Firmware — Mobile Tag (tag_uwb.ino)", 1)
    add_heading(doc, "6.1 Purpose", 2)
    add_para(doc,
        "The tag is the mobile node mounted on the truck. It periodically wakes from deep sleep, "
        "broadcasts a BLINK frame, and participates in the TWR protocol via tagTwrLocalize(). "
        "It does not connect to WiFi — all network bridging is handled by Anchor A.")

    add_heading(doc, "6.2 Key Functions", 2)
    add_table(doc, ["Function / Call", "Description"], [
        ["DW1000Ng::initializeNoInterrupt(PIN_SS, PIN_RST)", "Initializes SPI and DW1000 on GPIO 5 (SS) and GPIO 27 (RST)"],
        ["DW1000Ng::applyConfiguration()", "Applies shared UWB radio parameters"],
        ["DW1000Ng::applySleepConfiguration()", "Enables deep sleep between BLINK cycles for power saving"],
        ["DW1000NgRTLS::tagTwrLocalize(1500)", "Executes full tag-side TWR localization sequence; timeout 1500 ms"],
        ["blink_rate (volatile)", "Adaptive inter-BLINK interval; updated on successful TWR"],
    ])

    add_heading(doc, "6.3 Flowchart", 2)
    add_image(doc, charts["tag"], Inches(5.6), "Figure 6.1 — Tag firmware execution flow")

    doc.add_page_break()

    # ── 7. Main Anchor ──
    add_heading(doc, "7. Firmware — Main Anchor (main_anchor.ino)", 1)
    add_heading(doc, "7.1 Purpose", 2)
    add_para(doc,
        "The main anchor is the system gateway. It performs UWB ranging with the tag (obtaining range_A), "
        "collects range reports from slave anchors B and C, and forwards the aggregated data to the PC "
        "over WiFi TCP. It maintains persistent WiFi and TCP connections with automatic recovery.")

    add_heading(doc, "7.2 Key Logic", 2)
    add_bullets(doc, [
        "On BLINK reception: transmits Ranging Initiation and calls anchorRangeAccept() → range_A.",
        "On 0x60 frame: parses source address bytes [7,8] to identify Anchor B (0x02,0x00) or C (0x03,0x00).",
        "Range value extracted from bytes [10,11] as uint16 millimetres ÷ 1000.",
        "Sends TCP packet only when both got_B and got_C are true and ≥35 ms since last send.",
        "Packet format: snprintf(\"%lu,%.3f,%.3f,%.3f\", msg_id, range_A, range_B, range_C).",
    ])

    add_heading(doc, "7.3 Flowchart", 2)
    add_image(doc, charts["main_anchor"], Inches(5.6), "Figure 7.1 — Main anchor firmware execution flow")

    doc.add_page_break()

    # ── 8. Anchor B ──
    add_heading(doc, "8. Firmware — Slave Anchor B (anchor_b.ino)", 1)
    add_para(doc,
        "Anchor B is a passive ranging node with device address 2. It waits for the RTLS scheduler "
        "to assign it a ranging slot via anchorRangeAccept(NextActivity::RANGING_CONFIRM, next_anchor=3), "
        "performs TWR with the tag, and transmits a range report frame to the main anchor.")
    add_heading(doc, "8.1 Range Report Frame Structure", 2)
    add_code_block(doc, """byte rangingReport[] = {
    DATA, SHORT_SRC_AND_DEST, seqNum,
    networkId[2], main_anchor_address[2], deviceAddress[2],
    0x60, range_mm[2]
};""")
    add_heading(doc, "8.2 Flowchart", 2)
    add_image(doc, charts["anchor_b"], Inches(5.6), "Figure 8.1 — Anchor B firmware execution flow")

    # ── 9. Anchor C ──
    add_heading(doc, "9. Firmware — Slave Anchor C (anchor_c.ino)", 1)
    add_para(doc,
        "Anchor C operates similarly to Anchor B but with device address 3 and "
        "NextActivity::ACTIVITY_FINISHED, signalling the end of the ranging round. "
        "It uses a 4 ms post-range delay (vs 2 ms on B) to accommodate hardware timing.")
    add_image(doc, charts["anchor_c"], Inches(5.6), "Figure 9.1 — Anchor C firmware execution flow")

    doc.add_page_break()

    # ── 10. Python ──
    add_heading(doc, "10. Python Application — data_share.py", 1)
    add_heading(doc, "10.1 Overview", 2)
    add_para(doc,
        "data_share.py is the host-side application combining a multi-threaded TCP server with a "
        "real-time Matplotlib visualization GUI. It receives range triplets from Anchor A, computes "
        "the tag position, applies noise filtering, logs data to CSV, and provides live turning-radius analysis.")

    add_heading(doc, "10.2 Architecture (Multi-threaded)", 2)
    add_table(doc, ["Thread", "Function"], [
        ["Main thread", "Matplotlib visualization_loop() — GUI, plotting, user buttons"],
        ["Daemon server thread", "start_server() → accept() → handle_client() per connection"],
        ["Per-client handler", "TCP recv, parse, trilaterate, Kalman, CSV write"],
    ])

    add_heading(doc, "10.3 Trilateration Algorithm", 2)
    add_para(doc,
        "Given three anchor positions A(x₁,y₁), B(x₂,y₂), C(x₃,y₃) and measured ranges rA, rB, rC, "
        "the tag position is found by solving the linear system derived from three circle equations:")
    add_code_block(doc, """(x - x₁)² + (y - y₁)² = rA²
(x - x₂)² + (y - y₂)² = rB²
(x - x₃)² + (y - y₃)² = rC²

Linearized via subtraction → solved by Cramer's rule.
Returns None if denominator < 1e-6 (degenerate geometry).""")
    add_para(doc,
        "Anchor coordinates are configured as A=(0,0), B=(0,1.8), C=(1.8,0) metres.")

    add_heading(doc, "10.4 Kalman Filter (1D per axis)", 2)
    add_para(doc,
        "A simple 1-dimensional Kalman filter is applied independently to the x and y coordinates "
        "to smooth UWB measurement noise:")
    add_table(doc, ["Parameter", "Symbol", "Value", "Meaning"], [
        ["Process noise", "Q", "0.02", "Expected position change per update"],
        ["Measurement noise", "R", "0.2", "UWB position uncertainty"],
        ["Initial covariance", "P", "1", "Initial estimate uncertainty"],
    ])
    add_code_block(doc, """P += Q                  # Predict step
K = P / (P + R)         # Kalman gain
x += K * (z - x)        # Update step
P *= (1 - K)            # Covariance update""")
    add_para(doc,
        "Separate Kalman1D instances (kx, ky) filter the x and y trilateration outputs before "
        "plotting and logging. This reduces jitter while maintaining responsiveness to genuine motion.")

    add_heading(doc, "10.5 Circle Fitting and Turning-Radius Report", 2)
    add_para(doc,
        "During capture and on STOP, the system fits a circle to the recorded (x,y) points using "
        "algebraic least-squares (Pratt method via linear least-squares on 2x, 2y, 1 coefficients). "
        "The report compares each point's radial distance to the target circle (centre 0.8, 0.8 m; R=1.0 m):")
    add_bullets(doc, [
        "Mean radius error (cm)",
        "RMS radius error (cm)",
        "Maximum radius error (cm)",
        "Stability (standard deviation, cm)",
        "Fitted circle centre and radius",
        "Circularity error vs target radius",
    ])

    add_heading(doc, "10.6 CSV Logging (SafeCSV)", 2)
    add_para(doc,
        "Thread-safe CSV writer with file locking and os.fsync() for crash-safe logging. "
        "Columns: time, msg_id, rA, rB, rC, x, y. Files named uwb_capture_YYYYMMDD_HHMMSS.csv.")

    add_heading(doc, "10.7 GUI Controls", 2)
    add_table(doc, ["Button", "Action"], [
        ["START CAPTURE", "Clears track, creates new CSV, begins recording filtered positions"],
        ["STOP", "Stops capture, prints turning-radius report, keeps CSV on disk"],
        ["EXIT", "Stops capture if active, closes application"],
    ])

    add_heading(doc, "10.8 Flowchart", 2)
    add_image(doc, charts["python"], Inches(5.6), "Figure 10.1 — Python server and visualization flow")

    doc.add_page_break()

    # ── 11. player.py ──
    add_heading(doc, "11. Python Application — player.py (Offline Analysis)", 1)
    add_para(doc,
        "player.py provides offline replay and analysis of CSV files captured by data_share.py. "
        "It features a Tkinter file-picker GUI for selecting a CSV, then animates the trajectory "
        "on a Matplotlib plot with the target circle, fitted circle, and turning-radius report. "
        "Users can configure target circle parameters (centre X, Y and radius) before playback.")
    add_bullets(doc, [
        "Reads CSV columns x, y via csv.DictReader.",
        "Animated point-by-point playback with configurable delay.",
        "Same fit_circle() and compute_and_print_report() algorithms as data_share.py.",
        "Useful for post-test analysis and report generation without live hardware.",
    ])

    # ── 12. Results ──
    add_heading(doc, "12. System Operation and Expected Results", 1)
    add_para(doc,
        "When operating correctly, the system provides:")
    add_bullets(doc, [
        "Live position updates at ~28 Hz (limited by 35 ms send gate on Anchor A).",
        "Sub-10 cm positioning accuracy in a clear line-of-sight 2 m × 2 m test area.",
        "Real-time track overlay on target circle with live fitted-radius estimate (≥10 points).",
        "Timestamped CSV logs for reproducible offline analysis via player.py.",
        "Console turning-radius report on capture stop with mean/RMS/max error statistics.",
    ])

    # ── 13. Conclusion ──
    add_heading(doc, "13. Conclusion and Future Work", 1)
    add_para(doc,
        "This UWB-based steering tracking system demonstrates an end-to-end solution from "
        "embedded UWB ranging firmware through WiFi data bridging to Python-based real-time "
        "positioning and turning-radius validation. The three-anchor RTLS architecture with a "
        "dedicated gateway anchor provides a scalable, infrastructure-free positioning method "
        "suitable for truck steering validation.")
    add_heading(doc, "13.1 Future Enhancements", 2)
    add_bullets(doc, [
        "Extended Kalman Filter (EKF) fusing range and velocity for improved dynamic tracking.",
        "Automatic antenna delay calibration routine across all nodes.",
        "NLOS detection and range bias compensation using DW1000 diagnostic registers.",
        "MQTT/cloud logging for remote monitoring of field tests.",
        "Integration with CAN bus vehicle speed/steering angle for sensor fusion.",
        "Replace hardcoded WiFi credentials with WiFiManager provisioning.",
    ])

    # ── References ──
    add_heading(doc, "14. References", 1)
    add_bullets(doc, [
        "DW1000Ng Arduino Library — https://github.com/FilipPuerta/DW1000-ng",
        "IEEE 802.15.4a — UWB Physical Layer Standard",
        "ISO/IEC 24730-62:2013 — RTLS Two-Way Ranging",
        "Decawave DW1000 Datasheet and Application Notes",
        "DW1000Ng_config_settings.pdf (included in project)",
        "TCD PIN CONNECTIONS.docx — Hardware wiring documentation",
    ])

    try:
        doc.save(OUTPUT)
        print(f"Report saved: {OUTPUT}")
    except PermissionError:
        alt = OUTPUT.replace(".docx", "_updated.docx")
        doc.save(alt)
        print(f"Original file is open — saved as: {alt}")


if __name__ == "__main__":
    build_report()
