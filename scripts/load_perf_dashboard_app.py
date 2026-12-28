#!/usr/bin/env python3
"""GGen Load Performance — desktop audit + live track UI.

No browser. Press Update for a full local/live audit. Enable Live Track for
light continuous pulses (workers=2 cost/help, snappy-bar alerts, Windows toast).
Critical alerts also write scripts/load_perf_agent_wakeup.json for away handoff.

Usage:
  py -3 scripts/load_perf_dashboard_app.py
  py -3 scripts/load_perf_dashboard_app.py --live-track
  scripts\\Load_Perf.bat
"""
from __future__ import annotations

import argparse
import atexit
import os
import subprocess
import sys
import threading
from pathlib import Path
from tkinter import Canvas, messagebox

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

try:
    import customtkinter as ctk
except ModuleNotFoundError:
    print(
        "customtkinter is required (same as GGen App Update).\n"
        "  py -3 -m pip install customtkinter\n"
        "  py -3 scripts/load_perf_dashboard_app.py",
        file=sys.stderr,
    )
    sys.exit(1)

from load_perf_lib import (  # noqa: E402
    AGENT_WAKEUP_STORE,
    LIVE_BASE,
    LOCAL_BASE,
    LOCAL_RANGE_EX_CANARY_UID,
    build_dashboard,
    build_verdict,
    chart_bars,
    clear_agent_wakeup,
    load_history,
    load_report,
    restart_local_flask,
    run_audit,
    run_pulse_cycle,
    save_report,
)

# Match canvas dark theme from the screenshot
BG = "#181818"
PANEL = "#1f1f1f"
BORDER = "#333333"
TEXT = "#f0f0f0"
MUTED = "#9a9a9a"
OK = "#45a081"
WARN = "#c2996b"
DANGER = "#f07178"
CHART = "#5eead4"
PILL_BG = "#2a2a2a"
ACCENT = "#5eead4"
_DASHBOARD_LOCK = Path(__file__).with_name("load_perf_dashboard.lock")


def _pid_alive(pid: int) -> bool:
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    if sys.platform.startswith("win"):
        try:
            r = subprocess.run(
                ["tasklist", "/FI", f"PID eq {pid}", "/NH"],
                capture_output=True,
                text=True,
                timeout=8,
                check=False,
            )
            return str(pid) in (r.stdout or "")
        except Exception:
            return False
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _release_dashboard_lock() -> None:
    try:
        if _DASHBOARD_LOCK.is_file():
            cur = os.getpid()
            try:
                if int(_DASHBOARD_LOCK.read_text(encoding="utf-8").strip()) == cur:
                    _DASHBOARD_LOCK.unlink(missing_ok=True)
            except (TypeError, ValueError):
                pass
    except Exception:
        pass


def ensure_single_dashboard_instance() -> bool:
    """One Tk app — duplicate windows break Live Track pacing and alert files."""
    return _ensure_single_dashboard_instance()


def _ensure_single_dashboard_instance() -> bool:
    """One Tk app — duplicate windows break Live Track pacing and alert files."""
    if _DASHBOARD_LOCK.is_file():
        try:
            old = int(_DASHBOARD_LOCK.read_text(encoding="utf-8").strip())
        except (TypeError, ValueError):
            old = 0
        if old and _pid_alive(old):
            return False
        try:
            _DASHBOARD_LOCK.unlink(missing_ok=True)
        except Exception:
            pass
    try:
        _DASHBOARD_LOCK.write_text(str(os.getpid()), encoding="utf-8")
        atexit.register(_release_dashboard_lock)
        return True
    except Exception:
        return True


def _enrich_report(report: dict | None) -> dict | None:
    if not report or not isinstance(report, dict):
        return report
    live = report.get("live") or {}
    if not live:
        return report
    insights = report.get("insights") or []
    if not report.get("verdict"):
        report["verdict"] = build_verdict(live, insights)
    if not report.get("chart_bars"):
        report["chart_bars"] = chart_bars(live)
    if not report.get("dashboard"):
        hist = report.get("history") or load_history()
        report["dashboard"] = build_dashboard(
            live,
            report.get("local") if (report.get("local") or {}).get("steady") else report.get("local"),
            hist,
        )
    return report


def _tone(t: str | None) -> str:
    return {"ok": OK, "success": OK, "warn": WARN, "warning": WARN, "bad": DANGER, "danger": DANGER}.get(
        t or "", TEXT
    )


class LoadPerfPanel(ctk.CTkFrame):
    """Dashboard body. Hosted by the standalone window or the App Update tab."""

    def __init__(
        self,
        master,
        live_base: str,
        local_base: str,
        *,
        probe_live: bool = False,
        live_track: bool = False,
        track_interval: int = 60,
    ) -> None:
        super().__init__(master, fg_color=BG, corner_radius=0)

        self._live_base = live_base.rstrip("/")
        self._local_base = local_base.rstrip("/")
        self._busy = False
        self._include_local = ctk.BooleanVar(value=True)
        self._include_live = ctk.BooleanVar(value=False)
        self._include_matrix = ctk.BooleanVar(value=False)
        self._live_track = ctk.BooleanVar(value=bool(live_track))
        self._track_interval = max(20, int(track_interval or 60))
        self._track_after: str | None = None
        self._last_alert_sig: str | None = None
        if probe_live or live_track:
            self._include_live.set(True)
        self._stat_labels: dict[str, ctk.CTkLabel] = {}
        self._pill_frame: ctk.CTkFrame | None = None
        self._table_hosts: dict[str, ctk.CTkFrame] = {}

        self._build()
        last = _enrich_report(load_report())
        if last:
            self._apply_report(last, error=None)
        if live_track:
            # First pulse right away so Live Track owns monitoring immediately.
            self.after(800, lambda: self._schedule_live_track(immediate=True))

    def shutdown(self) -> None:
        """Stop Live Track timers before the host window closes."""
        try:
            self._live_track.set(False)
        except Exception:
            pass
        self._cancel_live_track()
        pending = getattr(self, "_chart_configure_after", None)
        if pending is not None:
            try:
                self.after_cancel(pending)
            except Exception:
                pass
            self._chart_configure_after = None

    def _build(self) -> None:
        # Top action strip — Restart first so local code changes are easy to pick up
        action = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=10, border_width=1, border_color=BORDER)
        action.pack(fill="x", padx=20, pady=(14, 0))
        action_inner = ctk.CTkFrame(action, fg_color="transparent")
        action_inner.pack(fill="x", padx=12, pady=10)
        self.restart_btn = ctk.CTkButton(
            action_inner,
            text="Restart local flask",
            height=40,
            width=200,
            fg_color="#3b6ea5",
            hover_color="#2f5a87",
            text_color="#f5f8fc",
            font=("Segoe UI", 14, "bold"),
            command=self.run_restart_local,
        )
        self.restart_btn.pack(side="left")
        self.restart_status = ctk.CTkLabel(
            action_inner,
            text="Kills :5000 → python wsgi.py → waits /health → Range-5 EX canary (no SSP)",
            font=("Segoe UI", 11),
            text_color=MUTED,
            anchor="w",
            justify="left",
            wraplength=680,
        )
        self.restart_status.pack(side="left", fill="x", expand=True, padx=(14, 0))

        top = ctk.CTkFrame(self, fg_color=BG)
        top.pack(fill="x", padx=20, pady=(12, 0))

        left = ctk.CTkFrame(top, fg_color="transparent")
        left.pack(side="left", fill="both", expand=True)
        ctk.CTkLabel(
            left,
            text="GGen load performance",
            font=("Segoe UI", 26, "bold"),
            text_color=TEXT,
            anchor="w",
        ).pack(fill="x")
        self.sub = ctk.CTkLabel(
            left,
            text="Local audit by default · Live Track = light continuous pulse · full live probe still opt-in",
            font=("Segoe UI", 12),
            text_color=MUTED,
            anchor="w",
        )
        self.sub.pack(fill="x", pady=(2, 0))

        right = ctk.CTkFrame(top, fg_color="transparent")
        right.pack(side="right")
        ctk.CTkCheckBox(
            right,
            text="Compare local :5000",
            variable=self._include_local,
            font=("Segoe UI", 12),
            text_color=MUTED,
            fg_color=OK,
            hover_color=OK,
            border_color=BORDER,
        ).pack(anchor="e", pady=2)
        ctk.CTkCheckBox(
            right,
            text="Probe live site (full audit)",
            variable=self._include_live,
            font=("Segoe UI", 12),
            text_color=WARN,
            fg_color=WARN,
            hover_color=WARN,
            border_color=BORDER,
        ).pack(anchor="e", pady=2)
        ctk.CTkCheckBox(
            right,
            text="Include /tm /dm boards (heavy)",
            variable=self._include_matrix,
            font=("Segoe UI", 12),
            text_color=MUTED,
            fg_color=OK,
            hover_color=OK,
            border_color=BORDER,
        ).pack(anchor="e", pady=2)
        ctk.CTkCheckBox(
            right,
            text=f"Live Track (~{self._track_interval}s pulse + alerts)",
            variable=self._live_track,
            font=("Segoe UI", 12),
            text_color=ACCENT,
            fg_color=ACCENT,
            hover_color=OK,
            border_color=BORDER,
            command=self._on_live_track_toggle,
        ).pack(anchor="e", pady=2)
        self.update_btn = ctk.CTkButton(
            right,
            text="Update",
            height=40,
            width=130,
            fg_color=OK,
            hover_color="#3a8f72",
            text_color="#041018",
            font=("Segoe UI", 15, "bold"),
            command=self.run_update,
        )
        self.update_btn.pack(anchor="e", pady=(8, 0))
        self.pulse_btn = ctk.CTkButton(
            right,
            text="Pulse now",
            height=32,
            width=130,
            fg_color="#2a4a5a",
            hover_color="#1e3844",
            text_color=TEXT,
            font=("Segoe UI", 12, "bold"),
            command=self.run_pulse_once,
        )
        self.pulse_btn.pack(anchor="e", pady=(6, 0))

        self._pill_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._pill_frame.pack(fill="x", padx=20, pady=(10, 8))

        scroll = ctk.CTkScrollableFrame(self, fg_color=BG, scrollbar_button_color=BORDER)
        scroll.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self._scroll = scroll

        # Verdict
        self.verdict_frame = ctk.CTkFrame(
            scroll, fg_color="#1a2420", corner_radius=10, border_width=1, border_color=OK
        )
        self.verdict_frame.pack(fill="x", padx=8, pady=(0, 12))
        self.verdict_title = ctk.CTkLabel(
            self.verdict_frame,
            text="Press Update to audit local · enable Live Track for continuous live watch",
            font=("Segoe UI", 15, "bold"),
            text_color=OK,
            anchor="w",
            justify="left",
            wraplength=880,
        )
        self.verdict_title.pack(fill="x", padx=14, pady=(12, 4))
        self.verdict_body = ctk.CTkLabel(
            self.verdict_frame,
            text="Tracks workers=2 RAM cost vs snappy latency. Alerts toast + write agent wakeup on critical.",
            font=("Segoe UI", 12),
            text_color=TEXT,
            anchor="w",
            justify="left",
            wraplength=880,
        )
        self.verdict_body.pack(fill="x", padx=14, pady=(0, 12))

        # Alerts + workers cost
        self.alerts_frame = ctk.CTkFrame(
            scroll, fg_color=PANEL, corner_radius=10, border_width=1, border_color=BORDER
        )
        self.alerts_frame.pack(fill="x", padx=8, pady=(0, 12))
        ctk.CTkLabel(
            self.alerts_frame,
            text="Live alerts",
            font=("Segoe UI", 14, "bold"),
            text_color=TEXT,
            anchor="w",
        ).pack(fill="x", padx=14, pady=(12, 4))
        self.alerts_body = ctk.CTkLabel(
            self.alerts_frame,
            text="No pulse yet — enable Live Track or press Pulse now.",
            font=("Segoe UI", 12),
            text_color=MUTED,
            anchor="w",
            justify="left",
            wraplength=880,
        )
        self.alerts_body.pack(fill="x", padx=14, pady=(0, 8))
        self.wakeup_row = ctk.CTkFrame(self.alerts_frame, fg_color="transparent")
        self.wakeup_row.pack(fill="x", padx=14, pady=(0, 12))
        self.wakeup_note = ctk.CTkLabel(
            self.wakeup_row,
            text="",
            font=("Segoe UI", 11),
            text_color=WARN,
            anchor="w",
            justify="left",
            wraplength=640,
        )
        self.wakeup_note.pack(side="left", fill="x", expand=True)
        self.clear_wakeup_btn = ctk.CTkButton(
            self.wakeup_row,
            text="Clear agent wakeup",
            width=150,
            height=28,
            fg_color="#5a3a2a",
            hover_color="#6b4530",
            text_color=TEXT,
            font=("Segoe UI", 11),
            command=self._clear_agent_wakeup,
        )
        self._refresh_wakeup_row()

        self.workers_frame = ctk.CTkFrame(
            scroll, fg_color=PANEL, corner_radius=10, border_width=1, border_color=BORDER
        )
        self.workers_frame.pack(fill="x", padx=8, pady=(0, 12))
        ctk.CTkLabel(
            self.workers_frame,
            text="workers=2 — cost vs help",
            font=("Segoe UI", 14, "bold"),
            text_color=TEXT,
            anchor="w",
        ).pack(fill="x", padx=14, pady=(12, 4))
        self.workers_body = ctk.CTkLabel(
            self.workers_frame,
            text="Pulse live to compare container RAM cost against snappy /health + detail latency.",
            font=("Segoe UI", 12),
            text_color=MUTED,
            anchor="w",
            justify="left",
            wraplength=880,
        )
        self.workers_body.pack(fill="x", padx=14, pady=(0, 12))

        # Stats rows
        self._stats_row1 = ctk.CTkFrame(scroll, fg_color="transparent")
        self._stats_row1.pack(fill="x", padx=8, pady=(0, 8))
        self._stats_row2 = ctk.CTkFrame(scroll, fg_color="transparent")
        self._stats_row2.pack(fill="x", padx=8, pady=(0, 12))
        for row, keys in (
            (self._stats_row1, ("rss", "body", "unit", "bsp")),
            (self._stats_row2, ("prior_rss", "prior_body", "char", "health")),
        ):
            labels = {
                "rss": "Worker RSS",
                "body": "Body cache",
                "unit": "Unit warm p50",
                "bsp": "BSP warm p50",
                "prior_rss": "Container RSS est",
                "prior_body": "Prior worker RSS",
                "char": "Char warm p50",
                "health": "/health after",
            }
            for i, key in enumerate(keys):
                cell = ctk.CTkFrame(row, fg_color=PANEL, corner_radius=8, border_width=1, border_color=BORDER)
                cell.pack(side="left", expand=True, fill="both", padx=(0 if i == 0 else 8, 0))
                ctk.CTkLabel(cell, text=labels[key], font=("Segoe UI", 11), text_color=MUTED, anchor="w").pack(
                    fill="x", padx=12, pady=(10, 0)
                )
                val = ctk.CTkLabel(cell, text="—", font=("Segoe UI", 24, "bold"), text_color=OK, anchor="w")
                val.pack(fill="x", padx=12, pady=(2, 12))
                self._stat_labels[key] = val

        # Chart
        chart_box = ctk.CTkFrame(scroll, fg_color=PANEL, corner_radius=10, border_width=1, border_color=BORDER)
        chart_box.pack(fill="x", padx=8, pady=(0, 14))
        ctk.CTkLabel(
            chart_box,
            text="Settled warm TTFB (ms)",
            font=("Segoe UI", 13, "bold"),
            text_color=MUTED,
            anchor="w",
        ).pack(fill="x", padx=14, pady=(12, 4))
        self.chart = Canvas(chart_box, height=240, bg=PANEL, highlightthickness=0, bd=0)
        self.chart.pack(fill="x", padx=10, pady=(0, 4))
        self.chart_cap = ctk.CTkLabel(
            chart_box,
            text="Source: this Update run · Y-axis = response time (ms)",
            font=("Segoe UI", 11),
            text_color=MUTED,
            anchor="w",
            wraplength=880,
            justify="left",
        )
        self.chart_cap.pack(fill="x", padx=14, pady=(0, 12))
        # Scroll jank: CTkScrollableFrame fires Configure on the canvas while
        # scrolling; redrawing every tick freezes the wheel. Only redraw on width change.
        self._chart_drawn_w = 0
        self._chart_configure_after: str | None = None
        self.chart.bind("<Configure>", self._on_chart_configure)

        # Tables
        for key, title in (
            ("steady", "Steady warm detail / BSP"),
            ("critical", "Critical path cold vs warm (ms)"),
            ("matrix", "/tm /dm matrix APIs (ms)"),
            ("rss", "RSS / body cache (Update history)"),
            ("adaptive", "Adaptive / cache fingerprint"),
            ("gate", "Deploy gate"),
            ("compare", "Live vs local warm (ms)"),
            ("caveats", "Honest caveats"),
        ):
            box = ctk.CTkFrame(scroll, fg_color=PANEL, corner_radius=10, border_width=1, border_color=BORDER)
            box.pack(fill="x", padx=8, pady=(0, 12))
            ctk.CTkLabel(
                box, text=title, font=("Segoe UI", 14, "bold"), text_color=TEXT, anchor="w"
            ).pack(fill="x", padx=14, pady=(12, 6))
            host = ctk.CTkFrame(box, fg_color="transparent")
            host.pack(fill="x", padx=10, pady=(0, 12))
            self._table_hosts[key] = host

    def _clear_host(self, key: str) -> None:
        host = self._table_hosts[key]
        for w in host.winfo_children():
            w.destroy()

    def _render_table(self, key: str, headers: list[str], rows: list[list[str]], tones: list[str] | None = None) -> None:
        self._clear_host(key)
        host = self._table_hosts[key]
        if not rows:
            ctk.CTkLabel(host, text="No data yet — press Update.", text_color=MUTED, font=("Segoe UI", 12)).pack(
                anchor="w", padx=4
            )
            return
        grid = ctk.CTkFrame(host, fg_color="transparent")
        grid.pack(fill="x")
        for c, h in enumerate(headers):
            ctk.CTkLabel(
                grid,
                text=h,
                font=("Segoe UI", 11, "bold"),
                text_color=MUTED,
                anchor="w",
            ).grid(row=0, column=c, sticky="ew", padx=6, pady=(0, 4))
        for r, row in enumerate(rows, start=1):
            tone = (tones[r - 1] if tones and r - 1 < len(tones) else None)
            color = _tone(tone) if tone else TEXT
            for c, cell in enumerate(row):
                ctk.CTkLabel(
                    grid,
                    text=str(cell),
                    font=("Consolas", 12) if c > 0 else ("Segoe UI", 12),
                    text_color=color if c == len(row) - 1 and tone else TEXT,
                    anchor="w",
                ).grid(row=r, column=c, sticky="ew", padx=6, pady=2)
        for c in range(len(headers)):
            grid.grid_columnconfigure(c, weight=1)

    def _set_pills(self, pills: list[dict]) -> None:
        assert self._pill_frame is not None
        for w in self._pill_frame.winfo_children():
            w.destroy()
        if not pills:
            return
        for p in pills:
            active = bool(p.get("active"))
            lab = ctk.CTkLabel(
                self._pill_frame,
                text=f"  {p.get('text') or ''}  ",
                font=("Segoe UI", 11),
                text_color=OK if active else MUTED,
                fg_color=PILL_BG,
                corner_radius=999,
            )
            lab.pack(side="left", padx=(0, 8), pady=2)

    def _set_busy(self, busy: bool) -> None:
        self._busy = busy
        self.update_btn.configure(state="disabled" if busy else "normal")
        self.update_btn.configure(text="Running…" if busy else "Update")
        if hasattr(self, "pulse_btn"):
            # Allow Pulse during track idle; block only during full audit/restart
            self.pulse_btn.configure(state="disabled" if busy else "normal")
        if hasattr(self, "restart_btn"):
            self.restart_btn.configure(state="disabled" if busy else "normal")
            self.restart_btn.configure(text="Restarting…" if busy else "Restart local flask")

    def _refresh_wakeup_row(self) -> None:
        if AGENT_WAKEUP_STORE.is_file():
            self.wakeup_note.configure(
                text=(
                    f"Critical → {AGENT_WAKEUP_STORE.name} written for away-agent handoff. "
                    "Clear only after you confirm recovery."
                ),
                text_color=DANGER,
            )
            self.clear_wakeup_btn.pack(side="right", padx=(8, 0))
            self.alerts_frame.configure(border_color=DANGER)
        else:
            self.wakeup_note.configure(text="")
            self.clear_wakeup_btn.pack_forget()

    def _clear_agent_wakeup(self) -> None:
        ok = clear_agent_wakeup()
        if ok:
            messagebox.showinfo(
                "Agent wakeup cleared",
                "Removed load_perf_agent_wakeup.json.\nRe-pulse if you want to confirm live is still healthy.",
            )
        else:
            messagebox.showinfo("Agent wakeup", "No wakeup file to clear.")
        self._refresh_wakeup_row()

    def _on_live_track_toggle(self) -> None:
        if self._live_track.get():
            self.sub.configure(text=f"Live Track ON · pulse every {self._track_interval}s · toast on warn/critical")
            self._schedule_live_track(immediate=True)
        else:
            self._cancel_live_track()
            self.sub.configure(text="Live Track OFF · press Pulse now or Update")

    def _cancel_live_track(self) -> None:
        if self._track_after is not None:
            try:
                self.after_cancel(self._track_after)
            except Exception:
                pass
            self._track_after = None

    def _schedule_live_track(self, *, immediate: bool = False) -> None:
        self._cancel_live_track()
        if not self._live_track.get():
            return
        delay = 50 if immediate else int(self._track_interval * 1000)
        self._track_after = self.after(delay, self._live_track_tick)

    def _live_track_tick(self) -> None:
        self._track_after = None
        if not self._live_track.get():
            return
        if self._busy:
            # Retry shortly — don't skip the watch window entirely
            self._track_after = self.after(5000, self._live_track_tick)
            return
        self._run_pulse(background_track=True)

    def run_pulse_once(self) -> None:
        if self._busy:
            return
        self._run_pulse(background_track=False)

    def _run_pulse(self, *, background_track: bool) -> None:
        if self._busy:
            return
        self._busy = True
        if hasattr(self, "pulse_btn"):
            self.pulse_btn.configure(state="disabled", text="Pulsing…")
        if not background_track:
            self.verdict_title.configure(text="Live pulse…", text_color=ACCENT)
            self.verdict_body.configure(text="Light /health + warm samples (not a full audit).")

        def work() -> None:
            err = None
            pulse = None
            try:
                pulse = run_pulse_cycle(
                    live_base=self._live_base,
                    notify=True,
                    wake_agent=True,
                )
            except Exception as e:
                err = str(e)[:400]

            def done() -> None:
                self._busy = False
                if hasattr(self, "pulse_btn"):
                    self.pulse_btn.configure(state="normal", text="Pulse now")
                if pulse is not None:
                    self._apply_pulse(pulse)
                elif err:
                    self.alerts_body.configure(text=f"Pulse failed: {err}", text_color=DANGER)
                if self._live_track.get():
                    self._schedule_live_track(immediate=False)

            self.after(0, done)

        threading.Thread(target=work, name="load-perf-pulse", daemon=True).start()

    def _apply_pulse(self, pulse: dict) -> None:
        alerts = list(pulse.get("alerts") or [])
        wc = pulse.get("workers_cost") or {}
        at = pulse.get("at") or ""
        host = self._live_base.replace("https://", "").replace("http://", "")
        if at:
            self.sub.configure(
                text=f"Live Track pulse · {at} · {host} · next in {self._track_interval}s"
                if self._live_track.get()
                else f"Live pulse · {at} · {host}"
            )

        # Alerts panel
        if not alerts:
            self.alerts_body.configure(
                text="All clear vs snappy bar (health/detail/RSS thresholds).",
                text_color=OK,
            )
            self.alerts_frame.configure(border_color=OK)
        else:
            lines = []
            worst = "ok"
            for a in alerts:
                lvl = a.get("level") or "info"
                if lvl == "critical":
                    worst = "bad"
                elif lvl == "warn" and worst != "bad":
                    worst = "warn"
                lines.append(f"[{lvl}] {a.get('title')}")
                if a.get("action"):
                    lines.append(f"  → {a.get('action')}")
            self.alerts_body.configure(text="\n".join(lines), text_color=_tone(worst))
            self.alerts_frame.configure(
                border_color={"bad": DANGER, "warn": WARN}.get(worst, BORDER)
            )

        # Workers cost panel
        wlines = [
            str(wc.get("verdict") or "—"),
            str(wc.get("cost_note") or ""),
            "",
            "Cost: " + str(wc.get("cost") or ""),
            "",
            "Help: " + str(wc.get("benefit") or ""),
        ]
        bits = wc.get("help_bits") or []
        if bits:
            wlines.append("")
            wlines.append("Recent pulses: " + " · ".join(str(b) for b in bits))
        self.workers_body.configure(text="\n".join(wlines), text_color=TEXT)

        # Lightweight stats from pulse (don't wipe full-audit tables)
        def _set(key: str, value: str, tone: str = "ok") -> None:
            lab = self._stat_labels.get(key)
            if lab is not None:
                lab.configure(text=value, text_color=_tone(tone))

        rss = pulse.get("rss_mb")
        c_rss = pulse.get("rss_container_est_mb")
        from load_perf_lib import _rss_tone, _warm_ms_tone  # local import ok

        _set("rss", f"{rss} MB" if rss is not None else "—", _rss_tone(rss, container=False))
        _set("prior_rss", f"{c_rss} MB" if c_rss is not None else "—", _rss_tone(c_rss, container=True))
        if pulse.get("body_mb") is not None:
            _set("body", f"{pulse.get('body_mb')} MB")
        ums = pulse.get("unit_warm_ms")
        cms = pulse.get("char_warm_ms")
        hms = pulse.get("health_ms")
        _set("unit", f"{ums}ms" if ums is not None else "—", _warm_ms_tone(ums))
        _set("char", f"{cms}ms" if cms is not None else "—", _warm_ms_tone(cms))
        _set("health", f"{hms}ms" if hms is not None else "—", _warm_ms_tone(hms, health=True))

        # Verdict strip mirrors worst alert
        if any(a.get("level") == "critical" for a in alerts):
            top = next(a for a in alerts if a.get("level") == "critical")
            self.verdict_title.configure(text=f"Alert: {top.get('title')}", text_color=DANGER)
            self.verdict_body.configure(text=str(top.get("action") or top.get("detail") or ""))
            self.verdict_frame.configure(border_color=DANGER, fg_color="#241818")
        elif any(a.get("level") == "warn" for a in alerts):
            top = next(a for a in alerts if a.get("level") == "warn")
            self.verdict_title.configure(text=f"Watch: {top.get('title')}", text_color=WARN)
            self.verdict_body.configure(text=str(top.get("action") or top.get("detail") or ""))
            self.verdict_frame.configure(border_color=WARN, fg_color="#242018")
        else:
            workers = pulse.get("gunicorn_workers") or "?"
            self.verdict_title.configure(
                text=(
                    f"Live OK — workers={workers} · worker RSS {rss} MB · "
                    f"container ~{c_rss} MB · /health {hms} ms"
                ),
                text_color=OK,
            )
            self.verdict_body.configure(
                text=str(wc.get("verdict") or "Snappy thresholds clear on this pulse.")
            )
            self.verdict_frame.configure(border_color=OK, fg_color="#1a2420")

        # Chart from pulse samples when available
        bars = []
        for label, key in (
            ("unit warm", "unit_warm_ms"),
            ("char warm", "char_warm_ms"),
            ("/api/characters", "chars_list_ms"),
            ("/api/banner_timeline", "timeline_ms"),
            ("/health", "health_ms"),
        ):
            ms = pulse.get(key)
            if ms is not None:
                bars.append({"label": label, "ms": int(ms)})
        if bars:
            self._redraw_chart(bars)
            self.chart_cap.configure(text="Source: live pulse · light sample (not full steady rounds)")

        pills = []
        if pulse.get("gunicorn_workers") is not None:
            pills.append({"text": f"Workers: {pulse.get('gunicorn_workers')}", "active": True})
        if pulse.get("band"):
            pills.append({"text": f"Band: {pulse.get('band')}", "active": False})
        if pulse.get("rpm") is not None:
            pills.append({"text": f"rpm ~{pulse.get('rpm')}", "active": False})
        hit = pulse.get("detail_hit_rate")
        if hit is not None:
            try:
                pills.append({"text": f"Detail hit {float(hit):.0%}", "active": float(hit) >= 0.5})
            except (TypeError, ValueError):
                pass
        if alerts:
            pills.append(
                {
                    "text": f"{sum(1 for a in alerts if a.get('level')=='critical')} critical / "
                    f"{sum(1 for a in alerts if a.get('level')=='warn')} warn",
                    "active": False,
                }
            )
        self._set_pills(pills)
        self._refresh_wakeup_row()

    def run_restart_local(self) -> None:
        if self._busy:
            return
        self._set_busy(True)
        self.restart_status.configure(
            text="Stopping :5000 and starting wsgi.py — waiting for Database ready…",
            text_color=ACCENT,
        )
        self.verdict_title.configure(text="Restarting local Flask…", text_color=ACCENT)
        self.verdict_body.configure(
            text="Kill listeners on :5000 → python wsgi.py → /health ready → "
            f"canary {LOCAL_RANGE_EX_CANARY_UID} in Seed+Range5 without SSP."
        )

        def work() -> None:
            err = None
            result: dict | None = None
            try:
                result = restart_local_flask(base=self._local_base)
            except Exception as e:
                err = str(e)[:400]

            def done() -> None:
                ok = bool(result and result.get("ok"))
                msg = ""
                if result:
                    msg = result.get("message") or result.get("err") or ""
                if err:
                    msg = (msg + " · " if msg else "") + err
                if ok:
                    self.restart_status.configure(text=msg or "Local Flask ready.", text_color=OK)
                    self.verdict_title.configure(text="Local Flask restarted", text_color=OK)
                    canary = (result or {}).get("canary") or {}
                    self.verdict_body.configure(
                        text=(
                            f"pid {(result or {}).get('pid')} · canary uid {LOCAL_RANGE_EX_CANARY_UID} "
                            f"present={canary.get('present')} total={canary.get('total')} · "
                            "Hard-refresh the browser (Ctrl+F5) so InstantBrowse picks up app.min.js."
                        )
                    )
                else:
                    self.restart_status.configure(text=msg or "Restart failed.", text_color=DANGER)
                    self.verdict_title.configure(text="Local Flask restart failed", text_color=DANGER)
                    self.verdict_body.configure(text=msg or "See restart status.")
                self._set_busy(False)

            self.after(0, done)

        threading.Thread(target=work, name="load-perf-restart-flask", daemon=True).start()

    def _on_chart_configure(self, event) -> None:
        # Ignore height-only Configure events from the scrollable parent.
        w = int(getattr(event, "width", 0) or 0)
        if w <= 1 or w == self._chart_drawn_w:
            return
        if self._chart_configure_after is not None:
            try:
                self.after_cancel(self._chart_configure_after)
            except Exception:
                pass
        self._chart_configure_after = self.after(
            80, lambda: self._redraw_chart(getattr(self, "_bars", []))
        )

    def _redraw_chart(self, bars: list) -> None:
        self._bars = bars or []
        self._chart_configure_after = None
        c = self.chart
        c.delete("all")
        w = max(int(c.winfo_width()), 40)
        self._chart_drawn_w = w
        h = max(int(c.winfo_height()), 120)
        if not self._bars:
            c.create_text(w // 2, h // 2, text="No chart data yet — press Update", fill=MUTED, font=("Segoe UI", 12))
            return
        # Y grid like canvas
        pad_l, pad_r, pad_t, pad_b = 36, 8, 22, 40
        plot_w = w - pad_l - pad_r
        plot_h = h - pad_t - pad_b
        max_ms = max(int(b.get("ms") or 0) for b in self._bars) or 1
        # nice max ~ next 200
        y_max = max(200, ((max_ms + 199) // 200) * 200)
        for tick in range(0, y_max + 1, max(1, y_max // 3)):
            y = pad_t + plot_h - (tick / y_max) * plot_h
            c.create_line(pad_l, y, w - pad_r, y, fill="#2a2a2a")
            c.create_text(pad_l - 6, y, text=str(tick), fill=MUTED, font=("Segoe UI", 8), anchor="e")
        n = len(self._bars)
        gap = 10
        bar_w = max(14, (plot_w - gap * (n - 1)) // n)
        for i, b in enumerate(self._bars):
            ms = int(b.get("ms") or 0)
            bh = max(2, int(plot_h * (ms / y_max)))
            x0 = pad_l + i * (bar_w + gap)
            x1 = x0 + bar_w
            y1 = pad_t + plot_h
            y0 = y1 - bh
            c.create_rectangle(x0, y0, x1, y1, fill=CHART, outline="")
            c.create_text((x0 + x1) / 2, y0 - 10, text=str(ms), fill=TEXT, font=("Consolas", 10, "bold"))
            lab = str(b.get("label") or "")
            if len(lab) > 16:
                lab = lab[:15] + "…"
            c.create_text((x0 + x1) / 2, h - 14, text=lab, fill=MUTED, font=("Segoe UI", 8))

    def _apply_report(self, report: dict, error: str | None) -> None:
        report = _enrich_report(report) or {}
        dash = report.get("dashboard") or {}
        at = report.get("at") or ""
        host = self._live_base.replace("https://", "").replace("http://", "")
        if at:
            self.sub.configure(text=f"Live audit · {at} · {host}")

        self._set_pills(list(dash.get("pills") or []))

        v = report.get("verdict") or {}
        tone = v.get("tone") or "ok"
        self.verdict_title.configure(text=v.get("title") or "No verdict", text_color=_tone(tone))
        body = v.get("body") or ""
        if error:
            body = f"ERROR: {error}\n{body}"
        self.verdict_body.configure(text=body)
        border = {"ok": OK, "warn": WARN, "bad": DANGER}.get(tone, BORDER)
        bg = {"ok": "#1a2420", "warn": "#242018", "bad": "#241818"}.get(tone, PANEL)
        self.verdict_frame.configure(border_color=border, fg_color=bg)

        by_key = {}
        for s in list(dash.get("stats_primary") or []) + list(dash.get("stats_secondary") or []):
            by_key[s.get("key")] = s
        for key, lab in self._stat_labels.items():
            s = by_key.get(key) or {}
            lab.configure(text=str(s.get("value") or "—"), text_color=_tone(s.get("tone") or "ok"))

        self._redraw_chart(report.get("chart_bars") or [])
        self.chart_cap.configure(text=str(dash.get("chart_caption") or "Source: this Update run"))

        # Steady
        steady_rows = [
            [
                str(r.get("metric")),
                str(r.get("n")),
                str(r.get("p50")),
                str(r.get("mean")),
                str(r.get("min")),
                str(r.get("max")),
            ]
            for r in dash.get("steady_rows") or []
        ]
        self._render_table(
            "steady",
            ["Metric", "n", "p50 (ms)", "mean", "min", "max"],
            steady_rows,
        )

        crit = [
            [
                str(r.get("path")),
                "—" if r.get("cold") is None else str(r.get("cold")),
                "—" if r.get("warm") is None else str(r.get("warm")),
                str(r.get("gzip") or "—"),
            ]
            for r in dash.get("critical_rows") or []
        ]
        self._render_table("critical", ["Path", "Cold ms", "Warm ms", "Gzip"], crit)

        mat = [
            [
                str(r.get("path")),
                str(r.get("p50")),
                str(r.get("min")),
                str(r.get("max")),
                str(r.get("gzip") or "—"),
            ]
            for r in dash.get("matrix_rows") or []
        ]
        self._render_table("matrix", ["Board", "p50", "min", "max", "Gzip"], mat)

        rss = [
            [str(r.get("when")), str(r.get("rss")), str(r.get("body")), str(r.get("note"))]
            for r in dash.get("rss_rows") or []
        ]
        self._render_table("rss", ["When", "RSS", "Body cache", "Note"], rss)

        ada = [
            [str(r.get("field")), str(r.get("start")), str(r.get("after")), str(r.get("prior"))]
            for r in dash.get("adaptive_rows") or []
        ]
        self._render_table("adaptive", ["Field", "Audit start", "After warm", "Prior Update"], ada)

        gates = dash.get("gate_rows") or []
        self._render_table(
            "gate",
            ["Check", "Live", "OK?"],
            [[str(g.get("check")), str(g.get("value")), "yes" if g.get("pass") else "NO"] for g in gates],
            tones=["ok" if g.get("pass") else "bad" for g in gates],
        )

        cmp_rows = [
            [
                str(r.get("name")),
                "—" if r.get("live_ms") is None else str(r.get("live_ms")),
                "—" if r.get("local_ms") is None else str(r.get("local_ms")),
            ]
            for r in report.get("compare_rows") or []
        ]
        self._render_table("compare", ["Path", "Live ms", "Local ms"], cmp_rows)

        self._clear_host("caveats")
        host = self._table_hosts["caveats"]
        for line in dash.get("caveats") or []:
            ctk.CTkLabel(
                host, text=f"• {line}", font=("Segoe UI", 12), text_color=TEXT, anchor="w", justify="left", wraplength=880
            ).pack(fill="x", padx=4, pady=2)
        for tip in (report.get("insights") or [])[:6]:
            ctk.CTkLabel(
                host, text=f"• {tip}", font=("Segoe UI", 12), text_color=MUTED, anchor="w", justify="left", wraplength=880
            ).pack(fill="x", padx=4, pady=1)

        wc = dash.get("workers_cost") or {}
        if wc:
            wlines = [
                str(wc.get("verdict") or "—"),
                str(wc.get("cost_note") or ""),
                "",
                "Cost: " + str(wc.get("cost") or ""),
                "",
                "Help: " + str(wc.get("benefit") or ""),
            ]
            bits = wc.get("help_bits") or []
            if bits:
                wlines.append("")
                wlines.append("Recent pulses: " + " · ".join(str(b) for b in bits))
            self.workers_body.configure(text="\n".join(wlines), text_color=TEXT)
        self._refresh_wakeup_row()

    def run_update(self) -> None:
        if self._busy:
            return
        include_local = bool(self._include_local.get())
        include_live = bool(self._include_live.get())
        include_matrix = bool(self._include_matrix.get())
        if not include_local and not include_live:
            self.verdict_title.configure(text="Nothing to probe", text_color=WARN)
            self.verdict_body.configure(text="Check Compare local, Probe live site, or both.")
            return
        if include_live:
            ok = messagebox.askokcancel(
                "Probe the live site?",
                "This sends requests to the production site.\n\n"
                "If the site is already slow, a full audit (especially matrix boards) "
                "can make it worse. The audit now starts with /health and stops early "
                "if the site is overloaded.\n\n"
                "Continue?",
            )
            if not ok:
                return
        self._set_busy(True)
        self.verdict_title.configure(text="Running audit…", text_color=ACCENT)
        if include_live:
            msg = "Live /health first (stops early if overloaded)."
            if include_local:
                msg += " Then local."
        else:
            msg = "Probing local :5000."
        if include_matrix:
            msg += " Matrix boards are included."
        self.verdict_body.configure(text=msg)

        def progress(text: str) -> None:
            def _ui() -> None:
                self.verdict_body.configure(text=text)

            self.after(0, _ui)

        def work() -> None:
            err = None
            report = None
            try:
                report = run_audit(
                    live_base=self._live_base,
                    local_base=self._local_base,
                    include_local=include_local,
                    include_live=include_live,
                    include_matrix=include_matrix,
                    on_progress=progress,
                )
                save_report(report)
            except Exception as e:
                err = str(e)[:400]

            def done() -> None:
                if report is not None:
                    self._apply_report(report, error=err)
                elif err:
                    self.verdict_title.configure(text="Audit failed", text_color=DANGER)
                    self.verdict_body.configure(text=err)
                self._set_busy(False)

            self.after(0, done)

        threading.Thread(target=work, name="load-perf-audit", daemon=True).start()


class LoadPerfApp(ctk.CTk):
    """Standalone Load Perf window. App Update embeds LoadPerfPanel instead."""

    def __init__(
        self,
        live_base: str,
        local_base: str,
        *,
        probe_live: bool = False,
        live_track: bool = False,
        track_interval: int = 60,
    ) -> None:
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title("GGen load performance")
        self.geometry("980x980")
        self.minsize(820, 720)
        self.configure(fg_color=BG)

        self.panel = LoadPerfPanel(
            self,
            live_base,
            local_base,
            probe_live=probe_live,
            live_track=live_track,
            track_interval=track_interval,
        )
        self.panel.pack(fill="both", expand=True)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _on_close(self) -> None:
        try:
            self.panel.shutdown()
        except Exception:
            pass
        self.destroy()


def main() -> None:
    ap = argparse.ArgumentParser(description="GGen Load Performance (desktop + live track)")
    ap.add_argument("--live", default=LIVE_BASE, help="Live site base URL")
    ap.add_argument("--local", default=LOCAL_BASE, help="Local Flask base URL")
    ap.add_argument(
        "--probe-live",
        action="store_true",
        help="Pre-check the live-site box (still confirms before a full audit)",
    )
    ap.add_argument(
        "--live-track",
        action="store_true",
        help="Start Live Track immediately (light pulse + alerts)",
    )
    ap.add_argument(
        "--interval",
        type=int,
        default=60,
        help="Live Track interval seconds (default 60)",
    )
    args = ap.parse_args()
    if not ensure_single_dashboard_instance():
        try:
            messagebox.showinfo(
                "GGen load performance",
                "Load Perf is already running.\nClose the other window (keep Live Track on there).",
            )
        except Exception:
            print(
                "Load Perf already running — close the other window.",
                file=sys.stderr,
            )
        sys.exit(0)
    app = LoadPerfApp(
        live_base=args.live,
        local_base=args.local,
        probe_live=bool(args.probe_live),
        live_track=bool(args.live_track),
        track_interval=int(args.interval or 60),
    )
    app.mainloop()


if __name__ == "__main__":
    main()
