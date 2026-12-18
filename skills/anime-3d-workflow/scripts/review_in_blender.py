"""review_in_blender：把 GLB 排成審查用的 ``Review_<group>`` collection，給使用者在 Blender 裡轉著看（不截圖）。

用法一：Blender MCP（使用者開著的 Blender，用 MCP 執行 Python）::

    import sys; sys.path.insert(0, "<skill>/scripts")
    import review_in_blender as r
    r.open_review("demo", "<GLB 資料夾的絕對路徑>")   # 匯入、排成一列、標籤、1 m 格線、1.8 m 人形比例尺、框選
    r.report("demo")                                 # 數值檢查：三角形、離地、高度、法線朝外比例
    r.close_review("demo")                            # 使用者看完後刪掉，不存檔、不動原本的場景

用法二：備用（使用者沒開 Blender 或 MCP 連不上）::

    <Blender> -b --factory-startup -P review_in_blender.py -- <GLB 資料夾> <group> <輸出.blend>

    然後用系統的開檔方式打開輸出的 .blend（macOS：open <輸出.blend>）。

讀取規則：資料夾裡所有 ``*.glb``，預設略過 ``*Lod.glb``（``include_lod=True`` 時一起排）。
正式模型的資料夾或審查資料夾都可以直接讀。
"""

from __future__ import annotations

import math
import os
import sys
from typing import Sequence

import bmesh
import bpy
from mathutils import Vector

SPACING_RATIO = 1.5  # 模型之間的間距 = 模型寬度 × 1.5
PERSON_HEIGHT = 1.8  # 人形比例尺高度（公尺）
LABEL_SIZE = 0.22


def _collection_name(group: str) -> str:
    return f"Review_{group}"


def _glb_files(glb_dir: str, ids: Sequence[str] | None, include_lod: bool) -> list[str]:
    if not os.path.isdir(glb_dir):
        raise FileNotFoundError(f"找不到 GLB 資料夾：{glb_dir}")
    files = []
    for name in sorted(os.listdir(glb_dir)):
        if not name.lower().endswith(".glb"):
            continue
        if not include_lod and name.endswith("Lod.glb"):
            continue
        if ids and name[: -len(".glb")] not in ids:
            continue
        files.append(os.path.join(glb_dir, name))
    if not files:
        raise FileNotFoundError(f"{glb_dir} 裡沒有可審查的 GLB")
    return files


def _flat_material(name: str, hex_color: str) -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    rgb = tuple(int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5))
    mat.diffuse_color = (*rgb, 1.0)
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    return mat


def _world_bbox(objects: Sequence[bpy.types.Object]) -> tuple[Vector, Vector]:
    corners = [obj.matrix_world @ Vector(corner) for obj in objects for corner in obj.bound_box]
    lo = Vector((min(c.x for c in corners), min(c.y for c in corners), min(c.z for c in corners)))
    hi = Vector((max(c.x for c in corners), max(c.y for c in corners), max(c.z for c in corners)))
    return lo, hi


def _triangles(objects: Sequence[bpy.types.Object]) -> int:
    return sum(len(p.vertices) - 2 for obj in objects for p in obj.data.polygons)


def _add_label(text: str, location: Vector, coll: bpy.types.Collection) -> None:
    curve = bpy.data.curves.new(f"label_{text}", type="FONT")
    curve.body = text
    curve.size = LABEL_SIZE
    curve.align_x = "CENTER"
    label = bpy.data.objects.new(f"label_{text}", curve)
    label.location = location
    label.rotation_euler = (math.radians(90), 0.0, math.radians(180))  # 立起來、面向 +Y（模型正面）
    label.data.materials.append(_flat_material("review_label", "#141418"))
    coll.objects.link(label)


def _add_grid(min_x: float, max_x: float, half_depth: float, coll: bpy.types.Collection) -> None:
    """地面 1 m 格線（只有線，不擋視線）。"""
    width = math.ceil(max_x - min_x) + 2
    depth = math.ceil(half_depth * 2) + 2
    bm = bmesh.new()
    for i in range(width + 1):
        x = min_x - 1 + i
        a, b = bm.verts.new((x, -depth / 2, 0.0)), bm.verts.new((x, depth / 2, 0.0))
        bm.edges.new((a, b))
    for j in range(depth + 1):
        y = -depth / 2 + j
        a, b = bm.verts.new((min_x - 1, y, 0.0)), bm.verts.new((min_x - 1 + width, y, 0.0))
        bm.edges.new((a, b))
    mesh = bpy.data.meshes.new("review_grid_1m")
    bm.to_mesh(mesh)
    bm.free()
    grid = bpy.data.objects.new("review_grid_1m", mesh)
    coll.objects.link(grid)


def _add_person(x: float, coll: bpy.types.Collection) -> None:
    """1.8 m 人形比例尺：身體圓柱＋頭。"""
    head_r = 0.12
    body_h = PERSON_HEIGHT - head_r * 2
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.18, radius2=0.16, depth=body_h)
    bmesh.ops.translate(bm, vec=(0.0, 0.0, body_h / 2), verts=bm.verts)
    head = bmesh.new()
    bmesh.ops.create_uvsphere(head, u_segments=12, v_segments=8, radius=head_r)
    bmesh.ops.translate(head, vec=(0.0, 0.0, body_h + head_r), verts=head.verts)
    head_mesh = bpy.data.meshes.new("_head")
    head.to_mesh(head_mesh)
    head.free()
    bm.from_mesh(head_mesh)
    bpy.data.meshes.remove(head_mesh)
    mesh = bpy.data.meshes.new("review_person_1.8m")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(_flat_material("review_person", "#E6591A"))
    person = bpy.data.objects.new("review_person_1.8m", mesh)
    person.location = (x, 0.0, 0.0)
    coll.objects.link(person)


def _frame_view(coll: bpy.types.Collection) -> None:
    """有視窗時把 3D 視圖對準整組（無頭模式自動略過）。"""
    window_manager = bpy.context.window_manager
    if window_manager is None or not window_manager.windows:
        return
    for window in window_manager.windows:
        for area in window.screen.areas:
            if area.type != "VIEW_3D":
                continue
            region = next((r for r in area.regions if r.type == "WINDOW"), None)
            if region is None:
                continue
            for obj in bpy.context.view_layer.objects:
                obj.select_set(obj.name in coll.all_objects)
            try:
                with bpy.context.temp_override(window=window, area=area, region=region):
                    bpy.ops.view3d.view_selected()
            except RuntimeError as err:
                print(f"REVIEW 無法自動框選：{err}")
            return


def open_review(
    group: str,
    glb_dir: str,
    ids: Sequence[str] | None = None,
    include_lod: bool = False,
) -> bpy.types.Collection:
    """匯入 ``glb_dir`` 的 GLB 到 ``Review_<group>``，一列一個模型並加上標籤、格線、人形比例尺。"""
    close_review(group)
    coll = bpy.data.collections.new(_collection_name(group))
    bpy.context.scene.collection.children.link(coll)
    view_layer = bpy.context.view_layer
    view_layer.active_layer_collection = view_layer.layer_collection.children[coll.name]

    cursor_x = 0.0
    max_half_depth = 1.0
    for path in _glb_files(glb_dir, ids, include_lod):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=path)
        new_objects = [obj for obj in bpy.data.objects if obj not in before]
        view_layer.update()
        meshes = [obj for obj in new_objects if obj.type == "MESH"]
        if not meshes:
            print(f"REVIEW 略過（沒有網格）：{os.path.basename(path)}")
            continue
        lo, hi = _world_bbox(meshes)
        width = max(hi.x - lo.x, 0.2)
        offset = Vector((cursor_x + width / 2 - (lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, 0.0))
        for root in (obj for obj in new_objects if obj.parent is None):
            root.location += offset
            root["review_asset"] = os.path.basename(path)[: -len(".glb")]
        tris = _triangles(meshes)
        asset_id = os.path.basename(path)[: -len(".glb")]
        _add_label(f"{asset_id}  {tris} tris", Vector((cursor_x + width / 2, (hi.y - lo.y) / 2 + 0.3, 0.05)), coll)
        print(f"REVIEW {asset_id}: {tris} tris，寬 {width:.2f} m、高 {hi.z - lo.z:.2f} m、底部 z = {lo.z:.3f}")
        max_half_depth = max(max_half_depth, (hi.y - lo.y) / 2 + 0.6)
        cursor_x += width * SPACING_RATIO

    _add_person(-1.0, coll)
    _add_grid(-1.5, cursor_x, max_half_depth, coll)
    _frame_view(coll)
    print(f"REVIEW {coll.name} 已排好，可以看了")
    return coll


def report(group: str) -> None:
    """印出數值檢查：每個模型的三角形、離地高度、包圍盒高度、法線朝外比例。"""
    coll = bpy.data.collections.get(_collection_name(group))
    if coll is None:
        print(f"REVIEW 沒有 {_collection_name(group)}")
        return
    bpy.context.view_layer.update()
    for obj in coll.all_objects:
        if obj.type != "MESH" or obj.name.startswith("review_"):
            continue
        lo, hi = _world_bbox([obj])
        ratio = _outward_ratio(obj.data)
        print(
            f"CHECK {obj.name}: tris={sum(len(p.vertices) - 2 for p in obj.data.polygons)} "
            f"離地={lo.z:.3f} m 高={hi.z - lo.z:.2f} m 法線朝外={ratio:.0%}"
        )


def _outward_ratio(mesh: bpy.types.Mesh) -> float:
    """法線朝外的面積比例：每個相連零件（island）各自用自己的中心判斷，避免內側面被誤算。"""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    # GLB 匯出平塗面時會把頂點拆開，先合併重疊頂點，零件才會重新連成一塊
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.faces.ensure_lookup_table()
    bm.faces.index_update()
    seen: set[int] = set()
    outward_area = 0.0
    total_area = 0.0
    for start in bm.faces:
        if start.index in seen:
            continue
        island = []
        stack = [start]
        seen.add(start.index)
        while stack:  # 沿著共用邊走訪，找出一個相連零件
            face = stack.pop()
            island.append(face)
            for edge in face.edges:
                for linked in edge.link_faces:
                    if linked.index not in seen:
                        seen.add(linked.index)
                        stack.append(linked)
        area = sum(f.calc_area() for f in island)
        center = sum((f.calc_center_median() * f.calc_area() for f in island), Vector()) / max(area, 1e-9)
        for face in island:
            face_area = face.calc_area()
            total_area += face_area
            if face.normal.dot(face.calc_center_median() - center) >= 0:
                outward_area += face_area
    bm.free()
    return outward_area / max(total_area, 1e-9)


def close_review(group: str) -> None:
    """刪掉 ``Review_<group>`` 與它的物件和資料，不存檔。"""
    coll = bpy.data.collections.get(_collection_name(group))
    if coll is None:
        return
    data_blocks = []
    for obj in list(coll.all_objects):
        if obj.data is not None:
            data_blocks.append(obj.data)
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.collections.remove(coll)
    for block in data_blocks:
        if block.users == 0:
            if isinstance(block, bpy.types.Mesh):
                bpy.data.meshes.remove(block)
            elif isinstance(block, bpy.types.Curve):
                bpy.data.curves.remove(block)


def _cli() -> None:
    """無頭模式：``-- <GLB 資料夾> <group> <輸出.blend>``。"""
    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    if len(args) != 3:
        raise SystemExit("用法：<Blender> -b --factory-startup -P review_in_blender.py -- <GLB 資料夾> <group> <輸出.blend>")
    glb_dir, group, out_path = args
    for obj in list(bpy.data.objects):  # factory startup 的預設方塊、相機、燈
        bpy.data.objects.remove(obj, do_unlink=True)
    open_review(group, os.path.abspath(glb_dir))
    report(group)
    out_path = os.path.abspath(out_path)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out_path)
    print(f"REVIEW 已存成 {out_path}")


if __name__ == "__main__":
    _cli()
