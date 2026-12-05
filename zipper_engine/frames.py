from dataclasses import dataclass
import bisect
from .math3d import add, mul, sub, norm, cross, dot, unit, perpendicular, transport, angle


@dataclass(frozen=True)
class Frame:
    station: float
    point: tuple
    tangent: tuple
    u: tuple
    v: tuple

    def place(self, y, z): return add(self.point,add(mul(self.u,y),mul(self.v,z)))


class FrameField:
    def __init__(self,curve,stations,up=(0.,0.,1.),tolerance=1e-7):
        self.curve,self.stations=curve,tuple(stations)
        if not self.stations or any(b<=a for a,b in zip(stations,stations[1:])):
            raise ValueError("Frames require strictly increasing stations")
        ts=[unit(curve.tangent(s)) for s in stations]
        # Determine planarity from construction points; a planar field keeps
        # its binormal fixed even through an inflection/zero-curvature region.
        normal=None
        for t in ts[1:]:
            n=cross(ts[0],t)
            if norm(n)>1e-7:
                candidate=unit(n)
                origin=curve.point(stations[0])
                if all(abs(dot(sub(curve.point(s),origin),candidate))<=tolerance for s in stations):
                    # A plane normal has two signs. Choose the same sign after
                    # curve reversal, rather than inheriting curvature's sign.
                    dominant=max(range(3),key=lambda k:abs(candidate[k]))
                    if candidate[dominant]<0:candidate=mul(candidate,-1.)
                    normal=candidate
                break
        self.planar_normal=normal
        u=unit(cross(normal,ts[0])) if normal else perpendicular(ts[0],up)
        self.frames=[]
        for index,(s,t) in enumerate(zip(stations,ts)):
            if normal:
                u=unit(cross(normal,t))
            elif index:
                u=transport(u,ts[index-1],t)
            v=unit(cross(t,u))
            self.frames.append(Frame(s,curve.point(s),t,u,v))
        self._cache={round(f.station,12):f for f in self.frames}

    def at(self,s):
        key=round(s,12)
        if key in self._cache:return self._cache[key]
        if s < self.stations[0]-1e-8 or s > self.stations[-1]+1e-8:
            raise ValueError("Reference station outside curve domain")
        i=max(0,min(len(self.frames)-1,bisect.bisect_right(self.stations,s)-1))
        frame=self.frames[i]
        t=self.curve.tangent(s)
        u=unit(cross(self.planar_normal,t)) if self.planar_normal else transport(frame.u,frame.tangent,t)
        result=Frame(s,self.curve.point(s),t,u,unit(cross(t,u)))
        self._cache[key]=result
        return result

    def discontinuities(self,limit=1.57079632679):
        return [i for i,(a,b) in enumerate(zip(self.frames,self.frames[1:]))
                if angle(a.u,b.u)>limit or angle(a.v,b.v)>limit]
