"""RhinoCommon-only boundary. Imported only when executing inside Rhino."""
import Rhino
import Rhino.Geometry as rg
from .math3d import unit


def xyz(point): return (float(point.X),float(point.Y),float(point.Z))


class RhinoCurve:
    def __init__(self,curve,tolerance=.001):
        if not isinstance(curve,rg.Curve) or not curve.IsValid:
            raise ValueError("A valid Rhino curve is required")
        self.curve=curve.DuplicateCurve();self.length=self.curve.GetLength()
        self.closed=self.curve.IsClosed
        if self.length<=tolerance:raise ValueError("Curve is shorter than model tolerance")
        # Knot spans are mandatory construction breaks; physical tooth spacing
        # is still determined solely by arc length.
        self.critical_stations=[]
        for t in sorted(set(float(self.curve.SpanDomain(i).T1) for i in range(self.curve.SpanCount))):
            if self.curve.Domain.T0<t<self.curve.Domain.T1:
                self.critical_stations.append(self.curve.GetLength(rg.Interval(self.curve.Domain.T0,t)))

    def parameter(self,s):
        if s<=0:return self.curve.Domain.T0
        if s>=self.length:return self.curve.Domain.T1
        ok,t=self.curve.LengthParameter(s)
        if not ok:raise ValueError("Rhino arc-length inversion failed at {}".format(s))
        return t
    def point(self,s):return xyz(self.curve.PointAt(self.parameter(s)))
    def tangent(self,s):return unit(xyz(self.curve.TangentAt(self.parameter(s))))


def mesh(surface):
    output=rg.Mesh()
    for point in surface.vertices:output.Vertices.Add(*point)
    for tri in surface.triangles:output.Faces.AddFace(*tri)
    output.Normals.ComputeNormals();output.Compact()
    if not output.IsValid:raise ValueError("Rhino mesh conversion failed for {}".format(surface.component))
    return output


def brep(surface,tolerance=.001):
    output=rg.Brep.CreateFromMesh(mesh(surface),True)
    if output is None or not output.IsValid:
        raise ValueError("Brep conversion failed for {}".format(surface.component))
    return output
