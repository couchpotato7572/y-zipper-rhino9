"""Triangle intersection/clearance with AABB pruning and explicit work budget."""
import math
from .math3d import add,sub,mul,dot,cross,norm,distance,clamp


def segment_distance(p1,q1,p2,q2):
    d1,d2,r=sub(q1,p1),sub(q2,p2),sub(p1,p2)
    a,e,f=dot(d1,d1),dot(d2,d2),dot(d2,r)
    if a<1e-24 and e<1e-24:return distance(p1,p2)
    if a<1e-24:s,t=0.,clamp(f/e,0.,1.)
    else:
        c=dot(d1,r)
        if e<1e-24:s,t=clamp(-c/a,0.,1.),0.
        else:
            b=dot(d1,d2);den=a*e-b*b
            s=clamp((b*f-c*e)/den,0.,1.) if abs(den)>1e-24 else 0.
            t=(b*s+f)/e
            if t<0:t,s=0.,clamp(-c/a,0.,1.)
            elif t>1:t,s=1.,clamp((b-c)/a,0.,1.)
    return distance(add(p1,mul(d1,s)),add(p2,mul(d2,t)))


def point_triangle(p,a,b,c):
    # Closest point in the seven Voronoi regions (no plane-only shortcut).
    ab,ac,ap=sub(b,a),sub(c,a),sub(p,a)
    d1,d2=dot(ab,ap),dot(ac,ap)
    if d1<=0 and d2<=0:return distance(p,a)
    bp=sub(p,b);d3,d4=dot(ab,bp),dot(ac,bp)
    if d3>=0 and d4<=d3:return distance(p,b)
    vc=d1*d4-d3*d2
    if vc<=0 and d1>=0 and d3<=0:return distance(p,add(a,mul(ab,d1/(d1-d3))))
    cp=sub(p,c);d5,d6=dot(ab,cp),dot(ac,cp)
    if d6>=0 and d5<=d6:return distance(p,c)
    vb=d5*d2-d1*d6
    if vb<=0 and d2>=0 and d6<=0:return distance(p,add(a,mul(ac,d2/(d2-d6))))
    va=d3*d6-d5*d4
    if va<=0 and d4-d3>=0 and d5-d6>=0:
        return distance(p,add(b,mul(sub(c,b),(d4-d3)/((d4-d3)+(d5-d6)))))
    den=va+vb+vc
    if abs(den)<1e-24:return min(segment_distance(p,p,a,b),segment_distance(p,p,b,c),segment_distance(p,p,c,a))
    return distance(p,add(a,add(mul(ab,vb/den),mul(ac,vc/den))))


def segment_hits_triangle(p,q,triangle,tol):
    a,b,c=triangle;direction=sub(q,p);e1,e2=sub(b,a),sub(c,a)
    h=cross(direction,e2);det=dot(e1,h)
    if abs(det)<1e-14:return False
    inv=1/det;s=sub(p,a);u=inv*dot(s,h)
    if u < -tol or u > 1+tol:return False
    v=inv*dot(direction,cross(s,e1))
    if v < -tol or u+v > 1+tol:return False
    t=inv*dot(e2,cross(s,e1))
    return -tol<=t<=1+tol


def triangle_distance(a,b,tolerance=1e-9):
    ea=list(zip(a,a[1:]+a[:1]));eb=list(zip(b,b[1:]+b[:1]))
    if any(segment_hits_triangle(p,q,b,tolerance) for p,q in ea) or any(segment_hits_triangle(p,q,a,tolerance) for p,q in eb):return 0.
    return min([point_triangle(p,*b) for p in a]+[point_triangle(p,*a) for p in b]+
               [segment_distance(p,q,r,s) for p,q in ea for r,s in eb])


def validate(surfaces,clearance,tolerance=1e-7,pair_budget=1000000):
    import heapq
    import itertools
    if clearance<0 or pair_budget<0:raise ValueError("Invalid clearance/work budget")
    def bounds(points):return (tuple(min(p[k] for p in points) for k in range(3)),tuple(max(p[k] for p in points) for k in range(3)))
    def lower(a,b):return math.sqrt(sum(max(0.,a[0][k]-b[1][k],b[0][k]-a[1][k])**2 for k in range(3)))
    trees=[];face_tables=[]
    def build(faces,indices):
        box=bounds([p for i in indices for p in faces[i][2]])
        if len(indices)<=8:return (box,indices,None)
        axis=max(range(3),key=lambda k:box[1][k]-box[0][k])
        indices=sorted(indices,key=lambda i:sum(p[axis] for p in faces[i][2]))
        mid=len(indices)//2
        return (box,None,(build(faces,indices[:mid]),build(faces,indices[mid:])))
    for surface in surfaces:
        faces=[]
        for fi,tri in enumerate(surface.triangles):
            points=tuple(surface.vertices[v] for v in tri)
            faces.append((bounds(points),tri,points,fi))
        face_tables.append(faces)
        trees.append(build(faces,list(range(len(faces)))) if faces else None)
    minimum=float("inf");pairs=0;visits=0;collisions=[];queue=[];serial=itertools.count()
    def push(a,b,si,sj):
        if a is not None and b is not None:heapq.heappush(queue,(lower(a[0],b[0]),next(serial),a,b,si,sj))
    # Component distances are resolved first; the self pass only needs to find
    # actual intersections. A BVH avoids an O(n^2) global-axis candidate scan.
    for si in range(len(trees)):
        for sj in range(si+1,len(trees)):push(trees[si],trees[sj],si,sj)
    phase="intercomponent"
    while True:
        while queue:
            bound,_,na,nb,si,sj=heapq.heappop(queue);same=si==sj
            visits+=1
            if visits+pairs>pair_budget:return {"complete":False,"pairs":pairs,"bvh_visits":visits,"collisions":collisions,"minimum_clearance":None if math.isinf(minimum) else minimum,"reason":"collision work budget exceeded"}
            threshold=tolerance if same else max(tolerance,clearance,minimum)
            if bound>threshold:continue
            if not same and bound>=minimum-tolerance and bound>max(tolerance,clearance):continue
            if na is nb:
                if na[2]:
                    left,right=na[2];push(left,left,si,sj);push(left,right,si,sj);push(right,right,si,sj)
                    continue
            elif na[2] or nb[2]:
                if na[2] and (not nb[2] or norm(sub(na[0][1],na[0][0]))>=norm(sub(nb[0][1],nb[0][0]))):
                    for child in na[2]:push(child,nb,si,sj)
                else:
                    for child in nb[2]:push(na,child,si,sj)
                continue
            for ai in na[1]:
                for bi in nb[1]:
                    if same and ((na is nb and ai>=bi) or set(face_tables[si][ai][1])&set(face_tables[sj][bi][1])):continue
                    a,b=face_tables[si][ai],face_tables[sj][bi]
                    bound=lower(a[0],b[0])
                    if bound>(tolerance if same else max(clearance,minimum,tolerance)):continue
                    if not same and bound>=minimum-tolerance and bound>max(clearance,tolerance):continue
                    pairs+=1
                    if visits+pairs>pair_budget:return {"complete":False,"pairs":pairs,"bvh_visits":visits,"collisions":collisions,"minimum_clearance":None if math.isinf(minimum) else minimum,"reason":"collision work budget exceeded"}
                    d=triangle_distance(a[2],b[2],tolerance)
                    if not same:minimum=min(minimum,d)
                    if d<=tolerance or (not same and d<clearance-tolerance):
                        collisions.append({"a_component":surfaces[si].component,"a_face":surfaces[si].face_ids[ai],"a_tooth":surfaces[si].tooth_ids[ai],
                                           "b_component":surfaces[sj].component,"b_face":surfaces[sj].face_ids[bi],"b_tooth":surfaces[sj].tooth_ids[bi],"distance":d})
        if phase=="self":break
        phase="self"
        for si,tree in enumerate(trees):push(tree,tree,si,si)
    # Face intersections alone miss one closed shell completely inside another.
    for ai,a in enumerate(surfaces):
        for bi,b in enumerate(surfaces):
            if ai==bi or not a.vertices:continue
            p=a.vertices[0];omega=0.
            for triangle in b.triangles:
                u,v,w=(sub(b.vertices[i],p) for i in triangle)
                nu,nv,nw=norm(u),norm(v),norm(w)
                den=nu*nv*nw+dot(u,v)*nw+dot(v,w)*nu+dot(w,u)*nv
                omega+=2*math.atan2(dot(u,cross(v,w)),den)
            if abs(omega)>2*math.pi:
                minimum=0.
                collisions.append({"a_component":a.component,"b_component":b.component,"kind":"shell_containment"})
    return {"complete":True,"pairs":pairs,"bvh_visits":visits,"collisions":collisions,
            "minimum_clearance":None if math.isinf(minimum) else minimum}
