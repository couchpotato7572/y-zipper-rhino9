# Inputs: curve (tree), segments (tree). Output: a (same paths as segments).
a = gh.DataTree[rg.Curve]()
parents = curve_records(curve)
for key, values in branches(segments):
    path = path_of(key)
    a.EnsurePath(path)
    try:
        parent = owner(parents, key)
        if not valid_curve(parent):
            raise ValueError("Missing or invalid parent curve.")
        for index, segment in enumerate(values):
            if not valid_curve(segment):
                raise ValueError("Invalid segment {}.".format(index))
            copy = segment.DuplicateCurve()
            midpoint = copy.PointAt(copy.Domain.Mid)
            ok, parameter = parent.ClosestPoint(midpoint)
            if not ok:
                raise ValueError("Closest-point projection failed.")
            # Tangent comparison also works across a closed parent seam.
            if copy.TangentAt(copy.Domain.Mid) * parent.TangentAt(parameter) < 0:
                copy.Reverse()
            a.Add(copy, path)
    except (ValueError, TypeError) as error:
        message("Direction {}: {}".format(key, error), True)
