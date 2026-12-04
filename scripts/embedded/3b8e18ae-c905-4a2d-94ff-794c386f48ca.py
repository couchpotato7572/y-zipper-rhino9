"""Shared helpers; embedded into each edited component by tools/port.cjs."""
import math
import Rhino
import Rhino.Geometry as rg
import Grasshopper as gh
from Grasshopper.Kernel.Data import GH_Path


def message(text, error=False):
    level = (gh.Kernel.GH_RuntimeMessageLevel.Error if error
             else gh.Kernel.GH_RuntimeMessageLevel.Warning)
    ghenv.Component.AddRuntimeMessage(level, text)


def tolerance():
    doc = Rhino.RhinoDoc.ActiveDoc
    return max(1e-9, doc.ModelAbsoluteTolerance if doc else 0.001)


def unwrap(value):
    for _ in range(4):
        if value is None or isinstance(value, rg.GeometryBase):
            return value
        if hasattr(value, "Value"):
            value = value.Value
        elif hasattr(value, "Geometry"):
            value = value.Geometry
        else:
            return value
    return value


def branches(tree):
    if tree is None:
        return []
    if hasattr(tree, "BranchCount"):
        return [(tuple(int(i) for i in path.Indices),
                 [unwrap(v) for v in tree.Branch(path)]) for path in tree.Paths]
    if isinstance(tree, rg.GeometryBase):
        return [((0,), [tree])]
    try:
        return [((0,), [unwrap(v) for v in tree])]
    except TypeError:
        return [((0,), [unwrap(tree)])]


def path_of(key):
    # Avoid Python.NET overload ambiguity for GH_Path(int[]).
    import System
    return GH_Path(System.Array[System.Int32](list(key)))


def curve_records(tree):
    records = []
    for key, values in branches(tree):
        for index, curve in enumerate(values):
            # Keep null slots: removing one must not shift the following curve.
            records.append((key, index, len(values), curve))
    return records


def owner(records, key):
    """Resolve an exact branch/item identity before considering broadcasting."""
    exact = [r for r in records if key == r[0] + (r[1],)]
    if len(exact) == 1:
        return exact[0][3]
    exact = [r for r in records if key == r[0] and r[2] == 1]
    if len(exact) == 1:
        return exact[0][3]
    matches = [r for r in records if r[2] == 1 and key[:len(r[0])] == r[0]]
    if matches:
        depth = max(len(r[0]) for r in matches)
        matches = [r for r in matches if len(r[0]) == depth]
        if len(matches) == 1:
            return matches[0][3]
    if len(records) == 1:
        return records[0][3]
    raise ValueError("No unique parent curve for branch {}. Preserve curve paths; "
                     "do not flatten or simplify only one input.".format(key))


def branch_values(tree, key):
    entries = branches(tree)
    exact = [values for path, values in entries if path == key]
    if len(exact) == 1:
        return exact[0]
    prefix = [(path, values) for path, values in entries if key[:len(path)] == path]
    if prefix:
        depth = max(len(path) for path, _ in prefix)
        best = [values for path, values in prefix if len(path) == depth]
        if len(best) == 1:
            return best[0]
    if len(entries) == 1:
        return entries[0][1]
    raise ValueError("No unique parameter branch for {}.".format(key))


def valid_curve(curve):
    if not isinstance(curve, rg.Curve) or not curve.IsValid:
        return False
    length = curve.GetLength()
    return math.isfinite(length) and length > tolerance()


# Inputs: legacy (tree), referenced (tree, optional). Output: a (curve tree).
a = gh.DataTree[rg.Curve]()
manual = branches(referenced)
manual_values = [v for _, values in manual for v in values]
source = manual if manual_values else branches(legacy)
if manual_values and len(manual_values) != 1:
    message("Reference one connected open curve. Join intended pieces in Rhino first.", True)
else:
    for key, values in source:
        path = path_of(key)
        a.EnsurePath(path)
        for value in values:
            curve = unwrap(value)
            if not valid_curve(curve):
                message("Input {} is null, invalid, or shorter than model tolerance.".format(key), True)
                continue
            if curve.IsClosed:
                message("Closed rails are not supported by the original open-ended zipper. "
                        "Use Split at two points and reference an open span.", True)
                continue
            hits = rg.Intersect.Intersection.CurveSelf(curve, tolerance())
            if hits is not None and hits.Count:
                message("Self-intersecting rail: split it into a simple open span.", True)
                continue
            has_kink, _ = curve.GetNextDiscontinuity(
                rg.Continuity.G1_continuous, curve.Domain.T0, curve.Domain.T1)
            if has_kink:
                message("Rail has tangent discontinuities. Fillet sharp corners if the sweep fails.")
            copy = curve.DuplicateCurve()
            copy.Domain = rg.Interval(0.0, 1.0)
            a.Add(copy, path)
