"""Versioned node registry. New nodes are recognised. They are not findings."""

import json
from pathlib import Path

from graphmedic.config import Config
from graphmedic.lint import lint_file
from graphmedic.registry import load_registry, validate_registry

ROOT = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "registry"


def test_registry_is_well_formed_and_ids_are_unique():
    problems = validate_registry()
    assert problems == []
    registry = load_registry()
    assert len({node.id for node in registry.nodes}) == len(registry.nodes)
    assert registry.get("GeometryNodeConstructCurves").released_in((5, 3, 0))
    assert not registry.get("GeometryNodeConstructCurves").released_in((5, 2))


def test_bone_info_envelope_is_released_and_parent_name_is_not():
    bone = load_registry().get("GeometryNodeBoneInfo")
    assert bone.socket("Envelope Distance").released_in((5, 3))
    assert bone.socket("Radius Head").released_in((5, 3))
    assert bone.socket("Radius Tail").released_in((5, 3))
    assert not bone.socket("Envelope Distance").released_in((5, 2))
    assert bone.socket("Pose").released_in((5, 2))
    assert bone.socket("Parent Name") is None


def test_get_bone_names_is_experimental_for_5_4():
    node = load_registry().get("GeometryNodeGetBoneNames")
    assert node.status == "experimental"
    assert node.expected == (5, 4)
    assert node.expected_in((5, 4, 0))
    assert not node.released_in((5, 4))
    assert not node.released_in((5, 3))
    assert node.socket("Names").structure == "list"
    assert node.socket("Armature").data_type == "object"
    assert node.socket("Parent Names") is None


def test_openpbr_and_poisson_keep_source_identifiers():
    registry = load_registry()
    open_pbr = registry.get("ShaderNodeBsdfOpenPBR")
    assert open_pbr.expected_in((5, 4))
    assert open_pbr.socket("Weight").availability == "gpu_internal"
    assert open_pbr.socket("Base Metalness") is not None
    assert open_pbr.socket("BSDF", "output").data_type == "shader"
    poisson = registry.get("GeometryNodeGridSolvePoisson")
    assert poisson.name == "Grid Solve Poisson"
    assert poisson.id == "GeometryNodeGridSolvePoisson"
    raster = registry.get("GeometryNodeRasterizePoints")
    cubic = [item.label for item in raster.menus if item.socket == "Kernel Type" and item.token == "CONSTANT"]
    assert cubic == ["Constant", "Cubic B-Spline"]
    sample = registry.get("GeometryNodeSampleGrid")
    tricubic = next(item for item in sample.menus if item.token == "TRICUBIC")
    assert tricubic.present_in((5, 3))
    assert not tricubic.present_in((5, 2))
    ply = registry.get("GeometryNodeImportPLY").socket("Geometry", "output")
    assert ply.key == "Mesh"


def test_doctor_names_the_registry(capsys):
    from graphmedic.cli import main

    assert main(["doctor"]) == 0
    text = capsys.readouterr().out
    assert "catalog blender 4.5.14" in text
    assert "node registry blender" in text
    assert "experimental" in text


def test_blender_53_fixture_lints_clean():
    result = lint_file(ROOT / "blender-5.3.json", Config())
    assert result["status"] == "linted", result["error"]
    assert result["findings"] == []
    assert result["recognition"]["unknown_nodes"] == []
    assert result["recognition"]["unknown_sockets"] == []
    assert result["recognition"]["experimental_nodes"] == []


def test_blender_54_fixture_lints_clean_and_marks_experimental_nodes():
    result = lint_file(ROOT / "blender-5.4.json", Config())
    assert result["findings"] == []
    assert result["recognition"]["unknown_nodes"] == []
    assert result["recognition"]["unknown_sockets"] == []
    assert result["recognition"]["experimental_nodes"] == [
        "GeometryNodeDelaunayTriangulation",
        "GeometryNodeGetBoneNames",
        "GeometryNodeGreasePencilMaterialInfo",
    ]


def test_openpbr_nodebridge_graph_lints_clean():
    result = lint_file(ROOT / "nodebridge-openpbr.json", Config())
    assert result["adapter"] == "nodebridge.graph"
    assert result["findings"] == []
    assert result["recognition"]["unknown_nodes"] == []
    assert result["recognition"]["unknown_sockets"] == []
    assert result["recognition"]["experimental_nodes"] == ["ShaderNodeBsdfOpenPBR"]


def test_parent_name_and_a_53_node_on_45_are_not_treated_as_known(tmp_path: Path):
    document = json.loads((ROOT / "blender-5.3.json").read_text(encoding="utf-8"))
    document["application"]["version"] = "5.3.0"
    bone = next(node for node in document["trees"][0]["nodes"] if node["id"] == "Bone Info")
    bone["outputs"].append({"identifier": "Parent Name", "name": "Parent Name", "type": "STRING", "enabled": True})
    path = tmp_path / "parent-name.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    result = lint_file(path, Config())
    assert result["findings"] == []
    assert {"node_id": "Bone Info", "node_type": "GeometryNodeBoneInfo", "socket": "Parent Name", "direction": "output"} in result["recognition"]["unknown_sockets"]

    older = json.loads((ROOT / "blender-5.3.json").read_text(encoding="utf-8"))
    older["application"]["version"] = "4.5.14"
    older_path = tmp_path / "too-old.json"
    older_path.write_text(json.dumps(older), encoding="utf-8")
    older_result = lint_file(older_path, Config())
    assert "GeometryNodeConstructCurves" in older_result["recognition"]["unknown_nodes"]
    assert "GeometryNodeGetGridNames" in older_result["recognition"]["unknown_nodes"]
    assert "GeometryNodeRealizeInstances" not in older_result["recognition"]["unknown_nodes"]
