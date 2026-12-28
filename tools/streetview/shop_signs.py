#!/usr/bin/env python3
"""Signs for shops whose own sign no street photo shows: one page of generic trade names, by kind of shop.

  python3 tools/streetview/shop_signs.py [--out models/taipei/street]

Every word here names a trade (noodles, hardware, pharmacy ...), never a business: these signs are made up, unlike the ones signs.py
redraws from readings. street.js hangs them only where a front has a shop and no sign was read (TGPStreet, dressing). Writes
signs_common.webp and the "common" entry of atlas.json: {kind: {"f": [[u0, v0, u1, v1, aspect], ...], "b": [...]}} (f: over the shop, b: blade).
"""
import argparse, json, os, random, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import signs as S

W = {  # kind: (names over the shop, names on blades)
    'eatery': (['牛肉麵', '小吃店', '滷肉飯 便當', '水餃 鍋貼', '家常快炒', '自助餐', '麵飯 小菜', '排骨便當', '羊肉羹 炒麵', '火鍋'], ['牛肉麵', '滷肉飯', '快炒', '便當', '火鍋']),
    'breakfast': (['早餐店', '燒餅 油條 豆漿', '蛋餅 漢堡 紅茶'], ['早餐', '豆漿']), 'drinks': (['冷飲 冰品', '現泡茶飲', '果汁 豆花'], ['飲料', '冰品']),
    'cafe': (['咖啡 簡餐', '咖啡館', '日式料理', '餐酒館'], ['咖啡', '日本料理']), 'grocery': (['水果行', '新鮮蔬果', '南北雜貨'], ['水果', '雜貨']),
    'hardware': (['五金行', '水電材料行', '電器行 維修', '油漆 五金 百貨', '鎖匙 刻印', '家用百貨'], ['五金', '水電行', '鎖匙', '電料']),
    'clothes': (['服飾', '成衣批發', '鞋店', '平價服飾', '布行 窗簾'], ['服飾', '皮鞋', '布行']), 'scooter': (['機車行', '輪胎 機油 保養', '機車修理'], ['機車', '輪胎']),
    'clinic': (['牙醫診所', '中醫診所', '內科 小兒科診所', '復健診所'], ['牙醫', '中醫診所', '診所', '復健科']), 'pharmacy': (['健保藥局', '藥局', '中藥行'], ['藥局', '中藥']),
    'salon': (['美髮', '理髮廳', '髮型設計'], ['美髮', '理髮']), 'optical': (['眼鏡行', '鐘錶 眼鏡'], ['眼鏡', '鐘錶']), 'books': (['文具行', '影印 印刷', '書局'], ['文具', '影印', '印刷']),
    'convenience': (['便利商店', '菸酒 飲料 雜貨'], ['便利商店']), 'incense': (['香舖 金紙', '佛具 神桌'], ['佛具', '香舖']),
    'office': (['不動產 租售', '代書事務所', '旅行社', '文理補習班', '保險 理財'], ['補習班', '會計事務所', '律師', '旅行社', '才藝教室']), 'shutter': (['刻印 鐘錶', '國術館', '裝潢 木作', '電機行', '租'], ['當舖', '國術館', '刻印', '裝潢']),
    'upper': ([], ['補習班', '牙醫', '會計師', '美容護膚', '健身', '語言中心', '才藝班', '鋼琴教室', '律師', '瑜珈']),
}
COL = [('#b3202a', '#f7f2e6'), ('#f2f0e8', '#b3202a'), ('#f0c01e', '#a51d22'), ('#1f4f9c', '#f5f5f0'), ('#f1f1ec', '#1f4f9c'), ('#1c6f43', '#f4f3ea'), ('#d9661c', '#fbf4e4'), ('#2b2b2d', '#ecd9a8'), ('#eceae2', '#26262a'),
       ('#6a2331', '#f0dfb5'), ('#123a5e', '#f3d24a'), ('#4b3424', '#efe3cb'), ('#f3e4b2', '#7a1d1d'), ('#0f7f86', '#f6f6f0')]

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--out', default=os.path.join(S.REPO, 'models/taipei/street')); a = ap.parse_args(); rnd = random.Random(20261228); items = []; last = None
    for kind, (F, B) in W.items():
        for k, names in (('f', F), ('b', B)):
            for i, t in enumerate(names):
                c = rnd.choice([c for c in COL if c is not last]); last = c; n = len(t.replace(' ', ''))
                w, h = (rnd.choice([3.4, 4.0, 4.6]), .95) if k == 'f' else (.78, max(1.7, n * .74 + .3))
                items.append((f'{kind}|{k}|{i}', {'k': 'fascia' if k == 'f' else 'blade', 't': t, 'bg': c[0], 'fg': c[1], 'sure': 1}, w, h))
    _, res, size, wh, ppm, lost = S.page(('common', items, a.out, 92)); assert not lost, lost
    out = {}
    for key, s, w, h in items: kind, k, _ = key.split('|'); out.setdefault(kind, {'f': [], 'b': []})[k].append(res[key]['uv'] + [round(w / h, 3)])
    p = os.path.join(a.out, 'atlas.json'); J = json.load(open(p)); J['files']['signs']['common'] = 'signs_common.webp'; J['common'] = out; json.dump(J, open(p, 'w'), ensure_ascii=False, indent=0)
    print(len(items), 'signs', wh, f'{ppm:.0f} px/m', size // 1024, 'KB')
if __name__ == '__main__': main()
