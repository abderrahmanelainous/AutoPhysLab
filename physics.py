"""Four one-factor experiments with fixed controls and seeded instrument noise."""
import numpy as np
from scipy.integrate import solve_ivp

CATALOG = {
    "pendulum": ("Length", "m", .25, 3., "Period", "s", .5),
    "spring": ("Mass", "kg", .25, 3., "Damped period", "s", .5),
    "cooling": ("Initial excess temperature", "K", 5., 60., "Excess temperature at 10 s", "K", 1.),
    "projectile": ("Release height", "m", .25, 3., "Time of fall", "s", .5),
}

def simulate(kind, x, noise, seed):
    _, _, low, high, _, _, _ = CATALOG[kind]
    if not low <= x <= high or not 0 <= noise <= .15:
        raise ValueError("Measurement settings outside supported bounds")
    if kind == "cooling":
        rhs = lambda t, y: [-.13*y[0]]
        initial, duration = [x], 10
    elif kind == "projectile":
        rhs = lambda t, y: [y[1], -9.79]
        initial, duration = [x, 0], 2
    elif kind == "pendulum":
        rhs = lambda t, y: [y[1], -9.79*np.sin(y[0])/x]
        initial, duration = [np.deg2rad(5), 0], 9
    else:
        rhs = lambda t, y: [y[1], -(18*y[0]+.12*y[1])/x]
        initial, duration = [.15, 0], 9
    def crossing(t, y):
        return y[0]
    crossing.direction = -1
    crossing.terminal = kind == "projectile"
    sol = solve_ivp(rhs, (0, duration), initial, events=crossing, dense_output=True,
                    rtol=1e-8, atol=1e-10, max_step=.04)
    times = np.linspace(0, sol.t[-1], 121)
    hits = sol.t_events[0]
    value = (sol.y[0,-1] if kind == "cooling" else
             hits[0] if kind == "projectile" else hits[1]-hits[0])
    return {"x": x, "y": float(value*(1+np.random.default_rng(seed).normal(0,noise))),
            "trajectory": np.column_stack((times, sol.sol(times).T)).tolist(), "seed": seed}
