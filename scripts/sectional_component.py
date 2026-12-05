"""Standalone GH adapter. Numerical engine lives beside the saved definition."""
import json
import pathlib
import sys
import Grasshopper as gh
import Rhino

geometry=[]
patterns=[]
diagnostics=""
try:
    document=ghenv.Component.OnPingDocument()
    if document is None or not document.FilePath:
        raise ValueError("Save this definition in the complete project folder first")
    root=pathlib.Path(str(document.FilePath)).resolve().parent
    if str(root) not in sys.path:sys.path.insert(0,str(root))
    from zipper_engine.reference import ReferenceAssembly
    from zipper_engine.rhino_adapter import RhinoCurve,mesh
    from zipper_engine.assembly import generate
    from zipper_engine.flatten import develop
    config=json.loads(str(settings)) if settings else {}
    make_patterns=bool(config.pop("flatten",False))
    segmented=bool(config.pop("segmented_patterns",False))
    reference_path=pathlib.Path(str(reference_file or "reference.json"))
    if not reference_path.is_absolute():reference_path=root/reference_path
    if not reference_path.is_file():
        raise ValueError("Missing original-design master: {}. Run scripts/capture_reference.py on a known-good straight original zipper. No substitute teeth will be generated.".format(reference_path))
    reference=ReferenceAssembly.load(reference_path)
    units=reference.provenance.get("baseline_model_units")
    active=Rhino.RhinoDoc.ActiveDoc
    if active is not None and units and units!=str(active.ModelUnitSystem):
        raise ValueError("Master units {} differ from active model units {}; convert the model/reference explicitly.".format(units,active.ModelUnitSystem))
    curve=RhinoCurve(rail)
    result=generate(curve,reference,**config)
    # Partial geometry remains inspectable; diagnostics explicitly label it.
    for surface in result.geometry:
        try:geometry.append(mesh(surface))
        except ValueError as error:
            result.status="PARTIAL_OR_INVALID"
            result.diagnostics.append({"stage":"Rhino mesh conversion","component":surface.component,"message":str(error)})
    report={"status":result.status,"metrics":result.metrics,"diagnostics":result.diagnostics,
            "reference":str(reference_path),"flattening":[],"experimental":True}
    if make_patterns and result.status=="VALIDATED_MESH":
        for surface in result.geometry:
            flat=develop(surface,config.get("tolerance",.02),segmented)
            report["flattening"].append({k:v for k,v in flat.items() if k not in ("geometry","segmented_facets")})
            if flat.get("geometry"):
                from zipper_engine.topology import Surface
                p=flat["geometry"]
                patterns.append(mesh(Surface(surface.component,[(x,y,0.) for x,y in p["vertices"]],p["triangles"])))
    diagnostics=json.dumps(report,indent=2)
    if result.status!="VALIDATED_MESH":
        ghenv.Component.AddRuntimeMessage(gh.Kernel.GH_RuntimeMessageLevel.Error,"Incomplete/invalid result. Inspect diagnostics; {} regions reported.".format(len(result.diagnostics)))
except Exception as error:
    diagnostics=json.dumps({"status":"FAILED","stage":"integration","message":str(error),"experimental":True},indent=2)
    ghenv.Component.AddRuntimeMessage(gh.Kernel.GH_RuntimeMessageLevel.Error,str(error))
