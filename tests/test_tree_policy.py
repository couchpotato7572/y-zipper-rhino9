"""Pure Python regression tests. These do not load Rhino or test geometry."""
import ast
import pathlib
import json
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
module = ast.parse((ROOT / "scripts/common.py").read_text(encoding="utf-8"))
functions = [node for node in module.body if isinstance(node, ast.FunctionDef)
             and node.name in ("owner", "branch_values", "curve_records")]
policy = {"branches": lambda tree: tree or []}
exec(compile(ast.Module(body=functions, type_ignores=[]), "common.py", "exec"), policy)
owner, values, records = (policy[name] for name in ("owner", "branch_values", "curve_records"))


class TreePolicyTests(unittest.TestCase):
    def test_exact_item_in_multicurve_branch(self):
        curves = records([((3, 7), ["left", "right"])])
        self.assertEqual(owner(curves, (3, 7, 1)), "right")

    def test_exact_sparse_singleton_path(self):
        self.assertEqual(owner(records([((8, 2), ["a"]), ((11,), ["b"])]), (11,)), "b")

    def test_longest_singleton_prefix(self):
        curves = records([((3,), ["outer"]), ((3, 7), ["inner"])])
        self.assertEqual(owner(curves, (3, 7, 2)), "inner")

    def test_single_curve_broadcast(self):
        self.assertEqual(owner(records([((9,), ["only"])]), (5, 4, 3)), "only")

    def test_ambiguous_curve_rejected(self):
        with self.assertRaises(ValueError):
            owner(records([((4,), ["a", "b"])]), (7,))

    def test_equal_counts_do_not_imply_correspondence(self):
        with self.assertRaises(ValueError):
            owner(records([((2,), ["a"]), ((8,), ["b"])]), (12,))

    def test_null_does_not_shift_item_identity(self):
        curves = records([((4,), [None, "second"])])
        self.assertIsNone(owner(curves, (4, 0)))
        self.assertEqual(owner(curves, (4, 1)), "second")

    def test_empty_curve_tree_rejected(self):
        with self.assertRaises(ValueError):
            owner([], (0,))

    def test_exact_parameter_branch(self):
        self.assertEqual(values([((2,), [1]), ((9,), [2, 3])], (9,)), [2, 3])

    def test_longest_parameter_prefix(self):
        self.assertEqual(values([((2,), [1]), ((2, 4), [9])], (2, 4, 7)), [9])

    def test_single_parameter_branch_broadcast(self):
        self.assertEqual(values([((0,), [5])], (12,)), [5])

    def test_missing_parameter_branch_rejected(self):
        with self.assertRaises(ValueError):
            values([((3,), [1]), ((8,), [2])], (10,))

    def test_invalid_slot_preserves_branch_length(self):
        self.assertEqual(records([((0,), [None, "b"])])[1][:3], ((0,), 1, 2))

    def test_edited_and_embedded_python_syntax(self):
        paths = list((ROOT / "scripts").rglob("*.py"))
        self.assertGreater(len(paths), 20)
        for path in paths:
            with self.subTest(path=path.name):
                ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TreePolicyTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    (ROOT / "tests/policy-results.json").write_text(json.dumps({
        "status": "PASS" if result.wasSuccessful() else "FAIL",
        "scope": "PURE_DATA_POLICY_AND_SOURCE_SYNTAX_ONLY",
        "tests_run": result.testsRun, "failures": len(result.failures),
        "errors": len(result.errors), "python": sys.version,
        "rhino_loaded": False, "geometry_engine_loaded": False
    }, indent=2) + "\n", encoding="utf-8")
    sys.exit(0 if result.wasSuccessful() else 1)
