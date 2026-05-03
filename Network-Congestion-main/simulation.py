"""
Network congestion game simulation (Python 3).

Core concept:
- Nash Equilibrium (major concept)

Supporting concepts:
- Prisoner's Dilemma framing (why selfish behavior is suboptimal)
- Mechanism Design (how to align selfish incentives with social optimum)
"""

from __future__ import annotations

import argparse
import math
from dataclasses import dataclass
from typing import List, Tuple


@dataclass
class GameParams:
    n_players: int = 2
    a_delay: float = 0.1
    weight: float = 1.0
    iterations: int = 40


def utility(x_i: float, total_load: float, weight: float, a_delay: float) -> float:
    """u_i = w*ln(x_i) - a*x_i*L, valid for x_i > 0."""
    if x_i <= 0:
        return float("-inf")
    return weight * math.log(x_i) - a_delay * x_i * total_load


def best_response(sum_other_rates: float, weight: float, a_delay: float) -> float:
    """
    Solve argmax_x [w ln(x) - a*x*(x + S)] where S=sum_other_rates.

    First-order condition:
    w/x = a*(2x + S)
    => 2a x^2 + aS x - w = 0
    """
    b = a_delay * sum_other_rates
    disc = b * b + 8.0 * a_delay * weight
    return (-b + math.sqrt(disc)) / (4.0 * a_delay)


def symmetric_ne_closed_form(n_players: int, weight: float, a_delay: float) -> float:
    """
    For symmetric players, x_NE solves:
    w/x = a*(n+1)x
    => x_NE = sqrt(w / (a*(n+1)))
    """
    return math.sqrt(weight / (a_delay * (n_players + 1)))


def symmetric_social_optimum(n_players: int, weight: float, a_delay: float) -> float:
    """
    Maximize n*w*ln(x) - a*n^2*x^2
    => w/x = 2*a*n*x
    => x_SO = sqrt(w / (2*a*n))
    """
    return math.sqrt(weight / (2.0 * a_delay * n_players))


def mechanism_penalty_for_alignment(n_players: int, a_delay: float) -> float:
    """
    Add penalty tau so effective delay coefficient is k = a + tau.
    Choose tau such that x_NE(k) == x_SO(a):
      k = 2an/(n+1)
      tau = a*(n-1)/(n+1)
    """
    return a_delay * (n_players - 1) / (n_players + 1)


def best_response_dynamics(
    params: GameParams,
    a_effective: float,
    x0: float = 0.5,
) -> List[List[float]]:
    """
    Sequential best-response updates for all players.
    Returns history of rate vectors.
    """
    rates = [x0 for _ in range(params.n_players)]
    history = [rates.copy()]

    for _ in range(params.iterations):
        for i in range(params.n_players):
            s_others = sum(rates) - rates[i]
            rates[i] = best_response(s_others, params.weight, a_effective)
        history.append(rates.copy())
    return history


def two_player_pd_table(
    coop_rate: float, defect_rate: float, weight: float, a_delay: float
) -> Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float], Tuple[float, float]]:
    """
    Build 2-player payoff tuples:
      (C,C), (C,D), (D,C), (D,D)
    using the same congestion utility model.
    """
    c, d = coop_rate, defect_rate

    cc_total = c + c
    cd_total = c + d
    dd_total = d + d

    cc = (utility(c, cc_total, weight, a_delay), utility(c, cc_total, weight, a_delay))
    cd = (utility(c, cd_total, weight, a_delay), utility(d, cd_total, weight, a_delay))
    dc = (utility(d, cd_total, weight, a_delay), utility(c, cd_total, weight, a_delay))
    dd = (utility(d, dd_total, weight, a_delay), utility(d, dd_total, weight, a_delay))
    return cc, cd, dc, dd


def fmt(x: float) -> str:
    return f"{x:.4f}"


def run(params: GameParams) -> None:
    print("=== Network Congestion Game Simulation ===")
    print(f"Players (n): {params.n_players}")
    print(f"Delay coefficient (a): {params.a_delay}")
    print(f"Utility weight (w): {params.weight}")
    print()

    x_ne = symmetric_ne_closed_form(params.n_players, params.weight, params.a_delay)
    x_so = symmetric_social_optimum(params.n_players, params.weight, params.a_delay)
    total_ne = params.n_players * x_ne
    total_so = params.n_players * x_so

    sw_ne = params.n_players * utility(x_ne, total_ne, params.weight, params.a_delay)
    sw_so = params.n_players * utility(x_so, total_so, params.weight, params.a_delay)
    welfare_gap = sw_so - sw_ne

    print("1) Core result: Nash Equilibrium vs Social Optimum")
    print(f"   Symmetric NE rate per user  x_NE = {fmt(x_ne)}")
    print(f"   Social-optimal rate per user x_SO = {fmt(x_so)}")
    print(f"   NE oversend factor (x_NE / x_SO): {fmt(x_ne / x_so)}")
    print(f"   Social welfare at NE: {fmt(sw_ne)}")
    print(f"   Social welfare at SO: {fmt(sw_so)}")
    print(f"   Welfare gap (SO - NE): {fmt(welfare_gap)}")
    print()

    if params.n_players == 2:
        print("2) Supporting concept: Prisoner's Dilemma framing (2 players)")
        cc, cd, dc, dd = two_player_pd_table(
            coop_rate=x_so, defect_rate=x_ne, weight=params.weight, a_delay=params.a_delay
        )
        print("   Strategy mapping: Cooperate = x_SO, Defect = x_NE")
        print(f"   (C, C): {fmt(cc[0])}, {fmt(cc[1])}")
        print(f"   (C, D): {fmt(cd[0])}, {fmt(cd[1])}")
        print(f"   (D, C): {fmt(dc[0])}, {fmt(dc[1])}")
        print(f"   (D, D): {fmt(dd[0])}, {fmt(dd[1])}")
        print("   Interpretation: mutual 'Defect' is an equilibrium but can be socially worse.")
        print()

    print("3) Supporting concept: Mechanism Design")
    tau = mechanism_penalty_for_alignment(params.n_players, params.a_delay)
    a_eff = params.a_delay + tau
    x_ne_mech = symmetric_ne_closed_form(params.n_players, params.weight, a_eff)
    print(f"   Required per-user penalty coefficient tau: {fmt(tau)}")
    print(f"   Effective delay coefficient a_eff = a + tau: {fmt(a_eff)}")
    print(f"   New equilibrium under mechanism x_NE_mech: {fmt(x_ne_mech)}")
    print(f"   Target social optimum x_SO: {fmt(x_so)}")
    print(f"   Alignment error |x_NE_mech - x_SO|: {abs(x_ne_mech - x_so):.8f}")
    print()

    print("4) Dynamic verification with best-response updates")
    base_hist = best_response_dynamics(params, a_effective=params.a_delay, x0=max(0.1, x_so / 2.0))
    mech_hist = best_response_dynamics(params, a_effective=a_eff, x0=max(0.1, x_so / 2.0))
    print(f"   Final average rate without mechanism: {fmt(sum(base_hist[-1]) / params.n_players)}")
    print(f"   Final average rate with mechanism:    {fmt(sum(mech_hist[-1]) / params.n_players)}")
    print()
    print("Done.")


def run_demo_scenarios(base: GameParams) -> None:
    """Run multiple preset scenarios for presentation/demo."""
    print("=== Demo Mode: Multiple Scenarios ===")
    scenarios = [
        ("S1", GameParams(n_players=2, a_delay=0.10, weight=1.0, iterations=base.iterations)),
        ("S2", GameParams(n_players=3, a_delay=0.10, weight=1.0, iterations=base.iterations)),
        ("S3", GameParams(n_players=5, a_delay=0.08, weight=1.0, iterations=base.iterations)),
        ("S4", GameParams(n_players=8, a_delay=0.06, weight=1.2, iterations=base.iterations)),
    ]
    print("ID   n    a      w      x_NE    x_SO    gap(SO-NE)")
    print("-" * 52)
    for sid, p in scenarios:
        x_ne = symmetric_ne_closed_form(p.n_players, p.weight, p.a_delay)
        x_so = symmetric_social_optimum(p.n_players, p.weight, p.a_delay)
        sw_ne = p.n_players * utility(x_ne, p.n_players * x_ne, p.weight, p.a_delay)
        sw_so = p.n_players * utility(x_so, p.n_players * x_so, p.weight, p.a_delay)
        gap = sw_so - sw_ne
        print(
            f"{sid:<4} {p.n_players:<4} {p.a_delay:<6.3f} {p.weight:<6.2f} "
            f"{x_ne:<7.4f} {x_so:<7.4f} {gap:<10.4f}"
        )
    print()
    print("Tip: Use --interactive for custom professor-given values live.")
    print()


def ask_float(prompt: str, default: float) -> float:
    raw = input(f"{prompt} [{default}]: ").strip()
    return default if raw == "" else float(raw)


def ask_int(prompt: str, default: int) -> int:
    raw = input(f"{prompt} [{default}]: ").strip()
    return default if raw == "" else int(raw)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Network congestion game simulation")
    p.add_argument("--players", type=int, default=2, help="Number of users/players")
    p.add_argument("--a", type=float, default=0.1, help="Delay coefficient")
    p.add_argument("--w", type=float, default=1.0, help="Utility weight")
    p.add_argument("--iters", type=int, default=40, help="Best-response iterations")
    p.add_argument(
        "--interactive",
        action="store_true",
        help="Ask for custom inputs during runtime",
    )
    p.add_argument(
        "--demo",
        action="store_true",
        help="Run multiple built-in scenarios for presentation",
    )
    return p.parse_args()


if __name__ == "__main__":
    args = parse_args()
    params = GameParams(
        n_players=args.players,
        a_delay=args.a,
        weight=args.w,
        iterations=args.iters,
    )

    if args.interactive:
        print("=== Interactive Input Mode ===")
        params = GameParams(
            n_players=ask_int("Players (n)", params.n_players),
            a_delay=ask_float("Delay coefficient (a)", params.a_delay),
            weight=ask_float("Utility weight (w)", params.weight),
            iterations=ask_int("Best-response iterations", params.iterations),
        )
        print()

    if args.demo:
        run_demo_scenarios(params)

    run(params)
