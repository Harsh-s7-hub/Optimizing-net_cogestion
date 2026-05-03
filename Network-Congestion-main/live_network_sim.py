"""
Live network congestion scenario simulator (Tkinter, no external dependencies).

What this shows visually:
1) Selfish phase (baseline NE-like behavior): users transmit aggressively.
2) Mechanism phase (game-theory design): controller introduces congestion pricing,
   users reduce rates, and congestion stabilizes near a cooperative target.
"""

from __future__ import annotations

import argparse
import math
import random
import tkinter as tk
from dataclasses import dataclass


@dataclass
class SimConfig:
    users: int = 8
    fps: int = 30
    phase_seconds: int = 8
    link_capacity: int = 22
    selfish_rate: float = 3.2
    mechanism_rate: float = 1.4
    mechanism_strength: float = 0.05


class LiveCongestionApp:
    def __init__(self, cfg: SimConfig):
        self.cfg = cfg
        self.root = tk.Tk()
        self.root.title("Network Congestion Live Scenario - Game Theory")
        self.root.geometry("1120x780")
        self.canvas_w = 1100
        self.canvas_h = 700
        self.canvas = tk.Canvas(self.root, width=self.canvas_w, height=self.canvas_h, bg="#0f172a")
        self.hud_bottom = 350
        self.sim_top = 360
        self.sim_bottom = self.canvas_h - 35

        self.tick = 0
        self.phase = "problem"
        self.phases = ["problem", "nash_equilibrium", "prisoners_dilemma", "mechanism_impact", "final_solution"]
        self.packets = []  # [x, y, vx, vy, color]
        self.congestion = 0.0
        self.price = 0.0
        self.phase_index = 0
        self.phase_snapshot = {}
        self.total_delivered = 0
        self.paused = False
        self.phase_start_tick = 0

        self.center = (self.canvas_w * 0.50, 535)
        self.gw_pos = (self.canvas_w * 0.80, 535)
        self.user_positions = self._build_user_positions(cfg.users)

        self.user_load = [0.0 for _ in range(cfg.users)]
        self.base_rates = [random.uniform(0.9, 1.1) for _ in range(cfg.users)]

        self._build_controls()
        self.canvas.pack()
        self.phase_label.configure(text=f"Phase {self.phase_index + 1}/{len(self.phases)}")
        self._draw_static()
        self._loop()

    def _active_user_indices(self):
        # Use representative 2-user game for theory-focused phases.
        if self.phase in {"nash_equilibrium", "prisoners_dilemma"}:
            return [0, 1]
        return list(range(self.cfg.users))

    def _active_avg_rate(self) -> float:
        active = self._active_user_indices()
        if not active:
            return 0.0
        return sum(self.user_load[i] for i in active) / len(active)

    @staticmethod
    def _utility_for_rate(x_i: float, total_load: float, weight: float = 1.0, a_delay: float = 0.1) -> float:
        if x_i <= 0:
            return -1e9
        return weight * math.log(x_i) - a_delay * x_i * total_load

    @staticmethod
    def _best_response(sum_other_rates: float, weight: float = 1.0, a_delay: float = 0.1) -> float:
        # w/x = a(2x + S) -> 2a x^2 + aS x - w = 0
        b = a_delay * sum_other_rates
        disc = b * b + 8.0 * a_delay * weight
        return (-b + math.sqrt(disc)) / (4.0 * a_delay)

    def _build_controls(self):
        control_frame = tk.Frame(self.root, bg="#0f172a")
        control_frame.pack(fill="x", padx=10, pady=(0, 8))

        self.phase_label = tk.Label(
            control_frame,
            text=f"Phase 1/{len(self.phases)}",
            fg="#cbd5e1",
            bg="#0f172a",
            font=("Segoe UI", 10, "bold"),
        )
        self.phase_label.pack(side="left", padx=(4, 14))

        btn_style = {
            "font": ("Segoe UI", 10, "bold"),
            "fg": "white",
            "activeforeground": "white",
            "bd": 0,
            "padx": 12,
            "pady": 6,
            "cursor": "hand2",
        }
        self.prev_btn = tk.Button(
            control_frame,
            text="<< Previous Phase",
            bg="#334155",
            activebackground="#475569",
            command=self._go_prev_phase,
            **btn_style,
        )
        self.prev_btn.pack(side="left", padx=4)

        self.next_btn = tk.Button(
            control_frame,
            text="Next Phase >>",
            bg="#0ea5e9",
            activebackground="#0284c7",
            command=self._go_next_phase,
            **btn_style,
        )
        self.next_btn.pack(side="left", padx=4)

        self.pause_btn = tk.Button(
            control_frame,
            text="Pause",
            bg="#7c3aed",
            activebackground="#6d28d9",
            command=self._toggle_pause,
            **btn_style,
        )
        self.pause_btn.pack(side="left", padx=14)

        hint = tk.Label(
            control_frame,
            fg="#94a3b8",
            bg="#0f172a",
            font=("Segoe UI", 9),
        )
        hint.pack(side="left", padx=8)

    def _build_user_positions(self, n: int):
        # Fixed, non-overlapping user slots in lower-left simulation area.
        pts = []
        cols = 2
        rows = (n + cols - 1) // cols
        x_cols = [140, 250]
        y_start = self.sim_top + 70
        y_end = self.sim_bottom - 45
        y_step = max(55, int((y_end - y_start) / max(1, rows - 1)))

        idx = 0
        for r in range(rows):
            for c in range(cols):
                if idx >= n:
                    break
                jitter_x = random.uniform(-8, 8)
                jitter_y = random.uniform(-8, 8)
                x = x_cols[c] + jitter_x
                y = y_start + r * y_step + jitter_y
                pts.append((x, y))
                idx += 1
        return pts

    def _draw_static(self):
        self.canvas.delete("all")
        # Background panel
        self.canvas.create_rectangle(20, 20, self.canvas_w - 20, self.canvas_h - 20, outline="#1e293b", width=2)
        self.canvas.create_rectangle(25, self.sim_top, self.canvas_w - 25, self.canvas_h - 25, outline="#1f2a44", width=1)

        # Towers / routers (more visual icon style)
        self._draw_tower_gateway()

        # Users
        for i in self._active_user_indices():
            ux, uy = self.user_positions[i]
            # person icon
            self.canvas.create_oval(ux - 7, uy - 20, ux + 7, uy - 6, fill="#fde68a", outline="#f59e0b", width=1)
            self.canvas.create_rectangle(ux - 9, uy - 6, ux + 9, uy + 15, fill="#8b5cf6", outline="#c4b5fd", width=1)
            self.canvas.create_line(ux - 4, uy + 15, ux - 8, uy + 26, fill="#c4b5fd", width=2)
            self.canvas.create_line(ux + 4, uy + 15, ux + 8, uy + 26, fill="#c4b5fd", width=2)
            self.canvas.create_line(ux - 9, uy, ux - 16, uy + 6, fill="#c4b5fd", width=2)
            self.canvas.create_line(ux + 9, uy, ux + 16, uy + 6, fill="#c4b5fd", width=2)
            label = f"User {i+1}" if i > 1 else ("User A" if i == 0 else "User B")
            self.canvas.create_text(ux, uy + 38, fill="#ddd6fe", font=("Segoe UI", 9), text=label)

    def _draw_tower_gateway(self):
        tx, ty = self.center
        # Strong background glow plate so tower is always visible.
        self.canvas.create_oval(
            tx - 45, ty - 80, tx + 45, ty + 70, fill="#0b1f4d", outline="#60a5fa", width=2
        )
        self.canvas.create_polygon(
            tx - 30,
            ty + 60,
            tx + 30,
            ty + 60,
            tx + 11,
            ty - 28,
            tx - 11,
            ty - 28,
            fill="#2563eb",
            outline="#dbeafe",
            width=3,
        )
        self.canvas.create_line(tx, ty - 28, tx, ty - 78, fill="#dbeafe", width=4)
        self.canvas.create_arc(
            tx - 56, ty - 108, tx + 56, ty - 28, start=30, extent=120, style=tk.ARC, outline="#93c5fd", width=3
        )
        self.canvas.create_arc(
            tx - 82, ty - 134, tx + 82, ty - 12, start=30, extent=120, style=tk.ARC, outline="#60a5fa", width=3
        )
        self.canvas.create_text(tx, ty - 96, fill="#dbeafe", font=("Segoe UI", 12, "bold"), text="Shared Link Tower")
        self.canvas.create_text(tx, ty + 22, fill="#ffffff", font=("Segoe UI", 11, "bold"), text="CAPACITY")

        gx, gy = self.gw_pos
        self.canvas.create_rectangle(gx - 60, gy - 45, gx + 60, gy + 45, fill="#0f766e", outline="#5eead4", width=3)
        self.canvas.create_text(gx, gy - 62, fill="#99f6e4", font=("Segoe UI", 11, "bold"), text="Gateway / Internet")
        self.canvas.create_text(gx, gy, fill="white", font=("Segoe UI", 10, "bold"), text="DESTINATION")


    def _spawn_packets(self):
        tx, ty = self.center
        phase_ticks = max(1, self.cfg.phase_seconds * self.cfg.fps)
        phase_progress = min(1.0, max(0.0, (self.tick - self.phase_start_tick) / phase_ticks))
        active = set(self._active_user_indices())
        for i in range(self.cfg.users):
            if i not in active:
                self.user_load[i] = 0.0
                continue
            ux, uy = self.user_positions[i]
            base = self.base_rates[i]
            if self.phase == "problem":
                # Main problem: demand ramps up quickly over time.
                ramp = 1.0 + 0.55 * phase_progress
                burst = random.uniform(0.9, 1.25)
                desired_rate = self.cfg.selfish_rate * base * ramp * burst
            elif self.phase == "nash_equilibrium":
                # Nash phase: stable selfish best-response behavior.
                desired_rate = (self.cfg.selfish_rate * 0.92) * base
            elif self.phase == "prisoners_dilemma":
                # PD phase: dominant "defect" action, higher aggressive sending.
                burst = random.uniform(1.0, 1.20)
                desired_rate = (self.cfg.selfish_rate * 1.12) * base * burst
            elif self.phase == "mechanism_impact":
                # Transition: move from selfish rates to mechanism-governed rates.
                selfish = self.cfg.selfish_rate * base
                governed = max(0.5, self.cfg.mechanism_rate * base - self.cfg.mechanism_strength * self.price)
                desired_rate = (1.0 - phase_progress) * selfish + phase_progress * governed
            else:
                # Final solution: stabilized low-variance cooperative behavior.
                desired_rate = max(
                    0.5,
                    (self.cfg.mechanism_rate * 0.90) * base - (self.cfg.mechanism_strength * 1.20) * self.price,
                )

            self.user_load[i] = desired_rate
            whole = int(desired_rate)
            frac = desired_rate - whole
            k = whole + (1 if random.random() < frac else 0)

            for _ in range(k):
                vx = (tx - ux) / 42.0
                vy = (ty - uy) / 42.0
                color = "#facc15" if self.phase in {"problem", "nash_equilibrium", "prisoners_dilemma"} else "#22d3ee"
                self.packets.append([ux, uy, vx, vy, color, "to_tower"])

    def _update_packets(self):
        tx, ty = self.center
        gx, gy = self.gw_pos

        delivered_to_gateway = 0
        queue_hits = 0
        new_packets = []

        # Process toward tower and then gateway
        for p in self.packets:
            p[0] += p[2]
            p[1] += p[3]

            if p[5] == "to_tower":
                if abs(p[0] - tx) < 14 and abs(p[1] - ty) < 14:
                    queue_hits += 1
                    # Only a limited number can move through link per frame
                    if random.random() < min(1.0, self.cfg.link_capacity / max(1, len(self.packets))):
                        p[5] = "to_gateway"
                        p[2] = (gx - tx) / 58.0
                        p[3] = (gy - ty) / 58.0
                        p[4] = "#86efac" if self.phase in {"mechanism_impact", "final_solution"} else "#fb7185"
                        new_packets.append(p)
                    else:
                        # dropped at congestion point
                        continue
                else:
                    new_packets.append(p)
            else:
                if abs(p[0] - gx) < 18 and abs(p[1] - gy) < 18:
                    delivered_to_gateway += 1
                else:
                    new_packets.append(p)

        self.packets = new_packets

        # Congestion dynamics (simple bounded model)
        incoming_pressure = max(0.0, queue_hits - self.cfg.link_capacity * 0.25)
        self.congestion = max(0.0, min(100.0, 0.90 * self.congestion + 0.55 * incoming_pressure))
        self.price = 0.88 * self.price + 0.20 * (self.congestion / 10.0)
        self.total_delivered += delivered_to_gateway

        return delivered_to_gateway

    def _phase_logic(self):
        if self.paused:
            return
        ticks_per_phase = self.cfg.phase_seconds * self.cfg.fps
        if (self.tick - self.phase_start_tick) >= ticks_per_phase and self.phase_index < len(self.phases) - 1:
            self._switch_to_phase(self.phase_index + 1)

    def _snapshot_current_phase(self):
        self.phase_snapshot[self.phase] = {
            "congestion": self.congestion,
            "price": self.price,
            "avg_rate": self._active_avg_rate(),
            "delivered": self.total_delivered,
        }

    def _switch_to_phase(self, new_index: int):
        new_index = max(0, min(new_index, len(self.phases) - 1))
        self._snapshot_current_phase()
        self.phase_index = new_index
        self.phase = self.phases[self.phase_index]
        self.phase_start_tick = self.tick
        self.packets.clear()
        if self.phase == "problem":
            self.congestion = 0.0
            self.price = 0.0
        elif self.phase == "nash_equilibrium":
            # Stable but inefficient selfish equilibrium.
            self.congestion = max(18.0, self.congestion * 0.90)
            self.price = 0.0
        elif self.phase == "prisoners_dilemma":
            # Dominant defection pushes system closer to collapse.
            self.congestion = max(40.0, self.congestion * 1.05)
            self.price = 0.0
        elif self.phase == "mechanism_impact":
            # Start intervention from current congested state.
            self.congestion = max(12.0, self.congestion * 0.9)
            self.price = 0.0
        else:
            # Final stable phase has reduced congestion and steady pricing.
            self.congestion = max(8.0, self.congestion * 0.7)
            self.price = max(1.0, self.price * 0.8)
        self.phase_label.configure(text=f"Phase {self.phase_index + 1}/{len(self.phases)}")

    def _go_prev_phase(self):
        self._switch_to_phase(self.phase_index - 1)

    def _go_next_phase(self):
        self._switch_to_phase(self.phase_index + 1)

    def _toggle_pause(self):
        self.paused = not self.paused
        self.pause_btn.configure(text="Resume" if self.paused else "Pause")

    def _draw_dynamic(self, delivered: int):
        self._draw_static()

        tx, ty = self.center
        gx, gy = self.gw_pos

        # Packets
        for x, y, _, _, col, _ in self.packets:
            self.canvas.create_oval(x - 3, y - 3, x + 3, y + 3, fill=col, outline=col)
        # Repaint key network nodes above packets so they stay visible.
        self._draw_tower_gateway()

        # HUD
        avg_rate = self._active_avg_rate()
        if self.phase == "problem":
            mode_label = "PHASE 1: MAIN PROBLEM - Shared link overload"
            mode_color = "#fda4af"
            expl = "All users push high traffic to maximize own utility; bottleneck starts saturating."
            concept = "Concept focus: Problem setup (shared resource conflict)"
            impact = "Impact: Congestion rises because individual incentives ignore collective delay."
            signal = "Signal: Rising queue pressure and unstable delivery."
        elif self.phase == "nash_equilibrium":
            mode_label = "PHASE 2: NASH EQUILIBRIUM (SELFISH STABLE POINT)"
            mode_color = "#fb7185"
            expl = "Each user plays a best response to others; no one gains by unilateral deviation."
            concept = "Concept focus: Nash Equilibrium"
            impact = "Impact: System reaches stable selfish rates,\n but total welfare is still below social optimum."
            signal = "Signal: Congestion remains elevated yet comparatively stable over time."
        elif self.phase == "prisoners_dilemma":
            mode_label = "PHASE 3: PRISONER'S DILEMMA (DEFECT-DEFECT REGIME)"
            mode_color = "#f43f5e"
            expl = "Defecting (send more) dominates cooperating, so everyone over-sends and all suffer."
            concept = "Concept focus: Prisoner's Dilemma"
            impact = "Impact: Dominant selfish action drives worse congestion than cooperative behavior."
            signal = "Signal: Congestion spikes and packet drops become more severe."
        elif self.phase == "mechanism_impact":
            mode_label = "PHASE 4: MECHANISM DESIGN IMPACT"
            mode_color = "#67e8f9"
            expl = "Congestion price penalizes aggressive sending. Best response shifts to lower rates."
            concept = "Concept focus: Mechanism Design (incentive redesign)"
            impact = "Impact: Utility now includes congestion pricing, so lower rates become rational."
            signal = "Signal: Congestion trend turns downward; throughput stabilizes."
        else:
            mode_label = "PHASE 5: FINAL SOLUTION (STABLE COOPERATIVE OUTCOME)"
            mode_color = "#22d3ee"
            expl = "System converges near social optimum: lower congestion, better sustained throughput."
            concept = "Concept focus: Engineered equilibrium (NE aligned to social optimum)"
            impact = "Impact: Self-interest and system welfare are aligned; stable efficient operation."
            signal = "Signal: Low congestion and smoother packet delivery."

        self.canvas.create_text(
            35,
            115,
            anchor="w",
            fill=mode_color,
            font=("Segoe UI", 14, "bold"),
            text=mode_label,
        )
        self.canvas.create_text(
            35,
            145,
            anchor="w",
            fill="#e2e8f0",
            font=("Consolas", 12),
            text=f"Congestion Index: {self.congestion:6.2f} / 100",
        )
        self.canvas.create_text(
            35,
            170,
            anchor="w",
            fill="#e2e8f0",
            font=("Consolas", 12),
            text=f"Congestion Price (mechanism): {self.price:6.2f}",
        )
        self.canvas.create_text(
            35,
            195,
            anchor="w",
            fill="#e2e8f0",
            font=("Consolas", 12),
            text=f"Avg user send rate: {avg_rate:6.2f} packets/tick",
        )
        self.canvas.create_text(
            35,
            220,
            anchor="w",
            fill="#e2e8f0",
            font=("Consolas", 12),
            text=f"Packets delivered this tick: {delivered:3d}",
        )
        self.canvas.create_text(
            35,
            245,
            anchor="w",
            fill="#94a3b8",
            font=("Segoe UI", 10),
            text=expl,
        )
        self.canvas.create_text(
            35,
            270,
            anchor="w",
            fill="#a5b4fc",
            font=("Consolas", 11),
            text=f"Progress: phase {self.phase_index + 1}/{len(self.phases)} | Total delivered so far: {self.total_delivered}",
        )

        if self.phase == "nash_equilibrium":
            self._draw_nash_analysis_panel()
        elif self.phase == "prisoners_dilemma":
            self._draw_pd_analysis_panel()

        # Highlight panel: explicit game-theory impact for current phase.
        h_left, h_top, h_right, h_bottom = 35, 275, 610, 345
        self.canvas.create_rectangle(h_left, h_top, h_right, h_bottom, fill="#0b1220", outline=mode_color, width=2)
        self.canvas.create_text(
            h_left + 12,
            h_top + 18,
            anchor="w",
            fill=mode_color,
            font=("Segoe UI", 11, "bold"),
            text="GAME THEORY IMPACT (Current Phase)",
        )
        self.canvas.create_text(
            h_left + 12,
            h_top + 28,
            anchor="w",
            fill="#e2e8f0",
            font=("Segoe UI", 9, "bold"),
            text=concept,
        )
        self.canvas.create_text(
            h_left + 12,
            h_top + 46,
            anchor="w",
            fill="#cbd5e1",
            font=("Consolas", 9),
            text=impact,
        )
        self.canvas.create_text(
            h_left + 12,
            h_top + 62,
            anchor="w",
            fill="#93c5fd",
            font=("Consolas", 9),
            text=signal,
        )

        # Mini scoreboard to show feature impact (top-right, no overlap).
        p2 = self.phase_snapshot.get("nash_equilibrium")
        p3 = self.phase_snapshot.get("prisoners_dilemma")
        p4_live = {
            "congestion": self.congestion,
            "avg_rate": avg_rate,
            "delivered": self.total_delivered,
        }
        left, top, right, bottom = 640, 95, 1060, 220
        self.canvas.create_rectangle(left, top, right, bottom, fill="#111827", outline="#334155", width=2)
        self.canvas.create_text(left + 12, top + 18, anchor="w", fill="#cbd5e1", font=("Segoe UI", 10, "bold"), text="Impact Summary")
        if p2:
            self.canvas.create_text(
                left + 12,
                top + 42,
                anchor="w",
                fill="#fda4af",
                font=("Consolas", 10),
                text=f"Phase-2 (Nash) congestion:   {p2['congestion']:6.2f} | avg rate: {p2['avg_rate']:5.2f}",
            )
        if p3:
            self.canvas.create_text(
                left + 12,
                top + 64,
                anchor="w",
                fill="#fb7185",
                font=("Consolas", 10),
                text=f"Phase-3 (PD) congestion:     {p3['congestion']:6.2f} | avg rate: {p3['avg_rate']:5.2f}",
            )
        self.canvas.create_text(
            left + 12,
            top + 86,
            anchor="w",
            fill="#67e8f9",
            font=("Consolas", 10),
            text=f"Current phase congestion:    {p4_live['congestion']:6.2f} | avg rate: {p4_live['avg_rate']:5.2f}",
        )
        baseline = p3 if p3 else p2
        if baseline and self.phase in {"mechanism_impact", "final_solution"}:
            delta = baseline["congestion"] - p4_live["congestion"]
            label = "PD baseline" if p3 else "Nash baseline"
            self.canvas.create_text(
                left + 12,
                top + 108,
                anchor="w",
                fill="#86efac",
                font=("Consolas", 10),
                text=f"Improvement from {label}: congestion reduced by {delta:6.2f}",
            )
        elif p2 and self.phase == "prisoners_dilemma":
            delta = p2["congestion"] - p4_live["congestion"]
            self.canvas.create_text(
                left + 12,
                top + 108,
                anchor="w",
                fill="#86efac",
                font=("Consolas", 10),
                text=f"Nash -> PD change: congestion increased by {(-delta):6.2f}",
            )

    def _draw_nash_analysis_panel(self):
        # Mirrors your slide: two-user setup + best-response condition.
        left, top, right, bottom = 640, 230, 1060, 345
        self.canvas.create_rectangle(left, top, right, bottom, fill="#101b30", outline="#334155", width=2)
        self.canvas.create_text(
            left + 12,
            top + 18,
            anchor="w",
            fill="#fda4af",
            font=("Segoe UI", 10, "bold"),
            text="Nash Equilibrium Analysis (Two-User Scenario)",
        )
        x1 = self.user_load[0]
        x2 = self.user_load[1]
        br1 = self._best_response(x2, weight=1.0, a_delay=0.1)
        br2 = self._best_response(x1, weight=1.0, a_delay=0.1)
        self.canvas.create_text(
            left + 12,
            top + 42,
            anchor="w",
            fill="#cbd5e1",
            font=("Consolas", 10),
            text="Best-response condition: w/x_i = d(L) + x_i*d'(L)",
        )
        self.canvas.create_text(
            left + 12,
            top + 64,
            anchor="w",
            fill="#cbd5e1",
            font=("Consolas", 10),
            text=f"User A current x_A={x1:4.2f}, BR_A(x_B)={br1:4.2f}",
        )
        self.canvas.create_text(
            left + 12,
            top + 86,
            anchor="w",
            fill="#cbd5e1",
            font=("Consolas", 10),
            text=f"User B current x_B={x2:4.2f}, BR_B(x_A)={br2:4.2f}",
        )
        stable = abs(x1 - br1) < 0.35 and abs(x2 - br2) < 0.35
        status = "Near Nash equilibrium: no profitable unilateral deviation." if stable else "Converging via best responses."
        self.canvas.create_text(
            left + 12,
            top + 108,
            anchor="w",
            fill="#93c5fd",
            font=("Consolas", 10),
            text=status,
        )

    def _draw_pd_analysis_panel(self):
        # Mirrors your slide: explicit C/D payoff mapping for congestion.
        left, top, right, bottom = 640, 230, 1060, 350
        self.canvas.create_rectangle(left, top, right, bottom, fill="#101b30", outline="#334155", width=2)
        self.canvas.create_text(
            left + 12,
            top + 18,
            anchor="w",
            fill="#fb7185",
            font=("Segoe UI", 10, "bold"),
            text="Prisoner's Dilemma Mapping (Two-User Congestion Game)",
        )
        c_rate = 1.3
        d_rate = 3.2
        cc = (
            self._utility_for_rate(c_rate, c_rate + c_rate),
            self._utility_for_rate(c_rate, c_rate + c_rate),
        )
        cd = (
            self._utility_for_rate(c_rate, c_rate + d_rate),
            self._utility_for_rate(d_rate, c_rate + d_rate),
        )
        dc = (
            self._utility_for_rate(d_rate, d_rate + c_rate),
            self._utility_for_rate(c_rate, d_rate + c_rate),
        )
        dd = (
            self._utility_for_rate(d_rate, d_rate + d_rate),
            self._utility_for_rate(d_rate, d_rate + d_rate),
        )
        self.canvas.create_text(
            left + 12,
            top + 42,
            anchor="w",
            fill="#cbd5e1",
            font=("Consolas", 10),
            text="Cooperate = send low rate, Defect = send high rate",
        )
        self.canvas.create_text(
            left + 12,
            top + 64,
            anchor="w",
            fill="#cbd5e1",
            font=("Consolas", 10),
            text=f"(C,C)=({cc[0]:4.2f},{cc[1]:4.2f})  (C,D)=({cd[0]:4.2f},{cd[1]:4.2f})",
        )
        self.canvas.create_text(
            left + 12,
            top + 86,
            anchor="w",
            fill="#cbd5e1",
            font=("Consolas", 10),
            text=f"(D,C)=({dc[0]:4.2f},{dc[1]:4.2f})  (D,D)=({dd[0]:4.2f},{dd[1]:4.2f})",
        )
        self.canvas.create_text(
            left + 12,
            top + 108,
            anchor="w",
            fill="#93c5fd",
            font=("Consolas", 10),
            text="Both choose Defect as best individual action -> (D,D) Nash,\n but lower collective welfare.",
        )

    def _loop(self):
        self.tick += 1
        self._phase_logic()
        self._spawn_packets()
        delivered = self._update_packets()
        self._draw_dynamic(delivered)
        ms = int(1000 / self.cfg.fps)
        self.root.after(ms, self._loop)

    def run(self):
        self.root.mainloop()


def parse_args() -> SimConfig:
    p = argparse.ArgumentParser(description="Live network congestion scenario (Tkinter animation)")
    p.add_argument("--users", type=int, default=8, help="Number of users")
    p.add_argument("--fps", type=int, default=30, help="Frame rate")
    p.add_argument("--phase-seconds", type=int, default=12, help="Seconds per phase")
    p.add_argument("--capacity", type=int, default=22, help="Link throughput capacity per tick")
    args = p.parse_args()
    return SimConfig(
        users=args.users,
        fps=args.fps,
        phase_seconds=args.phase_seconds,
        link_capacity=args.capacity,
    )


if __name__ == "__main__":
    config = parse_args()
    app = LiveCongestionApp(config)
    app.run()
