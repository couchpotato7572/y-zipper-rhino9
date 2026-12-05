"""Indexed surfaces: one shared vertex table per component, no solid-union step."""
from dataclasses import dataclass, field
import math
from collections import defaultdict, deque
from .math3d import sub, cross, norm, distance, lerp


@dataclass
class Surface:
    component: str
    vertices: list
    triangles: list
    vertex_ids: list = field(default_factory=list)
    face_ids: list = field(default_factory=list)
    tooth_ids: list = field(default_factory=list)

    def __post_init__(self):
        if not self.vertex_ids:
            self.vertex_ids=[(self.component,"vertex",i) for i in range(len(self.vertices))]
        if not self.face_ids:
            self.face_ids=[(self.component,"face",i) for i in range(len(self.triangles))]
        if not self.tooth_ids:
            self.tooth_ids=[None]*len(self.triangles)
        if len(self.face_ids)!=len(self.triangles) or len(self.vertex_ids)!=len(self.vertices) or len(self.tooth_ids)!=len(self.triangles):
            raise ValueError("Topology identifier arrays do not match geometry")


def inspect(surface,tolerance=1e-9,closed=True):
    edges=defaultdict(list)
    adjacency=[set() for _ in surface.triangles]
    invalid=[]
    for fi,triangle in enumerate(surface.triangles):
        if len(triangle)!=3 or len(set(triangle))!=3 or any(v<0 or v>=len(surface.vertices) for v in triangle):
            invalid.append(fi)
            continue
        a,b,c=(surface.vertices[v] for v in triangle)
        if any(not math.isfinite(x) for p in (a,b,c) for x in p) or norm(cross(sub(b,a),sub(c,a)))<=tolerance*tolerance:
            invalid.append(fi)
        for i,j in zip(triangle,triangle[1:]+triangle[:1]):
            edges[tuple(sorted((i,j)))].append((fi,i,j))
    boundary,nonmanifold,winding=[],[],[]
    for edge,faces in edges.items():
        if len(faces)==1: boundary.append(edge)
        if len(faces)>2: nonmanifold.append(edge)
        if len(faces)==2 and faces[0][1:]==faces[1][1:]: winding.append(edge)
        for a in faces:
            for b in faces:
                if a[0]!=b[0]: adjacency[a[0]].add(b[0])
    remaining=set(range(len(surface.triangles)));components=[]
    while remaining:
        start=remaining.pop();group=[start];queue=[start]
        while queue:
            for other in adjacency[queue.pop()] & remaining:
                remaining.remove(other);group.append(other);queue.append(other)
        components.append(group)
    unused=len(set(range(len(surface.vertices)))-set(v for t in surface.triangles for v in t))
    id_errors=(len(set(map(repr,surface.vertex_ids)))!=len(surface.vertex_ids)
               or len(set(map(repr,surface.face_ids)))!=len(surface.face_ids))
    return {"valid":bool(surface.triangles) and not invalid and not nonmanifold and not winding and not unused and not id_errors and (not closed or not boundary),
            "invalid_faces":invalid,"boundary_edges":len(boundary),"nonmanifold_edges":len(nonmanifold),
            "winding_errors":len(winding),"components":len(components),"unused_vertices":unused,"duplicate_feature_ids":id_errors}


def sectionalize(surface,stations,pitch,tolerance=1e-9):
    """Conforming triangle cuts at construction planes x=s.

    Shared reference-space vertices are keyed globally per component. Cutting
    adjacent faces independently must not create duplicate seam vertices.
    Tooth identity is inherited from the reference face, never from cut count.
    """
    import bisect
    vertices=[];triangles=[];vertex_ids=[];face_ids=[];tooth_ids=[];cache={}
    def vertex(p):
        key=tuple(round(x/tolerance) for x in p)
        if key not in cache:
            cache[key]=len(vertices);vertices.append(p)
            vertex_ids.append((surface.component,"section_vertex",key))
        return cache[key]
    def clip(poly,x,keep_above):
        out=[]
        for a,b in zip(poly,poly[1:]+poly[:1]):
            inside_a=a[0]>=x-tolerance if keep_above else a[0]<=x+tolerance
            inside_b=b[0]>=x-tolerance if keep_above else b[0]<=x+tolerance
            if inside_a: out.append(a)
            if inside_a!=inside_b and abs(b[0]-a[0])>tolerance:
                p=lerp(a,b,(x-a[0])/(b[0]-a[0]));out.append((x,p[1],p[2]))
        clean=[]
        for p in out:
            if not clean or distance(p,clean[-1])>tolerance: clean.append(p)
        if len(clean)>1 and distance(clean[0],clean[-1])<=tolerance: clean.pop()
        return clean
    for fi,triangle in enumerate(surface.triangles):
        points=[surface.vertices[i] for i in triangle]
        low,high=min(p[0] for p in points),max(p[0] for p in points)
        first=max(0,min(len(stations)-2,bisect.bisect_right(stations,low+tolerance)-1))
        last=min(len(stations)-2,bisect.bisect_left(stations,high-tolerance))
        if abs(high-low)<=tolerance:
            # End faces on a section plane belong to one slab, not both.
            last=first
        for slab in range(first,last+1):
            polygon=clip(clip(points,stations[slab],True),stations[slab+1],False)
            for j in range(1,len(polygon)-1):
                pts=[polygon[0],polygon[j],polygon[j+1]]
                if norm(cross(sub(pts[1],pts[0]),sub(pts[2],pts[0])))<=tolerance*tolerance:
                    continue
                triangles.append(tuple(vertex(p) for p in pts))
                face_ids.append((surface.component,"section_face",surface.face_ids[fi],slab,j-1))
                tooth_ids.append(surface.tooth_ids[fi])
    return Surface(surface.component,vertices,triangles,vertex_ids,face_ids,tooth_ids)
