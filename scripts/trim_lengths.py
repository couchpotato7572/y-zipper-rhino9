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
