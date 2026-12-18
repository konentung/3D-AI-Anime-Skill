# demo 規格卡

> 用途：`build_demo_props.py` 的 4 張規格卡，也是 [規格卡範本](../../templates/規格卡.md) 的填寫範例。　什麼時候讀：第一次跑示範、或要看規格卡怎麼寫時。

## 1. 共通

- 腳本：`build_demo_props.py`（示範把 4 個模型寫在同一支；正式專案一個模型一支 `build_<group>_<id>.py`）。
- 輸出：`GLB_OUT_DIR`（預設 `./out/models`）、`BLEND_OUT_DIR`（預設 `./out/blend`）。
- 座標：Blender Z-up，正面朝 +Y；原點在地面中心、底部 z = 0；`rot` 用度數。
- 三角形用到上限的 75–100%；要 `SUMMARY 4 個資產，0 個有問題`。
- 世界觀不限：這 4 個是任何 RPG 聚落都會用到的通用物件。

## 2. demoCrate 木箱

- 用在哪裡：聚落、碼頭、倉庫的堆疊擺設。
- 類別：`prop`。尺寸 [0.8, 0.8, 0.8]。三角形上限 1,400。碰撞：`box`。
- 一句話外觀：四面橫向板條、深色角柱框、鐵角片的方形木箱。
- 三個一定要有的特徵：①每面 3 片橫板，板縫露出深色內芯 ②四根角柱與上下框 ③八個角的鐵角片。
- 顏色：`wood_light`（板）、`wood_mid`（蓋）、`wood_dark`（框）、`wood_gap`（縫）、`iron_dark`（角片）。

## 3. demoLamp 街燈

- 用在哪裡：聚落街道，夜間點亮。
- 類別：`prop`。尺寸 [0.5, 3.0, 0.5]。三角形上限 1,300。碰撞：`radius` 0.25。
- 一句話外觀：石座上一根細鐵桿，頂端四角燈籠與尖頂。
- 三個一定要有的特徵：①兩階石座 ②桿上的黃銅環 ③會發光的暖色燈籠玻璃，燈籠在桿子上面。
- 顏色：`stone_mid`、`stone_light`（座）、`iron`、`iron_dark`（桿、燈籠框）、`brass`（環、尖頂）、`glass_warm`（玻璃，自發光）。
- 高度順序：`lantern` 在 `pole` 上面。

## 4. demoSignpost 路標

- 用在哪裡：道路分岔口。
- 類別：`prop`。尺寸 [1.2, 2.2, 0.3]。三角形上限 600。碰撞：`radius` 0.3。
- 一句話外觀：方木柱上左右兩塊箭頭板，柱腳有石座和小石頭。
- 三個一定要有的特徵：①兩塊指向相反的箭頭板，高低錯開 ②固定箭頭板的繩結 ③四角錐柱頂。
- 顏色：`wood_dark`（柱）、`wood_light`（板）、`rope`（繩）、`stone_mid`、`stone_dark`（座與石頭）。
- 高度順序：`board` 在 `base` 上面。

## 5. demoHut 小屋

- 用在哪裡：村莊民宅、野外小屋。
- 類別：`building`。尺寸 [3.3, 3.2, 3.3]。三角形上限 1,500（同畫面會大量出現的街屋要訂在 1,500 以下）。碰撞：`box`。
- 一句話外觀：石基座上的灰泥牆小屋，深色木框、雙坡紅瓦屋頂、煙囪。
- 三個一定要有的特徵：①灰泥牆加深色木框（半木造） ②正面的門與側面發光的窗 ③雙坡屋頂與山牆、側邊煙囪。
- 顏色：`stone_dark`、`stone_mid`（基座、煙囪）、`plaster`（牆）、`wood_dark`（木框、門）、`glass_warm`（窗）、`roof_red`、`roof_dark`（屋頂）。
- 高度順序：`roof` 在 `wall` 上面。

## 6. 預期結果

```text
ASSET demoCrate category=prop tris=1296/1400 lod=950/1000 size=[…] problems=0
ASSET demoLamp category=prop tris=1022/1300 lod=950/1000 size=[…] problems=0
ASSET demoSignpost category=prop tris=514/600 lod=514/1000 size=[…] problems=0
ASSET demoHut category=building tris=1420/1500 lod=1140/1200 size=[…] problems=0
SUMMARY 4 個資產，0 個有問題
```

數字會隨 Blender 版本略有差異；只要 `0 個有問題` 就算通過。
