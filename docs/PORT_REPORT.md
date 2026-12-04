# Port report — unverified candidate

## Inspection and preserved workflow

Upstream has eight files and no external source tree or tests. `Y-zippers.gh` was saved with Grasshopper **8.20.25157.13001**. Inspection found **1,033 top-level objects, 28 top-level clusters, 70 nested cluster documents in total, and 18 scripts**: 17 Python 3 and one C#. Every nested archive was parsed. The PNGs are preset icons, not geometry regression evidence.

The workflow builds/adjusts line, arc, spiral, and section presets in Human UI; orients sections relative to prior geometry; references saved sections named `1`–`6` on `Default`; joins rails; sweeps polygonal sections; selects longitudinal edges by relative length; samples the guide and projects onto those edges; creates tooth chords; then uses scaling, construction planes, unrolling, arc coordinates, trimming, offsets, lofts, booleans, and fillets to construct zipper parts.

The single C# script implements persistent two-button selection; no Rhino 8-specific API was identified there. Existing native component IDs were preserved outside the changes listed below. **43 core geometry operator containers are byte-identical** across root and nested definitions, including sweeps, unroll, offsets, lofts, extrusion, booleans, caps, rebuild, and variable fillets. This preserves their configuration, but does not prove identical resulting geometry after input changes.

## Changes embedded in Y-zippers.gh

| Area | Change |
| --- | --- |
| Rhino input | Added native `INPUT - Rhino rail`; duplicates, validates, and reparameterizes one open curve. Empty input uses legacy guide sources. Direction and control geometry are retained. |
| Polyline error | Replaced both divide/project/polyline/explode routes with explicit guide sampling, per-edge projection, and consecutive LineCurve chords. The smooth guide remains a curve; tooth chords retain the original design's discretization. Invalid/duplicate projected points receive a diagnostic. |
| List/tree error | Replaced both scripts' strict curve-count/branch-count equality with path/item matching. Sparse paths and null positions remain meaningful; singleton broadcasting is explicit; ambiguous matches report errors. |
| Direction | Uses duplicated segments and local tangent comparison; removes the fixed `0.001` maximum projection distance and repeated endpoint projections. |
| Length coordinates | Both scripts accept parent-curve trees and keep paths; no truncation to the shorter list. |
| Trimming | Uses `LengthParameter` directly instead of PointAtLength followed by ClosestPoint; checks endpoints, finite lengths, bounds, and reversed spans. Retains absolute-length semantics and the original `{group;curve-index}` output contract. |
| Shared state | Duplicates the long/short curves before the original orientation script reverses them. |
| Transport | Replaced 345 explicitly wired Telepathy parameters, including nested clusters, with the native generic-data Relay type already used in the file. Two other senders became input validators. Source links/nicknames are retained. |
| Archive hygiene | Removed nine pre-existing dangling source references, 13 stale group memberships, and seven dead components from the replaced segmentation paths. |
| UI launch | Both original windows default to False. Original UI construction and controls remain. |

The actual uncompressed original archive roundtrips byte-for-byte through the included typed GH_IO reader/writer. Opaque geometry payloads are preserved. This is file-structure evidence; **GH_DocumentIO loading still requires Rhino testing**.

## Compatibility and dependency limits

The original README omits Pufferfish, Sasquatch, LunchBox, Human, EleFront, Anemone, and Telepathy. Telepathy is no longer required; the other seven plugin families remain. `inventory.json` contains recursive usage and archived version metadata. Saved versions are not verified Rhino 9 version pins. No retained plugin binary was available for a compatibility scan.

McNeel documents .NET 10 as Rhino 9's default and provides `compat.exe`. Human UI's maintainer thread documents modernized builds and a `0.8.11-beta.1` test build for dragging/Value Listener issues. Testing that maintained interface is a smaller change than rewriting its 129 serialized objects. This project has not certified that build or another Human UI build on Rhino 9.

Closed rails are rejected with an explanation because the original geometry is open-ended; closed-loop construction was not added. Self-intersections are rejected and tangent breaks warn. Tight radii, section overlap, non-developable sweeps, and failing fillets/unrolls can remain limitations of the preserved geometry. Further replacement of a retained plugin is outstanding if it fails on the target Rhino 9 build.

Potential performance benefits are fewer projections, per-solution guide-sample reuse, fewer components, and reduced trimming logs. **No benchmark or measured speedup is claimed.**

## Actual evidence and outstanding acceptance

The modified file has **1,027 top-level objects and 22 scripts**. Offline checks found no unresolved wires or duplicate instance IDs across 71 root/cluster archives. Fourteen Python policy/syntax tests pass. Rhino 9 load/recompute, multiple actual spline runs, UI interaction, preset comparison against Rhino 8, geometry screenshots, bake/export, and performance timing are **not run**.

Full acceptance requires those Rhino 9 checks, visual tooth alignment/clearance review, and exact Rhino/plugin version records. The supplied Rhino test runner is diagnostic and itself unrun; automated counts do not replace shape or fabrication review.

## Primary references

- [Upstream](https://github.com/Imran2205/y-zipper-design-tool), commit `67f1fd30c1f0aa750f590a577ded87650d06a6b6`.
- [McNeel .NET migration guide](https://developer.rhino3d.com/en/guides/rhinocommon/moving-to-dotnet-core/).
- [Human UI maintainer's test builds](https://discourse.mcneel.com/t/new-humanui-for-rhino-8-wip-for-testing/219339).
- [GH_IO types](https://developer.rhino3d.com/api/grasshopper/html/T_GH_IO_Types_GH_Types.htm).
- [RhinoCommon Curve API](https://developer.rhino3d.com/api/rhinocommon/type/rhino.geometry.curve/).
- [Grasshopper GH_DocumentIO](https://developer.rhino3d.com/api/grasshopper/html/T_Grasshopper_Kernel_GH_DocumentIO.htm).
