# Network Congestion Game Theory Simulation System

<div align="center">
  <h3>🎓 Real-time Network Congestion Game Theory Simulator with Mechanism Design</h3>
  <p><strong>Advanced Platform for Teaching & Demonstrating Nash Equilibrium, Prisoner's Dilemma, and Adaptive Congestion Pricing</strong></p>
</div>

---

## 🚀 Overview

This is a **fully integrated, enterprise-grade simulation platform** that combines:

- **Real-time simulation engine** (Python) with high-frequency network packet emulation
- **WebSocket-powered dashboard** (pure HTML/CSS/JavaScript, no frameworks)
- **Game-theoretic modeling** of bandwidth allocation as a continuous-strategy non-cooperative game
- **Mechanism design** through adaptive congestion pricing to align Nash Equilibrium with Social Optimum
- **Beautiful interactive visualization** featuring computer icons, router/gateway topology, and animated document packets flowing in real-time

### 🎯 What Makes It Special

✅ **Educationally Rigorous**: Proves unique Nash Equilibrium via strict concavity of utility functions  
✅ **Visually Engaging**: Live packet flow with color-coded users, glowing connections, and network topology  
✅ **Interactive Controls**: Real-time protocol switching, pricing toggles, multi-user/multi-link configuration  
✅ **Game Theory Integrated**: Demonstrates Prisoner's Dilemma, Social Optimum vs. Selfish Equilibrium  
✅ **Mechanism Design**: Adaptive pricing controller that drives equilibrium toward social optimum  
✅ **Production Ready**: Clean separation of concerns (simulation → API → UI), proper error handling

---

## 📦 Architecture

```
┌─────────────────────────────────────────────────────────┐
│                   WEB BROWSER (Frontend)                │
│  ┌──────────────────────────────────────────────────┐   │
│  │ index.html - Pure HTML/CSS/JavaScript Dashboard │   │
│  │ • Canvas rendering (users, router, gateway)      │   │
│  │ • Real-time metrics display                      │   │
│  │ • Interactive sliders & protocol selector        │   │
│  │ • WebSocket client (auto-reconnect)              │   │
│  └──────────────────────────────────────────────────┘   │
│                         ↕️ WebSocket /ws                │
└─────────────────────────────────────────────────────────┘
                            ↕️ HTTP/WebSocket
┌─────────────────────────────────────────────────────────┐
│              FastAPI Backend (app.py)                   │
│  ┌──────────────────────────────────────────────────┐   │
│  │ REST Endpoints:                                  │   │
│  │  • GET  /api/state      - Full simulation state  │   │
│  │  • GET  /api/config     - Current config        │   │
│  │  • POST /api/config     - Update parameters     │   │
│  │  • POST /api/control    - Control actions       │   │
│  │  • POST /api/rate       - Set user rates        │   │
│  │  • WS   /ws             - Continuous streaming  │   │
│  └──────────────────────────────────────────────────┘   │
│                         ↕️                                │
│  ┌──────────────────────────────────────────────────┐   │
│  │     Simulation Engine (simulation_core.py)       │   │
│  │                                                  │   │
│  │  SimulationEngine:                               │   │
│  │   • Multi-user bandwidth allocation              │   │
│  │   • Multi-link network topology                  │   │
│  │   • Price/rate update algorithms (AIMD/MIAD...) │   │
│  │   • Congestion tracking & prediction             │   │
│  │   • Game theory metrics (Nash, SO, PoA, etc)     │   │
│  │   • Adaptive pricing controller                  │   │
│  │                                                  │   │
│  │  Packet simulation:                              │   │
│  │   • Real packet spawning based on user rates    │   │
│  │   • Link traversal with utilization feedback    │   │
│  │   • Congestion-aware packet movement            │   │
│  └──────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
```

---

## 🎮 Features

### Real-Time Visualization
- **User Icons**: Color-coded computer symbols arranged in circular topology
- **Router & Gateway**: Network hub with antenna connections + destination server
- **Animated Packets**: Document icons flowing from users → router → gateway with pulse effects
- **Link Utilization Bars**: Real-time bandwidth usage indicators with color-coded status
- **Network Stats Overlay**: Active packet count, congestion, throughput, fairness metrics

### Interactive Controls
- **Protocol Switching**: AIMD, MIAD, MIMD, or Custom mechanism selection
- **User/Link Configuration**: Sliders for 2-12 users, 1-4 links
- **Capacity & Pricing Parameters**: Adjustable base capacity, price gain, custom gain
- **Pricing Toggle**: Enable/disable congestion pricing mechanism
- **Adaptive Controller**: Toggle intelligent pricing adjustment based on congestion trends
- **Quick Actions**: Set Social Optimum, Set Nash Equilibrium, Reset, Pause/Resume

### Game Theory Metrics
- **Congestion Index** (0-100%): Aggregate link utilization
- **Delay**: Average network latency based on loads
- **Throughput**: Total delivered bandwidth
- **Jain's Fairness Index** (0-1): Rate distribution fairness
- **Price of Anarchy**: Ratio of social optimum welfare to Nash equilibrium welfare
- **SO Alignment**: How close current equilibrium is to social optimum (%)
- **Real-time Per-User Utilities**: Logarithmic utility with delay and pricing costs

### Mechanism Design
- **Adaptive Pricing**: Links dynamically adjust congestion prices based on utilization
- **Trend-Aware Controller**: Prices react to congestion trends, not just current state
- **Target Utilization**: Defaults to 72% sweet spot
- **Convergence**: System automatically converges toward social optimum when pricing enabled

### Predictive Analytics
- **Congestion Prediction**: Forecasts next-tick utilization based on historical trends
- **Metric History Chart**: 180-tick rolling history of congestion, throughput, fairness
- **Trend Analysis**: 6-tick windows to detect rising/falling patterns

---

## 🛠️ Installation & Setup

### Prerequisites
- Python 3.8+
- Modern web browser (Chrome, Firefox, Safari, Edge)

### Install Dependencies
```bash
python -m pip install -r requirements.txt
```

**requirements.txt:**
```
fastapi>=0.110
uvicorn[standard]>=0.27
pydantic>=2
```

### Run the Server
```bash
# Default port 8000
python -m uvicorn app:app --host 127.0.0.1 --port 8000 --reload

# Or custom port
python -m uvicorn app:app --host 127.0.0.1 --port 8888 --reload
```

### Access the Dashboard
Open your browser:
```
http://127.0.0.1:8000
```

Or if using port 8888:
```
http://127.0.0.1:8888
```

---

## 📊 Game Theory Concepts Demonstrated

### 1. **Nash Equilibrium (Unique)**
- **Proof**: Each player's utility is strictly concave → First-order condition defines unique best response
- **Formula**: `x_NE = sqrt(w / (a*(n+1)))`  where `n = #competitors`
- **Observation**: Users independently converge here through best-response dynamics
- **Demo**: Click "Set NE" to show selfish behavior

### 2. **Social Optimum**
- **Objective**: Maximize aggregate welfare `sum(u_i)`
- **Formula**: `x_SO = sqrt(w / (2*a*n))`
- **Property**: Only 50% of the congestion cost appears in selfish incentives
- **Demo**: Click "Set SO" to show cooperative outcome

### 3. **Prisoner's Dilemma**
- **Setup**: Cooperate → SO rate, Defect → NE rate
- **Payoff Structure**:
  - (C,C): High collective welfare, fair distribution
  - (C,D): Defector gets higher individual utility, cooperator suffers
  - (D,D): Lower collective welfare, everyone worse off than (C,C)
- **Demo**: Switch between "Set SO" and "Set NE" to see the trade-off
- **Observation**: Rational selfish behavior leads to mutual harm

### 4. **Mechanism Design & Pricing**
- **Goal**: Move Nash Equilibrium → Social Optimum through incentives
- **Mechanism**: Adaptive congestion prices that approximate marginal external cost
- **Formula**: `tau_l(t) = price_gain * (utilization - target)`
- **Controller**: Trend-aware adjustment `price_gain *= (1 + trend*4)`
- **Demo**: Toggle "Pricing" and "Adaptive controller" checkboxes
- **Result**: System converges to SO without central authority

### 5. **Price of Anarchy (PoA)**
- **Definition**: `PoA = welfare_SO / welfare_NE`
- **Interpretation**: Efficiency loss due to selfish behavior
- **Range**: 1.0 (perfect) to ∞ (terrible)
- **Demo**: Observe metric at top right
- **Observation**: Pricing reduces PoA by aligning incentives

---

## 📡 API Reference

### WebSocket: `/ws`
**Real-time streaming of full simulation state**

#### Message Format (Server → Client):
```json
{
  "tick": 12345,
  "paused": false,
  "config": { /* current configuration */ },
  "users": [ /* user state array */ ],
  "links": [ /* link state array */ ],
  "packets": [ /* active packet array */ ],
  "metrics": { /* game theory metrics */ },
  "theory": { /* game model descriptions */ }
}
```

#### Message Format (Client → Server):
```json
{
  "type": "config",  // or "control", "rate"
  "users": 5,
  "links": 2,
  "capacity": 100,
  "protocol": "aimd",
  "price_gain": 0.45,
  "custom_gain": 0.13,
  "pricing_enabled": true,
  "controller_enabled": true
}
```

### REST: `GET /api/state`
**Returns full current simulation state (same format as WebSocket)**

### REST: `POST /api/config`
**Update configuration parameters**

Request:
```json
{
  "users": 6,
  "protocol": "miad",
  "pricing_enabled": true
}
```

### REST: `POST /api/control`
**Execute control action**

Request:
```json
{
  "action": "social_optimum"  // or "nash", "reset", "pause", "resume"
}
```

### REST: `POST /api/rate`
**Set a specific user's rate**

Request:
```json
{
  "user": 0,
  "rate": 5.5
}
```

---

## 🔧 Configuration Parameters

| Parameter | Range | Default | Description |
|-----------|-------|---------|-------------|
| `users` | 2-12 | 5 | Number of users/flows |
| `links` | 1-4 | 2 | Number of bottleneck links |
| `capacity` | 30-240 | 100 | Base link capacity (packets/tick) |
| `protocol` | AIMD/MIAD/MIMD/Custom | AIMD | Rate control protocol |
| `tick_ms` | 30-500 | 80 | Simulation step duration (ms) |
| `base_delay_alpha` | 0.001-0.1 | 0.018 | Network delay coefficient |
| `price_gain` | 0-1.5 | 0.45 | Pricing update sensitivity |
| `custom_gain` | 0.02-0.5 | 0.13 | Custom protocol gain |
| `pricing_enabled` | true/false | true | Enable congestion pricing |
| `controller_enabled` | true/false | true | Enable adaptive control |

---

## 📈 Metrics Explained

### Congestion Index (%)
- Weighted sum of link utilization relative to capacity
- Target sweet spot: ~72%
- Green: <55%, Yellow: 55-78%, Red: >78%

### Delay (seconds)
- Average network delay across all links
- Function of link load and queue depth
- Formula: `delay = alpha * load * queue_factor`

### Throughput
- Total successfully delivered packet rate
- Limited by bottleneck link capacity
- Typically 70-100% of aggregate user demand

### Jain's Fairness Index
- Measures how evenly bandwidth is distributed
- Range: 0 (completely unfair) to 1 (perfectly fair)
- Formula: `(sum(rate))^2 / (n * sum(rate^2))`

### Price of Anarchy (PoA)
- Efficiency ratio: social optimum welfare / Nash equilibrium welfare
- 1.0 = perfect efficiency, >1 = inefficiency due to selfish behavior
- Decreases with mechanism design implementation

### SO Alignment (%)
- How close current welfare is to social optimum
- 0% = pure selfish Nash equilibrium
- 100% = perfect alignment with social optimum
- Increases when pricing is enabled

---

## 🧪 Testing the System

### Demo Scenario 1: Prisoner's Dilemma
1. Start server on port 8000
2. Set users = 4, links = 2, pricing disabled
3. Click "Set NE" - observe high congestion, negative utilities
4. Click "Set SO" - observe low congestion, positive utilities
5. Conclusion: Cooperation is better, but individually irrational without enforcement

### Demo Scenario 2: Mechanism Design Works
1. Keep users = 4, links = 2
2. Set NE and observe: congestion ~40%, PoA ~1.1
3. Enable "Pricing" checkbox
4. Wait 10-20 ticks
5. Observe: users naturally reduce rates, congestion decreases, SO alignment increases
6. Conclusion: Prices align selfish incentives with social good!

### Demo Scenario 3: Protocol Comparison
1. Disable pricing/controller for pure protocol behavior
2. Set users = 5, links = 2, start with AIMD
3. Note final congestion level and utility distribution
4. Switch to MIAD - observe different convergence speed
5. Switch to MIMD - observe sensitivity to overload
6. Conclusion: Different protocols have different stability/efficiency trade-offs

### Demo Scenario 4: Adaptive Controller Sensitivity
1. Set users = 8, links = 1, enable pricing
2. Observe price evolution when congestion spikes
3. Disable "Adaptive controller" - prices adjust slower
4. Re-enable - observe faster convergence
5. Conclusion: Trend-aware control improves response time

---

## 📂 File Structure

```
Network-Congestion/
├── app.py                    # FastAPI backend with WebSocket handler
├── simulation_core.py        # Core simulation engine
├── simulation.py             # Original CLI proof-of-concept
├── live_network_sim.py       # Tkinter visual scenario demo
├── index.html               # Web dashboard (pure HTML/CSS/JS)
├── requirements.txt          # Python dependencies
└── README.md                # This file
```

---

## 🎓 Educational Resources

### Game Theory
- **Rosen's Theorem**: Ensures uniqueness of Nash equilibrium in convex games with diagonal strict concavity
- **Congestion Game**: Classic model where cost depends on link utilization
- **Mechanism Design**: Engineering incentives to achieve desired outcomes

### Network Economics
- **Congestion Pricing**: Toll-based allocation used in real networks (e.g., Singapore, London)
- **Bandwidth Auctions**: Game-theoretic analysis of spectrum allocation
- **TCP Congestion Control**: AIMD dynamics in real networks

### References
- Roughgarden, T. (2016). "Twenty Lectures on Algorithmic Game Theory"
- Mas-Colell, A., Whinston, M., Green, J. (1995). "Microeconomic Theory"
- Kelly, F. P. (1997). "Charging and rate control for elastic traffic"

---

## 🚀 Future Enhancements

- [ ] Multi-session collaboration (multiple users controlling flows simultaneously)
- [ ] Recording/playback of simulation runs
- [ ] Network topology editor (custom link configurations)
- [ ] Machine learning controller optimization
- [ ] Real traffic pattern import (pcap files)
- [ ] LaTeX export of metrics for research papers
- [ ] Mobile-responsive dashboard
- [ ] Dark/Light theme toggle

---

## 📝 License & Attribution

**Created by**: Game Theory Lab  
**Date**: May 2026  
**Educational Purpose**: Teaching continuous-strategy games, Nash equilibrium, mechanism design

This system demonstrates principles from:
- Non-cooperative game theory
- Algorithmic mechanism design
- Network resource allocation
- Behavioral economics

Suitable for courses in:
- Microeconomic Theory
- Game Theory
- Network Economics
- Mechanism Design
- Algorithms and Incentives

---

## 💬 Support & Feedback

For questions or suggestions:
1. Check the game theory readout panel (right side of dashboard)
2. Review metric definitions in "Metrics Explained" section above
3. Try the demo scenarios in "Testing the System"

Enjoy learning game theory through interactive simulation! 🎉
POST /api/config      update users, links, capacity, protocol, controller settings
POST /api/control     actions: pause, resume, reset, nash, social_optimum
POST /api/rate        set an individual user rate
WS   /ws              bidirectional live simulation stream
```

## Academic Model

Each user chooses a continuous send rate `x_i`. The payoff is:

```text
u_i(x) = w_i ln(x_i) - sum_l a_l x_i L_l - sum_l tau_l x_i
```

where `L_l` is total load on link `l`, `a_l` is the congestion-delay coefficient, and `tau_l` is the adaptive congestion price.

For each player, the second derivative is negative on the feasible positive strategy space:

```text
d2u_i/dx_i2 = -w_i / x_i^2 - 2a_l < 0
```

This gives a strictly concave individual optimization problem. In the symmetric convex setting, Rosen diagonal strict concavity gives a unique Nash Equilibrium. The adaptive controller raises prices on overloaded links to approximate marginal external congestion cost, shifting the engineered equilibrium toward the social optimum.

## Original CLI Demo

```bash
python simulation.py
python simulation.py --players 5 --a 0.08 --w 1.0 --iters 60
```

## Original Tkinter Scenario

```bash
python live_network_sim.py
python live_network_sim.py --users 10 --phase-seconds 10 --capacity 20 --fps 30
```
