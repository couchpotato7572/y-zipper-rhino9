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


# Inputs: guides (tree), edges (tree), counts (tree). Output: a (curve tree).
# Preserve the original algorithm: sample the GUIDE, project onto each swept
# edge, then connect consecutive projected points with straight tooth chords.
# The smooth guide itself is never replaced by a polyline.
a = gh.DataTree[rg.Curve]()
guide_records = curve_records(guides)
samples = {}
for key, edge_values in branches(edges):
    try:
        guide = owner(guide_records, key)
        values = branch_values(counts, key)
        count_value = float(values[0]) if len(values) == 1 else float("nan")
        if not math.isfinite(count_value) or count_value < 1 or count_value > 10000:
            raise ValueError("Segment count must be between 1 and 10000; increase rail length "
                             "or reduce tooth pitch if the count is zero.")
        count = max(1, int(round(count_value)))
        if not valid_curve(guide) or guide.IsClosed:
            raise ValueError("A valid open guide curve is required.")
        cache_key = (id(guide), count)
        if cache_key not in samples:
            ts = guide.DivideByCount(count, True)
            if ts is None or len(ts) < 2:
                raise ValueError("Guide division returned fewer than two points.")
            samples[cache_key] = [guide.PointAt(t) for t in ts]
        for edge_index, edge in enumerate(edge_values):
            output_path = path_of(key + (edge_index,))
            a.EnsurePath(output_path)
            if not valid_curve(edge):
                message("Invalid swept edge at {} item {}.".format(key, edge_index), True)
                continue
            points = []
            for point in samples[cache_key]:
                ok, parameter = edge.ClosestPoint(point)
                if not ok:
                    raise ValueError("Projection onto swept edge failed.")
                points.append(edge.PointAt(parameter))
            # Reject a complete branch instead of silently shifting tooth indices.
            if any(points[i].DistanceTo(points[i+1]) <= tolerance()
                   for i in range(len(points)-1)):
                message("Collapsed tooth chord at {} item {}. Reduce segment count, "
                        "increase bend radius, or check sweep edges.".format(key, edge_index), True)
                continue
            a.AddRange([rg.LineCurve(points[i], points[i+1])
                        for i in range(len(points)-1)], output_path)
    except (ValueError, TypeError) as error:
        message("Segmentation {}: {}".format(key, error), True)
