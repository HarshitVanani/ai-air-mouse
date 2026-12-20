import math


class _LowPass:
    def __init__(self):
        self.value = None

    def __call__(self, x, alpha):
        self.value = x if self.value is None else self.value + alpha * (x - self.value)
        return self.value


class OneEuroFilter:
    def __init__(self, min_cutoff, beta, d_cutoff=1.0):
        if min_cutoff <= 0 or d_cutoff <= 0 or beta < 0:
            raise ValueError("min_cutoff and d_cutoff must be > 0, beta must be >= 0")
        self.min_cutoff = min_cutoff
        self.beta = beta
        self.d_cutoff = d_cutoff
        self.reset()

    def reset(self):
        self._x = _LowPass()
        self._dx = _LowPass()
        self._x_prev = None
        self._t_prev = None

    @staticmethod
    def _alpha(cutoff, dt):
        tau = 1.0 / (2.0 * math.pi * cutoff)
        return 1.0 / (1.0 + tau / dt)

    def __call__(self, x, t):
        if self._t_prev is None:
            self._x_prev, self._t_prev = x, t
            self._dx(0.0, 1.0)
            return self._x(x, 1.0)

        dt = max(t - self._t_prev, 1e-3)
        edx = self._dx((x - self._x_prev) / dt, self._alpha(self.d_cutoff, dt))
        cutoff = self.min_cutoff + self.beta * abs(edx)
        self._x_prev, self._t_prev = x, t
        return self._x(x, self._alpha(cutoff, dt))
