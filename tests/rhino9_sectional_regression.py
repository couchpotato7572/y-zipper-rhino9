"""Run in Rhino 9 ScriptEditor Python 3 with an audited reference.json.

No fake original zipper masters are generated when the reference is absent.
All mathematical fixtures are converted to actual Rhino NURBS for these runs.
"""
import json
import pathlib
import sys
import time
import Rhino
import Rhino.Geometry as rg

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/"tests")]
from zipper_engine.reference import ReferenceAssembly
from zipper_engine.rhino_adapter import RhinoCurve,mesh,brep
from zipper_engine.assembly import generate
from zipper_engine.flatten import develop
from engine_fixtures import fixtures


def native(fixture):
    source=fixture.curve
    if hasattr(source,"h"):
        rational=any(abs(p[3]-1)>1e-12 for p in source.h)
        result=rg.NurbsCurve(3,rational,source.degree+1,len(source.h))
        for i,p in enumerate(source.h):result.Points.SetPoint(i,rg.Point3d(*(c/p[3] for c in p[:3])),p[3])
        for i,k in enumerate(source.knots[1:-1]):result.Knots[i]=k
        result.Domain=rg.Interval(*source.domain)
    else:
        result=rg.Curve.CreateInterpolatedCurve([rg.Point3d(*source.point(i/256)) for i in range(257)],3)
    if fixture.reverse:result.Reverse()
    return result


def main():
    output=ROOT/"tests/rhino9-sectional-results.json"
    report={"status":"RUNNING","rhino_version":str(Rhino.RhinoApp.Version),"cases":[],"visual_baseline_comparison":"PENDING"}
    try:
        if Rhino.RhinoApp.ExeVersion!=9:raise ValueError("Rhino 9 required")
        reference=ReferenceAssembly.load(ROOT/"reference.json")
        for name,fixture in fixtures().items():
            try:
                rail=native(fixture)
                # Keep physical tooth size fixed. Change the input curve's scale
                # to the captured baseline length, never scale the tooth master.
                rail.Transform(rg.Transform.Scale(rg.Point3d.Origin,reference.length/rail.GetLength()))
                result=generate(RhinoCurve(rail),reference)
                result.metrics["native_rhino_curve_type"]=str(rail.GetType().FullName)
                meshes=[];breps=[];conversion_errors=[]
                for surface in result.geometry:
                    try:meshes.append(mesh(surface));breps.append(brep(surface))
                    except ValueError as error:conversion_errors.append(str(error))
                flat=[develop(s) for s in result.geometry] if result.status=="VALIDATED_MESH" else []
                case={"name":name,"status":result.status,"metrics":result.metrics,"diagnostics":result.diagnostics,
                      "rhino_invalid_meshes":sum(not m.IsValid for m in meshes),"rhino_invalid_breps":sum(not b.IsValid for b in breps),
                      "conversion_errors":conversion_errors,"flattening":[{k:v for k,v in f.items() if k!="geometry"} for f in flat]}
                if conversion_errors:case["status"]="FAILED_RHINO_CONVERSION"
            except Exception as error:case={"name":name,"status":"FAILED","message":str(error)}
            report["cases"].append(case)
            output.write_text(json.dumps(report,indent=2),encoding="utf-8")
        report["status"]="REVIEW_REQUIRED" if all(c["status"]=="VALIDATED_MESH" for c in report["cases"]) else "FAILURES_OR_GEOMETRIC_LIMITS"
    except Exception as error:report.update(status="BLOCKED",message=str(error))
    output.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(output)


main()
