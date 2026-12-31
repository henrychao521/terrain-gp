# 回歸測試與量測工具

開發時用來確認「改了東西沒有弄壞」的檢查，以及量測賽車、電腦車與畫面效能的工具，全部從 `tools/test/run.py` 執行。

每次執行會做這幾件事：

1. 把 checkout 複製一份到 `tools/test/.out/www-<程序編號>/`，並修改**複本**的 `game.js`（`instrument.py`），把遊戲內部的物件掛到 `window.TGP`、加上各階段的計時器。repo 裡的 `game.js` 不會被改到。
2. 在本機空閒的 port 開一個靜態檔案伺服器（只聽 127.0.0.1）。
3. 用 Playwright 開本機的 Google Chrome（有視窗），跑指定的檢查。
4. 在 stdout 印出一個 JSON（進度訊息印在 stderr，所以可以直接 `> 結果.json`），結束後刪掉複本、關掉伺服器和瀏覽器。

## 需要的環境

- Python 3.8 以上，`pip install playwright`。不需要 `playwright install`：用的是電腦上已安裝的 Google Chrome（`channel="chrome"`）。
- 網路：three.js 從 cdnjs／jsDelivr 載入，Draco 解碼器從 gstatic 載入。
- 有螢幕的環境：Chrome 一定要開視窗（不是 headless），WebGL 才會用真的 GPU。`--headless` 可以試，但 WebGL 可能不能用或改成軟體算繪，結果不可信。
- 不必另外開 `python -m http.server`。Python 內建的伺服器一次只排 5 個連線，Chrome 同時抓幾十個街景區塊時會斷線；這裡用的是多執行緒、佇列 256 的版本（`harness.py` 的 `StaticServer`）。

## 用法

```
python3 tools/test/run.py quick                       # walls + line + ai（每條賽道 60 秒）+ envelope，約 35 秒
python3 tools/test/run.py walls  [--presets 0,1,2] [--tile-timeout 90]
python3 tools/test/run.py line   [--presets 0,1,2] [--shots 截圖目錄]
python3 tools/test/run.py ai     [--presets 0,1,2] [--seeds 1,2] [--secs 240] [--count 5] [--skill 0.45] [--max-player-contact 1]
python3 tools/test/run.py envelope [--setup '{"aero": 0.2}']
python3 tools/test/run.py bench  [--preset 0] [--quality high] [--ai 5] [--secs 30] [--shot 檔案.png] [--min-fps 50]
python3 tools/test/run.py novice [--preset 0] [--secs 60] [--quality low] [--max-spins N] [--max-hits N]
```

共用選項要放在檢查名稱**前面**：

| 選項 | 說明 |
|---|---|
| `--src 路徑` | 要測的 checkout（預設：這個 repo）。可以拿另一個分支的 worktree 來比較。 |
| `--out-root 目錄` | 複本放在哪個目錄底下（預設 `tools/test/.out`，已列入 `.gitignore`）。 |
| `--keep` | 跑完保留複本（例如想用瀏覽器打開看看）。 |
| `--url 網址` | 不自己建複本和伺服器，直接測別人已經做好、修改過的複本。 |
| `--headless` | 不開視窗（見上面的限制）。 |

結束代碼：

| 代碼 | 意思 |
|---|---|
| 0 | 每項門檻都通過 |
| 1 | 有門檻沒通過，原因列在 JSON 的 `failures` |
| 2 | 檢查沒辦法跑（錨點對不上、頁面沒載入、逾時等），原因在 `harnessError` |
| 130 | 被 Ctrl-C 或 SIGTERM 中斷 |

不論哪一項檢查，頁面出現 JavaScript 錯誤（`pageerror`）或 `console.error` 都算失敗。只有兩種訊息會略過：瀏覽器自己去抓的 `favicon.ico`，以及街景區塊沒有 `.inst.json` 時的 404（遊戲本來就把它當成「這塊沒有附加物件」）。

JSON 的 `src` 會記下測的是哪個 commit，以及 `game.js`、`index.html`、`data`、`models` 有沒有未提交的修改（`dirty`），方便比對前後結果。

## 各項檢查

| 檢查 | 量什麼 | 正常結果（2026-10 現況） | 失敗條件 | 時間 | 要獨佔這台電腦？ |
|---|---|---|---|---|---|
| `walls` | 臺北賽道上有沒有建物長在車道裡 | 三條預設環線都是 0 | 撞到建物的射線 > 0、街景區塊沒載入完、沒有建物可測 | 約 15 秒 | 不用 |
| `line` | 最佳行車線有沒有跑出路面、有沒有比中線快 | 跑出路面 0 個取樣點，三條都比中線快 7～10% | 跑出路面 > 0、行車線比中線慢 | 約 8 秒 | 不用 |
| `ai` | 電腦車互相比賽（超車、碰撞、跑出路面、被套圈、閃過停住的玩家車） | 沒有車落後一圈；碰撞每 240 秒多半 1～8 秒；碰到玩家車 0 秒 | 有車落後一圈以上、碰撞每 240 秒超過 12 秒、跑出路面每 240 秒超過 2 秒、碰到停住的玩家車每 240 秒超過 1 秒 | 每場 240 秒約 3 秒 | 不用 |
| `envelope` | 賽車在平坦柏油上的性能 | 極速約 309 km/h、100→200 km/h 約 2.3 秒 | 車子離開柏油、量不到極速 | 約 3 秒 | 不用 |
| `bench` | 畫面更新率、每一幀各階段花的時間 | 依機器而定，只能同一台前後比 | 只有 `--min-fps` 時才判斷 | 實際 30 秒＋載入 | **要** |
| `novice` | 新手機器人實際開 60 秒會不會打滑、撞牆 | 三條賽道 0 次打滑、0 次撞牆 | 只有給 `--max-spins`／`--max-hits` 時才判斷 | 實際 60 秒＋載入 | **要** |
| `phys` | 不開瀏覽器：Node 跑真正的 game.js，穿牆、車身進建物、瞬移、卡住、電腦車互相重疊／停住（`physaudit.py`） | 2026-10：電腦車重疊 0、頂牆 3 秒內脫困、建物 0；彎道口瞬移與高速撞牆 0.6～0.7 m 見 docs/賽道修正_2026-10.md | 建物、索引跳動、瞬移、自動油門卡住、電腦車重疊或停住 > 0、穿過護欄 > 0.8 m、頂牆沒脫困 | 每條賽道約 3 秒 | 不用 |

時間是在 M4 Max 上量的。臺北預設環線：0＝中正紀念堂環線（5.2 km）、1＝萬華艋舺環線（3.4 km）、2＝大安仁愛短程（1.9 km）。

### walls：建物不能長在車道裡

選好預設環線、重建世界，等這條賽道用到的 Blender 街景區塊全部載入後，從中線每隔一個取樣點（約 4 m）、離路面 1 m 高的地方，往左右各射一條射線，長度剛好到路緣（`W.hwL`／`W.hwR`）。射線碰到區塊裡的建物或地標網格，就表示有建物站在車道上（遊戲裡會變成一道看不見的牆或穿模）。

- 「沒有建物可測」也算失敗：區塊沒載入時射線什麼都打不到，會得到假的 0。
- 只檢查 Blender 區塊裡的建物；區塊範圍外由遊戲即時產生的建物不在這項檢查內。
- 另外會輸出路線摘要：全長、高架路段長度、150° 以上的髮夾彎、經過的道路與長度。
- 現況：三條都是 0；區塊 27／20／15 塊全部載入，建物網格 878／647／533 個。

### line：最佳行車線

行車線（`RACE.line`）是在建立世界時算的，這項檢查讀出：

- `out`：行車線離路緣不到 1.3 m（車寬一半加一點餘裕）的取樣點數，必須是 0。`outAt` 列出前幾個位置。
- `lapCentre`／`lapLine`：沿中線、沿行車線的速度規劃算出的單圈時間，行車線一定要比較快。
- `linePace`：電腦車用來換算速度的比例；`profileMs`：重算一次速度規劃花的毫秒數。
- `--shots 目錄`：另外開跑，把車放在最急的彎前 45 m，截一張路面導引線的圖。

現況（物理校準後）：

| 預設環線 | 中線單圈 | 行車線單圈 | 跑出路面 |
|---|---|---|---|
| 0 中正紀念堂環線 | 81.6 秒 | 75.7 秒 | 0 |
| 1 萬華艋舺環線 | 59.2 秒 | 55.0 秒 | 0 |
| 2 大安仁愛短程 | 39.3 秒 | 35.4 秒 | 0 |

### ai：電腦車模擬

從選單開一場「電腦對手」比賽，然後不經過畫面，直接用固定步長（1/60 秒）呼叫 `opponentsStep()`，比實際時間快很多。`Math.random` 換成有種子的版本，同一個種子每次結果都一樣。玩家的車停在發車格不動，所以每一圈電腦車也要閃過一台停住的車。

模擬裡沒有跑玩家車的物理（`physicsStep`），電腦車擦到它時，`bump()` 會把它推開、給它速度，但它不會自己動也不會停下來：電腦車會以為前面有一台時速幾十公里、其實停著的車，而被推走的車還會被電腦車一路頂著走（以前種子 2 的中正紀念堂環線就是這樣，一台電腦車頂著玩家車開了 1.6 km，落後 2.2 km）。所以每一步之後都把玩家車放回發車格、速度歸零，擦到的時間另外算成 `playerContactSec`。

預設：5 台電腦車、強度 0.45（選單預設值）、每場 240 秒、種子 1。輸出：

- `contactSec`：任兩台車前後距離 < 4.4 m、左右 < 1.8 m 的時間總和；`contactKind` 分成並排（side）／追撞（tail），以及兩台車當時在做什麼（P 超車、D 防守、E 犯錯）；`contactWhere` 是碰撞最多的路段。
- `offroadSec`：電腦車輪子出了柏油的時間總和。
- `playerContactSec`：電腦車碰到停在發車格的玩家車的時間總和。
- `overtakes`：每 0.1 秒檢查一次，名次有變動的次數。
- `spread`：第一名到最後一名差幾公尺；`lappedCars`：落後第一名一整圈以上的車數，必須是 0。
- `best`：每台車的最快圈；`skillSetting`／`skillMean`：這場實際用的強度設定，以及各車的速度係數平均（確認參數真的有套用）。

門檻用「每 240 秒」換算（`contactPer240s`、`offroadPer240s`、`playerContactPer240s`）：碰撞 12 秒、跑出路面 2 秒、碰到玩家車 1 秒，可以用 `--max-contact`、`--max-offroad`、`--max-player-contact` 調整。短於 120 秒的場次一律當作 120 秒換算，因為光是起跑就會有一點碰撞，不換算會被放大。

現況（240 秒、種子 1～12、三條預設環線共 36 場）：碰撞 0～11.9 秒、跑出路面最多 1.1 秒、超車 0～10 次、碰到玩家車 0 秒、最前到最後 53～429 m、沒有車被套圈；最快圈中正紀念堂約 85～88 秒、萬華艋舺約 61～63 秒、大安仁愛約 40～42 秒。同一個種子的結果會因為任何一點行為改變而整場不同，比較前後版本請看多個種子的總和，不要只看單一種子。

舊版腳本的問題已修正：以前在按「開始」前改 `setup.aiSkill`，但開始比賽時選單會用滑桿的值蓋掉，所以命令列給的強度其實沒有作用。現在會先設定選單的滑桿，模擬開始前再設定一次 `setup`，輸出也會列出實際用到的強度。

### envelope：賽車性能（平坦柏油）

純物理計算（每秒 240 步的 `physicsStep`），不看畫面：

- 從 60 km/h 全油門直線加速：極速 `top_kmh`、100→200 km/h 的時間 `t_100_200_s`、各速度區間的加速 G 值 `accel_g`。
- 從極速全力煞車到 70 km/h：各速度區間的減速 G 值 `brake_g`、煞車距離 `brake_dist_m`。
- 定速慢慢加大轉向，車子失去抓地（側滑角 > 0.35 rad）前的最大側向 G 值 `lat_g`（80、125、175、225、275 km/h）。

條件和 `tools/f1/README.md` 校準時相同：專業模式、循跡控制和防鎖死開啟、車身穩定關閉（`setupUsed` 會列出實際設定）。用 `--setup` 可以在這個基礎上再改，例如 `--setup '{"level": "easy", "esc": true}'` 就是新手模式。

賽道是 60 m 寬的平坦地形，而且每個取樣點的路寬都設成極大，車子不管跑到哪裡都在柏油上。舊的 `handling.js` 把車放在原點，那裡其實是草地，量到的是草地的數字；現在輸出的 `maxSurf`（跑過的最差路面：0 柏油、1 路緣石、2 草地、3 碎石）必須是 0，否則算失敗。

現況（2026-10-22 物理校準後，`6f09a6b`）：

| 項目 | 數值 |
|---|---|
| 極速 | 309.1 km/h |
| 100→200 km/h | 2.32 秒 |
| 加速 60～120／120～180／180～240／240～300 km/h | 1.41／1.41／1.28／0.70 G |
| 煞車 80～150／150～220／220～290 km/h | 2.67／4.75／6.98 G，煞車距離 90 m |
| 側向 80／125／175／225／275 km/h | 2.19／2.93／3.56／4.53／5.60 G |

這些數字只要調整物理就會變：改了 `SPEC`、`aeroOf`、輪胎摩擦係數的 PR，請一併更新這張表。新手模式（`{"level": "easy", "esc": true}`）比較慢：100→200 km/h 約 2.9 秒，側向 2.0 G@80、4.4 G@275 km/h。

### bench：畫面效能（要獨佔這台電腦）

開一場臺北「電腦對手」比賽（預設 1600×900、2 倍像素密度、高畫質、5 台電腦車、自動油門），開跑後量 30 秒：

- `fps`、`p50_ms`／`p95_ms`／`p99_ms`：每一幀間隔的中位數與百分位數。
- `phys_ms`、`opp_ms`、`rend_ms`、`hud_ms`、`cpu_ms`：每一幀花在物理、電腦車、送出算繪指令（CPU 端）、HUD，以及整幀 CPU 的平均毫秒數。
- `calls`、`tris`：每一幀的 draw call 數與三角形數；`build_ms`：按「開始」到世界建好的時間。

這是實際時間的量測，同一台電腦上有其他工作（其他 Chrome、Blender、編譯、另一個測試）時數字就不能比。執行時會印出系統負載，負載超過 CPU 核心數的四分之一時，JSON 的 `warnings` 會註明「數字不能比較」。沒有固定的標準值：要比較就在同一台電腦、同樣設定下跑改動前後各一次。

### novice：新手機器人（要獨佔這台電腦）

用鍵盤操作的「新手」實際開 60 秒：開自動油門，每 1/60 秒看中線前方 18 m（或 0.7 秒）的點，只按左、右或不按，反應延遲約 0.12 秒。計算打滑次數（側滑角 > 0.5 rad 且車速 > 18 km/h）和撞牆次數（撞擊力道 > 2，0.8 秒內只算一次），並記下每次打滑當下的狀態，以及第一次打滑前約 0.2 秒的逐格紀錄。

PR #19 的結果是三條賽道都 0 次打滑、0 次撞牆。這也是實際時間的測試（機器人的反應時間以真實時間計），一樣要單獨執行。

## 街道物件的位置（單獨執行，不在 run.py 裡）

`clutter_check.py` 與 `ground_check.py` 都用 `--headless`、可用 `--presets 0,1,2`、`--modes race,cruise` 縮小範圍；JSON 印在標準輸出，不合格時結束代碼 1。

- `clutter_check.py`：街道雜物與 `furniture.js` 的每一種設施。設施的占地由檢查程式自己重算，不使用擺放時的判斷：壓到賽道（加 0.6 m）、街道（加 0.3 m）、建物、樹幹，或兩件互相重疊超過 2 cm 就算錯；伸到車道上方的部分淨高不得低於 4.6 m。
- `inside_check.py`：樹、路燈、停著的車與機車（全圖），以及郵筒、電箱、站牌等設施（`--places` 列出的機構周圍 400 m），中心點都不得落在建物裡。建物輪廓直接讀 `footprints.json` 與 `data/civic`，不用遊戲自己的判斷；高架橋上的路燈不算。沒有 `--headless`、`--presets`、`--modes`，一律無頭執行。
- `ground_check.py`：從實際畫面網格量每個物件底面和下方地面的距離。設施（`furn_*`）逐一量底面每個頂點，沉入或離地超過 3 cm、或有一角懸空超過 6 cm 就算錯，上限 0 個；其他物件的上限寫在檔案裡的 `GATE`。
- 漫步模式只量起點附近 400 m 內、街區已經載入的物件；其他地方要換起點才量得到。

## rider_traffic_check：車流裡的機車

需要 `rider.js`。用手動步進，幾秒鐘跑完幾分鐘的車流。

- `python3 tools/test/rider_traffic_check.py 0 walk 3600`：自動巡航在街上開一小時。機車不能離開車道、和汽車、停放的車、建物或別台機車重疊、闖紅燈、卡住不走、在玩家 28 公尺內憑空出現；`crashes_with_riders` 是巡航撞倒騎士的次數，應為 0。
- `… 0 race 1200`：賽道旁的機車不進賽道、不和汽車或彼此重疊。
- `… 0 hit`：以 20、40、60 km/h 從後、側、對向撞機車，另有煞車、不煞車與擦撞。人與車要分開倒地、滑行距離要和 v²／(2μg) 相符、不停在建物裡或路面下，`TGPIncident.hit` 只呼叫一次，玩家能離開，後車等一分鐘不碰到人。8 km/h 以下只會晃一下、停住再走，不算事故。
- 第四個參數加 `coarse` 測手機的數量。偶發的個位數違規（一小時一、兩次）會讓它以 1 結束，要看 `eg` 判斷。

## all.py：整套回歸一次跑完

```
python3 tools/test/all.py                          # 同時跑 3 項，結果在 tools/test/.out/all/
python3 tools/test/all.py --jobs 2 --out ~/reg1    # 改同時項數與輸出目錄
python3 tools/test/all.py --only 'police|pause'    # 只跑名字符合的；--skip 相反，--list 只列出不執行
python3 tools/test/all.py --set quick              # 每項一分鐘以內的；--set map 只跑地圖檢查
python3 tools/test/all.py --base ../wt-main        # 最後單獨加跑效能比較（和另一份 checkout 比）
```

每項一個 `名稱.log`，全部結束後印出並寫入 `table.txt`：名稱、結束代碼、秒數、紀錄的最後一行。全部為 0 才以 0 結束。逾時的項目記為 124。電腦同時有別的重活時，按真實時間等待的項目（tutorial、pause、cruise-ui、map-drive）可能誤報，先用 `--only` 單獨重跑一次再判斷。

## map_check：整張地圖的檢查（擴大地圖時加的）

地圖的範圍寫在 `tools/area.py`；`--size`、`--old-size` 可以改成別的大小（東邊與北邊的資料座標），`--y0`、`--old-y0` 是南邊（`Y0`、`OLD_Y0`，沒有就是 0；南邊往南延伸時是負的，區塊名稱變成 `t_3_-1`）。「舊範圍」是擴大前的 5.6 × 4.2 公里，拿來和 `--old`（預設 `origin/main`，也可以給一個 checkout 目錄）比較。印出來的地點一律是資料座標（公尺，從西南角算起）。

- `map_check.py data`（不開瀏覽器，需要 numpy，十幾秒）：高程格、範圍內每一個街景區塊與腳印是否齊全、讀得懂、位置對；舊範圍的高程與 12,626 棟建物一個都沒變；站在車道上的建物；坡度超過 20% 的街道；街道是否連通；停車格的街道編號對不對；每種資料在新舊範圍各有多少。永和的巷弄（`taipei_osm.json` 的 `alleys`）另外算：長度、寬不到 2.5 公尺只能走路的有幾公里、上面有沒有房子、連不連得到街道。

  橋封閉時，過了河的永和自成一片街道：每一片 25 公里以上、彼此到得了的街道都算「能開」（`roam.js` 的 `PART`），五輛警車、接縫、邊界各片分開查。
- `map_check.py roads`：遊戲把地面配合道路修過之後的坡度、每個出發地點是否在能開的車道上、五輛警車離各處多遠；從另一片街道出發的地點（永和），五輛警車都要到得了。
- `map_check.py sweep`：手動步進，在每個新街區自動巡航幾分鐘（實際只要幾秒），查開出路面、卡住、掉到地面下、突然跳動。
- `map_check.py seen`：從駕駛座的高度看，前方 3～40 公尺的車道上「看得到的」是不是路面（草地或地面有沒有蓋在路上）。全圖每條街每 50 公尺、每個可行駛的方向看一次，三條賽道環線也看；地面照遊戲的方式畫（同樣的 polygonOffset、深度位元數、畫面大小），只把顏色換成編號，再查 55 個點（`js/road_seen.js`）。`--phone` 是手機的畫面與畫質；`--step` 改間距。印出的 `worst` 可以直接當 `street_shots.py` 的 poses 用來拍照。不看車、樹、人，也不看坡頂後面看不到的地方；轉角處沒有畫柏油的小角落另計為 `bare`，不算被蓋住。2026-12-31 修正前（3eb3869）2 萬個地點裡有 1,500 個以上被草地或地面蓋住。
- `map_check.py drive`：真實時間，從舊範圍開過接縫，再開進每個新街區。查區塊有沒有趕在車子到之前載入、頁面錯誤、缺檔；加 `--shots 目錄` 每 300 公尺存一張畫面，要用眼睛看過。車流是隨機的：途中若撞到人，記下地點並從頭再開，最多重開兩次，連三次都撞才算失敗（結果的 `accidents`）。
- `map_check.py edge`：從東、北、南三邊（各片街道分開）往地圖邊界開，車要停得住、不掉下去，之後自動巡航要能開回街上。
- `map_check.py perf --base 舊版目錄 [--phone]`：同一段路輪流在新舊兩版開，比載入時間、每格時間與 JS 記憶體。`--phone` 是縮小畫面、觸控、處理器降速的模擬，不是真的手機。這一項要獨佔電腦，預設各跑三次（另有一次暖機不計），約 40 分鐘。

門檻寫在檔案開頭的 `LIM`，是這支檢查自己訂的，不是法規或標準。

**測試裡寫死的地點一律用資料座標**，用 `Game.world((X, Y), …)`（`harness.py`）換成遊戲裡的座標。遊戲的原點是地圖正中央，地圖一改大小，同一組遊戲座標就變成另一條街。

## 警車的巡邏點

街道資料一改就重跑一次（無頭，約一分鐘），會把清單寫進 `police.js`：

```
python3 tools/test/police_homes.py --write
```

前五個點固定。主要的一片街道依長度給點（560 公里 11 個），另一片有出發地點的街道（永和）再給五個以上。之後跑 `map_check.py roads`，再跑 `all.py --only 'police'`：名字結尾 6 的四項是從永和出發（車都在玩家這一岸、報案後一定有警車到、換岸重新出發）。

## 中斷

Ctrl-C 或 SIGTERM 會停止檢查，並關掉瀏覽器和伺服器、刪掉複本，結束代碼 130。`bench`、`novice` 量測中可以立刻停；正在等 Playwright 的步驟（例如等臺北資料載入）時，要等那一步做完才會停。

## 檔案

| 檔案 | 用途 |
|---|---|
| `run.py` | 主程式：命令列、門檻判斷、JSON 輸出 |
| `harness.py` | 共用：靜態伺服器、開 Chrome、操作選單（選臺北預設環線、設定滑桿、開始比賽）、收集頁面錯誤 |
| `instrument.py` | 複製 checkout 並修改複本的 `game.js`；也可以單獨用：`python3 tools/test/instrument.py <checkout> tools/test/.out/www` |
| `all.py` | 整套回歸：同時跑幾項、每項一個紀錄檔、一張結束代碼表 |
| `map_check.py` | 整張地圖：資料、街道、開車經過新街區與邊界、效能比較 |
| `js/walls.js` | 建物射線檢查與路線摘要 |
| `js/road_seen.js` | 從駕駛的視線看車道上是不是路面（`map_check.py seen`） |
| `js/line.js`、`js/line_shot.js` | 行車線統計；截圖前把車放到最急的彎前 |
| `js/ai_sim.js` | 電腦車快轉模擬 |
| `js/envelope.js` | 賽車性能 |
| `js/bench.js` | 畫面效能（開始／結束兩個階段） |
| `js/novice.js` | 新手機器人（開始／結束兩個階段） |

每個 `js/*.js` 都是一個函式，由 Playwright 的 `page.evaluate` 在遊戲頁面裡執行，透過 `window.TGP` 存取遊戲。

## instrument.py：錨點與安全規則

`game.js` 是一整個 IIFE，外面拿不到任何東西，所以要在複本裡加幾行。每一處修改都對準 `game.js` 裡一段原樣的程式碼（錨點），**每個錨點必須剛好出現一次**；`game.js` 改動後如果對不上，會停下來並說明是哪個錨點，請把 `instrument.py` 裡的錨點改成新的程式碼，修改的內容保持不變。`window.TGP` 裡的名稱是逐一讀取的，`game.js` 裡改名或刪掉的變數會列在 `TGP.missing`；檢查用得到的名稱不見了會直接停止，用不到的只會出現在 `warnings`。

複本的目錄在每次執行前後都會被刪除，所以有這些限制（全部用解析過符號連結的實際路徑比較，`/tmp` 和 `/private/tmp` 視為同一個地方）：

- 複本一定要在輸出根目錄（預設 `tools/test/.out`，可用 `--out-root` 指定）**底下的子目錄**，不能是輸出根目錄本身。
- 輸出根目錄和複本都不能是、也不能包含：checkout、家目錄、`/`、`/tmp`、`/private/tmp`、系統暫存目錄。
- 輸出根目錄如果在 checkout 裡，只能是 `tools/test/.out`。
- 只會刪除 `instrument.py` 自己建立的目錄：建立複本時會寫入標記檔 `.tgp-instrumented-copy`，沒有這個檔案的目錄一律拒絕刪除，請自己確認後手動處理。

## 不開瀏覽器的版本（建中周邊走廊時加的）

不能開 Chrome 的環境可以用這兩支，結果和瀏覽器版一致（建中環線 19／924、三條預設環線的 walls 與 `line.js` 數字都對得上）：

```
python3 tools/test/instrument.py . tools/test/.out/node-a
node tools/test/node/world.js tools/test/.out/node-a '{"preset": 0}' > track0.json           # 或 {"loop": [[X, Y], ...]}；加 "check": "line.js" 一起跑行車線
blender -b --factory-startup --python tools/test/blender_walls.py -- . walls.json track0.json   # 可放多個 track.json
```

- `node/world.js` 在 Node 裡跑複本的 `game.js`（假 DOM、假 WebGL，three.js r128 快取在 `.cache/`），輸出中線、車道半寬、路面高度、用到的區塊。
- `blender_walls.py` 規則同 `js/walls.js`，另外輸出 4／8 m 高的懸空（`overhang`）與騎樓柱（`columns`）。`TGP_TILE_DIR` 可以指定另一組區塊。
- `ai`、`envelope` 沒有替代版本（假 DOM 的設定值和瀏覽器不同，envelope 數字對不上）。
- `world.js` 也能建自訂地形（丘陵練習場）：`'{"terrain": {"preset": "hills", "seed": 7, "track": 20251019}}'`（`track` 是 `randomTrack` 的種子；遊戲的「標準丘陵 A」是 20261024）。
- `js/height_mesh.js`（`"check": "height_mesh.js"`）：車道內每 0.5 m 比對物理高度 `Sq` 與實際畫出的三角形（地面網格、賽道柏油、臺北街道，讀各網格自己的索引），輸出最大值、p99、平均與最差位置。2026-10-24 的結果見 `docs/高度取樣與地圖模式檢查.md`。
- `node/geo_test.js`：地圖模式的幾何測試（OSM 經緯度換公尺對照 WGS84 大地線、z_x_y 圖磚的角點與實際大小、Terrarium 跨進位的斜坡解碼），`node tools/test/node/geo_test.js`，失敗時結束代碼 1。

## 不開瀏覽器的物理稽核（2026-10 加）

```
python3 tools/test/run.py phys [--presets 0,1,2] [--set full|quick]
python3 tools/test/physaudit.py --loop '[[X,Y],...]'            # 另外加一條環線（資料座標）
python3 tools/test/physaudit.py --pack data/trackpacks/campus_a.json --track campus_a
python3 tools/test/physaudit.py --setup '{"wideCorners": true}'   # 遊戲設定，例如初階較寬的轉彎區域
python3 tools/test/run.py quick --no-browser                     # phys（quick）＋ node/opponents_test.js、recover_test.js
node tools/test/node/opponents_test.js [game.js]                 # P1 電腦車間距（協作 AI 的四個情境，測 game.js 裡的程式）
node tools/test/node/recover_test.js [game.js]                   # P2 自動油門脫困
```

- 原本是 iOS 移植 CampusRacer 的 `tools/physaudit/`。`js/physaudit.js` 在 `node/world.js` 建好的世界裡照遊戲的 `frame()` 步驟開車（輸入 → 換檔 → 1/240 秒物理 → 計圈 → 電腦車），不畫畫面。
- 亂數固定（每個情境開頭用種子重設 `Math.random`，預設 1），同一個版本每次數字相同；「電腦車9台故意撞 種子8」排第一個，重現中正紀念堂起跑格頂牆卡住。
- `--set quick` 是 `run.py quick --no-browser` 用的短版。

### rider_check：機車與騎士

- `python3 tools/test/rider_check.py --headless`：在網頁裡把 60 種騎士（騎行、停等、後座載人；近、中、遠三級）逐一擺出來量：三角形數、有沒有 NaN、車長車寬、安全帽頂高度、最低點離路面、手離握把、腳的位置、頭髮有沒有穿出安全帽、朝向與側傾方向。約 20 秒，有不符就以 1 結束。
- 加 `--shots 目錄` 另外拍特寫（5、25、60 公尺，前後左右）；`--k` 換地點，`--tod night` 看夜間車燈，`--only rear5,front5` 只拍幾張。
- 撞車之後人車分開（`part: 'rider'`、`part: 'scooter'`）也在同一次檢查：60 種騎士從還坐著（`down` 0）到躺平（1），照頂點著色器的算法把頂點算出來，量最低點離路面（-2～+3 公分）、躺下的高度（0.55 公尺以下）、頭（8 公分內，側躺的人頭枕在手臂上）與軀幹、手、腳有沒有碰地、`down` 每走 0.01 頂點移動多少（6 公分內，不可跳動）、有沒有 NaN；機車單獨側倒到 ±1.45 的最低點；沒有人倒地時不多畫。
- `--shots 目錄 --only fall` 只拍摔車：`f_side`、`f_back`、`f_front` 是三種摔法各五個階段，`f_lie_*`、`f_top_*` 是躺著的特寫，`f_drive8`、`f_drive8b`、`f_air8` 是後方 8 公尺駕駛座看到的樣子。路人是遊戲自己的，偶爾會走過鏡頭前。
- 摔法由 `tools/people/riders_fall.py` 用 MuJoCo 算（有關節活動範圍的人體落在路面），`riders_pack.py` 打包成 `models/riders/fall.bin`、`fall.json`。
- 模型由 `tools/people/scooter.py`（機車，全部由程式建模）、`riders.py`、`riders_pack.py` 產生，放在 `models/riders/`；重做的指令寫在各檔開頭。

### cop_check：警車、警察，以及路人的新姿勢

- `python3 tools/test/cop_check.py --headless`：在網頁裡量警車（近、中、遠三級）的三角形數、長寬高、最低點、朝向與俯仰側傾方向、警示燈只在 `light` 為 1 時發光；10 位警察每一格姿勢（走路、站、彎腰問話、舉手攔停、警戒、無線電）的身高、最低點、有沒有 NaN、腳會不會滑、格與格之間會不會跳動，舉手與無線電的手有沒有到位；沒有人要畫時不多畫。
- 用量：5 輛警車加 10 位警察擠在鏡頭前，連同陰影圖（電腦兩張、手機一張）一起算，電腦 60,000、手機 20,000 個三角形以內；下載量 500 KB 以內。
- 路人：10 種人 × 三種跌法 × 左右兩側，`down` 0～1 每 0.01 一步，量最低點（-2～+3 公分）、每步最大位移（8 公分內）、`down` 0 是不是原來的姿勢、躺下的高度（0.6 公尺以下）與位置、頭、軀幹、腿有沒有著地；打電話（`phone`）的手離頭多遠、張望（`look`）有沒有站穩。
- 加 `--shots 目錄` 拍街上的樣子（5、25、60 公尺，跌倒的六個階段）；`--tod night` 看夜間，`--only scene8,car5` 只拍幾張，`--phone` 用觸控手機的畫面與精細度，`--no-check` 只拍不量。
- 警察由 `tools/people/cops_extract.py`、`cops_pack.py` 產生，路人的姿勢與跌法由 `people_fall.py`（MuJoCo）、`people_pose.py` 產生；重做的指令寫在各檔開頭。

### incident_check、pause_check、people_hit_check、police_story：撞到人之後的整個過程

- `python3 tools/test/incident_check.py all`：說明面板、電話、離開現場的時間與路程、沒有 `police.js` 時的開法、三種撞擊地點（人行道、車道、行人穿越道）各列哪一條規定、鍵盤與手把、手機直式與橫式的版面。
- `python3 tools/test/pause_check.py all`：案件的七個階段各用五種方式暫停（按鈕、Esc、選單、資料來源、切到別的分頁），3 秒內街上的一切與計時都不能動，也不能有東西蓋上來，「繼續」要回到遊戲；另查面板開著時切分頁、換地點、換模式，以及 `data/furniture.json` 一直沒有回應的情形。
- `python3 tools/test/people_hit_check.py all`：撞行人、低速推擠、閃避、圍觀與報案；`solid` 查 `TGPRoam.solid()` 找得到每一棵樹、每一盞路燈；`away` 查玩家開到一公里外再回來，倒地的人、圍觀的人和後方的車隊還在。
- `python3 tools/test/police_story.py all`：從撞擊到面板關閉，全部用真的程式跑一遍（留在現場、離開、第二次碰撞、回到撞擊前、換地點、換模式）。
- `python3 tools/test/civic_check.py [--slug 代號] [--only T4,T5] [--dump 目錄] --base <分支>`：學校與公共機構的資料與模型（不開瀏覽器）：建物順序、被取代的建物、輪廓重疊、車道淨空、三角形與檔案大小、每個數字的來源。
- `/usr/bin/python3 tools/test/civic_run.py --slug 代號`：在遊戲裡（電腦與手機）看近版、遠版切換、字樣正反、離開後釋放、檔案載不到時的替代方塊。
- `/usr/bin/python3 tools/test/civic_perf.py --base <舊版資料夾>`：t_4_5、t_4_6 四個地點有、無機構模型的每格時間與繪製次數。
