import math

EPS = 1e-12


def add(a, b): return tuple(x+y for x, y in zip(a, b))
def sub(a, b): return tuple(x-y for x, y in zip(a, b))
def mul(a, s): return tuple(x*s for x in a)
def dot(a, b): return sum(x*y for x, y in zip(a, b))
def cross(a, b): return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def norm(a): return math.sqrt(dot(a, a))
def distance(a, b): return norm(sub(a, b))
def lerp(a, b, t): return add(mul(a, 1-t), mul(b, t))
def clamp(x, a=-1.0, b=1.0): return max(a, min(b, x))


def unit(a):
    n = norm(a)
    if not math.isfinite(n) or n < EPS:
        raise ValueError("Undefined tangent or normal: zero/nonfinite vector")
    return mul(a, 1/n)


def angle(a, b): return math.acos(clamp(dot(unit(a), unit(b))))


def perpendicular(tangent, up=(0., 0., 1.)):
    t = unit(tangent)
    u = sub(up, mul(t, dot(up, t)))
    if norm(u) < 1e-8:
        axis = min(((1., 0., 0.), (0., 1., 0.), (0., 0., 1.)), key=lambda a: abs(dot(a, t)))
        u = sub(axis, mul(t, dot(axis, t)))
    return unit(u)


def transport(u, t0, t1, opposite="reject"):
    """Shortest-rotation parallel transport. No Frenet normal is used."""
    t0, t1 = unit(t0), unit(t1)
    v, c = cross(t0, t1), clamp(dot(t0, t1))
    if c < -1+1e-10:
        if opposite == "reject":
            raise ValueError("Opposite tangents: transport axis is ambiguous; refine or remove cusp")
        # Explicit deterministic half-turn around the previous transverse axis.
        axis = perpendicular(t0, u)
        return unit(sub(mul(axis, 2*dot(axis, u)), u))
    if norm(v) < EPS:
        return perpendicular(t1, u)
    rotated = add(add(u, cross(v, u)), mul(cross(v, cross(v, u)), 1/(1+c)))
    return perpendicular(t1, rotated)


def point_segment(p, a, b):
    v = sub(b, a)
    return distance(p, lerp(a, b, clamp(dot(sub(p, a), v)/max(dot(v, v), EPS), 0, 1)))
