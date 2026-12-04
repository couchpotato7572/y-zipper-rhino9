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
