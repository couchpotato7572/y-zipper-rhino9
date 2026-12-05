# Sectional engine: experimental, acceptance blocked

This is an incremental engine implementation, **not a demonstrated repair of the pictured zipper**. The old `Y-zippers.gh` and original MIT baseline remain intact. The separate `Y-zippers-sectional.gh` is a four-object Grasshopper entry point. It has not been opened in Rhino 9 here.

## Failure mechanisms verified against source

- `scripts/project_segments.py` projects onto complete edge curves with `ClosestPoint`. A nearby return span can become the nearest point on complex geometry; parameter order/physical station identity is not protected.
- `scripts/trim_lengths.py` constructs paths from only `key[0]` and the curve index. Distinct nested branch identities can collapse into the same output branch. Changing this alone would also require updating downstream fixed-depth Path Mappers.
- Original object 396 creates frames with `Plane 3Pt` from short chord endpoints and a midpoint between neighboring rails. Nearly collinear points are an unstable basis. Objects 392/393/401/402/405 pair branches by fixed positional permutations; longitudinal-edge selection is based on edge length. Neither provides persistent feature identity.
- The original main output really does depend on flattening. Verified dependency: `1024 Solid Union ← 625 Merge ← 634 Relay ← 557 Extrude ← 633 Boundary Surfaces ← 536 Loft ← 535 Curve ← 556 Cluster ← 552 Remote Sender ← 733 Python ← 497 Dispatch ← 498 Relay ← 577 Deconstruct Brep ← 493 Deconstruct Brep ← 510 Move ← 492 Unroll Brep`.

These are source-level failure mechanisms. The screenshots alone cannot establish which one occurred in the user's particular curve. A separated flat-pattern preview can also be intentional. The exact failing .3dm/.gh and control settings have not been supplied.

## Implemented architecture

| Module | Responsibility |
| --- | --- |
| `zipper_engine/curves.py` | Rational B-spline reference evaluator and adaptive numerical arc-length inversion for non-Rhino tests. |
| `zipper_engine/sampling.py` | Physical pitch stations separate from adaptive construction stations; midpoint/quarter-point deviation, tangent rotation, transport-integration error, budgets, and knot-span break support. |
| `zipper_engine/frames.py`, `math3d.py` | Shortest-rotation parallel transport, planar normal consistency, orthonormal frames, inflections, near-parallel tangents, explicit opposite-tangent ambiguity. |
| `zipper_engine/reference.py` | Audited original-design geometry input. No synthetic zipper/tooth fallback. |
| `zipper_engine/topology.py` | Conforming section cuts with shared indexed vertices, stable source-face and station identities, inherited tooth-cell identifiers, edge incidence/winding/manifold/connectivity checks. |
| `zipper_engine/assembly.py` | Maps the original reference surface sectionally through one frame field; measures edge strain and labels incomplete/invalid geometry. No union of independent tooth solids. |
| `zipper_engine/collision.py` | Triangle intersection/clearance, self-intersections excluding shared features, shell containment, AABB pruning, explicit incomplete status on work-budget exhaustion. |
| `zipper_engine/flatten.py` | Independent sheet development with edge and cycle-closure errors; refuses stretched/non-developable output; optional seam-requiring facet patterns. Closed solid shells require a carrier skin. |
| `zipper_engine/rhino_adapter.py` | Native Rhino arc lengths and span domains, mesh output, and optional Brep conversion with explicit failure. |
| `scripts/sectional_component.py` | Grasshopper adapter; units check, three outputs (spatial meshes, patterns, diagnostics), no dependency from spatial generation to flattening. |
| `scripts/capture_reference.py` | Captures three actual, connected, known-good original zipper components from Rhino. It does not invent their profiles. |

## Preserving the original zipper

The new numerical engine **does not yet contain a verified procedural reconstruction of the original tooth profiles**. It consumes a mesh captured from actual original geometry. This avoids pretending that triangular tabs or a generic tooth are the original design. Reference faces are cut at longitudinal stations and mapped while preserving their indexed connectivity. Profile-section dimensions are preserved; longitudinal bending strain is measured and results exceeding the configured limit are rejected as invalid/partial.

Consequences: a validated original master is required; its physical pitch and total length are fixed. A different rail length or tooth dimension requires another original master. Cell IDs track longitudinal pitch intervals, but correspondence to the original tool's semantic tooth features still needs visual verification. The captured reference is a mesh approximation with its own meshing tolerance. An equivalent original-profile generator, rigid-tooth/flexible-carrier behavior, automatic master generation, and live reuse of all legacy UI controls are **not completed**.

There is intentionally no bundled `reference.json` fabricated from test coupons. Without a genuine master the Grasshopper adapter reports a missing-reference error and emits no zipper. Coupon meshes in the tests validate numerical/topological machinery only and are prohibited as production reference assets.

## Test evidence

`tests/engine-results.json` records actual Python numerical tests and per-fixture metrics. `generated_zipper_teeth` is null because no original-design master was available. Coupon connectivity, invalid faces, clearance/collision work, frame continuity, sampled deviation, and timings are labeled as coupon/numerical results. `tests/rhino9-sectional-results.json` records Rhino testing as NOT_RUN.

The executed suite comprises 11 main engine tests across 15 numerical fixtures plus 7 targeted limit/pipeline tests. The latter include a clearly labeled numerical test double for straight-identity assembly and a fold/inversion that must fail even with the edge-strain limit disabled; production master validation remains mandatory. All 15 fixture runs retained three connected coupon components with zero invalid coupon faces and zero frame discontinuities. Six coupon collision checks exhausted their 200,000-work test budget: multiple inflections, planar loop, helix, spatial loop, changing torsion, and complex spatial spline. Rapid curvature produced coupon collisions. These are explicit unresolved limits; they are not accepted zipper results. Coupon run times ranged approximately 1–42 seconds; this is not evidence of an original-tool speedup. `tests/engine-summary.json` summarizes the recorded failures and blockers.

The targeted cylinder test initially exposed a distinction between intrinsic non-developability and a developable surface needing a seam. Angle deficit and closure conflicts are now reported separately (`NONDEVELOPABLE` versus `CUT_REQUIRED`), and both reject a forced stretched pattern. Flat-pattern overlap checking also has an explicit incomplete result.

The tests caught an endpoint slab-index error in the first section cutter; it was corrected. They also test rejection of closed input and ambiguous antiparallel tangents, missing provenance, non-manifold topology, containment, and non-developable flattening. Native Grasshopper instantiation and RhinoCommon conversions are unrun.

## Testing in Rhino 9

1. Keep the whole project folder together. Obtain a known-good **straight, fully assembled** original zipper and verify its tooth geometry and all three connected components. The pictures and .gh archive are not such a master asset.
2. In Rhino 9 Python 3 ScriptEditor, run `scripts/capture_reference.py`. Select exactly three original components and define the canonical rail axis and section +Y direction. Enter the actual physical station pitch. The length must be an integral number of pitches. Connectivity and geometry checks must pass; the script writes `reference.json`.
3. First test the straight identity case and compare generated geometry against the original Breps. Audit the captured mesh tolerance, tooth cells, handedness, clearances, and units. This audit is not automatically proven by a checksum.
4. Open `Y-zippers-sectional.gh` from this folder. Reference one open Rhino curve of the same physical length. The JSON panel controls tolerance, maximum construction step, clearance, strain limit, and optional flattening. Inspect the diagnostic output; `PARTIAL_OR_INVALID` must not be used as a completed zipper.
5. Run `tests/rhino9_sectional_regression.py` in Rhino 9. It converts the fixture suite to real Rhino NURBS, keeps the reference's physical dimensions, records native mesh/Brep conversion failures, and writes the host results. It scales the **fixture input rails**, not the zipper master, to the master length.
6. Test real curve edits, parameter changes, and printing/export. The original interface remains in the legacy definition. The new entry point does not yet retarget its complete slider interface.

## Explicit limitations

Closed-loop holonomy/seam assembly is unsupported. Construction deviation is checked at adaptive quarter/midpoints, not a formal global Hausdorff bound on arbitrary high-frequency curves. Extremely sharp bends/cusps can exhaust sampling limits or exceed permitted strain. Collision work has a budget and incomplete checks never count as valid generation. Unrolling a closed solid is not sheet development; carrier midsurfaces and manufacturable seam/kerf design remain separate work. No claim of arbitrary spline support or completed Rhino 9 acceptance is made.
