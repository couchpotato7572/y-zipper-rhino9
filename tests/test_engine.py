import json
import math
import pathlib
import sys
import time
import unittest

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from zipper_engine.math3d import *
from zipper_engine.sampling import sample,SamplingSettings
from zipper_engine.frames import FrameField
from zipper_engine.topology import inspect,sectionalize,Surface
from zipper_engine.assembly import construct,generate
from zipper_engine.reference import ReferenceAssembly
from zipper_engine.flatten import develop
from zipper_engine.collision import triangle_distance,validate
from engine_fixtures import fixtures,box_coupon


class EngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.fixtures=fixtures();cls.regressions=[]

    def test_planar_and_spatial_numerical_regressions(self):
        for name,curve in self.fixtures.items():
            with self.subTest(name=name):
                print("  numerical fixture: "+name,flush=True)
                started=time.perf_counter()
                settings=SamplingSettings(pitch=3.,tolerance=.02,max_step=2.,radius=.5)
                stations=sample(curve,settings);field=FrameField(curve,stations.construction,up=(0.,1.,0.))
                self.assertTrue(all(abs(b-a-3)<1e-10 for a,b in zip(stations.teeth,stations.teeth[1:])))
                self.assertEqual(field.discontinuities(),[])
                for f in field.frames:
                    self.assertLess(abs(dot(f.u,f.tangent)),1e-10)
                    self.assertLess(distance(cross(f.tangent,f.u),f.v),1e-10)
                # Numerical assembly validation uses explicitly labeled coupons,
                # not fake zipper teeth. Production provenance forbids them.
                coupons=[box_coupon(curve.length,y=i*.4,width=.08,height=.08,name="test_coupon_"+str(i)) for i in range(3)]
                mapped,reports,strain=construct(curve,coupons,stations,field,.02)
                self.assertTrue(all(r["mapped_topology"]["valid"] for r in reports),reports)
                self.assertTrue(all(r["mapped_topology"]["components"]==1 for r in reports))
                clearance=validate(mapped,0.,tolerance=1e-7,pair_budget=200000)
                measured=max(point_segment(curve.point((a+b)/2),curve.point(a),curve.point(b)) for a,b in zip(stations.construction,stations.construction[1:]))
                self.assertLessEqual(measured,.02)
                self.regressions.append({"fixture":name,"scope":"NUMERICAL_CURVE_FRAME_AND_COUPON_ASSEMBLY_ONLY",
                    "generated_zipper_teeth":None,"requested_tooth_intervals":len(stations.teeth)-1,
                    "construction_samples":len(stations.construction),"connected_coupon_components":sum(r["mapped_topology"]["components"] for r in reports),
                    "invalid_coupon_faces":sum(len(r["mapped_topology"]["invalid_faces"]) for r in reports),
                    "frame_discontinuities":len(field.discontinuities()),"maximum_checked_curve_deviation":measured,
                    "minimum_coupon_clearance":clearance["minimum_clearance"],"collision_check_complete":clearance["complete"],
                    "coupon_collision_regions":len(clearance["collisions"]),"maximum_coupon_edge_strain":strain,
                    "generation_seconds":time.perf_counter()-started,"rhino9_run":False,
                    "flattening":"NOT_APPLICABLE_CLOSED_TEST_COUPON","zipper_fidelity":"NOT_TESTED_NO_APPROVED_MASTER"})

    def test_sampling_tolerance_does_not_change_tooth_count(self):
        c=self.fixtures["spatial_s"]
        a=sample(c,SamplingSettings(3.,.05,3.));b=sample(c,SamplingSettings(3.,.005,1.))
        self.assertEqual(a.teeth,b.teeth);self.assertGreater(len(b.construction),len(a.construction))

    def test_domain_and_reversal(self):
        a,b=self.fixtures["smooth_s"],self.fixtures["different_domain"]
        self.assertAlmostEqual(a.length,b.length,places=6)
        self.assertLess(distance(a.point(a.length*.3),b.point(b.length*.3)),1e-6)
        reverse=self.fixtures["reversed_s"]
        self.assertLess(distance(a.point(a.length*.3),reverse.point(reverse.length*.7)),1e-6)

    def test_parallel_and_opposite_tangents(self):
        u=transport((0.,1.,0.),(1.,0.,0.),(1.,1e-13,0.))
        self.assertLess(distance(u,(0.,1.,0.)),1e-10)
        with self.assertRaises(ValueError):transport((0.,1.,0.),(1.,0.,0.),(-1.,0.,0.))
        self.assertLess(distance(transport((0.,1.,0.),(1.,0.,0.),(-1.,0.,0.),"deterministic"),(0.,1.,0.)),1e-10)

    def test_planar_reference_plane_preserved(self):
        c=self.fixtures["multiple_inflections"];s=sample(c,SamplingSettings(3.))
        f=FrameField(c,s.construction)
        self.assertIsNotNone(f.planar_normal)
        self.assertTrue(all(abs(dot(x.v,f.planar_normal)-1)<1e-10 for x in f.frames))

    def test_closed_and_budget_rejections(self):
        c=self.fixtures["straight"];c.closed=True
        try:
            with self.assertRaisesRegex(ValueError,"Closed"):sample(c,SamplingSettings(3.))
        finally:c.closed=False
        with self.assertRaisesRegex(ValueError,"budget"):sample(c,SamplingSettings(.001,max_samples=3))

    def test_section_cuts_remain_connected_and_manifold(self):
        a=box_coupon(10.);b=sectionalize(a,[0.,1.,3.,5.,10.],2.)
        self.assertTrue(inspect(b)["valid"],inspect(b));self.assertEqual(inspect(b)["components"],1)
        self.assertEqual(set(b.tooth_ids),{0})

    def test_bad_topology_detected(self):
        a=box_coupon(10.);a.triangles.pop();a.face_ids.pop();a.tooth_ids.pop()
        self.assertFalse(inspect(a)["valid"])

    def test_intersections_clearance_and_containment(self):
        a=((0.,0.,0.),(2.,0.,0.),(0.,2.,0.))
        b=((.3,.3,-1.),(.3,.3,1.),(1.,1.,0.))
        self.assertEqual(triangle_distance(a,b),0.)
        c=tuple((x,y,z+3) for x,y,z in a)
        self.assertAlmostEqual(triangle_distance(a,c),3.)
        outer=box_coupon(10.,width=2.,height=2.,name="outer")
        inner=box_coupon(3.,y=.5,z=.5,width=.2,height=.2,name="inner")
        inner.vertices=[(x+1,y,z) for x,y,z in inner.vertices]
        result=validate([outer,inner],0.)
        self.assertTrue(any(c.get("kind")=="shell_containment" for c in result["collisions"]))

    def test_flattening_independent_and_distortion_checked(self):
        plane=Surface("skin",[(0.,0.,0.),(1.,0.,0.),(1.,1.,0.),(0.,1.,0.)],[(0,1,2),(0,2,3)])
        self.assertEqual(develop(plane)["status"],"DEVELOPED")
        # Four triangles meeting at a cone apex have a nonzero angular deficit.
        cone=Surface("cone",[(0.,0.,1.),(1.,0.,0.),(0.,1.,0.),(-1.,0.,0.),(0.,-1.,0.)],[(0,1,2),(0,2,3),(0,3,4),(0,4,1)])
        developed=develop(cone,.0001,segmented=True)
        self.assertEqual(developed["status"],"NONDEVELOPABLE")
        self.assertIsNone(developed["geometry"]);self.assertEqual(len(developed["segmented_facets"]),4)
        self.assertEqual(develop(box_coupon(2.))["status"],"CARRIER_SKIN_REQUIRED")

    def test_placeholder_reference_is_not_accepted(self):
        r=ReferenceAssembly(90.,3.,[box_coupon(90.,name=str(i)) for i in range(3)],{"design":"test_coupon"})
        result=generate(self.fixtures["straight"],r)
        self.assertEqual(result.status,"FAILED");self.assertFalse(result.geometry)
        self.assertIn("provenance",result.diagnostics[0]["message"])


if __name__=="__main__":
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(EngineTests))
    report={"status":"PASS" if result.wasSuccessful() else "FAIL","tests_run":result.testsRun,
            "failures":[str(t)+"\n"+s for t,s in result.failures],"errors":[str(t)+"\n"+s for t,s in result.errors],
            "rhino9_tested":False,"original_zipper_geometry_tested":False,"fixtures":EngineTests.regressions}
    (ROOT/"tests/engine-results.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    sys.exit(0 if result.wasSuccessful() else 1)
