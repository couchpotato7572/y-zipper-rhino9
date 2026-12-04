# Testing

**Actual Rhino 9 tests: NOT RUN.** No Rhino installation was found. No spline geometry, UI, export, or speed results are claimed.

## Executed offline

- Original and candidate archive lossless uncompressed roundtrips.
- All 71 root/cluster archives: counts, indices, source links, source counts, unique instance IDs, and group memberships.
- 43 core geometry operator containers unchanged.
- No serialized Telepathy objects remain.
- Python 3.14: 14 policy/syntax tests covering sparse paths, ambiguous equal-length inputs, empty trees, singleton broadcasting, null-slot identity, and parameter pairing.

See `offline-results.json`. These checks do not load GH_IO.dll, Grasshopper, RhinoCommon, or the Rhino geometry engine.

## Rhino runner

Install retained plugins, start Grasshopper in Rhino 9, and run `rhino9_regression.py` in **ScriptEditor → Python 3**, in a disposable model. The runner refuses a different Rhino major version. It loads the actual modified definition and locks bake/window components. It records runtime messages, nonempty outputs, invalid geometry and solid Brep counts, initial/repeated solve times, count stability, and input rejection. It writes `rhino9-results.json` and `spline-fixtures.3dm`.

| Fixture | Check | Current result |
| --- | --- | --- |
| Planar cubic | Full generation | NOT RUN |
| Reversed cubic | Direction | NOT RUN |
| Cubic domain `[12.5,83.75]` | Domain handling | NOT RUN |
| Rational cubic NURBS | Non-unit weights | NOT RUN |
| Spatial cubic | 3D geometry limits | NOT RUN |
| Kinked open curve | Diagnostic | NOT RUN |
| Closed circle | Clear rejection, no stale output | NOT RUN |
| Zero-length curve | Clear rejection, no stale output | NOT RUN |

The runner itself is unverified until executed in Rhino 9. Record load/compile failures as failures. Even passing automated counts require visual review.

## Manual acceptance still required

Reference real Rhino curves with Set one Curve; edit control points; reverse direction; change pitch/width; clear input and exercise the legacy workflow. Check shape, tooth spacing, clearances, and stale geometry across repeated recomputes. Exercise Human UI dragging, quick clicks, sliders, expanders, and Generate/Save. Compare original presets in Rhino 8 against Rhino 9. Deliberately bake and validate STL/3MF/STEP exports as applicable. Record Rhino build, .NET version, OS, plugin versions, units/tolerance, screenshots, and unresolved messages before calling this a working Rhino 9 release.
