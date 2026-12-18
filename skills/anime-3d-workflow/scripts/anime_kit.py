"""anime_kit：動漫平塗風 3D 資產的共用建模函式庫（給 Blender 無頭模式的建模腳本用）。

用法（建模腳本開頭）::

    import os, sys
    sys.path.insert(0, "<anime_kit.py 所在資料夾>")
    import anime_kit as kit

    kit.reset()
    with kit.asset("demoCrate", "prop", budget=1200, size=(0.8, 0.8, 0.8)) as a:
        a.box("body", (0.8, 0.8, 0.8), (0, 0, 0.4), "wood_mid", bevel=0.02)
    kit.save_blend("demo")

執行::

    <Blender> -b --factory-startup -P build_<group>_<id>.py 2>&1 \
      | grep -E "ASSET|SUMMARY|PROBLEM|Error|Traceback"

座標（Blender Z-up）：
    * ``asset(size=...)`` 用遊戲順序 ``(寬 x, 高 y, 深 z)``（公尺）；Blender 裡寬在 X、深在 Y、高在 Z。
    * 零件函式的尺寸 ``dims`` 與位置 ``loc`` 一律用 Blender 座標 ``(x, y, z)``，z 是高。
    * 正面朝 +Y（= 遊戲 −z）。prop／interior／scenery／building 原點在地面中心、底部 z = 0。
    * ``rot`` 單位是「度數」，不是弧度（XYZ 順序）。

輸出：
    * GLB → 環境變數 ``GLB_OUT_DIR``（預設 ``./out/models``）：``<id>.glb``，有遠景預算的類別另出 ``<id>Lod.glb``。
    * .blend → 環境變數 ``BLEND_OUT_DIR``（預設 ``./out/blend``）：``<group>.blend``。
    * 做變體時把 ``GLB_OUT_DIR`` 設成審查資料夾，正式模型才不會被混進去。

風格：平塗純色、無貼圖。每個調色盤色名對應一個共用材質 ``kit_<色名>``（Principled BSDF，粗糙度 1、無金屬），
遊戲端載入時再轉成卡通材質。
"""

from __future__ import annotations

import math
import os
from contextlib import contextmanager
from typing import Iterator, Sequence

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

# ---------------------------------------------------------------------------
# 常數
# ---------------------------------------------------------------------------

#: 調色盤（sRGB 十六進位）。建模腳本只能用這裡的色名；專案可依 {{主色調}} 自行增減。
PALETTE: dict[str, str] = {
    # 木
    "wood_light": "#C8955A",
    "wood_mid": "#A0703F",
    "wood_dark": "#6E4A2A",
    "wood_gap": "#3E2A1A",
    # 石
    "stone_light": "#E9E2D0",
    "stone_mid": "#BDB4A0",
    "stone_dark": "#8A8272",
    "stone_gap": "#5E584D",
    # 金屬
    "iron": "#5A5E66",
    "iron_dark": "#34363C",
    "brass": "#C9A24A",
    "silver": "#C8CDD4",
    # 屋頂、灰泥、布
    "roof_red": "#B5553C",
    "roof_dark": "#7E3A2A",
    "roof_blue": "#4F6F9A",
    "plaster": "#F1E8D6",
    "cloth_cream": "#EFE3C6",
    "cloth_red": "#B8433A",
    "rope": "#C2A878",
    # 自然
    "leaf": "#6CC24A",
    "leaf_dark": "#3E8E5A",
    "bark": "#6B4B33",
    "moss": "#7FA05A",
    # 生物（怪物的毛皮、骨角、裝備）；紅眼用不發光的 eye_dark，發亮的紅是保留色
    "fur_brown": "#7A5638",
    "fur_dark": "#4A3324",
    "fur_light": "#A88262",
    "hide_grey": "#7C7F86",
    "bone": "#EFE6CF",
    "hoof": "#2F2A26",
    "eye_dark": "#7A1E22",
    "leather": "#7B5234",
    "bronze": "#A8773A",
    "verdigris": "#6FA08C",
    # 玻璃／發光
    "glass_warm": "#FFD59A",
    "glow_warm": "#FFC46B",
}

#: 會加自發光的色名（燈、窗）。
EMISSIVE: dict[str, float] = {"glass_warm": 0.6, "glow_warm": 1.0}

#: 單一模型的近景三角形上限（依類別）。
CATEGORY_BUDGET: dict[str, int] = {
    "prop": 5200,
    "interior": 4000,
    "scenery": 2400,
    "building": 8000,
    "weapon": 2000,
    "shield": 1800,
    "boss": 12000,
    "creature": 4000,
}

#: 遠景簡模 ``<id>Lod`` 的三角形上限；不在表裡的類別不做 Lod。
LOD_BUDGET: dict[str, int] = {"prop": 1000, "interior": 1000, "scenery": 400, "building": 1200}

#: 原點必須在地面中心、底部 z = 0 的類別。
GROUNDED = {"prop", "interior", "scenery", "building"}

#: 三角形至少要用到上限的比例（細節要看得出來）。
MIN_BUDGET_RATIO = 0.75

#: 尺寸檢查容許誤差：取「規格的 10%」與「2 cm」較大者。
SIZE_TOLERANCE_RATIO = 0.10
SIZE_TOLERANCE_MIN = 0.02

_results: list[dict[str, object]] = []


# ---------------------------------------------------------------------------
# 場景與材質
# ---------------------------------------------------------------------------


def reset() -> None:
    """清空場景裡的物件、網格、材質與 collection（腳本開頭呼叫一次）。"""
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for blocks in (bpy.data.meshes, bpy.data.materials, bpy.data.curves, bpy.data.collections):
        for block in list(blocks):
            blocks.remove(block)
    _results.clear()


def _srgb_to_linear(channel: float) -> float:
    """sRGB 0–1 轉線性（Blender 與 glTF 的顏色都是線性）。"""
    if channel <= 0.04045:
        return channel / 12.92
    return ((channel + 0.055) / 1.055) ** 2.4


def _hex_to_linear(hex_color: str) -> tuple[float, float, float]:
    value = hex_color.lstrip("#")
    return tuple(_srgb_to_linear(int(value[i : i + 2], 16) / 255) for i in (0, 2, 4))  # type: ignore[return-value]


def material(color_name: str) -> bpy.types.Material:
    """取得（或建立）調色盤色名對應的共用純色材質 ``kit_<色名>``。"""
    if color_name not in PALETTE:
        raise KeyError(f"調色盤沒有這個色名：{color_name}（只能用 PALETTE 裡的名稱）")
    name = f"kit_{color_name}"
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    rgb = _hex_to_linear(PALETTE[color_name])
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, 1.0)
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        bsdf = mat.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
        output = next(n for n in mat.node_tree.nodes if n.type == "OUTPUT_MATERIAL")
        mat.node_tree.links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Metallic"].default_value = 0.0
    if color_name in EMISSIVE:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = EMISSIVE[color_name]
    return mat


def _out_dir(env_name: str, default_parts: Sequence[str]) -> str:
    path = os.environ.get(env_name) or os.path.join(os.getcwd(), *default_parts)
    os.makedirs(path, exist_ok=True)
    return path


def _collection(name: str, hidden: bool = False) -> bpy.types.Collection:
    coll = bpy.data.collections.get(name)
    if coll is None:
        coll = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(coll)
    coll.hide_render = hidden
    return coll


def _triangles(mesh: bpy.types.Mesh) -> int:
    return sum(len(poly.vertices) - 2 for poly in mesh.polygons)


# ---------------------------------------------------------------------------
# 資產
# ---------------------------------------------------------------------------


class Asset:
    """一個模型。零件函式把幾何加進同一個網格，結束時檢查、匯出 GLB 與 Lod。"""

    def __init__(self, asset_id: str, category: str, budget: int, size: Sequence[float]) -> None:
        if category not in CATEGORY_BUDGET:
            raise ValueError(f"未知類別：{category}（可用：{', '.join(CATEGORY_BUDGET)}）")
        self.asset_id = asset_id
        self.category = category
        self.budget = int(budget)
        self.size = tuple(float(v) for v in size)  # 遊戲順序 (寬, 高, 深)
        self.bm = bmesh.new()
        self.colors: list[str] = []
        self.parts: dict[str, tuple[Vector, Vector]] = {}
        self.above_checks: list[tuple[str, str]] = []
        self.problems: list[str] = []

    # ----- 內部 -----

    def _slot(self, color: str) -> int:
        material(color)  # 先驗證色名
        if color not in self.colors:
            self.colors.append(color)
        return self.colors.index(color)

    def _bevel_edges(self, tmp: bmesh.types.BMesh, offset: float, segments: int) -> None:
        """只倒角夾角大於 30° 的邊（方塊的稜、圓柱的上下緣）。"""
        edges = [e for e in tmp.edges if e.is_manifold and e.calc_face_angle(0.0) > math.radians(30)]
        if edges and offset > 0:
            bmesh.ops.bevel(
                tmp,
                geom=edges,
                offset=offset,
                segments=segments,
                profile=0.5,
                affect="EDGES",
                clamp_overlap=True,
            )

    def _add(
        self,
        tmp: bmesh.types.BMesh,
        part: str,
        color: str,
        loc: Sequence[float],
        rot: Sequence[float],
    ) -> None:
        """把暫存幾何旋轉（度）、平移後合併進資產網格，並記錄零件包圍盒。"""
        matrix = Matrix.Translation(Vector(loc)) @ Euler([math.radians(r) for r in rot], "XYZ").to_matrix().to_4x4()
        bmesh.ops.transform(tmp, matrix=matrix, verts=tmp.verts)
        bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
        index = self._slot(color)
        for face in tmp.faces:
            face.material_index = index
        lo = Vector((min(v.co.x for v in tmp.verts), min(v.co.y for v in tmp.verts), min(v.co.z for v in tmp.verts)))
        hi = Vector((max(v.co.x for v in tmp.verts), max(v.co.y for v in tmp.verts), max(v.co.z for v in tmp.verts)))
        if part in self.parts:
            old_lo, old_hi = self.parts[part]
            lo = Vector(map(min, old_lo, lo))
            hi = Vector(map(max, old_hi, hi))
        self.parts[part] = (lo, hi)
        temp_mesh = bpy.data.meshes.new("_kit_tmp")
        tmp.to_mesh(temp_mesh)
        tmp.free()
        self.bm.from_mesh(temp_mesh)  # 附加到資產網格（不會覆蓋）
        bpy.data.meshes.remove(temp_mesh)

    # ----- 零件函式（尺寸、位置都用 Blender 座標，z 是高） -----

    def box(
        self,
        part: str,
        dims: Sequence[float],
        loc: Sequence[float],
        color: str,
        bevel: float = 0.0,
        segments: int = 1,
        rot: Sequence[float] = (0, 0, 0),
    ) -> None:
        """方塊。``dims`` = (x, y, z) 全長；``loc`` = 中心點；``bevel`` = 倒角寬（公尺）。"""
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        bmesh.ops.scale(tmp, vec=Vector(dims), verts=tmp.verts)
        self._bevel_edges(tmp, min(bevel, min(dims) * 0.45), segments)
        self._add(tmp, part, color, loc, rot)

    def cylinder(
        self,
        part: str,
        radius: float,
        height: float,
        loc: Sequence[float],
        color: str,
        segments: int = 12,
        radius_top: float | None = None,
        bevel: float = 0.0,
        bevel_segments: int = 1,
        rot: Sequence[float] = (0, 0, 0),
    ) -> None:
        """圓柱（``radius_top`` 不同時是截頭圓錐）。中心在 ``loc``，沿 Z 軸。"""
        tmp = bmesh.new()
        top = radius if radius_top is None else radius_top
        bmesh.ops.create_cone(tmp, cap_ends=True, segments=segments, radius1=radius, radius2=top, depth=height)
        self._bevel_edges(tmp, min(bevel, height * 0.45, radius * 0.45), bevel_segments)
        self._add(tmp, part, color, loc, rot)

    def cone(
        self,
        part: str,
        radius: float,
        height: float,
        loc: Sequence[float],
        color: str,
        segments: int = 12,
        rot: Sequence[float] = (0, 0, 0),
    ) -> None:
        """圓錐（尖端朝 +Z）。中心在 ``loc``。"""
        tmp = bmesh.new()
        bmesh.ops.create_cone(tmp, cap_ends=True, segments=segments, radius1=radius, radius2=0.0, depth=height)
        bmesh.ops.remove_doubles(tmp, verts=tmp.verts, dist=1e-6)
        self._add(tmp, part, color, loc, rot)

    def sphere(
        self,
        part: str,
        radius: float,
        loc: Sequence[float],
        color: str,
        segments: int = 12,
        rings: int = 8,
        scale: Sequence[float] = (1, 1, 1),
        rot: Sequence[float] = (0, 0, 0),
    ) -> None:
        """UV 球，``scale`` 可壓成橢球。"""
        tmp = bmesh.new()
        bmesh.ops.create_uvsphere(tmp, u_segments=segments, v_segments=rings, radius=radius)
        bmesh.ops.scale(tmp, vec=Vector(scale), verts=tmp.verts)
        self._add(tmp, part, color, loc, rot)

    def lathe(
        self,
        part: str,
        profile: Sequence[tuple[float, float]],
        loc: Sequence[float],
        color: str,
        segments: int = 16,
        rot: Sequence[float] = (0, 0, 0),
    ) -> None:
        """車床旋轉體。``profile`` = 由下到上的 (半徑, 高度) 點列；兩端半徑 > 0 時自動封口。"""
        tmp = bmesh.new()
        verts = [tmp.verts.new((r, 0.0, z)) for r, z in profile]
        edges = [tmp.edges.new((verts[i], verts[i + 1])) for i in range(len(verts) - 1)]
        bmesh.ops.spin(
            tmp,
            geom=verts + edges,
            cent=(0.0, 0.0, 0.0),
            axis=(0.0, 0.0, 1.0),
            angle=math.tau,
            steps=segments,
            use_merge=True,
        )
        bmesh.ops.remove_doubles(tmp, verts=tmp.verts, dist=1e-6)
        boundary = [e for e in tmp.edges if e.is_boundary]
        if boundary:
            bmesh.ops.holes_fill(tmp, edges=boundary, sides=0)
        self._add(tmp, part, color, loc, rot)

    def prism(
        self,
        part: str,
        profile: Sequence[tuple[float, float]],
        depth: float,
        loc: Sequence[float],
        color: str,
        plane: str = "XZ",
        bevel: float = 0.0,
        rot: Sequence[float] = (0, 0, 0),
    ) -> None:
        """把 2D 輪廓擠出成柱體（招牌、箭頭、山牆）。

        ``plane`` 決定輪廓所在平面：``"XZ"``（沿 Y 擠出）、``"YZ"``（沿 X 擠出）、``"XY"``（沿 Z 擠出）。
        輪廓點依逆時針或順時針皆可，法線會自動朝外。
        """
        axes = {"XZ": (0, 2, 1), "YZ": (1, 2, 0), "XY": (0, 1, 2)}
        if plane not in axes:
            raise ValueError("plane 只能是 XZ、YZ、XY")
        u_axis, v_axis, w_axis = axes[plane]
        tmp = bmesh.new()

        def point(u: float, v: float, w: float) -> tuple[float, float, float]:
            coords = [0.0, 0.0, 0.0]
            coords[u_axis], coords[v_axis], coords[w_axis] = u, v, w
            return tuple(coords)  # type: ignore[return-value]

        verts = [tmp.verts.new(point(u, v, -depth / 2)) for u, v in profile]
        face = tmp.faces.new(verts)
        extruded = bmesh.ops.extrude_face_region(tmp, geom=[face])
        moved = [g for g in extruded["geom"] if isinstance(g, bmesh.types.BMVert)]
        offset = [0.0, 0.0, 0.0]
        offset[w_axis] = depth
        bmesh.ops.translate(tmp, vec=Vector(offset), verts=moved)
        self._bevel_edges(tmp, bevel, 1)
        self._add(tmp, part, color, loc, rot)

    # ----- 數值檢查 -----

    def expect_above(self, upper: str, lower: str) -> None:
        """登記一個高度順序檢查：``upper`` 零件的中心要高於 ``lower``（例：屋頂在牆上面）。"""
        self.above_checks.append((upper, lower))

    # ----- 結束：建立物件、檢查、匯出 -----

    def _check(self, mesh: bpy.types.Mesh, tris: int) -> None:
        cap = CATEGORY_BUDGET[self.category]
        if self.budget > cap:
            self.problems.append(f"規格卡上限 {self.budget} 超過類別 {self.category} 的上限 {cap}")
        if tris > self.budget:
            self.problems.append(f"三角形 {tris} 超過上限 {self.budget}")
        elif tris < self.budget * MIN_BUDGET_RATIO:
            self.problems.append(
                f"細節不足：三角形 {tris} 只用到上限的 {tris / self.budget:.0%}（要 75–100%）"
            )
        xs = [v.co.x for v in mesh.vertices]
        ys = [v.co.y for v in mesh.vertices]
        zs = [v.co.z for v in mesh.vertices]
        actual = (max(xs) - min(xs), max(zs) - min(zs), max(ys) - min(ys))  # 轉成遊戲順序 (寬, 高, 深)
        for label, want, got in zip(("寬", "高", "深"), self.size, actual):
            tolerance = max(want * SIZE_TOLERANCE_RATIO, SIZE_TOLERANCE_MIN)
            if abs(got - want) > tolerance:
                self.problems.append(f"{label} {got:.2f} m 和規格 {want:.2f} m 差太多")
        if self.category in GROUNDED:
            if abs(min(zs)) > 0.01:
                self.problems.append(f"底部 z = {min(zs):.3f}，要在 0（不能浮空或陷地）")
            cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
            if abs(cx) > max(self.size[0] * 0.05, 0.02) or abs(cy) > max(self.size[2] * 0.05, 0.02):
                self.problems.append(f"原點不在地面中心（中心偏移 x={cx:.2f}、y={cy:.2f}）")
        for upper, lower in self.above_checks:
            if upper not in self.parts or lower not in self.parts:
                self.problems.append(f"高度檢查找不到零件：{upper} / {lower}")
                continue
            up_center = (self.parts[upper][0].z + self.parts[upper][1].z) / 2
            low_center = (self.parts[lower][0].z + self.parts[lower][1].z) / 2
            if up_center <= low_center:
                self.problems.append(f"{upper} 應該在 {lower} 上面")

    def _make_lod(self, src: bpy.types.Object, target: int, coll: bpy.types.Collection) -> bpy.types.Object:
        """用 Decimate（collapse）縮到遠景上限以內，保留大輪廓。"""
        tris = _triangles(src.data)
        if tris <= target:
            lod_mesh = src.data.copy()
        else:
            ratio = min(1.0, target / tris * 0.95)
            lod_mesh = None
            for _ in range(8):
                probe = src.copy()
                probe.data = src.data.copy()
                coll.objects.link(probe)
                modifier = probe.modifiers.new("lod", "DECIMATE")
                modifier.ratio = ratio
                depsgraph = bpy.context.evaluated_depsgraph_get()
                candidate = bpy.data.meshes.new_from_object(probe.evaluated_get(depsgraph))
                probe_data = probe.data
                bpy.data.objects.remove(probe, do_unlink=True)
                bpy.data.meshes.remove(probe_data)
                count = _triangles(candidate)
                if count <= target:
                    lod_mesh = candidate
                    break
                bpy.data.meshes.remove(candidate)
                ratio *= target / count * 0.9
            if lod_mesh is None:
                raise RuntimeError(f"{self.asset_id} 的 Lod 縮不到 {target} 以內")
        lod_mesh.name = f"{self.asset_id}Lod"
        lod_obj = bpy.data.objects.new(f"{self.asset_id}Lod", lod_mesh)
        coll.objects.link(lod_obj)
        return lod_obj

    def finish(self) -> None:
        mesh = bpy.data.meshes.new(self.asset_id)
        self.bm.to_mesh(mesh)
        self.bm.free()
        for color in self.colors:
            mesh.materials.append(material(color))
        obj = bpy.data.objects.new(self.asset_id, mesh)
        _collection("assets").objects.link(obj)
        tris = _triangles(mesh)
        self._check(mesh, tris)

        glb_dir = _out_dir("GLB_OUT_DIR", ("out", "models"))
        _export_glb(obj, os.path.join(glb_dir, f"{self.asset_id}.glb"))

        lod_text = "lod=無"
        if self.category in LOD_BUDGET:
            lod_coll = _collection("assets_lod")
            lod_obj = self._make_lod(obj, LOD_BUDGET[self.category], lod_coll)
            _export_glb(lod_obj, os.path.join(glb_dir, f"{self.asset_id}Lod.glb"))
            lod_obj.hide_set(True)
            lod_text = f"lod={_triangles(lod_obj.data)}/{LOD_BUDGET[self.category]}"

        size_text = "[" + ", ".join(f"{v:g}" for v in self.size) + "]"
        print(
            f"ASSET {self.asset_id} category={self.category} tris={tris}/{self.budget} "
            f"{lod_text} size={size_text} problems={len(self.problems)}"
        )
        for problem in self.problems:
            print(f"PROBLEM {self.asset_id}: {problem}")
        _results.append({"id": self.asset_id, "tris": tris, "problems": list(self.problems)})


def _export_glb(obj: bpy.types.Object, path: str) -> None:
    """只匯出這一個物件（glTF Y-up；Blender +Y 正面會變成遊戲的 −z）。"""
    view_layer = bpy.context.view_layer
    view_layer.update()  # reset() 刪掉物件後要先更新，不然清單裡會有失效的項目
    for other in list(view_layer.objects):
        if other is not None:
            other.select_set(False)
    obj.hide_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_materials="EXPORT",
        export_animations=False,
        export_cameras=False,
        export_lights=False,
    )
    obj.select_set(False)


@contextmanager
def asset(asset_id: str, category: str, budget: int, size: Sequence[float]) -> Iterator[Asset]:
    """建立一個資產；``with`` 區塊結束時自動檢查並匯出。

    Args:
        asset_id: 正式 id（也是 GLB 檔名）。
        category: ``CATEGORY_BUDGET`` 的類別。
        budget: 規格卡的三角形上限（不能超過類別上限）。
        size: 遊戲順序的尺寸 ``(寬 x, 高 y, 深 z)``，公尺。
    """
    current = Asset(asset_id, category, budget, size)
    try:
        yield current
    except Exception:
        if current.bm.is_valid:
            current.bm.free()
        raise
    current.finish()


def save_blend(group: str) -> str:
    """把目前場景存成 ``<group>.blend`` 並印出 SUMMARY。回傳 .blend 路徑。"""
    blend_dir = _out_dir("BLEND_OUT_DIR", ("out", "blend"))
    path = os.path.join(blend_dir, f"{group}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    summary()
    return path


def summary() -> None:
    """印出 ``SUMMARY <n> 個資產，<k> 個有問題``。"""
    bad = sum(1 for result in _results if result["problems"])
    print(f"SUMMARY {len(_results)} 個資產，{bad} 個有問題")
