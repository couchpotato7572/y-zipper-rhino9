"""Run in Rhino 9 Python 3, after baking a known-good STRAIGHT original zipper.

Select exactly three actual connected zipper components, then the canonical
rail's start/end and its section +Y direction. Captures real geometry, not a
newly invented profile. This utility has not been executed in Rhino here.
"""
import hashlib
import json
import math
import pathlib
import sys
import Rhino
import Rhino.Geometry as rg
from Rhino.Commands import Result
from Rhino.DocObjects import ObjectType

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from zipper_engine.topology import Surface,inspect,sectionalize
from zipper_engine.math3d import sub,dot,unit,cross,distance
from zipper_engine.reference import ReferenceAssembly


def point(prompt):
    rc,p=Rhino.Input.RhinoGet.GetPoint(prompt,False)
    if rc!=Result.Success:raise ValueError("Capture cancelled")
    return (p.X,p.Y,p.Z)


def main():
    if Rhino.RhinoApp.ExeVersion!=9:raise ValueError("Run capture in Rhino 9")
    rc,objects=Rhino.Input.RhinoGet.GetMultipleObjects("Select the THREE actual original MIT zipper components of a known-good straight baseline",False,ObjectType.Brep|ObjectType.Mesh)
    if rc!=Result.Success:return
    if len(objects)!=3:raise ValueError("Exactly three original components required; do not silently omit teeth")
    origin=point("Original straight rail start")
    end=point("Original straight rail end")
    ypoint=point("Point defining original section positive Y")
    x=unit(sub(end,origin));yraw=sub(ypoint,origin)
    y=unit(sub(yraw,tuple(dot(yraw,x)*v for v in x)));z=unit(cross(x,y))
    length=distance(origin,end)
    rc,pitch=Rhino.Input.RhinoGet.GetNumber("Actual physical tooth-station pitch of this straight baseline",False,3.)
    if rc!=Result.Success:return
    tolerance=Rhino.RhinoDoc.ActiveDoc.ModelAbsoluteTolerance
    count=round(length/pitch)
    if count<1 or abs(count*pitch-length)>tolerance:raise ValueError("Baseline rail length must equal an integer multiple of the actual pitch")
    surfaces=[]
    mp=rg.MeshingParameters();mp.Tolerance=max(1e-7,tolerance*.25)
    for index,objref in enumerate(objects):
        geometry=objref.Geometry()
        if isinstance(geometry,rg.Brep):
            if not geometry.IsValid or not geometry.IsSolid:raise ValueError("Invalid/open baseline Brep at selected component {}".format(index))
            parts=rg.Mesh.CreateFromBrep(geometry,mp)
            if parts is None or len(parts)==0:raise ValueError("Brep meshing failed at component {}".format(index))
            m=rg.Mesh()
            for part in parts:m.Append(part)
        elif isinstance(geometry,rg.Mesh):m=geometry.DuplicateMesh()
        else:raise ValueError("Select actual Breps or meshes")
        m.Faces.ConvertQuadsToTriangles();m.Vertices.CombineIdentical(True,True);m.UnifyNormals();m.Normals.ComputeNormals();m.Compact()
        vertices=[]
        for vertex in m.Vertices:
            d=sub((vertex.X,vertex.Y,vertex.Z),origin)
            vertices.append((dot(d,x),dot(d,y),dot(d,z)))
        faces=[(f.A,f.B,f.C) for f in m.Faces]
        surface=Surface("component_{}".format(index),vertices,faces,tooth_ids=[-1]*len(faces))
        report=inspect(surface,tolerance*1e-3)
        if not report["valid"] or report["components"]!=1:raise ValueError("Master connectivity failure {}: {}".format(index,report))
        # Split at physical tooth-cell boundaries before attaching stable IDs.
        surface=sectionalize(surface,[i*pitch for i in range(count+1)],pitch,max(1e-9,tolerance*1e-5))
        surface.tooth_ids=[max(0,min(count-1,int(sum(surface.vertices[v][0] for v in face)/(3*pitch)))) for face in surface.triangles]
        surfaces.append(surface)
    provenance={"design":"original-mit-yzip","source_sha256":hashlib.sha256((ROOT/"original/Y-zippers.gh").read_bytes()).hexdigest(),
                "capture":"user_selected_known_good_original_output","rhino_version":str(Rhino.RhinoApp.Version),
                "baseline_model_units":str(Rhino.RhinoDoc.ActiveDoc.ModelUnitSystem),"meshing_tolerance":mp.Tolerance,
                "tooth_identifiers":"physical_longitudinal_cells; original feature correspondence requires visual verification",
                "geometry_fidelity":"captured reference mesh; verify against original Breps before acceptance"}
    reference=ReferenceAssembly(length,pitch,surfaces,provenance)
    reference.validate(tolerance)
    payload={"schema":"original-mit-yzip-reference-v1","length":length,"pitch":pitch,"provenance":provenance,
             "surfaces":[{"component":s.component,"vertices":s.vertices,"triangles":s.triangles,"tooth_ids":s.tooth_ids} for s in surfaces]}
    (ROOT/"reference.json").write_text(json.dumps(payload,separators=(",",":")),encoding="utf-8")
    print("Captured actual baseline to {}. Run identity/straight-rail comparison before using complex splines.".format(ROOT/"reference.json"))


if __name__=="__main__":main()
