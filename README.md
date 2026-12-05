# Y-Zipper Design Tool — Rhino 9 migration candidate

An incremental sectional-engine experiment is available in **`Y-zippers-sectional.gh`** and `zipper_engine/`. Read [its status, architecture, and blockers](docs/SECTIONAL_ENGINE.md). It requires a genuine original-design reference assembly; that asset is not bundled. The legacy definition below remains unchanged for comparison.

**Modified project; NOT tested in Rhino 9. This is not a verified working Rhino 9 release.**

Changes are embedded in the actual **Y-zippers.gh**. `original/Y-zippers.gh` and `original/README.md` preserve upstream. All four reference images and the MIT license are retained. See [port details](docs/PORT_REPORT.md) and [test status](tests/TESTING.md).

## Installation

1. Extract the complete folder. Use **Rhino 9 on Windows, bundled Grasshopper 1, and Python 3 script components**. Grasshopper 2 is not the target.
2. Install **Human UI, Pufferfish, Sasquatch, LunchBox, Human, EleFront, and Anemone**. Actual usage and saved versions are in [dependencies.json](dependencies.json). These binaries are not bundled and were not runtime-tested here. Telepathy has been removed as a dependency.
3. Review [Human UI's maintainer discussion](https://discourse.mcneel.com/t/new-humanui-for-rhino-8-wip-for-testing/219339). The `0.8.11-beta.1` test build addresses reported .NET 10 dragging and Value Listener faults; it is a test candidate, not verification of this definition. Avoid duplicate plugin versions. No .NET Framework fallback is required by this patch.
4. Open **Y-zippers.gh** and resolve any missing-plugin dialogs. Both `Open Human UI` toggles are saved as **False**; enable them after checking the installed Human UI build.

## Reference a drawn curve

1. Draw one open spline or NURBS curve. Use model tolerance small relative to tooth pitch and zipper width.
2. Find **INPUT - Rhino rail**, a standard Curve parameter near canvas coordinates `(600,450)`.
3. Right-click → **Set one Curve** → select the Rhino curve. It overrides both original guide senders. Rhino curve edits should expire the downstream graph automatically.
4. Adjust the original controls. Check runtime messages before baking. Short rails, collapsed chords, and ambiguous tree paths receive diagnostics.
5. **Clear values** on the parameter to return to the original Human UI preset/section workflow. Native referenced-curve mode computes directly; legacy Generate controls retain their original role for legacy input.

Direction is preserved; reverse the Rhino curve to change it. Geometry is duplicated before domains or directions are changed. Closed and self-intersecting rails are rejected explicitly. Sharp corners warn because the original sweeps/unrolls may require tangent continuity. Arbitrary valid 3D curves can still exceed the original construction's geometric limits.

## Verification / development

- `node tests/archive_integrity.cjs` checks archive structure and preserved geometry nodes.
- `python tests/test_tree_policy.py` checks data-tree policy and script syntax.
- `node tools/port.cjs` rebuilds the modified definition from the preserved original; `node tools/inventory.cjs` refreshes the inventory.
- In Rhino 9 **ScriptEditor, Python 3**, run `tests/rhino9_regression.py` in a disposable model. It loads this actual definition, generates multiple spline fixtures, and records messages, output counts, invalid geometry, and timings. The runner itself remains unverified until executed there.

**Rhino 9 was not installed in the available environment. There are no actual Rhino 9 spline, UI, bake/export, or speed results.** Offline checks cannot establish Rhino compatibility or manufacturing fitness. [MIT license](LICENSE), original copyright retained; new source uses the same license.
