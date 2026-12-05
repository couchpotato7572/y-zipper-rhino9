import json
import math
import pathlib
import sys
import unittest
from types import SimpleNamespace

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from engine_fixtures import fixtures,box_coupon
from zipper_engine.topology import Surface,inspect
from zipper_engine.sampling import sample,SamplingSettings
from zipper_engine.frames import FrameField
from zipper_engine.assembly import regularity,generate
from zipper_engine.reference import ReferenceAssembly
from zipper_engine.collision import validate
from zipper_engine.flatten import develop


class LimitTests(unittest.TestCase):
    def test_full_pipeline_identity_test_double(self):
        class NumericalReference(ReferenceAssembly):
            def validate(self,tolerance):
                assert self.provenance["design"]=="NUMERICAL_TEST_DOUBLE_NOT_ZIPPER"
        c=fixtures()["straight"]
        reference=NumericalReference(c.length,3.,[box_coupon(c.length,y=i*.4,name=str(i)) for i in range(3)],
                                     {"design":"NUMERICAL_TEST_DOUBLE_NOT_ZIPPER"})
        result=generate(c,reference)
        self.assertEqual(result.status,"VALIDATED_MESH",result.diagnostics)
        self.assertEqual(result.metrics["connected_components"],3)
        self.assertTrue(result.metrics["collision_check_complete"])

    def test_inversion_is_rejected_even_if_length_strain_limit_disabled(self):
        class NumericalReference(ReferenceAssembly):
            def validate(self,tolerance):
                assert self.provenance["design"]=="NUMERICAL_TEST_DOUBLE_NOT_ZIPPER"
        c=fixtures()["tight_bend"]
        reference=NumericalReference(c.length,c.length/4,[box_coupon(c.length,y=8+i*.4,name=str(i)) for i in range(3)],
                                     {"design":"NUMERICAL_TEST_DOUBLE_NOT_ZIPPER"})
        result=generate(c,reference,max_strain=100.,pair_budget=20000)
        self.assertEqual(result.status,"PARTIAL_OR_INVALID")
        self.assertTrue(any(d["stage"]=="section_regularity" for d in result.diagnostics))

    def test_curve_error_names_physical_station(self):
        cusp=SimpleNamespace(length=10.,closed=False,point=lambda s:(s,0.,0.),tangent=lambda s:(0.,0.,0.) if s==3 else (1.,0.,0.))
        with self.assertRaisesRegex(ValueError,"physical station 3"):
            sample(cusp,SamplingSettings(3.))

    def test_fold_risk(self):
        c=fixtures()["tight_bend"];s=sample(c,SamplingSettings(3.));f=FrameField(c,s.construction)
        ratio,indices=regularity(f,8.)
        self.assertGreater(ratio,1.9);self.assertTrue(indices)

    def test_unused_vertex_and_duplicate_identity(self):
        s=box_coupon(3.);s.vertices.append((1.,2.,3.));s.vertex_ids.append(("unused",))
        self.assertFalse(inspect(s)["valid"])
        s=box_coupon(3.);s.face_ids[1]=s.face_ids[0]
        self.assertFalse(inspect(s)["valid"])

    def test_work_budget_incomplete(self):
        r=validate([box_coupon(3.),box_coupon(3.,y=.5,name="b")],0.,pair_budget=0)
        self.assertFalse(r["complete"])
        self.assertIn("budget",r["reason"])

    def test_developable_cylinder_needs_seam(self):
        n=8
        v=[(math.cos(2*math.pi*i/n),math.sin(2*math.pi*i/n),z) for z in (0.,1.) for i in range(n)]
        f=[]
        for i in range(n):
            j=(i+1)%n;f.extend([(i,j,n+j),(i,n+j,n+i)])
        result=develop(Surface("cylinder_skin",v,f),.001)
        self.assertEqual(result["status"],"CUT_REQUIRED")
        self.assertIsNone(result["geometry"])
        self.assertLess(result["maximum_interior_angle_deficit"],1e-5)


if __name__=="__main__":
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(LimitTests))
    (ROOT/"tests/engine-targeted-results.json").write_text(json.dumps({"status":"PASS" if result.wasSuccessful() else "FAIL", "tests_run":result.testsRun,"failures":[str(t)+"\n"+s for t,s in result.failures],"errors":[str(t)+"\n"+s for t,s in result.errors],"rhino9_tested":False},indent=2),encoding="utf-8")
    sys.exit(not result.wasSuccessful())
