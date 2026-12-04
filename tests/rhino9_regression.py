"""Run in Rhino 9 ScriptEditor (Python 3), in an empty disposable Rhino model.

Exercises the real .gh document; does not replace the definition with test geometry.
Results are diagnostic, not an automatic visual/manufacturing certification.
"""
import datetime
import json
import pathlib
import time
import traceback
import System
import Rhino
import Rhino.Geometry as rg
import Grasshopper as gh
from Grasshopper.Kernel import GH_DocumentIO, GH_RuntimeMessageLevel
from Grasshopper.Kernel.Types import GH_Curve

ROOT = pathlib.Path(__file__).resolve().parents[1]
REPORT = ROOT / "tests" / "rhino9-results.json"
MANIFEST = json.loads((ROOT / "docs/patch-manifest.json").read_text())


def curve_fixtures():
    points = [rg.Point3d(0, 0, 0), rg.Point3d(80, 40, 0),
              rg.Point3d(180, -40, 0), rg.Point3d(280, 40, 0), rg.Point3d(360, 0, 0)]
    planar = rg.Curve.CreateInterpolatedCurve(points, 3)
    reverse = planar.DuplicateCurve()
    reverse.Reverse()
    domain = planar.DuplicateCurve()
    domain.Domain = rg.Interval(12.5, 83.75)
    nurbs = rg.NurbsCurve.Create(False, 3, points)
    # Rational NURBS: retain an actual non-unit weight.
    nurbs.Points.SetPoint(2, points[2], 0.65)
    spatial = rg.Curve.CreateInterpolatedCurve([
        rg.Point3d(0, 0, 0), rg.Point3d(100, 40, 15),
        rg.Point3d(200, 30, 60), rg.Point3d(320, 0, 120)], 3)
    kinked = rg.PolylineCurve([rg.Point3d(0, 0, 0), rg.Point3d(180, 0, 0), rg.Point3d(180, 180, 0)])
    return [("planar_cubic", planar, "geometry"), ("reversed_cubic", reverse, "geometry"),
            ("nondefault_domain", domain, "geometry"), ("rational_nurbs", nurbs, "geometry"),
            ("spatial_cubic", spatial, "geometry"), ("kinked_open", kinked, "diagnostic"),
            ("closed_circle", rg.Circle(rg.Plane.WorldXY, 100).ToNurbsCurve(), "reject"),
            ("zero_length", rg.LineCurve(rg.Point3d.Origin, rg.Point3d.Origin), "reject")]


def find(document, instance):
    guid = System.Guid(instance)
    return next((obj for obj in document.Objects if obj.InstanceGuid == guid), None)


def messages(document):
    result = []
    for obj in document.Objects:
        if not hasattr(obj, "RuntimeMessages"):
            continue
        for level in (GH_RuntimeMessageLevel.Error, GH_RuntimeMessageLevel.Warning):
            for text in obj.RuntimeMessages(level):
                result.append({"instance": str(obj.InstanceGuid), "name": obj.NickName,
                               "level": str(level), "text": str(text)})
    return result


def unwrap(value):
    return value.Value if hasattr(value, "Value") else value


def geometries(obj):
    if hasattr(obj, "Params"):
        params = obj.Params.Output
    elif hasattr(obj, "VolatileData"):
        params = [obj]
    else:
        return []
    result = []
    for param in params:
        for value in param.VolatileData.AllData(True):
            value = unwrap(value)
            if isinstance(value, rg.GeometryBase):
                result.append(value)
    return result


def main():
    report = {"status": "RUNNING", "utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
              "rhino_version": str(Rhino.RhinoApp.Version),
              "dotnet_version": str(System.Environment.Version), "cases": [],
              "requires_manual_visual_review": True}
    io, document = None, None
    try:
        if Rhino.RhinoApp.ExeVersion != 9:
            raise RuntimeError("Run this script in Rhino 9. Other versions cannot verify this port.")
        io = GH_DocumentIO()
        if not io.Open(str(ROOT / "Y-zippers.gh")):
            raise RuntimeError("Grasshopper could not open the candidate definition.")
        document = io.Document
        if document is None:
            raise RuntimeError("Definition opened without a document.")
        gh.Instances.DocumentServer.AddDocument(document)
        document.Enabled = True
        input_param = find(document, MANIFEST["manual_input_id"])
        if input_param is None:
            raise RuntimeError("Native Rhino rail parameter was not loaded.")
        # Never let regression checks bake or launch windows in the user's model.
        bake_scripts = {"b8f0f824-43d0-4da8-9c3e-9d2a30577550",
                        "bcff13ba-b327-4f9e-8750-d9382cffa909"}
        for obj in document.Objects:
            if (obj.Name in ("Bake Geometry", "Bake Objects", "Launch Window")
                    or str(obj.InstanceGuid) in bake_scripts):
                obj.Locked = True
        original = json.loads((ROOT / "docs/original-output-ids.json").read_text())
        outputs = {name: find(document, instance) for name, instance in original.items()}
        fixtures = curve_fixtures()
        sample_model = Rhino.FileIO.File3dm()
        for name, curve, expectation in fixtures:
            if curve and curve.IsValid:
                attrs = Rhino.DocObjects.ObjectAttributes()
                attrs.Name = name
                sample_model.Objects.AddCurve(curve, attrs)
        sample_model.Write(str(ROOT / "tests/spline-fixtures.3dm"), 8)
        for name, curve, expectation in fixtures:
            case = {"name": name, "expectation": expectation}
            try:
                input_param.PersistentData.Clear()
                input_param.PersistentData.Append(GH_Curve(curve))
                input_param.ExpireSolution(False)
                t0 = time.perf_counter()
                document.NewSolution(False)
                case["initial_seconds"] = time.perf_counter() - t0
                case["messages"] = messages(document)
                case["stages"] = {}
                for stage, obj in outputs.items():
                    if obj is None:
                        case["stages"][stage] = {"missing_component": True}
                        continue
                    geometry = geometries(obj)
                    case["stages"][stage] = {"count": len(geometry),
                        "invalid": sum(not g.IsValid for g in geometry),
                        "solid_breps": sum(isinstance(g, rg.Brep) and g.IsSolid for g in geometry)}
                before = {k: v.get("count", 0) for k, v in case["stages"].items()}
                input_param.ExpireSolution(False)
                t0 = time.perf_counter()
                document.NewSolution(False)
                case["recompute_seconds"] = time.perf_counter()-t0
                case["repeat_count_stable"] = all(obj is not None and len(geometries(obj)) == before[k]
                                                   for k, obj in outputs.items())
                errors = [m for m in case["messages"] if m["level"] == "Error"]
                final_stage = case["stages"].get("solid_union", {})
                if expectation == "reject":
                    validators = [m for m in errors if m["name"] == "Validate Rhino rail"]
                    case["status"] = "PASS_REJECTION" if validators and not final_stage.get("count", 0) else "FAIL"
                elif expectation == "diagnostic":
                    case["status"] = "REVIEW_REQUIRED"
                else:
                    case["status"] = ("PASS_AUTOMATED" if final_stage.get("count", 0) > 0
                                      and not errors and not final_stage.get("invalid", 0)
                                      and case["repeat_count_stable"] else "FAIL")
            except Exception:
                case["status"] = "ERROR"
                case["traceback"] = traceback.format_exc()
            report["cases"].append(case)
            REPORT.write_text(json.dumps(report, indent=2), encoding="utf-8")
        # Passing numerical checks still requires visual comparison and bake/export checks.
        report["status"] = "REVIEW_REQUIRED" if all(c["status"].startswith("PASS") or c["status"] == "REVIEW_REQUIRED"
                                                   for c in report["cases"]) else "FAIL"
    except Exception:
        report["status"] = "ERROR"
        report["traceback"] = traceback.format_exc()
    finally:
        if document is not None:
            gh.Instances.DocumentServer.RemoveDocument(document)
            document.Dispose()
        REPORT.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(str(REPORT))


main()
