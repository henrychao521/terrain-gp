# 沿街立面的照片來源

立面、樓高與招牌資料（本目錄、`models/taipei/*.walls.json`、`models/taipei/street/signs*`）依下列 Mapillary 貢獻者的街景照片判讀而成，以 CC BY-SA 4.0 釋出。照片原圖不在本 repo。

| 攝影者 | 照片數 |
|---|---|
| [heretpe2019](https://www.mapillary.com/app/user/heretpe2019) | 631 |
| [hcyen](https://www.mapillary.com/app/user/hcyen) | 425 |
| [irvinfly](https://www.mapillary.com/app/user/irvinfly) | 355 |
| [alllenwang](https://www.mapillary.com/app/user/alllenwang) | 106 |
| [Kevin_Omnig](https://www.mapillary.com/app/user/Kevin_Omnig) | 69 |
| [lisbethw1130](https://www.mapillary.com/app/user/lisbethw1130) | 60 |
| [littlebtc](https://www.mapillary.com/app/user/littlebtc) | 29 |
| [supaplex](https://www.mapillary.com/app/user/supaplex) | 23 |
| [raymond2828520](https://www.mapillary.com/app/user/raymond2828520) | 15 |
| [shangkuanlc](https://www.mapillary.com/app/user/shangkuanlc) | 12 |
| [sammy197](https://www.mapillary.com/app/user/sammy197) | 10 |
| [tryweb](https://www.mapillary.com/app/user/tryweb) | 7 |
| [meng](https://www.mapillary.com/app/user/meng) | 7 |
| [jiazheng](https://www.mapillary.com/app/user/jiazheng) | 4 |
| [letitiacaesa](https://www.mapillary.com/app/user/letitiacaesa) | 3 |
| [ben890804](https://www.mapillary.com/app/user/ben890804) | 3 |
| [tangyuxuan](https://www.mapillary.com/app/user/tangyuxuan) | 2 |
| [monica_migu](https://www.mapillary.com/app/user/monica_migu) | 2 |
| [fish](https://www.mapillary.com/app/user/fish) | 2 |
| [filipb](https://www.mapillary.com/app/user/filipb) | 1 |
| [josephine__12](https://www.mapillary.com/app/user/josephine__12) | 1 |
| [jou](https://www.mapillary.com/app/user/jou) | 1 |
| [yiu](https://www.mapillary.com/app/user/yiu) | 1 |
| [casehsu](https://www.mapillary.com/app/user/casehsu) | 1 |

## canopy.json（樹冠寬高與補列的樹）

由 5283 張 Mapillary 照片（CC BY-SA 4.0）的分割結果推算，未收錄照片本身；本檔同樣以 CC BY-SA 4.0 授權。攝影者與張數：

[heretpe2019](https://www.mapillary.com/app/user/heretpe2019) 2134、[hcyen](https://www.mapillary.com/app/user/hcyen) 1751、[irvinfly](https://www.mapillary.com/app/user/irvinfly) 577、[alllenwang](https://www.mapillary.com/app/user/alllenwang) 164、[littlebtc](https://www.mapillary.com/app/user/littlebtc) 157、[lisbethw1130](https://www.mapillary.com/app/user/lisbethw1130) 147、[Kevin_Omnig](https://www.mapillary.com/app/user/Kevin_Omnig) 103、[supaplex](https://www.mapillary.com/app/user/supaplex) 84、[raymond2828520](https://www.mapillary.com/app/user/raymond2828520) 71、[tryweb](https://www.mapillary.com/app/user/tryweb) 27、[josephine__12](https://www.mapillary.com/app/user/josephine__12) 16、[monica_migu](https://www.mapillary.com/app/user/monica_migu) 12、[letitiacaesa](https://www.mapillary.com/app/user/letitiacaesa) 8、[meng](https://www.mapillary.com/app/user/meng) 8、[jou](https://www.mapillary.com/app/user/jou) 7、[tangyuxuan](https://www.mapillary.com/app/user/tangyuxuan) 4、[jiazheng](https://www.mapillary.com/app/user/jiazheng) 4、[ben890804](https://www.mapillary.com/app/user/ben890804) 4、[sammy197](https://www.mapillary.com/app/user/sammy197) 2、[filipb](https://www.mapillary.com/app/user/filipb) 1、[avanal](https://www.mapillary.com/app/user/avanal) 1、[yiu](https://www.mapillary.com/app/user/yiu) 1


## extra_buildings.json（補列的建物）

建物輪廓與部分樓層、高度：© OpenStreetMap contributors，[ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)，經 Overture Maps 取得；本檔為其衍生資料庫，同樣以 ODbL 1.0 釋出。部分高度由 Mapillary 街景照片量測。

2026-12-30 由 `tools/fill_old_part.py` 在檔尾再加 2,691 棟（`id` 以 `tpe3d:` 或 `osm:` 開頭），逐棟的 `src`、`how` 註明高度怎麼來：
`tpe3d:` 的輪廓與高度取自臺北市 3D 近似建物模型（臺北市政府，政府資料開放授權條款第 1 版）；`osm:` 的輪廓取自 OpenStreetMap（Geofabrik 的臺灣檔，2026-12-29），高度依序用 OSM 高度、內政部 20 公尺 DSM 減 DTM、OSM 樓層（每層 3.2 公尺加 2 公尺），都沒有的取鄰近建物中位數，那是推測。同一支程式加在 `data/taipei.json` 檔尾的 2,587 棟來源相同（見該檔 `bsrc`），也是 OpenStreetMap 的衍生資料（ODbL 1.0）。
