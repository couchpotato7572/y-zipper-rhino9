import math
import time
from dataclasses import dataclass,field
from .sampling import sample,SamplingSettings
from .frames import FrameField
from .topology import Surface,inspect,sectionalize
from .collision import validate as validate_collisions
from .math3d import norm,sub


def regularity(field,radius):
    ratios=[radius*norm(sub(b.tangent,a.tangent))/(b.station-a.station)
            for a,b in zip(field.frames,field.frames[1:])]
    return max(ratios,default=0.),[i for i,r in enumerate(ratios) if r>=.9]


@dataclass
class GenerationResult:
    status: str
    geometry: list=field(default_factory=list)
    diagnostics: list=field(default_factory=list)
    metrics: dict=field(default_factory=dict)
    stations: object=None


def construct(curve,surfaces,stations,field,tolerance):
    mapped=[];reports=[];maximum_strain=0.
    for surface in surfaces:
        cut=sectionalize(surface,stations.construction,stations.teeth[1]-stations.teeth[0],max(tolerance*1e-5,1e-10))
        points=[field.at(max(0.,min(curve.length,p[0]))).place(p[1],p[2]) for p in cut.vertices]
        result=Surface(cut.component,points,cut.triangles,cut.vertex_ids,cut.face_ids,cut.tooth_ids)
        before,after=inspect(cut,tolerance*1e-3),inspect(result,tolerance*1e-3)
        # Local axial strain is a geometric limit, not silently adjusted tooth dimensions.
        for triangle in cut.triangles:
            for i,j in zip(triangle,triangle[1:]+triangle[:1]):
                from .math3d import distance
                length=distance(cut.vertices[i],cut.vertices[j])
                if length>tolerance*1e-4:
                    maximum_strain=max(maximum_strain,abs(distance(points[i],points[j])/length-1))
        reports.append({"component":surface.component,"reference_topology":before,"mapped_topology":after})
        mapped.append(result)
    return mapped,reports,maximum_strain


def generate(curve,reference,tolerance=.02,max_step=2.,clearance=0.,max_strain=.02,pair_budget=1000000):
    started=time.perf_counter();result=GenerationResult("FAILED")
    try:
        reference.validate(tolerance)
        if abs(curve.length-reference.length)>tolerance:
            raise ValueError("Rail/reference lengths differ. Capture a master for {:.6g} units; no tooth scaling is applied.".format(curve.length))
        radius=max(math.hypot(p[1],p[2]) for surface in reference.surfaces for p in surface.vertices)
        stations=sample(curve,SamplingSettings(reference.pitch,tolerance,max_step,radius=radius))
        field=FrameField(curve,stations.construction,up=(0.,1.,0.),tolerance=tolerance*1e-3)
        regularity_ratio,fold_risk=regularity(field,radius)
        geometry,reports,strain=construct(curve,reference.surfaces,stations,field,tolerance)
        collision=validate_collisions(geometry,clearance,tolerance*1e-3,pair_budget)
        discontinuities=field.discontinuities()
        invalid=sum(len(r["mapped_topology"]["invalid_faces"]) for r in reports)
        result.geometry=geometry;result.stations=stations
        result.metrics={"teeth_per_component":len(stations.teeth)-1,"construction_stations":len(stations.construction),
                        "connected_components":sum(r["mapped_topology"]["components"] for r in reports),
                        "invalid_geometry_count":invalid,"frame_discontinuities":len(discontinuities),
                        "minimum_clearance":collision["minimum_clearance"],"maximum_checked_curve_deviation":stations.max_checked_deviation,
                        "maximum_mesh_edge_strain":strain,"collision_check_complete":collision["complete"],
                        "maximum_radius_curvature_product":regularity_ratio,
                        "topology":reports,"reference_provenance":reference.provenance}
        if discontinuities:result.diagnostics.append({"stage":"frames","indices":discontinuities})
        if fold_risk:result.diagnostics.append({"stage":"section_regularity","construction_intervals":fold_risk,
                                              "message":"Cross-section radius approaches local bend radius; sectional map can fold/invert."})
        for report in reports:
            if not report["reference_topology"]["valid"] or not report["mapped_topology"]["valid"] or report["mapped_topology"]["components"]!=1:
                result.diagnostics.append({"stage":"topology",**report})
        if strain>max_strain:result.diagnostics.append({"stage":"dimensions","message":"Bending exceeds permitted edge strain; reference tooth dimensions cannot be guaranteed","strain":strain,"limit":max_strain})
        if collision["collisions"]:result.diagnostics.append({"stage":"collision","regions":collision["collisions"]})
        if not collision["complete"]:result.diagnostics.append({"stage":"collision","message":collision["reason"]})
        result.status="VALIDATED_MESH" if not result.diagnostics else "PARTIAL_OR_INVALID"
    except (ValueError,ArithmeticError) as error:
        result.diagnostics.append({"stage":"generation","message":str(error)})
    result.metrics["generation_seconds"]=time.perf_counter()-started
    result.metrics["rhino9_verified"]=False
    result.metrics["geometry_representation"]="indexed_triangle_mesh_from_original_design_master"
    return result
