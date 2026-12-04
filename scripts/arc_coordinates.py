# Inputs: x (parent curve tree), y (point tree). Output: a (length tree).
a = gh.DataTree[float]()
parents = curve_records(x)
for key, values in branches(y):
    path = path_of(key)
    a.EnsurePath(path)
    try:
        curve = owner(parents, key)
        if not valid_curve(curve):
            raise ValueError("Missing or invalid parent curve.")
        lengths = []
        for point in values:
            ok, t = curve.ClosestPoint(point)
            if not ok:
                raise ValueError("Point projection failed.")
            lengths.append(0.0 if t <= curve.Domain.T0 else
                           curve.GetLength(rg.Interval(curve.Domain.T0, t)))
        a.AddRange(lengths, path)
    except (ValueError, TypeError) as error:
        message("Arc coordinates {}: {}".format(key, error), True)
