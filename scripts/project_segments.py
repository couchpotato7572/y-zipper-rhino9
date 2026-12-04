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
