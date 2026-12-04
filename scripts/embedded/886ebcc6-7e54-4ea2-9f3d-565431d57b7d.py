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


# Inputs x/y: start/end LENGTH trees; z: parent curve tree. Output a: GH_Curve tree.
# Retains the original {group;curve-index} output contract.
a = gh.DataTree[gh.Kernel.Types.GH_Curve]()
for key, curves in branches(z):
    try:
        starts, ends = branch_values(x, key), branch_values(y, key)
        if len(starts) != len(ends):
            raise ValueError("Start/end length counts differ; no segments were discarded.")
        for curve_index, curve in enumerate(curves):
            path = path_of((key[0], curve_index))
            a.EnsurePath(path)
            if not valid_curve(curve):
                raise ValueError("Invalid parent curve.")
            total = curve.GetLength()
            pieces = []
            for start, end in zip(starts, ends):
                start, end = float(start), float(end)
                if not math.isfinite(start) or not math.isfinite(end):
                    raise ValueError("Lengths must be finite.")
                if min(start, end) < -tolerance() or max(start, end) > total + tolerance():
                    raise ValueError("Trim length is outside the parent curve.")
                start, end = max(0.0, min(total, start)), max(0.0, min(total, end))
                if abs(end-start) <= tolerance():
                    raise ValueError("Trim interval is shorter than model tolerance.")
                # Direct length inversion avoids PointAtLength -> ClosestPoint
                # selecting another span near an endpoint or a self-near curve.
                lo, hi = min(start, end), max(start, end)
                ok0, t0 = (True, curve.Domain.T0) if lo == 0 else curve.LengthParameter(lo)
                ok1, t1 = (True, curve.Domain.T1) if hi == total else curve.LengthParameter(hi)
                if not ok0 or not ok1:
                    raise ValueError("Length-to-parameter inversion failed.")
                piece = curve.Trim(t0, t1)
                if not valid_curve(piece):
                    raise ValueError("Curve trim failed.")
                if end < start:
                    piece.Reverse()
                pieces.append(gh.Kernel.Types.GH_Curve(piece))
            a.AddRange(pieces, path)
    except (ValueError, TypeError) as error:
        message("Trim {}: {}".format(key, error), True)
