"""Deterministic scheduling: no timing feedback or knowledge of map solvability."""
import math

class Backoff:
    def __init__(self,reset_on_improvement=False):
        self.reset_on_improvement=reset_on_improvement
        self.last_upper=None
        self.next_due=0
        self.delay=8

    def reason(self,expansions,upper):
        if not math.isfinite(upper): return None
        if self.last_upper is None: return 'first_route'
        if self.reset_on_improvement and upper < self.last_upper-1e-10:
            return 'shorter_route'
        if expansions >= self.next_due: return 'scheduled'
        return None

    def record(self,expansions,upper,reason):
        if reason=='shorter_route': self.delay=8
        wait=self.delay
        self.next_due=expansions+wait
        self.delay=min(2*wait,128)
        self.last_upper=float(upper)
        return wait
