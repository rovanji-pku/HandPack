"""24 V station drive envelopes; proposed winding constants, not vendor qualification.
Power enters MuJoCo through rotor torques only. Leads convert rotation to translation.
Cam output is an eccentric crank with a sliding yoke. SI units throughout.
"""

from math import sin, cos, pi, asin
from dataclasses import dataclass


@dataclass(frozen=True)
class Motor:
    ratio: float
    R: float
    L: float
    K: float
    Imax: float
    eff: float
    J: float
    limit: float


# ratio in radians per metre. Transmission efficiency is modelled as a torque derating.
YOKE = Motor(2 * pi / 0.002, 1.7, 0.00038, 0.034, 4.5, 0.38, 1.42e-6, 24.0)
GATE = Motor(2 * pi / 0.0007, 8.0, 0.00072, 0.011, 1.45, 0.26, 1.25e-7, 24.0)
ECC = Motor(1.0, 8.2, 0.001, 0.047, 1.15, 0.66, 5.5e-6, 24.0)
CR = 0.00225
ZERO = 0.001825


def cam(target):
    return asin(max(-0.975, min(0.975, (target - ZERO) / CR)))


class Drive:
    def __init__(self, mtr, name):
        self.m = mtr
        self.i = 0.0
        self.name = name
        self.samples = 0
        self.V = 0
        self.tau = 0
        self.omega = 0
        self.peak = [0.0] * 6
        self.disabled = False
        self.energy = 0.0
        self.fault = False

    def step(self, tau, w, dt):
        m = self.m
        self.samples += 1
        self.omega = w
        if self.disabled:
            self.i = self.V = self.tau = 0.0
            return 0.0
        # Proportional inner current loop with feed-forward winding drop and back EMF
        ip = max(-m.Imax, min(m.Imax, tau / (m.K * m.eff)))
        self.V = max(
            -m.limit, min(m.limit, ip * m.R + w * m.K + 0.16 * m.R * (ip - self.i))
        )
        self.i = (self.i + dt * (self.V - w * m.K) / m.L) / (1.0 + dt * m.R / m.L)
        self.i = max(-m.Imax, min(m.Imax, self.i))
        # dissipative approximation valid in all quadrants: output torque derated in motor mode,
        # regenerative braking capped by drive, surplus energy dumped, no bus energy credited
        self.tau = self.i * m.K * m.eff
        self.energy += max(self.V * self.i, 0.0) * dt
        a = self.peak
        a[0] = max(a[0], abs(self.V))
        a[1] = max(a[1], abs(self.i))
        a[2] = max(a[2], abs(self.tau))
        a[3] = max(a[3], abs(w) * 30 / pi)
        a[4] = max(a[4], abs(self.tau * w))
        a[5] = max(a[5], self.V * self.i)
        return self.tau
