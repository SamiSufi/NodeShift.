"""Deterministic single-phase steady-state nodal & rate attribution engine.

Pressure: bar absolute; rate: in-situ liquid bbl/day; TVD: m; density kg/m3.
K: bar/(1000 bbl/day)^2 (effective distributed resistance).
"""
from dataclasses import dataclass, replace
from itertools import combinations
from math import factorial, isfinite, sqrt

G = 9.80665
FACTORS = ("reservoir_bar", "pi", "wellhead_bar", "resistance")
LABELS = {"reservoir_bar":"Reservoir pressure", "pi":"Inflow productivity",
          "wellhead_bar":"Wellhead pressure", "resistance":"Outflow resistance"}

@dataclass(frozen=True)
class State:
    reservoir_bar: float
    pi: float
    wellhead_bar: float
    resistance: float
    head_bar: float

    def validate(self):
        if not all(isfinite(v) for v in vars(self).values()):
            raise ValueError("All model parameters must be finite.")
        if self.pi <= 0 or self.resistance < 0 or self.head_bar < 0:
            raise ValueError("PI must be positive; resistance and hydrostatic head must be nonnegative.")
        if self.reservoir_bar <= 0 or self.wellhead_bar <= 0:
            raise ValueError("Use positive absolute pressures.")

    def inflow(self, q):
        return self.reservoir_bar - q/self.pi

    def outflow(self, q):
        return self.wellhead_bar + self.head_bar + self.resistance*(q/1000)**2

@dataclass(frozen=True)
class Point:
    rate: float
    pwf: float | None
    flowing: bool

def head(tvd_m, density):
    if not all(isfinite(v) and v > 0 for v in (tvd_m, density)):
        raise ValueError("TVD and density must be positive and finite.")
    return density*G*tvd_m/1e5

def solve(s: State) -> Point:
    """Stable positive quadratic root; zero production when no positive root exists."""
    s.validate()
    available = s.reservoir_bar - s.wellhead_bar - s.head_bar
    if available <= 0:
        return Point(0, None, False)
    a, b = s.resistance/1e6, 1/s.pi
    q = 2*available/(b + sqrt(b*b + 4*a*available))
    return Point(q, s.inflow(q), True)

def calibrate(rate, pr, pwf, whp, head_bar):
    """Invert observed steady-state q/Pwf/Pr/WHP into apparent PI and K."""
    if not all(isfinite(x) for x in (rate,pr,pwf,whp,head_bar)):
        raise ValueError("All measured values must be finite.")
    if rate <= 0 or not pr > pwf > 0 or whp <= 0 or head_bar < 0:
        raise ValueError("Require positive rate, positive WHP, and Pr > Pwf > 0.")
    residual = pwf - whp - head_bar
    if residual < -1e-8:
        raise ValueError("Pwf is below WHP + assumed hydrostatic head. Check pressure datum, density or measurements.")
    s = State(pr,rate/(pr-pwf),whp,max(residual,0)/(rate/1000)**2,head_bar)
    s.validate()
    return s

def observation(s):
    p=solve(s)
    if not p.flowing:
        raise ValueError("No positive flowing operating point.")
    return dict(rate_bpd=p.rate, reservoir_bar=s.reservoir_bar, pwf_bar=p.pwf, whp_bar=s.wellhead_bar)

def attribution(base, current):
    """Exact four-factor Shapley rate change over all 16 hybrid model states."""
    base.validate(); current.validate()
    if abs(base.head_bar-current.head_bar)>1e-8:
        raise ValueError("Use the same hydrostatic head for this four-factor decomposition.")
    n=len(FACTORS)
    def value(subset):
        return solve(replace(base, **{k:getattr(current,k) for k in subset})).rate
    values={}
    for length in range(n+1):
        for subset in combinations(FACTORS,length):
            values[frozenset(subset)]=value(subset)
    result={}
    for key in FACTORS:
        others=[k for k in FACTORS if k!=key]
        total=0.0
        for size in range(n):
            weight=factorial(size)*factorial(n-size-1)/factorial(n)
            for subset in combinations(others,size):
                fs=frozenset(subset)
                total += weight*(values[fs|{key}]-values[fs])
        result[key]=total
    return result

def interpolate(base,current,fraction):
    if not 0 <= fraction <= 1:
        raise ValueError("Interpolation fraction must be 0–1.")
    return State(**{k:getattr(base,k)+(getattr(current,k)-getattr(base,k))*fraction for k in vars(base)})

def matched_cases(base, reduction):
    """Construct one PI-only and one K-only case at identical fractional rate loss."""
    if not 0 <= reduction < 1:
        raise ValueError("Reduction must be in [0, 1).")
    q=solve(base).rate*(1-reduction)
    if q<=0:
        raise ValueError("Baseline must be flowing.")
    pa=base.outflow(q)
    pb=base.inflow(q)
    return (replace(base,pi=q/(base.reservoir_bar-pa)),
            replace(base,resistance=(pb-base.wellhead_bar-base.head_bar)/(q/1000)**2))
