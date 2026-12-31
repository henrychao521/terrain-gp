# Terrain GP

F1 風格的瀏覽器賽車，場景是臺北市：市區環線賽道，或開一般車在街上漫步。（自訂地形與 OSM 匯入自 2026-12-28 起不再提供，最後的完整版本是 commit 397755b。）

線上試玩：https://henrychao521.github.io/terrain-gp/

- `index.html`、`game.js`：遊戲本體（three.js r128，從 cdnjs／jsDelivr 載入）。
- `data/taipei.json`：臺北市中心 9.1 × 5.6 公里（2026-12-30 由 5.6 × 4.2 公里擴大，往東到信義、松山，往北到中山、大同南側；2026-12-31 往南加 1.4 公里到永和，見下）。原點是 TWD97 二度分帶 E 299000、N 2766400，單位公尺。
  - 地形：內政部 20 公尺網格數值地形模型（https://data.gov.tw/dataset/178729 ，政府資料開放授權條款第 1 版），455 × 280 格。遊戲沒有隧道，擴大部分的地下道引道（辛亥路、基隆路）依旁邊地面填平（`tools/fill_underpass.py`）。
  - 建物：原有 12,626 棟（臺北市 3D 近似建物模型，sheethub/tpe3d）不變；擴大部分新增 21,917 棟，其中 16,047 棟取自同一模型，5,870 棟的輪廓取自 OpenStreetMap（ODbL）。
  - **推估、不是實測**：1,031 棟的高度取自鄰棟，1,462 棟由樓層數推算（每層 3.2 公尺加 2 公尺），17 座高樓的塔形由 20 公尺網格的地表模型（https://data.gov.tw/dataset/178728 ）推出，臺北大巨蛋與國父紀念館的屋頂是階梯狀的近似。
  - 擴大部分由 `tools/prep_area_base.py` 產生。**不要再執行舊的 `tools/prep_taipei.py`**：它只會做出原本 5.6 × 4.2 公里的範圍，並覆蓋現在的檔案。舊範圍原本來自 [xindian-flood-sim](https://github.com/henrychao521/xindian-flood-sim)。

- `data/taipei_osm.json`：臺北街道賽的實際道路細節（車道數、路寬、單行道、行道樹、公園、號誌與路名、斑馬線、地標 3D 造型），行道樹與公園樹木來自臺北市政府工務局公園路燈工程管理處的樹木資料（政府資料開放授權條款第1版，data.gov.tw/dataset/128274，含樹種與樹高）；圖資沒有的樹（山坡林地、部分公園）是隨機撒的，**位置是推測**。由 `tools/prep_taipei_osm.py` 從 OpenStreetMap 圖資（Geofabrik 2026-12-29 的臺灣檔）產生，再由 `tools/osm_finish.py` 把相接的橋面高度接平，並修正 13 處地標的高度。
  路寬：主要道路依臺北市的道路與人行道圖資量測，其餘是車道數 × 3.2 公尺加邊距；21 條路的車道數由路寬推估。隧道、地下道與中央公車專用道不在遊戲的道路裡。

- `models/taipei/`：用 Blender 建模的臺北街景區塊（700 m 一塊，全圖 130 塊；遊戲只載入車子附近的區塊），包含建物的騎樓、鐵窗、冷氣、直立招牌、屋頂水塔，高架道路與橋，以及東門、中正紀念堂、國家戲劇院／音樂廳、自由廣場牌樓、台北101 等地標（台北101 的輪廓與高度依 OpenStreetMap，各節外傾的角度與轉角缺口是估計）。由 `tools/blender/` 的腳本產生：
  ```
  python3 tools/blender/make_textures.py <貼圖目錄>
  python3 tools/blender/build_tiles.py <貼圖目錄> tools/blender/all_tiles.json 700 4
  blender -b --factory-startup --python tools/blender/build_props.py -- models/props/props.gltf
  ```
  區塊範圍登記在 `models/taipei/tiles.json`；範圍內的建物與地標改用 Blender 模型，範圍外仍由遊戲即時產生。公寓立面與屋頂貼圖是 AI 生成（Colab SDXL，`tools/blender/ai_textures/`，見該目錄說明）。鐵窗、冷氣、騎樓柱、水塔以位置清單（`*.inst.json`）儲存，遊戲用 instancing 繪製。`models/props/` 是 Blender 建模的行道樹（樟樹、榕樹、台灣欒樹）、水馬、路燈與號誌燈頭；樹和水馬在鏡頭附近換成模型，遠處用簡化版本。

- `data/corridors/`：個別走廊的逐棟建物參數（輪廓、高度、屋頂、騎樓、用途、地標），`build_tile.py` 在範圍內改用它；目前有建中周邊（`tools/jianzhong/derive_params.py` 產生，說明見 `docs/jianzhong/`）。

- `debris.js`：撞擊後的零件飛散（翼片、輪拱蓋、碳纖維碎片）。碎片數量與存活時間都有上限，到期淡出移除。
  車輛碰撞與接觸由 [Rapier](https://rapier.rs)（`@dimforge/rapier3d-compat` 0.21，Apache-2.0，WASM，從 jsDelivr 載入）處理；輪胎模型照舊 240 Hz，Rapier 只接手位置積分與接觸。護欄只建立車子附近的碰撞體。

- `data/facades/`：中正紀念堂環線 400–1700 m 一帶，用 Mapillary 街景照片投影出來的真實外牆貼圖（41 片、RGBA WebP，透明的地方仍顯示原本的貼圖）。
  屬實驗功能，預設關閉，在設定勾「照片外牆（實驗）」才載入；遊戲牆面和真實建物位置有落差，近看會模糊、錯位。
  這是 Mapillary 照片的衍生作品，依原授權以 **CC BY-SA 4.0** 釋出，攝影者名單在 `data/facades/CREDITS.md`。
  只用 Mapillary 已模糊人臉與車牌的版本，再以 macOS Vision 模糊人與文字；語意分割（Mask2Former，Mapillary Vistas）只保留建物與招牌像素。
  照片覆蓋率 ≥ 30%、兩張照片一致率 ≥ 0.5 的牆面才會收錄。產生程式在 terrain-gp-jianzhong 的 `streetview/realism_poc/tools/`（`mly_fetch.py` → `mly_download2.py` → `facade_extract.py` → `facade_texture3.py`）。

- 沿街立面（2026-12）：三條臺北賽道沿路看得到的牆面，由 `street.js` 依 `models/taipei/<區塊>.walls.json` 畫出。934 個街面以 Mapillary 照片逐一判讀（樓層、窗型、牆色、店面、招牌），看不清楚的牆沿用鄰近同類建物的樣式，屬推測而非實況，逐面來源見 `data/street_facts/walls_report.json`。
  判讀資料與招牌以 **CC BY-SA 4.0** 釋出，攝影者名單在 `data/street_facts/CREDITS.md`；窗戶與店面圖是 AI 生成（Google Gemini 圖像模型，經 Antigravity），提示詞在 `tools/streetview/cells/`。
- 補缺樓（2026-12-28）：`data/street_facts/extra_buildings.json` 補上 148 棟臺北市 3D 近似模型沒有的樓（建出 146 棟）。輪廓取自 OpenStreetMap（ODbL，經 Overture Maps），高度依 OSM 樓層、OSM 高度或街景照片量測，逐棟註明來源；沒有可靠高度的不補。
- 學校與公共機構（2026-12-31）：271 處依輪廓、樓層資料與照片判讀重建外觀（35 處單獨建模，其餘用共用零件），資料在 `data/civic/`，每個數字都註明取得方式；模型 `models/taipei/civic/` 由 `tools/blender/build_civic.py` 產生，`civic.js` 顯示，`tools/test/civic_check.py`、`civic_run.py` 檢查。只做外部看得到的樣子，背面與未拍到的面是推估。參考照片未收錄，作者與授權見 `data/civic/CREDITS.md`。
- 永和區與南側延伸（2026-12-31）：地圖往南加 1.4 公里（Y −1400～0，共 9.1 × 7.0 公里），新北市永和區完整收錄；中和、板橋、新店只有落在長方形內的部分。原點、原有座標與原有 37,130 棟建物不變，`data/taipei.json` 的 `y0` 是南緣。
  - **地形**：同一份內政部 20 公尺網格，455 × 350 格。南側山坡路的格點改過，使街道在遊戲裡不超過 30 %（主要道路 19 %），**不是實測地面**。
  - **巷弄**：永和 1,105 段（86.8 公里）在 OpenStreetMap 標為服務道路的有名巷弄可以開進去（`data/taipei_osm.json` 的 `alleys`）；不到 2.5 公尺寬的只能走路。寬度 8 段依 OpenStreetMap，80 段依「新北市狹小巷道列管清冊」（https://data.gov.tw/dataset/126164），**其餘 1,017 段是推測**：巷 4.5 公尺、弄 3.5 公尺。
  - **路寬**：永和 50 條雙向道路的寬度由兩側人行道的距離**推估**（內政部國土管理署「人行道」，https://data.gov.tw/dataset/58791 ，2026 年 6 月版）。
  - **一般建物**：`tools/fill_yonghe.py` 加 17,872 棟（`data_add/buildings.json`，`tools/append_buildings.py` 接在原有建物之後），逐筆來源在 `bsrc`。南側臺北市 4,897 棟取自臺北市 3D 近似建物模型與 OpenStreetMap；其中 1,246 棟的高度取自 20 公尺地表模型，299 棟由樓層數推算，659 棟取鄰棟高度，是推測。永和、中和 4,240 棟的輪廓是機器從空照圖判讀的（East Asian buildings，https://doi.org/10.5281/zenodo.8174931 ，CC BY 4.0，經 Overture Maps，位置修正過），高度取自 20 公尺地表模型。
  - **8,735 棟是推測的房子**（永和、中和）：地表模型只告訴我們那裡有這麼高的東西；輪廓、戶界與間隔是依周圍真實建物的分布由規則排出的，沒有人看過這些房子，**不可當成實況**；擋住校門的兩棟切去一角（`tools/blender/civic/gates_clear.py`）。14 棟原有建物壓在巷弄上，退到路邊（`data/street_facts/lane_cuts.json`）。
  - **街道設施**：新北市的公車站位（https://data.gov.tw/dataset/123091 ）、YouBike 2.0（146969）、路燈（123962）、測速照相（123740）、路邊停車格（122901）。YouBike 車架排列、停車方向與清冊沒有的路燈高度是推測；行道樹沒有新北市的位置資料，只有 OpenStreetMap 的樹，山坡林木是隨機撒的。新北市沒有公開的人手孔、電信箱、標誌與號誌桿不畫。人行道鋪面沒有照片判讀，也是推測。
  - **學校與公共機構**：新增 75 處（24 所學校，51 處機關、消防與警察單位、醫院、捷運站、圖書館與廟宇，11 處單獨建模），全圖共 346 處。30 處機關與 15 所學校沒有可用的照片，立面與顏色是零件的預設值；7 座廟宇的紅柱、門窗、顏色與屋頂是臺灣廟宇的通式，不是實況；校門寬度（正門 6 公尺、其他 3.8 公尺）、4 處讓開鄰房的校門位置、永和國小校門與秀山國小拱門的大小、由樓層推算的高度、雙和醫院與財政部大樓的分棟、捷運永安市場站站名牌的位置都是推估。數字的取得方式寫在各筆資料的 `how` 與 `src`。
- 舊範圍補樓（2026-12-30）：`tools/fill_old_part.py` 在舊範圍（5600 × 4200 公尺）補上 5,213 棟原本沒畫的一般建物：永和、中和靠河一帶，以及中正、萬華、大安因廊道檔而空掉的街廓。高度逐棟註明來源（`bsrc` 與 `src`），其中 591 棟只能取鄰近建物的高度，是推測。OSM 沒畫的樓仍然空著。留給機關學校模型的地點列在 `tools/fill_left_out.json`。
- 招牌與一樓（2026-12-28）：照片裡讀到的招牌之外，沒有讀到招牌的店面由 `street.js` 補上通用行業名（牛肉麵、五金行、補習班……，`tools/streetview/shop_signs.py`），**這些是推測，不是該處真實商家**；看不清楚的店面，店種也是推測。騎樓下的店面較暗、門口有箱子貨物。
  沿街成排的機車由 `parking.js` 依停車格圖資擺放（模型在 `kerb.js`），`tools/test/clutter_check.py` 確認賽道旁人行道上的機車不在車道或建物內，其餘由 `parked_check.py` 在漫步模式檢查。新增的老街店面圖為 AI 生成（Google Gemini 圖像模型，經 Antigravity），提示詞 `tools/streetview/cells/jobs_shops2.json`。
- 萬華外牆（2026-12-29）：萬華車站兩棟大樓依 2021、2024 年街景照片改成淺灰石板、直條窗與玻璃基座（`tools/streetview/wall_fixes.py`，在 `walls.py` 之後執行）；全部老公寓的窗、鐵窗與陽台加上遮雨棚，冷氣改成有風扇的室外機。**哪一戶有遮雨棚、冷氣是推測**，依屋齡機率決定。
- 騎樓（2026-12-29）：有沒有騎樓改以街景照片的判讀為準，逐面牆決定（`data/street_facts/arcades.json`，由 `tools/streetview/arcades.py` 產生；人工複查的例外在 `tools/streetview/arcade_review.json`）。照片看不清楚的維持原樣。
  店面線由 `tools/blender/arcade.py` 計算，深度 3 m，放不下改 2.4 m；**深度是統一值，不是該棟實測**。輪廓太窄、照片正面比樓房輪廓後退 2.5 m 以上、或樓高不到 7 m 的沒有做。
- 試玩後修正（2026-12-29）：
  - 機車、行人、招牌與路燈不再陷進人行道（人行道鋪面比地形高 0.17 公尺，擺放時改用看得到的地面高度 `Gq`／`Gr`）。檢查：`python3 tools/test/ground_check.py`。少數站在鋪面邊緣的物件仍有約 0.17 公尺的落差。
  - 漫步模式的車被撞會動：依質量交換動量、偏心會轉向、輪胎摩擦減速，不會穿進建物；行駛中的車停幾秒後回到車道，回不去的留在原地。賽道模式在 Rapier 沒載入時也有同樣反應。檢查：`python3 tools/test/npc_hit_check.py 0`。
  - 白天晴天的天空、樹葉、外牆顏色依臺北街景照片的量測值校正。
  - 有中央分隔島的路（西藏路、艋舺大道、仁愛路、新生南路、中山南路等）由紅磚人行道改回綠籬與草帶。
- 實景貼近度的量尺（2026-12-29）：「像不像這個地點」與「看起來真不真實」分開量，並附誤差範圍；做法、目前數字與限制見 `tools/streetview/ruler/README.md`。下一條提到的相似度分數是修正相機俯仰角之前的舊數字。
- 行道樹大小與萬華車站天橋（2026-12-29）：行道樹整體放大（寬 1.2 倍、高 1.4 倍）；倍率是用 66 組實景照片的相似度分數試出來的（1.0／1.08 倍 44.6 分，1.2／1.4 倍 46.3 分，再大反而下降），原因是由照片雕刻出的樹冠偏小。萬華車站前艋舺大道的人行天橋、南側有頂步道與燈籠路燈由 `footbridge.js` 繪製，資料在 `data/street_facts/footbridges.json`：天橋路線取自 OpenStreetMap（ODbL），**高度、屋頂、樓梯塔、有頂步道、路燈與那一排行道樹的位置是依 2021–2025 年 Mapillary 街景照片推估，不是測量值**。相似度截圖工具 `tools/test/street_shots.py` 改成等街景建完再拍（先前畫面變慢時會拍到未載完的街景，分數失真）。
- 實景外牆（2026-12-28）：`models/taipei/street/photo/` 是二樓以上外牆的照片拼貼，取自 Mapillary 貢獻者的照片，拉正、調光、拼接而成，以 **CC BY-SA 4.0** 釋出，攝影者名單在該目錄的 `CREDITS.md`。只用照片裡判定為樓房的部分，招牌與看板以影像分割排除、殘留的文字再以 macOS Vision 模糊（仍有少數商家招牌留在牆上），被擋住的地方以同一面牆的其他樓層補上，所以細節不完全等於實況。製作程式 `tools/streetview/photo_walls.py`、`photo_pages.py`、`photo_credits.py`。
- 行道樹與路面（2026-12-28）：`trees.js` 在載入時產生樹幹枝條與透明葉片，並現場拍成遠處用的樹卡；葉叢（`models/props/leaves/spray_*.webp`）裁自 Mapillary 貢獻者的街景照片，以 **CC BY-SA 4.0** 釋出，名單在該目錄的 `CREDITS.md`，製作 `tools/trees/photo_leaves.py`；棕櫚葉、樹皮、柏油貼圖為 AI 生成（Google Gemini 圖像模型，經 Antigravity），提示詞 `tools/trees/jobs.json`、後製 `tools/trees/prepare.py`。預設天氣改為晴時多雲，手機「中」畫質也有影子（隔格更新）。
- 街上活動（2026-12-28）：`life.js` 畫人行道上的行人（走路、滑手機、聊天）與側街停等的車，都不在賽道上。漫步模式的行人會閃避，也會被撞倒（見下一條）；賽道模式關掉「賽道邊界」時也一樣。引道低於 3 公尺的橋下不站人。
- 事故、報案與警察（2026-12-30，漫步模式）：給國高中課堂在老師帶領下討論用。
  - 過程：以時速 8 公里以上撞到騎士或行人後，人、車倒地，玩家的車煞停。附近的路人停下來看，其中一位打 110；警車依號誌與速限開到現場，警察走到駕駛座旁，才打開說明面板。玩家可以留在現場，也可以開走；開走後由警車尋找，畫面不顯示警車在哪裡。警車被車隊擋住時，警察下車走過去；警車開不到的地方，畫面請玩家開到最近的街道等警察。暫停或打開選單時，街上的一切都停住。
  - 說明面板（`incident.js`）七頁：發生了什麼、為什麼來不及、可能的後果、該做什麼、法律責任、討論、資料來源。關閉後清除現場；也可以回到撞擊前再試一次。面板寫明「把車開到最近的街道」只是遊戲的限制，真實事故要留在現場。不畫血、不計分、沒有武器。
  - 賽道模式：「賽道邊界」預設開著，車子碰不到路人；關掉它，或邊界有缺口時，車子開得上人行道，撞到行人時車會停住、比賽中止，路人報案後打開同一個面板，可以重新起跑或回到選單；這個模式沒有警察。
  - **有出處的**：面板裡的法條、統計與停車距離，逐句列在 `docs/incident_sources.md`（2026-12-30 讀取）。機車滑行的摩擦係數 0.45 是 15 次賽道摔車以 GPS 實測的平均（標準差 0.09；Peck、Focha、Gloekler，*Motorcycle Sliding Friction for Accident Investigation*，ifz Forschungsheft 16，2014，[全文](https://static1.squarespace.com/static/52181f6ce4b00b7f8bab1355/t/55e0c60ae4b08ff871f20da9/1440794122806/Sliding+Motorcycle+Friction+for+Accident+Investigation.pdf)）；人體 0.66 是 Searle 拋射距離公式常用的數值之一，引自 Sullenberger，*Pedestrian Impact on Low Friction Surface*（SAE 2014-01-0470，https://saemobilus.sae.org/content/2014-01-0470），只讀過摘要。
  - **推測或遊戲自訂**：騎士、行人與警察的位置、數量、長相與衣著；騎士的數量對照 66 張街景照片裡的 57 位騎士調整，不是實際交通量。體重（騎士與行人 70、後座 60、機車 120 公斤）、彈起與碰撞係數、路人的反應時間、電話與警察說的話、五輛警車與十位警察、派車與尋找的規則、到場時間；開面板前的 3.5 秒、時速 8 公里、20 秒、15 公尺等數值也是遊戲的假設，不是警察勤務規定。救護車與 119 沒有做進遊戲，面板第 4 頁有說明。撞擊是簡化的模擬，不是事故重建，也不能用來判斷真實事故的傷勢或責任。
  - 模型與授權：騎士、行人、警察取自 Microsoft Rocketbox Avatar Library（Copyright (c) Microsoft Corporation，**MIT**，全文在 `models/riders/LICENSE`、`models/people/LICENSE`、`models/cops/LICENSE`），由 `tools/people/` 擺姿勢、簡化，騎士加安全帽，警察制服重新上色。倒地的動作先在 MuJoCo（Apache-2.0，只在製作時使用）裡模擬，再存成動畫。機車由 `tools/people/scooter.py` 以程式建模，是沒有廠牌的 125 cc 速克達。警車沿用車流的轎車，塗裝參考 Wikimedia Commons 的照片，只看過、沒有使用照片；不畫警徽、單位與編號，車牌空白。
  - 程式：`rider.js`（騎士）、`cops.js`（警車與警察的外觀）、`police.js`（巡邏、派車、尋找）、`life.js`（行人）、`roam.js`（車流與碰撞）。
  - 檢查（都在 `tools/test/`）：`incident_check.py all`、`pause_check.py`、`people_hit_check.py all`、`race_people_check.py 0`（賽道模式）、`police_story.py all`、`police_check.py`、`cop_check.py`、`rider_check.py`、`rider_traffic_check.py`、`npc_hit_check.py 0`；開場教學用 `tutorial_check.py`。
- 街道設施（2026-12-29）：`furniture.js` 依 `data/furniture.json` 擺放公車候車亭與站牌、公車專用道的長候車亭、YouBike 停車柱與車、變電箱與電信箱、消防栓、交通標誌、行人號誌、捷運出入口標示、郵筒、長椅、垃圾桶、車阻、圍欄、測速照相與門架式標誌牌，賽道兩旁與漫步模式的街道都有。擺放拆成每步約 1.5 毫秒的小工作，按下開始後陸續完成，也不等檔案下載；漫步時遠離的街區會收起，回來時照原樣放回。
  **種類與位置**由 `tools/prep_furniture.py` 從臺北市政府各機關、臺北自來水事業處、臺北大眾捷運股份有限公司與中華郵政股份有限公司的公開圖資轉出（政府資料開放授權條款第 1 版，2026-12-29 下載；每一份的名稱、機關、網址、資料集頁面更新日期都寫在該檔的 `meta`；YouBike 停車柱是 2021 年的位置，多數電信箱登記為 2003 年，人行道設施的調查日期不明，可能與現況不同）；測速照相與圍欄取自 OpenStreetMap（ODbL 1.0，© OpenStreetMap contributors）；5 座門架式標誌牌、羅斯福路一段的 1 座候車亭與 1 支捷運標示是從街景照片讀出的位置，沿道路方向可能差幾公尺。
  每一件都從圖資位置移到遊戲畫的路緣旁（最多約 6.5 公尺，測速照相 9 公尺），放在遊戲實際畫出的人行道面上；會壓到車道、側街、斑馬線、建物、樹、停放機車的就略過並依原因計數（`TGPFurniture.stats()`）。
  **以下是推測**：所有外觀、尺寸細節與舊化；標誌圖資沒有方向，朝向取最近車道的來車方向；圖資只列桿子的標誌桿上掛什麼牌（單行道、禁止進入、路名、停車場依地圖，其餘按比例分配）；速限牌不猜：圖資只有桿子時不掛有數字的牌，圖資列出的 4 面速限標誌（2 面 40、2 面 50）緊鄰匝道或快速道路、沒有方向，也不畫，門架上的 50 只掛在遊戲速限是 50 的街道；沒有列在圖資裡的「機慢車兩段左轉」牌；行人號誌掛在哪些號誌桿；哪些停車柱上有車。不可當作實際交通管制依據。牌面依《道路交通標誌標線號誌設置規則》的形狀與顏色以程式畫出，地名只用圖資、地圖或照片上有的；不放廣告與商標。沒有碰撞，行人會繞開。
  檢查：`python3 tools/test/clutter_check.py --headless`（不壓車道、側街、建物、樹幹，互不重疊，車道上方淨高至少 4.6 公尺）、`python3 tools/test/ground_check.py --headless`（底面離地或沉入超過 3 公分即不合格）；兩者都跑三區、賽車與漫步兩種模式。
- 停車格與標線（2026-12-29）：路邊汽車與機車停在臺北市公告的停車格上。`data/parking.json` 由 `tools/prep_parking.py` 從「臺北市路邊停車格位」圖資轉出（只取位置、大小與種類），`parking.js` 把每一格貼齊遊戲的路緣，行車路線自動讓開。圖資在地圖範圍內有 145,110 格，落在遊戲街道上的有 96,409 格（多數是機車格）。遊戲沒有畫的巷弄、位置放不下的格子略過；格子裡停什麼車、停不停是隨機的。漫步模式另在路面夠寬、沒有停車格的路邊放臨時停靠的車（不畫格線），**停在哪裡是推測**。漫步模式撞到汽車會推開，撞到機車會倒。60 公尺內的轎車與休旅車用 `models/cars/parked.bin`（出處見 `models/cars/CREDITS.md`）。
  緣石紅黃漆、分隔島旁黃實線、路口前的直行箭頭、實線車道線與「50」標字依《道路交通標誌標線號誌設置規則》的樣式畫；**哪一段是紅線、哪一段是黃線是推測**（找不到可下載的圖資，斑馬線旁除停車格與分隔島外一律紅線，其餘依街景照片的大致比例分配），不可當作實際停車依據。
  檢查：`python3 tools/test/parked_check.py 0`（汽車與機車不壓到斑馬線、側街、建物與行車路線，汽車不互相重疊）、`python3 tools/test/road_life_check.py 0 race`（標線、賽道旁的車）與 `… 0 walk`（漫步的車流）。
  人物取自 Microsoft Rocketbox Avatar Library（Copyright (c) Microsoft Corporation，**MIT**），授權全文在 `models/people/LICENSE`；以 `tools/people/` 簡化並烘成頂點動畫，放在 `models/people/`；車輛由程式建模。檢查：`python3 tools/test/life_check.py 0 1 2`。
- 路面、人行道與路燈（2026-12-29）：`ground.js`，資料 `data/ground.json`、`data/ground.bin`（由 `tools/prep_ground.py` 轉出）。**實際資料**：車道上的人手孔與閥盒蓋 30,833 個的位置（臺北市政府工務局 https://data.gov.tw/dataset/146013 等；其中包含臺北自來水事業處的地下式消防栓 https://data.gov.tw/dataset/128639；管線單位註明位置僅供參考）、路燈 53,279 盞的位置、高度與燈數（工務局公園路燈工程管理處 https://data.gov.tw/dataset/128270，併入新建工程處的桿類調查 https://data.gov.tw/dataset/134911），樹穴用新建工程處樹穴圖資（https://data.gov.tw/dataset/134908）的中位尺寸；都是政府資料開放授權條款第 1 版，完整清單在 `data/ground.json` 的 `sources`。**照片判讀**：22 條街的人行道鋪面（74 處，Mapillary 街景照片，只記判讀結果），以及機車停等區的騎士圖形、內側車道「禁行機車」（只畫在照片看得到的街道）、信義路二段的綠色自行車道、行人穿越處的黃色導盲磚。**推測**：圖資沒有寬度的孔蓋用常見大小代替，連形狀也不明的畫成圓形；其他街道的鋪面依同一區照片的比例抽選；信義、松山、中山、大同等 2026-12-30 新增的區域沒有判讀過照片，借用大安、中正、萬華的比例；柏油的切割修補、裂縫、輪跡與油漬，緣石旁的水溝蓋板（約每 8 公尺一個）與混凝土溝緣，路緣斜坡（一律畫在斑馬線兩端），最右車道的直行加右轉箭頭，路燈燈臂的方向，以及照片沒拍到的街道的燈桿樣式。路燈落在遊戲車道上或樹幹旁時會移開（最多 4.8 公尺），高架橋橋面範圍內、燈頭高過橋面的立在橋面邊緣；圖資沒有高度的（14,424 盞）與離街道較遠的只留燈光，找不到位置立桿的不畫。橋面上的燈其實立在橋上還是橋下，圖資沒有寫，這裡是推測。照片裡沒有看到「慢」字，所以沒有畫。
- 夜間路燈（2026-12-28）：`lamps.js` 把整條賽道的路燈光烘成一張小圖，路面、樹、人、車、牆都讀同一張，不增加燈光與繪製次數；白天不計算。
- 休閒逛街模式（2026-12）：在臺北市街道自由兜風，不走賽道。`roam.js`（路網、紅綠燈、車流、自動巡航）、`cockpit.js`（車內儀表與可點的中控螢幕）、`cruise.js`（引擎聲、電台）、`roadcar.js`（車輛材質與燈光）、`models/cars/`（五台真實車款，各 0.2～0.6 MB、含車輪 3～9 萬個三角形）。
  車款改自 Sketchfab 作者以 CC BY／CC BY-SA 公開的模型，出處見 `models/cars/CREDITS.md`，由 `tools/cars/convert.py`（Blender）轉換；與各車廠無關。
  8 個電台 48 首為 AI 生成（Google Flow Music），見 `audio/radio/CREDITS.md`。引擎聲由程式合成，不是實車錄音。
  車內直接點中控螢幕換台、調音量與巡航速度，拖曳畫面看窗外。按鍵：C 車內／車外、1～8 選電台、B 下一首、逗號／句號音量、G 自動／手動、− / = 巡航速度；轉向或煞車就交還手動。檢查：`python3 tools/test/cruise_check.py ui|cars|race`，長時間車流模擬：`python3 tools/test/roam/sim.py 600 sport,suv 0`。
- 寫實化（2026-12）：陰天打光（AgX 色調、軟陰影、霧），以 Mapillary 實景照語意分割後比對校色（game.js 的 `CAL`）；
  路口街道雜物（停放機車、直立招牌、箱子、盆栽、電線），`tools/test/clutter_check.py` 逐點確認沒有雜物落在車道、側街或建物內；
  OSM 雙向分隔道路的分隔島改成綠帶加樹籬；撞車示範 `tools/test/crash_demo.py`。

- 地圖擴大（2026-12-30）：漫步模式多了三個起點（信義計畫區、松山車站西側、南京敦化）。松山車站本身在地圖外。能開的街道約 560 公里（原本約 235 公里）；離地圖邊界 8 公尺處車子會停下。紅綠燈的位置取自地圖，**燈號的秒數與連鎖是遊戲自訂**；警車的 11 個巡邏點依路網距離挑選，**不是真實的派出所位置**，每次用離玩家最近的五個。
  高架橋的**橋墩位置是規則推測**：每 30 公尺一根，會壓到底下車道的沿橋移開、縮窄或改成跨路的門形柱，放不下就不畫；橋面的高度也是依圖層推估。
  檢查：`python3 tools/test/all.py`（全部測試依序或平行執行）、`python3 tools/test/map_check.py data|roads|sweep|drive|edge|perf`。

- `tools/test/`：回歸測試與量測工具（建物有沒有長在車道裡、行車線、電腦車模擬、賽車性能、畫面效能、新手機器人）。`python3 tools/test/run.py quick` 約 35 秒跑完不需要獨佔電腦的檢查，說明見 `tools/test/README.md`。

線上對戰使用 claude.ai Artifact 的即時房間功能，只在 claude.ai 上開啟時可用；GitHub Pages 版本支援單人計時與電腦對手。

資料來源：內政部 20 公尺網格數值地形模型與數值地表模型（政府資料開放授權條款第 1 版，2026 年取得）；臺北市 3D 近似建物模型（sheethub/tpe3d）；道路與部分建物輪廓 © OpenStreetMap contributors（ODbL）；永和、中和部分建物輪廓：East Asian buildings（https://doi.org/10.5281/zenodo.8174931 ，CC BY 4.0，經 Overture Maps，位置與形狀有修改）；人行道（永和路寬推估）：內政部國土管理署；永和、中和的狹小巷道清冊、路燈、公車站位、YouBike、測速照相、路邊停車格：新北市政府及其交通局、消防局、警察局（以上政府資料開放授權條款第 1 版，2026-12-31 取得）；遠山：Copernicus DEM GLO-30（© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA）；遠處高樓：© OpenStreetMap contributors、Overture Maps Foundation（ODbL）；人手孔、路燈與樹穴：臺北市政府工務局（含公園路燈工程管理處、新建工程處）、臺北自來水事業處；街道設施：臺北市政府工務局、交通局、環境保護局、臺北市公共運輸處、臺北市交通管制工程處、臺北自來水事業處、臺北大眾捷運股份有限公司、中華郵政股份有限公司（以上為政府資料開放授權條款第 1 版，2026-12-29 取得，逐份清單在 `data/ground.json` 與 `data/furniture.json`）；路邊停車格位：臺北市停車管理工程處（政府資料開放授權條款第 1 版，https://data.gov.tw/dataset/128288，2026-12-18 版）。外牆照片貼圖（`data/facades/`）：Mapillary 貢獻者，CC BY-SA 4.0（名單見 `data/facades/CREDITS.md`）；實景外牆（`models/taipei/street/photo/`）：Mapillary 貢獻者，CC BY-SA 4.0（名單見該目錄 `CREDITS.md`）。物理引擎 Rapier：Dimforge，Apache-2.0。
