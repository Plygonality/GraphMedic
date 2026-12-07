# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## Unreleased

## 0.2.0 - 2026-12-07

### Added

- Blender node registry in `src/graphmedic/data/node-registry.json`. A released entry applies from its `(major, minor)`. An experimental entry sets `expected` and is not treated as released.
- Blender 5.3 geometry and shader nodes named in the 5.3 release notes. Socket names and ids were taken from `node_declare` on `blender-v5.3-release`, including Grid Solve Poisson (`GeometryNodeGridSolvePoisson`), Set Point Cloud Type (`GeometryNodePointsSetType`), and the Bone Info envelope outputs.
- Nodes still on `main`, marked experimental and expected in 5.4: Get Bone Names (`GeometryNodeGetBoneNames`, commit `45528f6905`), Delaunay Triangulation, Grease Pencil Material Info, and OpenPBR BSDF (`ShaderNodeBsdfOpenPBR`). Deactivate Voxels keeps its 5.3 sockets, and Set Background Value is experimental for 5.4. Blender 5.4 is alpha until 3 February 2027.
- Lint results include `recognition`. A registered node outside its span is listed under `unknown_nodes`. An experimental node at its expected version is listed under `experimental_nodes` and is not unknown. Neither list is a rule finding. The 21 catalog rules stay pinned to Blender 4.5.14.

### Not included

- Bone Info `Parent Name`. The output is in `node_geo_bone_info.cc` on `main`. It is not in `blender-v5.3-release`, and the 5.4 geometry notes do not name it.
- MaterialX `open_pbr_surface`, Houdini `mtlxopen_pbr_surface`, and the Unreal Engine 5.9 Concave Hull node. GraphMedic does not read those hosts. `pcg-as-code` stays unsupported. OpenPBR is registered only as the Blender shader node.

## 0.1.0 - 2026-10-29

First offline release.

### Added

- Lint `blender.geometry_nodes.capture` v1 and, read-only, `nodebridge.graph` v1.
- Twenty-one rules with stable ids, severity, and confidence (`PROVEN`, `HIGH_CONFIDENCE`, `HEURISTIC`): `GM-STRUCT-001` through `GM-STRUCT-012`, `GM-DOMAIN-001` through `GM-DOMAIN-004`, `GM-GEO-013`, and `GM-PERF-002` through `GM-PERF-005`.
- Coverage counts for `PASS`, `FAIL`, `NOT_APPLICABLE`, and `NOT_EVALUATED`.
- Text, canonical JSON, SARIF 2.1.0, and a self-contained HTML summary.
- CLI: `lint`, `rules`, `list-rules`, `explain`, `validate-config`, `doctor`, `demo`.
- Exit codes 0, 1, 2, 3, and 4, as documented in the README.
- Project config for budgets, nesting depth, limits, rule selection, and justified suppressions.
- Verified Blender 4.5.14 LTS fixture (`fixtures/blender/valid_scatter.json`, hash `62c1db4208e8`) plus broken and inefficient variants.
- Catalog checks apply only when the host version is exactly 4.5.14. Other versions stay structurally lintable and mark catalog rules `NOT_EVALUATED`.
- `gn-as-code`, `hda-as-code`, `pcg-as-code`, `shader-as-code`, and `nodebridge.semantic` are explicit unsupported formats.
