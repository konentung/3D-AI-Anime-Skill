"""示範：用 anime_kit 建 4 個通用物件（木箱、街燈、路標、小屋），規格見同資料夾的 spec.md。

執行（在你想放輸出的資料夾下）::

    <Blender> -b --factory-startup -P <skill>/scripts/demo/build_demo_props.py 2>&1 \
      | grep -E "ASSET|SUMMARY|PROBLEM|Error|Traceback"

輸出：./out/models/<id>.glb、<id>Lod.glb，./out/blend/demo.blend（可用 GLB_OUT_DIR、BLEND_OUT_DIR 改位置）。
"""

import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import anime_kit as kit  # noqa: E402


def build_crate() -> None:
    """木箱：板條、深色框、鐵角片；板縫用深色內芯表現。"""
    with kit.asset("demoCrate", "prop", budget=1400, size=(0.8, 0.8, 0.8)) as a:
        a.box("core", (0.74, 0.74, 0.74), (0, 0, 0.40), "wood_gap")
        for z in (0.15, 0.40, 0.65):  # 四面各 3 片橫板
            for sign in (-1, 1):
                a.box("plank", (0.66, 0.03, 0.23), (0, sign * 0.385, z), "wood_light", bevel=0.008)
                a.box("plank", (0.03, 0.66, 0.23), (sign * 0.385, 0, z), "wood_light", bevel=0.008)
        for y in (-0.23, 0.0, 0.23):  # 蓋板
            a.box("lid", (0.66, 0.22, 0.03), (0, y, 0.785), "wood_mid", bevel=0.008)
        for sx in (-1, 1):  # 四根角柱
            for sy in (-1, 1):
                a.box("frame", (0.08, 0.08, 0.80), (sx * 0.36, sy * 0.36, 0.40), "wood_dark", bevel=0.01)
        for z in (0.04, 0.76):  # 上下框
            for sign in (-1, 1):
                a.box("frame", (0.64, 0.08, 0.08), (0, sign * 0.36, z), "wood_dark", bevel=0.01)
                a.box("frame", (0.08, 0.64, 0.08), (sign * 0.36, 0, z), "wood_dark", bevel=0.01)
        for sx in (-1, 1):  # 八個鐵角片
            for sy in (-1, 1):
                for z in (0.045, 0.755):
                    a.box("bracket", (0.09, 0.09, 0.09), (sx * 0.36, sy * 0.36, z), "iron")


def build_lamp() -> None:
    """街燈：石座、鐵桿、黃銅環、四角燈籠與尖頂。"""
    with kit.asset("demoLamp", "prop", budget=1300, size=(0.5, 3.0, 0.5)) as a:
        a.box("base", (0.50, 0.50, 0.25), (0, 0, 0.125), "stone_mid", bevel=0.025, segments=2)
        a.box("base", (0.36, 0.36, 0.12), (0, 0, 0.31), "stone_light", bevel=0.015, segments=2)
        a.cylinder("pole", 0.045, 2.15, (0, 0, 1.445), "iron", segments=12)
        a.cylinder("collar", 0.075, 0.08, (0, 0, 0.41), "brass", segments=16, bevel=0.01)
        a.cylinder("collar", 0.06, 0.05, (0, 0, 1.40), "brass", segments=16, bevel=0.008)
        a.cylinder("collar", 0.065, 0.06, (0, 0, 2.49), "brass", segments=16, bevel=0.01)
        a.box("lantern", (0.28, 0.28, 0.04), (0, 0, 2.54), "iron_dark", bevel=0.006)
        a.box("glass", (0.20, 0.20, 0.27), (0, 0, 2.695), "glass_warm")
        for sx in (-1, 1):
            for sy in (-1, 1):
                a.box("lantern", (0.03, 0.03, 0.29), (sx * 0.115, sy * 0.115, 2.695), "iron_dark", bevel=0.004)
        a.box("lantern", (0.26, 0.26, 0.03), (0, 0, 2.845), "iron_dark", bevel=0.006)
        a.cone("roof", 0.20, 0.10, (0, 0, 2.91), "iron_dark", segments=8, rot=(0, 0, 22.5))
        a.sphere("finial", 0.035, (0, 0, 2.965), "brass", segments=10, rings=6)
        a.expect_above("lantern", "pole")


def build_signpost() -> None:
    """路標：石座、方木柱、左右兩塊箭頭板、繩結、四角錐頂。"""
    with kit.asset("demoSignpost", "prop", budget=600, size=(1.2, 2.2, 0.3)) as a:
        a.box("base", (0.30, 0.30, 0.15), (0, 0, 0.075), "stone_mid", bevel=0.03, segments=2)
        a.sphere("rock", 0.07, (0.18, 0.06, 0.042), "stone_dark", segments=8, rings=5, scale=(1.2, 1.0, 0.6))
        a.sphere("rock", 0.05, (-0.16, -0.08, 0.03), "stone_dark", segments=8, rings=5, scale=(1.0, 1.3, 0.6))
        a.box("post", (0.12, 0.12, 2.00), (0, 0, 1.10), "wood_dark", bevel=0.015)
        a.cone("cap", 0.10, 0.10, (0, 0, 2.15), "wood_mid", segments=4, rot=(0, 0, 45))
        right = [(-0.05, -0.1), (0.45, -0.1), (0.6, 0.0), (0.45, 0.1), (-0.05, 0.1)]
        left = [(-u, v) for u, v in right]
        a.prism("board", right, 0.04, (0, 0.08, 1.75), "wood_light", plane="XZ", bevel=0.008)
        a.prism("board", left, 0.04, (0, 0.08, 1.45), "wood_light", plane="XZ", bevel=0.008)
        a.cylinder("rope", 0.078, 0.06, (0, 0, 1.60), "rope", segments=10, bevel=0.01)
        a.expect_above("board", "base")


def build_hut() -> None:
    """小屋：石基座、灰泥牆加深色木框、正面門、側窗、雙坡紅瓦屋頂、煙囪。"""
    rise, run = 0.9, 1.6
    angle = math.degrees(math.atan2(rise, run))
    slope = math.hypot(rise, run)
    with kit.asset("demoHut", "building", budget=1500, size=(3.3, 3.2, 3.3)) as a:
        a.box("foundation", (3.0, 3.0, 0.30), (0, 0, 0.15), "stone_dark", bevel=0.04, segments=2)
        a.box("wall", (2.6, 2.6, 1.80), (0, 0, 1.20), "plaster")
        for sx in (-1, 1):  # 角柱
            for sy in (-1, 1):
                a.box("frame", (0.16, 0.16, 1.80), (sx * 1.3, sy * 1.3, 1.20), "wood_dark", bevel=0.02)
        for sign in (-1, 1):  # 頂樑
            a.box("frame", (2.76, 0.16, 0.16), (0, sign * 1.3, 2.02), "wood_dark", bevel=0.02)
            a.box("frame", (0.16, 2.76, 0.16), (sign * 1.3, 0, 2.02), "wood_dark", bevel=0.02)
        a.box("door", (0.80, 0.06, 1.30), (0, 1.33, 0.95), "wood_mid", bevel=0.01)
        a.box("door", (1.00, 0.10, 0.12), (0, 1.34, 1.66), "wood_dark", bevel=0.01)
        for sx in (-1, 1):
            a.box("door", (0.10, 0.10, 1.36), (sx * 0.45, 1.34, 0.98), "wood_dark", bevel=0.01)
        for sx in (-1, 1):  # 兩側窗
            a.box("window", (0.06, 0.60, 0.50), (sx * 1.33, 0, 1.35), "glass_warm")
            for z in (1.06, 1.64):
                a.box("window", (0.08, 0.72, 0.08), (sx * 1.34, 0, z), "wood_dark", bevel=0.01)
            for y in (-0.33, 0.33):
                a.box("window", (0.08, 0.08, 0.62), (sx * 1.34, y, 1.35), "wood_dark", bevel=0.01)
            a.box("window", (0.07, 0.04, 0.50), (sx * 1.34, 0, 1.35), "wood_dark")
        for sign in (-1, 1):  # 屋頂兩坡＋瓦片分色帶
            center_y = sign * run / 2
            a.box("roof", (3.2, slope, 0.10), (0, center_y, 2.1 + rise / 2), "roof_red", bevel=0.02, rot=(-sign * angle, 0, 0))
            for t in (0.25, 0.5, 0.75):
                y = sign * run * t
                z = 2.1 + rise * (1 - t) + 0.055
                a.box("roof", (3.2, 0.06, 0.03), (0, y, z), "roof_dark", rot=(-sign * angle, 0, 0))
        a.box("roof", (3.3, 0.16, 0.12), (0, 0, 3.0), "roof_dark", bevel=0.02)
        gable = [(-1.3, 0.0), (1.3, 0.0), (0.0, 0.8)]
        for sx in (-1, 1):
            a.prism("gable", gable, 0.12, (sx * 1.25, 0, 2.1), "plaster", plane="YZ")
        a.box("chimney", (0.35, 0.35, 1.00), (0.8, -0.6, 2.62), "stone_mid", bevel=0.02, segments=2)
        a.box("chimney", (0.45, 0.45, 0.08), (0.8, -0.6, 3.16), "stone_dark", bevel=0.01)
        a.expect_above("roof", "wall")


if __name__ == "__main__":
    kit.reset()
    build_crate()
    build_lamp()
    build_signpost()
    build_hut()
    kit.save_blend("demo")
