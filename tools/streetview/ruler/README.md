# 實景貼近度的量尺

2026-12-29 起，「街景和實景像不像」不再只看一個總分，改成兩個各自獨立的問題：

| 問題 | 工具 | 怎麼量 |
|---|---|---|
| 像不像這個地點 | `place.py` | 把遊戲截圖當成查詢，在手上所有臺北實景照片裡找最像的一張；找到的照片在 25 公尺內就算對。四個地點辨識模型平均，並和「實景照片自己被認對的比例」相比 |
| 看起來真不真實 | `real.py` | 建物、樹、天空、地面各自的小塊畫面，和照片裡同類表面比較質感與顏色的分布距離（越小越像） |

原本的 `../likeness.py`（布局＋外觀，0＝別條街、100＝同地點另一張照片）繼續並列回報，方便和過去對照，但不再當目標。

## 為什麼改

檢查舊量尺時量到三件事（細節在各工具輸出的 JSON）：

1. **相機俯仰角有誤差。** 66 個視點中 11 個的俯仰角和照片差 3 度以上，其中 5 個差超過 10 度（Mapillary 把整段路的相機記成水平，實際朝上 11～12 度）。只修這 11 個角度、遊戲不動，總分就多 8.0 分（3.4～13.7）。`pitch_fix.py` 把這個修正固定存進測試集。
2. **誤差範圍大。** 單一版本總分的 95% 區間約 ±10 分；兩版相比，差距在 3 分以內分不出真假。`noise.py` 每次都會算。
3. **外觀分對電腦繪圖有天花板。** 專業團隊照實景逐格重建的 Virtual KITTI 2，對上它複製的 KITTI 影格，在同一把量尺上是布局 107、外觀 25。`ref_twin.py` 可以重現。

## 目前的數字

三個版本都用修正後的相機角度重拍（2026-12-29，66 個視點）。括號是 95% 區間。

**像不像這個地點**（`place.py`，資料庫 5,283 張，亂猜約 0.4%）

| | 被認對的比例 | 相對實景照片 | 0 區 | 萬華 | 2 區 |
|---|---|---|---|---|---|
| 實景照片自己 | 70.5%（60～80） | 100% | 73.9% | 40.9% | 96.6% |
| 最早版本 | 22.3%（16～29） | 32% | 30.7% | 1.1% | 35.2% |
| 行道樹放大前 | 36.0%（27～45） | 51% | 45.5% | 2.3% | 60.2% |
| 目前（行道樹放大＋天橋） | 33.0%（25～41） | 47%（37～57） | 40.9% | 6.8% | 51.1% |

- 行道樹放大前後的差是 −3.0 個百分點（−8.0～+1.5），分不出差別。
- 同一版、同樣的相機角度重拍一次，量到的是 34.1% 和 33.0%：重拍本身就有約 1 個百分點的差。
- 實景照片自己也只有七成：有些地點附近沒有別趟拍攝的照片可比。

**看起來真不真實**（`real.py`，建物＋樹；括號是只用一半圖片時的範圍）

| 比較 | 距離 |
|---|---|
| 臺北照片 對 另一半臺北照片 | 18（15～83） |
| 66 張配對照片 對 其他臺北照片（都是實景，相機與處理不同） | 467（314～854） |
| 遊戲目前版本 對 配對照片 | 911（843～1,059） |
| 遊戲最早版本 對 配對照片 | 1,859（1,690～2,119） |
| Virtual KITTI 2 對 KITTI | 2,357（2,212～2,629） |
| KITTI 對 臺北照片（都是實景） | 2,607（2,465～2,860） |

- 這個數字對「換一台相機」和對「電腦繪圖」一樣敏感，只能看趨勢和相對位置，不是絕對分數。
- 各類表面的中位數指出具體差異：遊戲的樹鮮豔度 13.4（照片 8.5），天空亮度 69（照片 97）、鮮豔度 14.9（照片 0.8）。

**舊量尺**（`../likeness.py`，修正俯仰角後）

| | 布局 | 外觀 | 總分 |
|---|---|---|---|
| 最早版本 | 53.9 | 6.1 | 30.0（21～41） |
| 行道樹放大前 | 68.4 | 31.0 | 49.7（40～63） |
| 目前 | 74.6 | 31.8 | 53.2（43～67） |

- 行道樹放大前後：總分 +3.5（0.9～6.4），布局 +6.2（2.6～10.4），外觀 +0.8（−1.2～3.0）。
- 修正俯仰角之前，同樣三個版本回報的是 23.0、44.6、46.8。

## 怎麼跑

需要 `match_pairs.py` 產生的測試集資料夾 `DIR`（照片不進 git），以及一份有座標的實景照片縮圖 `THUMB_DIR/<id>.jpg`。

```bash
# 1. 拍遊戲畫面並算舊量尺（三區各一次）
python3 tools/test/street_shots.py --poses DIR/poses0.json --out DIR/TAG --preset 0 --weather dry --clean --headless
python3 tools/streetview/likeness.py DIR TAG

# 2. 第一次使用測試集時：檢查並修正相機俯仰角，然後用新的 poses 重拍
python3 tools/streetview/ruler/pitch_fix.py DIR TAG            # 只檢查
python3 tools/streetview/ruler/pitch_fix.py DIR TAG --apply    # 寫回 pairs.json 與 poses*.json

# 3. 誤差範圍與版本差異
python3 tools/streetview/ruler/noise.py DIR TAG_A TAG_B

# 4. 兩個新指標
python3 tools/streetview/ruler/place_db.py --raw meta_raw.json --photos THUMB_DIR --pairs DIR/pairs.json --out DIR/ruler/meta.json
python3 tools/streetview/ruler/place.py DIR DIR/ruler/meta.json THUMB_DIR TAG_A TAG_B
python3 tools/streetview/ruler/real.py  DIR DIR/ruler/meta.json THUMB_DIR TAG_A TAG_B

# 5.（選做）專業數位分身的對照
python3 tools/streetview/ruler/fetch_kitti.py EXT/kitti
python3 tools/streetview/ruler/fetch_vkitti.py EXT/vkitti
python3 tools/streetview/ruler/ref_twin.py EXT DIR
python3 tools/streetview/ruler/real.py DIR DIR/ruler/meta.json THUMB_DIR TAG --ext=EXT
```

結果都寫在 `DIR/ruler/`：`pitch.json`、`noise.json`、`place.json`、`real.json`、`ref_twin.json`。`place.json` 和 `real.json` 的 `summary` 是上面表格的來源。

套件：`likeness.py`、`noise.py`、`pitch_fix.py`、`ref_twin.py` 需要 torch 與 transformers；`place.py` 另需 torchvision、timm、pytorch-lightning、pytorch-metric-learning；`real.py` 另需 torchvision。`place.py` 會用 `torch.hub` 從四個模型作者的 GitHub 下載程式與權重（EigenPlaces、CosPlace、SALAD、BoQ）。

## 限制

- `pitch_fix.py` 用「地面從畫面哪一列開始」估計俯仰角，只修 3 度以上的差；朝向、視角大小、位置沒有檢查。修正值是用某一版遊戲畫面量出來後固定存檔，之後的版本不再重新擬合。
- 「同地點另一張照片」本身取景差超過 6 度的不再當 100 分基準（目前 1 張），所以 100 分的位置和 2026-12-29 以前的回報略有不同。
- 測試集只有 66 個視點，三區各 22 個；萬華的照片較少，實景照片自己在萬華也只有四成被認對。
- `real.py` 沒有絕對的「夠真實」門檻。
- 還沒做：布局分改用遊戲引擎直接輸出的語意圖、人評。

## 資料與授權

- 臺北實景照片來自 Mapillary（CC BY-SA 4.0），只用人臉與車牌已模糊的版本；照片本身不進 git。
- KITTI 與 Virtual KITTI 2 是 CC BY-NC-SA 3.0，只用來校準量尺，不進 git、不進遊戲。
