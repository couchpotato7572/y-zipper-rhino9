"""Pure-Python rational B-spline fixtures and physical arc-length adapter.

Rhino integration uses RhinoCommon length inversion instead (rhino_adapter.py).
"""
import bisect
import math
from .math3d import norm, unit, mul


def _deboor(points, degree, knots, t):
    n = len(points)-1
    k = n if t >= knots[n+1] else max(degree, bisect.bisect_right(knots, t)-1)
    d = [list(points[k-degree+j]) for j in range(degree+1)]
    for r in range(1, degree+1):
        for j in range(degree, r-1, -1):
            i = k-degree+j
            denominator = knots[i+degree-r+1]-knots[i]
            a = (t-knots[i])/denominator if denominator else 0.
            d[j] = [(1-a)*x+a*y for x, y in zip(d[j-1], d[j])]
    return tuple(d[degree])


class Nurbs:
    def __init__(self, points, degree=3, knots=None, weights=None, domain=(0., 1.)):
        self.degree, self.domain = degree, domain
        if len(points) <= degree or degree < 1 or domain[1] <= domain[0]:
            raise ValueError("Invalid NURBS degree/domain")
        weights = weights or [1.]*len(points)
        if len(weights) != len(points) or any(w <= 0 or not math.isfinite(w) for w in weights):
            raise ValueError("NURBS weights must be positive and finite")
        self.h = [tuple(c*w for c in p)+(w,) for p, w in zip(points, weights)]
        spans = len(points)-degree
        self.knots = knots or [0.]*(degree+1)+[i/spans for i in range(1, spans)]+[1.]*(degree+1)
        if len(self.knots) != len(points)+degree+1 or any(b<a for a, b in zip(self.knots, self.knots[1:])):
            raise ValueError("Invalid knot vector")
        self.lo, self.hi = self.knots[degree], self.knots[len(points)]
        self.dh = []
        for i in range(len(points)-1):
            den = self.knots[i+degree+1]-self.knots[i+1]
            self.dh.append(tuple(degree*(b-a)/den if den else 0. for a, b in zip(self.h[i], self.h[i+1])))

    def _t(self, t):
        return self.lo+(self.hi-self.lo)*(t-self.domain[0])/(self.domain[1]-self.domain[0])

    def point(self, t):
        h = _deboor(self.h, self.degree, self.knots, self._t(t))
        return tuple(c/h[3] for c in h[:3])

    def derivative(self, t):
        u = self._t(t)
        h = _deboor(self.h, self.degree, self.knots, u)
        d = _deboor(self.dh, self.degree-1, self.knots[1:-1], u)
        scale = (self.hi-self.lo)/(self.domain[1]-self.domain[0])
        return tuple(scale*(d[i]*h[3]-h[i]*d[3])/(h[3]*h[3]) for i in range(3))


def integrate(f, a, b, tolerance=1e-8, depth=18):
    if b <= a:
        return 0.
    fa, fm, fb = f(a), f((a+b)/2), f(b)
    whole = (b-a)*(fa+4*fm+fb)/6
    def recurse(a, b, fa, fm, fb, whole, tol, depth):
        m = (a+b)/2
        fl, fr = f((a+m)/2), f((m+b)/2)
        left, right = (m-a)*(fa+4*fl+fm)/6, (b-m)*(fm+4*fr+fb)/6
        error = left+right-whole
        if abs(error) <= 15*tol:
            return left+right+error/15
        if depth <= 0:
            raise ValueError("Arc-length integration failed to converge")
        return recurse(a,m,fa,fl,fm,left,tol/2,depth-1)+recurse(m,b,fm,fr,fb,right,tol/2,depth-1)
    return recurse(a,b,fa,fm,fb,whole,tolerance,depth)


class ArcLengthCurve:
    """Reference evaluator for tests with integrated lengths, not parameter spacing."""
    closed = False
    def __init__(self, curve, tolerance=1e-7, reverse=False):
        self.curve, self.reverse, self.tolerance = curve, reverse, tolerance
        self.a, self.b = curve.domain
        self._parameters={}
        self.ts = [self.a+(self.b-self.a)*i/64 for i in range(65)]
        self.ss = [0.]
        self.speed = lambda t: norm(curve.derivative(t))
        for a, b in zip(self.ts, self.ts[1:]):
            self.ss.append(self.ss[-1]+integrate(self.speed, a, b, tolerance/64))
        self.length = self.ss[-1]
        if not math.isfinite(self.length) or self.length <= tolerance:
            raise ValueError("Zero/nonfinite curve length")

    def parameter(self, s):
        if s in self._parameters:return self._parameters[s]
        original_s=s
        if self.reverse:
            s = self.length-s
        s = max(0., min(self.length, s))
        if s == self.length:
            return self.b
        index = max(0, bisect.bisect_right(self.ss, s)-1)
        left, right = self.ts[index:index+2]
        base = left
        for _ in range(42):
            mid = (left+right)/2
            length = self.ss[index]+integrate(self.speed, base, mid, self.tolerance/128)
            if abs(length-s) <= self.tolerance:
                self._parameters[original_s]=mid
                return mid
            if length < s:
                left = mid
            else:
                right = mid
        raise ValueError("Arc-length inversion did not converge")

    def point(self, s): return self.curve.point(self.parameter(s))
    def tangent(self, s): return mul(unit(self.curve.derivative(self.parameter(s))), -1. if self.reverse else 1.)
