"""Numerical fixtures, not substitutes for the original zipper design."""
import math
from zipper_engine.curves import Nurbs,ArcLengthCurve
from zipper_engine.topology import Surface


class Parametric:
    domain=(0.,1.)
    def __init__(self,point,derivative):self.point,self.derivative=point,derivative


def fixtures():
    line=Nurbs([(0.,0.,0.),(30.,0.,0.),(60.,0.,0.),(90.,0.,0.)])
    s=Nurbs([(0.,0.,0.),(20.,35.,0.),(60.,-35.,0.),(90.,0.,0.)])
    inflect=Nurbs([(i*12.,(-1)**i*15.,0.) for i in range(9)])
    loop=Nurbs([(0.,0.,0.),(40.,0.,0.),(45.,45.,0.),(-10.,45.,0.),(-20.,-20.,0.),(55.,-25.,0.),(70.,15.,0.)])
    rapid=Nurbs([(0.,0.,0.),(20.,0.,0.),(22.,25.,0.),(23.,-25.,0.),(24.,0.,0.),(70.,0.,0.)],weights=[1,1,.5,2,1,1])
    helix=Parametric(lambda t:(15*math.cos(4*math.pi*t),15*math.sin(4*math.pi*t),35*t),
                     lambda t:(-60*math.pi*math.sin(4*math.pi*t),60*math.pi*math.cos(4*math.pi*t),35.))
    changing=Parametric(lambda t:(90*t,10*math.sin(2*math.pi*t),6*math.sin(6*math.pi*t)),
                        lambda t:(90.,20*math.pi*math.cos(2*math.pi*t),36*math.pi*math.cos(6*math.pi*t)))
    spatial=Nurbs([(0.,0.,0.),(20.,30.,5.),(40.,-25.,25.),(65.,20.,-10.),(90.,0.,30.)])
    space_loop=Nurbs([(0.,0.,0.),(40.,0.,20.),(45.,45.,40.),(-10.,45.,10.),(-20.,-20.,-5.),(55.,-25.,20.),(70.,15.,45.)])
    zero=Nurbs([(0.,0.,0.),(20.,0.,0.),(40.,0.,0.),(60.,15.,10.),(80.,15.,10.),(100.,15.,10.)])
    tight=Parametric(lambda t:(4*math.cos(2.8*t),4*math.sin(2.8*t),0.),
                     lambda t:(-11.2*math.sin(2.8*t),11.2*math.cos(2.8*t),0.))
    rational=Nurbs([(0.,0.,0.),(20.,35.,0.),(60.,-35.,0.),(90.,0.,0.)],weights=[1,.3,2,1])
    complex_spatial=Nurbs([(0.,0.,0.),(15.,30.,12.),(28.,-15.,40.),(10.,-35.,28.),
                           (45.,-5.,-10.),(65.,40.,5.),(82.,-20.,45.),(100.,0.,20.)])
    domain=Nurbs([(0.,0.,0.),(20.,35.,0.),(60.,-35.,0.),(90.,0.,0.)],domain=(12.5,83.75))
    data={"straight":line,"smooth_s":s,"tight_bend":tight,"multiple_inflections":inflect,
          "looping_planar":loop,"rapid_curvature":rapid,"helix":helix,"spatial_s":spatial,
          "looping_spatial":space_loop,"changing_torsion":changing,"complex_spatial":complex_spatial,
          "near_zero_curvature":zero,"rational_nurbs":rational,"different_domain":domain}
    out={name:ArcLengthCurve(curve) for name,curve in data.items()}
    out["reversed_s"]=ArcLengthCurve(s,reverse=True)
    return out


def box_coupon(length,y=0.,z=0.,width=.1,height=.1,name="coupon"):
    """Closed manifold test coupon. NEVER a zipper tooth/profile asset."""
    vertices=[(x,y+dy,z+dz) for x in (0.,length) for dy,dz in ((0.,0.),(width,0.),(width,height),(0.,height))]
    faces=[(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),
           (1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)]
    return Surface(name,vertices,faces,tooth_ids=[0]*12)
