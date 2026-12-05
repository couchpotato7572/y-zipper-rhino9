"""Independent metric-preserving sheet development with closure checks.

No 3D geometry is modified. Non-developable patches return diagnostics, not
stretched planar geometry advertised as an exact pattern.
"""
import math
from collections import defaultdict,deque
from .math3d import distance,sub,angle
from .topology import inspect


def develop(surface,tolerance=.02,segmented=False):
    topology=inspect(surface,tolerance*1e-4,closed=False)
    if not topology["valid"]:
        return {"status":"INVALID_SKIN","geometry":None,"topology":topology}
    if topology["boundary_edges"]==0:
        return {"status":"CARRIER_SKIN_REQUIRED","geometry":None,
                "message":"A closed solid shell is not a sheet. Select its carrier midsurface; do not flatten teeth/solid volume."}
    coords={};edge_faces=defaultdict(list)
    for fi,tri in enumerate(surface.triangles):
        for a,b in zip(tri,tri[1:]+tri[:1]):edge_faces[tuple(sorted((a,b)))].append(fi)
    boundary_vertices={v for edge,faces in edge_faces.items() if len(faces)==1 for v in edge}
    angle_sums=defaultdict(float)
    for tri in surface.triangles:
        for j,vertex in enumerate(tri):
            p=surface.vertices[vertex]
            angle_sums[vertex]+=angle(sub(surface.vertices[tri[(j+1)%3]],p),sub(surface.vertices[tri[(j+2)%3]],p))
    max_deficit=max((abs(2*math.pi-total) for v,total in angle_sums.items() if v not in boundary_vertices),default=0.)
    queue=deque([0]);done=set();max_closure=0.
    def third(a,b,c,side):
        pa,pb=coords[a],coords[b]
        length=math.dist(pa,pb)
        ac,bc=distance(surface.vertices[a],surface.vertices[c]),distance(surface.vertices[b],surface.vertices[c])
        if length<=1e-12:raise ValueError("Degenerate flattening edge")
        x=(ac*ac-bc*bc+length*length)/(2*length)
        y2=ac*ac-x*x
        if y2 < -tolerance*tolerance:raise ValueError("Inconsistent triangle metric")
        y=side*math.sqrt(max(0.,y2));ux,uy=(pb[0]-pa[0])/length,(pb[1]-pa[1])/length
        return pa[0]+ux*x-uy*y,pa[1]+uy*x+ux*y
    first=surface.triangles[0];a,b,c=first
    coords[a]=(0.,0.);coords[b]=(distance(surface.vertices[a],surface.vertices[b]),0.)
    coords[c]=third(a,b,c,1.)
    try:
        while queue:
            fi=queue.popleft()
            if fi in done:continue
            done.add(fi);tri=surface.triangles[fi]
            for a,b in zip(tri,tri[1:]+tri[:1]):
                for neighbor in edge_faces[tuple(sorted((a,b)))]:
                    if neighbor==fi:continue
                    n=surface.triangles[neighbor];other=next(v for v in n if v not in (a,b))
                    current=next(v for v in tri if v not in (a,b))
                    pa,pb,pc=coords[a],coords[b],coords[current]
                    sign=(pb[0]-pa[0])*(pc[1]-pa[1])-(pb[1]-pa[1])*(pc[0]-pa[0])
                    proposed=third(a,b,other,-1. if sign>=0 else 1.)
                    if other in coords:max_closure=max(max_closure,math.dist(coords[other],proposed))
                    else:coords[other]=proposed
                    if neighbor not in done:queue.append(neighbor)
        if len(done)!=len(surface.triangles):
            raise ValueError("Disconnected skin: flatten each identified component separately")
        max_edge_error=0.
        for a,b in edge_faces:
            max_edge_error=max(max_edge_error,abs(math.dist(coords[a],coords[b])-distance(surface.vertices[a],surface.vertices[b])))
        exact=max(max_edge_error,max_closure)<=tolerance
        result={"status":"DEVELOPED" if exact else ("NONDEVELOPABLE" if max_deficit>1e-5 else "CUT_REQUIRED"),"geometry":None,
                "maximum_edge_error":max_edge_error,"maximum_closure_error":max_closure,
                "maximum_interior_angle_deficit":max_deficit,
                "distortion_tolerance":tolerance,"component":surface.component}
        if exact:
            from .topology import Surface
            from .collision import validate
            flat=Surface(surface.component,[(coords[i][0],coords[i][1],0.) for i in range(len(surface.vertices))],surface.triangles)
            overlap=validate([flat],0.,tolerance=tolerance*1e-4,pair_budget=100000)
            if not overlap["complete"]:result["status"]="PATTERN_OVERLAP_CHECK_INCOMPLETE"
            elif overlap["collisions"]:result["status"]="OVERLAPPING_PATTERN"
            else:result["geometry"]={"vertices":[coords[i] for i in range(len(surface.vertices))],"triangles":surface.triangles}
        elif segmented:
            # Explicit facet patterns require seams; they are never a single exact sheet.
            facets=[]
            for fi,(a,b,c) in enumerate(surface.triangles):
                ab=distance(surface.vertices[a],surface.vertices[b]);ac=distance(surface.vertices[a],surface.vertices[c]);bc=distance(surface.vertices[b],surface.vertices[c])
                x=(ac*ac+ab*ab-bc*bc)/(2*ab)
                facets.append({"face_id":surface.face_ids[fi],"tooth":surface.tooth_ids[fi],
                               "vertices":[(0.,0.),(ab,0.),(x,math.sqrt(max(0.,ac*ac-x*x)))],"requires_seams":True})
            result["segmented_facets"]=facets
        return result
    except ValueError as error:
        # Closure conflicts can make a previously placed edge impossible for
        # a later triangle. On an otherwise valid intrinsic mesh this still
        # requires a seam (or is non-developable), not a stretched embedding.
        return {"status":"NONDEVELOPABLE" if max_deficit>1e-5 else "CUT_REQUIRED",
                "geometry":None,"message":str(error),"maximum_interior_angle_deficit":max_deficit,
                "maximum_closure_error":max_closure,"distortion_tolerance":tolerance}
