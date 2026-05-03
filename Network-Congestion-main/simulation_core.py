from __future__ import annotations

import math
import random
from collections import deque
from dataclasses import dataclass, field
from typing import Deque, Dict, List, Literal


Protocol = Literal["aimd", "miad", "mimd", "custom"]


@dataclass
class LinkConfig:
    id: str
    name: str
    capacity: float
    delay_alpha: float = 0.018


@dataclass
class UserConfig:
    id: str
    name: str
    weight: float
    route: List[str]
    rate: float


@dataclass
class SimConfig:
    users: int = 5
    links: int = 2
    protocol: Protocol = "aimd"
    capacity: float = 100.0
    tick_ms: int = 80
    pricing_enabled: bool = True
    controller_enabled: bool = True
    base_delay_alpha: float = 0.018
    custom_gain: float = 0.13
    price_gain: float = 0.45


@dataclass
class Packet:
    id: int
    user: int
    link: int
    progress: float
    speed: float


@dataclass
class SimulationEngine:
    config: SimConfig = field(default_factory=SimConfig)
    t: int = 0
    users: List[UserConfig] = field(default_factory=list)
    links: List[LinkConfig] = field(default_factory=list)
    prices: Dict[str, float] = field(default_factory=dict)
    congestion_memory: Dict[str, Deque[float]] = field(default_factory=dict)
    packets: List[Packet] = field(default_factory=list)
    next_packet_id: int = 1
    paused: bool = False

    def __post_init__(self) -> None:
        self.rebuild(self.config)

    def rebuild(self, config: SimConfig) -> None:
        self.config = config
        self.t = 0
        self.links = [
            LinkConfig(
                id=f"L{i + 1}",
                name=f"Backbone {i + 1}",
                capacity=config.capacity * (0.84 + 0.16 * i),
                delay_alpha=config.base_delay_alpha * (1.0 + 0.12 * i),
            )
            for i in range(config.links)
        ]
        self.users = []
        for i in range(config.users):
            route = [self.links[i % len(self.links)].id]
            if config.links > 1 and i % 3 == 0:
                route = [self.links[i % len(self.links)].id, self.links[(i + 1) % len(self.links)].id]
            self.users.append(
                UserConfig(
                    id=f"U{i + 1}",
                    name=f"User {i + 1}",
                    weight=1.0 + 0.08 * (i % 4),
                    route=route,
                    rate=max(3.0, config.capacity / (config.users + 2) * (0.9 + 0.06 * i)),
                )
            )
        self.prices = {link.id: 0.0 for link in self.links}
        self.congestion_memory = {link.id: deque(maxlen=28) for link in self.links}
        self.packets = []
        self.next_packet_id = 1

    def update_config(self, data: dict) -> None:
        cfg = SimConfig(
            users=int(data.get("users", self.config.users)),
            links=int(data.get("links", self.config.links)),
            protocol=data.get("protocol", self.config.protocol),
            capacity=float(data.get("capacity", self.config.capacity)),
            tick_ms=int(data.get("tick_ms", self.config.tick_ms)),
            pricing_enabled=bool(data.get("pricing_enabled", self.config.pricing_enabled)),
            controller_enabled=bool(data.get("controller_enabled", self.config.controller_enabled)),
            base_delay_alpha=float(data.get("base_delay_alpha", self.config.base_delay_alpha)),
            custom_gain=float(data.get("custom_gain", self.config.custom_gain)),
            price_gain=float(data.get("price_gain", self.config.price_gain)),
        )
        cfg.users = min(12, max(2, cfg.users))
        cfg.links = min(4, max(1, cfg.links))
        cfg.capacity = min(240.0, max(30.0, cfg.capacity))
        cfg.tick_ms = min(500, max(30, cfg.tick_ms))
        if cfg.protocol not in {"aimd", "miad", "mimd", "custom"}:
            cfg.protocol = "aimd"
        old_rates = [u.rate for u in self.users]
        self.rebuild(cfg)
        for i, rate in enumerate(old_rates[: len(self.users)]):
            self.users[i].rate = max(0.5, min(cfg.capacity * 1.4, rate))

    def control(self, action: str) -> None:
        if action == "pause":
            self.paused = True
        elif action == "resume":
            self.paused = False
        elif action == "reset":
            self.rebuild(self.config)
        elif action == "social_optimum":
            for i, user in enumerate(self.users):
                user.rate = self._target_rate(i, use_pricing=False, social=True)
        elif action == "nash":
            for i, user in enumerate(self.users):
                user.rate = self._target_rate(i, use_pricing=False, social=False)

    def set_user_rate(self, user_index: int, rate: float) -> None:
        if 0 <= user_index < len(self.users):
            self.users[user_index].rate = max(0.5, min(rate, self.config.capacity * 1.6))

    def step(self) -> dict:
        if not self.paused:
            self.t += 1
            loads = self._link_loads()
            self._update_prices(loads)
            self._update_rates(loads)
            self._spawn_packets(loads)
            self._move_packets(loads)
        return self.snapshot()

    def snapshot(self) -> dict:
        loads = self._link_loads()
        metrics = self._metrics(loads)
        return {
            "tick": self.t,
            "paused": self.paused,
            "config": self.config.__dict__,
            "users": [
                {
                    "id": u.id,
                    "name": u.name,
                    "weight": u.weight,
                    "route": u.route,
                    "rate": u.rate,
                    "utility": self._utility(i, u.rate, loads, priced=True),
                    "ne_rate": self._target_rate(i, use_pricing=False, social=False),
                    "so_rate": self._target_rate(i, use_pricing=False, social=True),
                    "priced_ne_rate": self._target_rate(i, use_pricing=True, social=False),
                }
                for i, u in enumerate(self.users)
            ],
            "links": [
                {
                    "id": link.id,
                    "name": link.name,
                    "capacity": link.capacity,
                    "load": loads[link.id],
                    "utilization": loads[link.id] / link.capacity,
                    "delay": self._link_delay(link, loads[link.id]),
                    "price": self.prices[link.id],
                    "prediction": self._predict_congestion(link.id),
                }
                for link in self.links
            ],
            "packets": [p.__dict__ for p in self.packets[:220]],
            "metrics": metrics,
            "theory": self._theory(metrics),
        }

    def _link_loads(self) -> Dict[str, float]:
        loads = {link.id: 0.0 for link in self.links}
        for user in self.users:
            for link_id in user.route:
                loads[link_id] += user.rate
        return loads

    def _update_prices(self, loads: Dict[str, float]) -> None:
        for link in self.links:
            utilization = loads[link.id] / link.capacity
            self.congestion_memory[link.id].append(utilization)
            if not self.config.pricing_enabled:
                self.prices[link.id] *= 0.88
                continue
            error = utilization - 0.72
            adaptive = self.config.price_gain
            if self.config.controller_enabled:
                trend = self._trend(link.id)
                adaptive *= 1.0 + min(1.2, max(0.0, trend * 4.0 + utilization - 0.82))
            self.prices[link.id] = max(0.0, 0.90 * self.prices[link.id] + adaptive * error)

    def _update_rates(self, loads: Dict[str, float]) -> None:
        for i, user in enumerate(self.users):
            target = self._target_rate(i, use_pricing=self.config.pricing_enabled, social=False)
            route_util = max(loads[lid] / self._link(lid).capacity for lid in user.route)
            if self.config.protocol == "aimd":
                if route_util > 1.0:
                    user.rate *= 0.55
                else:
                    user.rate += 0.75
            elif self.config.protocol == "miad":
                if route_util > 1.0:
                    user.rate = max(0.5, user.rate - 2.4)
                else:
                    user.rate *= 1.045
            elif self.config.protocol == "mimd":
                if route_util > 1.0:
                    user.rate *= 0.58
                else:
                    user.rate *= 1.065
            else:
                user.rate += self.config.custom_gain * (target - user.rate)
            if self.config.protocol != "custom":
                price_drag = sum(self.prices[lid] for lid in user.route)
                user.rate += 0.08 * (target - user.rate) - 0.08 * price_drag * user.rate
            user.rate = max(0.5, min(user.rate, self.config.capacity * 1.8))

    def _spawn_packets(self, loads: Dict[str, float]) -> None:
        for i, user in enumerate(self.users):
            route_util = max(loads[lid] / self._link(lid).capacity for lid in user.route)
            expected = min(7.0, user.rate / 12.0)
            count = int(expected) + (1 if random.random() < expected % 1 else 0)
            if route_util > 1.15:
                count = max(0, count - 1)
            for _ in range(count):
                self.packets.append(
                    Packet(
                        id=self.next_packet_id,
                        user=i,
                        link=self._link_index(user.route[0]),
                        progress=0.0,
                        speed=random.uniform(0.018, 0.045) * (0.9 + user.rate / self.config.capacity),
                    )
                )
                self.next_packet_id += 1

    def _move_packets(self, loads: Dict[str, float]) -> None:
        moved: List[Packet] = []
        for p in self.packets:
            link = self.links[p.link]
            util = loads[link.id] / link.capacity
            p.progress += p.speed / max(0.5, 1.0 + 1.6 * max(0.0, util - 0.7))
            if p.progress < 1.0:
                moved.append(p)
        self.packets = moved[-260:]

    def _metrics(self, loads: Dict[str, float]) -> dict:
        rates = [u.rate for u in self.users]
        total_load = sum(rates)
        delivered = sum(min(loads[link.id], link.capacity) for link in self.links)
        avg_delay = sum(self._link_delay(link, loads[link.id]) for link in self.links) / len(self.links)
        congestion = 100.0 * sum(min(1.6, loads[link.id] / link.capacity) for link in self.links) / (1.6 * len(self.links))
        welfare = sum(self._utility(i, self.users[i].rate, loads, priced=False) for i in range(len(self.users)))
        so_rates = [self._target_rate(i, use_pricing=False, social=True) for i in range(len(self.users))]
        ne_rates = [self._target_rate(i, use_pricing=False, social=False) for i in range(len(self.users))]
        sw_so = self._welfare_at(so_rates)
        sw_ne = self._welfare_at(ne_rates)
        poa = sw_so / max(0.001, sw_ne) if sw_ne > 0 else 1.0
        alignment = 1.0 - min(1.0, abs(welfare - sw_so) / max(1.0, abs(sw_so)))
        return {
            "total_load": total_load,
            "throughput": delivered,
            "delay": avg_delay,
            "congestion_index": congestion,
            "jain_fairness": self._jain(rates),
            "price_of_anarchy": poa,
            "social_welfare": welfare,
            "social_optimum_welfare": sw_so,
            "baseline_ne_welfare": sw_ne,
            "mechanism_alignment": alignment,
        }

    def _theory(self, metrics: dict) -> dict:
        return {
            "game_model": "u_i(x)=w_i ln(x_i)-sum_l a_l x_i L_l - sum_l tau_l x_i",
            "unique_ne": "Each utility is strictly concave in x_i because d2u_i/dx_i2 = -w_i/x_i^2 - 2a_l < 0 on every used link; Rosen diagonal strict concavity gives a unique continuous-strategy Nash equilibrium for this symmetric convex game.",
            "pd_frame": "Cooperate means choosing the social optimum rate; defect means choosing the selfish best response. Defection improves unilateral utility near the cooperative profile, but mutual defection lowers aggregate welfare.",
            "mechanism": "Adaptive congestion prices tau_l approximate the marginal external delay imposed on others, moving the engineered Nash equilibrium toward the social optimum.",
            "status": "Engineered equilibrium is near social optimum"
            if metrics["mechanism_alignment"] > 0.88
            else "Controller is still correcting selfish pressure",
        }

    def _target_rate(self, user_index: int, use_pricing: bool, social: bool) -> float:
        user = self.users[user_index]
        alpha = sum(self._link(lid).delay_alpha for lid in user.route)
        competitors = sum(1 for u in self.users if set(u.route) & set(user.route))
        if social:
            denom = max(0.001, 2.0 * alpha * competitors)
        else:
            price = sum(self.prices[lid] for lid in user.route) if use_pricing else 0.0
            denom = max(0.001, alpha * (competitors + 1.0) + price)
        return math.sqrt(user.weight / denom)

    def _utility(self, user_index: int, x_i: float, loads: Dict[str, float], priced: bool) -> float:
        user = self.users[user_index]
        if x_i <= 0:
            return -1e9
        delay_cost = sum(self._link(lid).delay_alpha * x_i * loads[lid] for lid in user.route)
        price_cost = sum(self.prices[lid] * x_i for lid in user.route) if priced else 0.0
        return user.weight * math.log(x_i) - delay_cost - price_cost

    def _welfare_at(self, rates: List[float]) -> float:
        loads = {link.id: 0.0 for link in self.links}
        for rate, user in zip(rates, self.users):
            for lid in user.route:
                loads[lid] += rate
        return sum(self._utility_at(i, rates[i], loads) for i in range(len(rates)))

    def _utility_at(self, user_index: int, rate: float, loads: Dict[str, float]) -> float:
        user = self.users[user_index]
        return user.weight * math.log(max(0.001, rate)) - sum(
            self._link(lid).delay_alpha * rate * loads[lid] for lid in user.route
        )

    def _link_delay(self, link: LinkConfig, load: float) -> float:
        utilization = load / link.capacity
        queue = 1.0 / max(0.08, 1.0 - min(0.92, utilization))
        return link.delay_alpha * load * queue

    def _predict_congestion(self, link_id: str) -> float:
        hist = list(self.congestion_memory[link_id])
        if len(hist) < 3:
            return hist[-1] if hist else 0.0
        return max(0.0, min(1.8, hist[-1] + 6.0 * self._trend(link_id)))

    def _trend(self, link_id: str) -> float:
        hist = list(self.congestion_memory[link_id])
        if len(hist) < 6:
            return 0.0
        recent = sum(hist[-3:]) / 3.0
        older = sum(hist[-6:-3]) / 3.0
        return recent - older

    def _jain(self, xs: List[float]) -> float:
        denom = len(xs) * sum(x * x for x in xs)
        return (sum(xs) ** 2 / denom) if denom else 1.0

    def _link(self, link_id: str) -> LinkConfig:
        return next(link for link in self.links if link.id == link_id)

    def _link_index(self, link_id: str) -> int:
        return next(i for i, link in enumerate(self.links) if link.id == link_id)
