import math
from dataclasses import dataclass
from .math3d import distance, angle, point_segment, cross, norm, unit, transport, perpendicular


@dataclass(frozen=True)
class SamplingSettings:
    pitch: float
    tolerance: float = 0.02
    max_step: float = 2.
    max_angle: float = math.radians(8)
    radius: float = 0.
    max_depth: int = 24
    max_samples: int = 100000


@dataclass(frozen=True)
class Stations:
    teeth: tuple
    construction: tuple
    max_checked_deviation: float
    evaluations: int


def sample(curve, settings):
    p = settings.pitch
    if (not math.isfinite(p) or p <= 0 or settings.tolerance <= 0
            or settings.max_step <= 0 or not 0 < settings.max_angle < math.pi/2):
        raise ValueError("Invalid physical pitch or sampling tolerances")
    if curve.closed:
        raise ValueError("Closed rail unsupported: periodic frame/closure validation is not implemented")
    count = int(math.floor((curve.length+1e-10)/p))
    if count < 1:
        raise ValueError("Rail shorter than one physical tooth pitch")
    if count+1 > settings.max_samples:
        raise ValueError("Tooth station budget exceeded")
    teeth = tuple(i*p for i in range(count+1))
    cache = {}
    def evaluate(s):
        if s not in cache:
            try:cache[s] = curve.point(s), unit(curve.tangent(s))
            except ValueError as error:raise ValueError("Curve evaluation at physical station {:.9g}: {}".format(s,error)) from error
        return cache[s]
    construction, max_error = [0.], 0.
    def split(a,b,depth):
        nonlocal max_error
        pa, ta = evaluate(a)
        pb, tb = evaluate(b)
        qs = [evaluate(a+(b-a)*fraction) for fraction in (.25,.5,.75)]
        deviation = max(point_segment(pt,pa,pb) for pt, _ in qs)
        tangents = [ta]+[t for _,t in qs]+[tb]
        turning = max(angle(x,y) for x,y in zip(tangents,tangents[1:]))
        u = perpendicular(ta)
        try:
            direct = transport(u, ta, tb)
            stepped = u
            for x,y in zip(tangents,tangents[1:]):
                stepped = transport(stepped,x,y)
            # Orientation integration error also refines changing-torsion spans.
            orientation_error = settings.radius*distance(direct,stepped)
        except ValueError:
            orientation_error = float("inf")
        offset_error = settings.radius*(1-math.cos(angle(ta,tb)/2))
        error = deviation+orientation_error+offset_error
        if (b-a <= min(settings.max_step,p/2) and error <= settings.tolerance
                and turning <= settings.max_angle and angle(ta,tb) <= settings.max_angle):
            max_error = max(max_error,error)
            construction.append(b)
            return
        if depth <= 0 or len(construction)+len(cache) > settings.max_samples*5:
            raise ValueError("Sampling limit at arc length [{:.6g},{:.6g}]; cusp or excessive curvature".format(a,b))
        m=(a+b)/2
        if m == a or m == b:
            raise ValueError("Numerically inseparable construction samples")
        split(a,m,depth-1)
        split(m,b,depth-1)
    boundaries=list(teeth)
    if curve.length-teeth[-1] > settings.tolerance*1e-3:
        boundaries.append(curve.length)
    boundaries=sorted(set(boundaries+[float(s) for s in getattr(curve,"critical_stations",[])
                                      if 0.<s<curve.length]))
    for a,b in zip(boundaries,boundaries[1:]):
        split(a,b,settings.max_depth)
    if len(construction)>settings.max_samples:
        raise ValueError("Construction sample budget exceeded")
    return Stations(teeth,tuple(construction),max_error,len(cache))
