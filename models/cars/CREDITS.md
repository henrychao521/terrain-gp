# 休閒逛街車款的模型出處

五台車都改自 Sketchfab 作者公開授權的 3D 模型（經 [Objaverse](https://huggingface.co/datasets/allenai/objaverse) 資料集取得）。
本專案的修改（`tools/cars/convert.py`）：移除內裝、減面、依實車軸距縮放、分出車輪、換材質與車色、改車牌字；Mini 另去除貼圖上的鏽蝕與磨損。

| 檔案 | 原作品 | 作者 | 授權 |
|---|---|---|---|
| `sport.glb` | [(FREE) Porsche 911 Carrera 4S](https://sketchfab.com/3d-models/d01b254483794de3819786d93e0e1ebf) | Karol Miklas | [CC BY-SA](https://creativecommons.org/licenses/by-sa/4.0/)（本檔同授權釋出） |
| `hatch.glb` | [Mini Cooper S](https://sketchfab.com/3d-models/b262744901a04cda823f17289d1a4847) | cenobyte | [CC BY](https://creativecommons.org/licenses/by/4.0/) |
| `sedan.glb` | [Mercedes E Class W212](https://sketchfab.com/3d-models/119c5e10733142b197aa53b86f6aeb04) | Peter_D | [CC BY](https://creativecommons.org/licenses/by/4.0/) |
| `suv.glb` | [Range Rover Evoque](https://sketchfab.com/3d-models/e0bb09118ab84fe0a0530bd0df2fd74a) | minghauLoh | [CC BY](https://creativecommons.org/licenses/by/4.0/) |
| `retro.glb` | [Fiat 500](https://sketchfab.com/3d-models/4606659ff31142e3b8080f995514452f) | Francesco Coldesina | [CC BY](https://creativecommons.org/licenses/by/4.0/) |

車名與廠徽屬各車廠所有，僅用來說明車款；本遊戲為非商業作品，與各車廠無關，也未經其贊助或認可。

`parked.bin`、`parked.json`：漫步模式路邊停放的車，由 `sedan.glb`、`suv.glb` 再減面而成（`tools/cars/parked.py`；移除看不到的面與休旅車字樣，不含貼圖），原作者與授權同上表（CC BY）。
