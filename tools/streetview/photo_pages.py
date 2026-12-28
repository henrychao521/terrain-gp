"""The pages of photo_walls.py for the game: people and lettering (billboards: portraits, telephone numbers) blurred with macOS Vision, then WebP.

  venv/bin/python tools/streetview/photo_pages.py <dir with <tile>.p<n>.jpg and .photo.json> <out dir>
"""
import glob, json, os, sys
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageFilter
# walls (index in <tile>.walls.json) looked at and turned down: portraits on billboards the segmentation took for wall, telephone numbers, night shots, blurred ones, tree trunks, traffic lights, another building laid askew
DROP = {'t_0_3': (26, 43),
        't_1_3': (71, 77, 132, 171, 175, 180, 200, 210, 211, 213, 214, 230, 242, 260, 306),
        't_1_4': (3, 50, 65, 67, 81, 97, 116, 126, 135, 163, 168, 191, 199, 201, 204, 211, 212, 216, 219, 220, 235, 244, 247, 255),
        't_2_3': (1, 4, 88, 97, 132, 133, 168, 169, 181, 186, 187),
        't_2_4': (7, 90, 99, 137, 195, 222, 223, 228, 237, 258, 283, 293, 298, 320, 325, 336, 348, 352, 359, 384, 393, 397, 418, 432, 485, 486, 487, 492, 505, 508, 543, 549, 554, 616),
        't_4_3': (345, 349),
        't_4_4': (111, 187, 196, 276, 293, 301, 318, 319, 322),
        't_5_3': (31, 37, 46, 64, 112, 131, 164, 190, 208, 210, 225, 240, 256, 257),
        't_5_4': (35, 155, 166, 167, 168, 170, 182, 183, 194, 201, 202),
        't_6_3': (14, 15, 16, 32, 100, 101, 102, 138, 159, 171, 230, 239, 271, 286, 299, 301, 308, 319, 323, 325, 333, 386, 392, 396),
        't_6_4': (8, 33, 38, 179, 210, 225, 228, 262, 264, 278, 283, 284, 294, 310, 312, 315, 328, 338, 340, 342, 345, 361, 362, 366, 371, 372, 413, 433, 442, 444, 448, 475, 476, 490, 569, 583, 593, 595, 603, 610, 612, 615, 630, 631, 644, 645),
        't_6_5': (122, 192, 197, 213, 219, 230, 239, 241, 242, 249, 255, 258, 259, 261, 286, 304, 312, 347, 387, 402, 445, 454, 456, 457, 464),
        't_7_3': (28, 58, 67)}
LOW = 5  # m: lower photo strips are mostly awnings and wires, a patchwork
CUT, STEP, UPS = 768, 640, (1, 2, 3, 4)  # what Vision finds changes with the enlargement: all of them together
def out_of(tile, J):
    return {str(k) for k in DROP.get(tile, ())} & set(J['walls']) | {k for k, w in J['walls'].items() if w[6] - w[5] < LOW}
def boxes(im):
    import Quartz, Vision
    from Foundation import NSData
    import io
    out = []; N = im.size[0]
    for y0 in range(0, N - 128, STEP):
        for x0 in range(0, N - 128, STEP):
            c = im.crop((x0, y0, min(N, x0 + CUT), min(N, y0 + CUT))); w0, h0 = c.size
            if c.resize((8, 8)).getextrema() == ((120, 120),) * 3: continue
            for UP in UPS:
              b = io.BytesIO(); c.resize((w0 * UP, h0 * UP), Image.BICUBIC).save(b, 'PNG', compress_level=1); d = b.getvalue()
              hum = Vision.VNDetectHumanRectanglesRequest.alloc().init(); hum.setUpperBodyOnly_(True); txt = Vision.VNRecognizeTextRequest.alloc().init(); txt.setRecognitionLevel_(0); txt.setRecognitionLanguages_(['zh-Hant', 'en-US'])
              rq = [Vision.VNDetectFaceRectanglesRequest.alloc().init(), hum, txt]; done, err = Vision.VNImageRequestHandler.alloc().initWithData_options_(NSData.dataWithBytes_length_(d, len(d)), None).performRequests_error_(rq, None)
              if not done: raise SystemExit(f'Vision did not run (over ssh it does not): {err}')
              for k, r in enumerate(rq):
                  for o in r.results() or []:
                      if o.confidence() < (.2, .3, .2)[k]: continue
                      if k == 2 and len(o.topCandidates_(1)[0].string().strip()) < 2: continue
                      q = o.boundingBox(); px, py = q.size.width * w0 * .12 + 1, q.size.height * h0 * .12 + 1
                      out.append((k, x0 + q.origin.x * w0 - px, y0 + (1 - q.origin.y - q.size.height) * h0 - py, x0 + (q.origin.x + q.size.width) * w0 + px, y0 + (1 - q.origin.y) * h0 + py))
    return out
def page(job):
    f, out = job; im = Image.open(f).convert('RGB'); n = [0, 0, 0]; N = im.size[0]; tile, pg = os.path.basename(f)[:-4].split('.p')
    J = json.load(open(f'{os.path.dirname(f)}/{tile}.photo.json'))
    for k in out_of(tile, J):
        w = J['walls'][k]
        if w[0] == int(pg): (a, b), (c, d) = sorted((w[1], w[3])), sorted((1 - w[2], 1 - w[4])); im.paste((120, 120, 120), (max(0, int(a * N) - 2), max(0, int(c * N) - 2), int(b * N) + 3, int(d * N) + 3))
    for k, *b in boxes(im):
        b = [max(0, int(b[0])), max(0, int(b[1])), min(im.size[0], int(b[2]) + 1), min(im.size[1], int(b[3]) + 1)]
        if b[2] - b[0] < 3 or b[3] - b[1] < 3: continue
        im.paste(im.crop(b).filter(ImageFilter.GaussianBlur(max(2.5, min(b[2] - b[0], b[3] - b[1]) / (5 if k < 2 else 4)))), b[:2]); n[k] += 1
    t = os.path.join(out, os.path.basename(f)[:-4]); im.save(t + '.webp', quality=80, method=5); im.resize((im.size[0] // 2,) * 2, Image.BOX).save(t + 's.webp', quality=78, method=5); return os.path.basename(t), n
if __name__ == '__main__':
    src, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
    for f in glob.glob(f'{out}/*.webp') + glob.glob(f'{out}/*.photo.json'): os.remove(f)
    for f in glob.glob(f'{src}/*.photo.json'):
        J = json.load(open(f)); t = os.path.basename(f)[:-11]
        for k in out_of(t, J): J['walls'].pop(k)
        json.dump(J, open(f'{out}/{t}.photo.json', 'w'), separators=(',', ':'))
    with ProcessPoolExecutor(4) as ex:
        for t, n in ex.map(page, [(f, out) for f in sorted(glob.glob(f'{src}/*.jpg'))]): print(t, 'faces, people, lettering:', *n)
