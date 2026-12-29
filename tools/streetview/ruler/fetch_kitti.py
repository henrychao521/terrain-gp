#!/usr/bin/env python3
"""Fetch only the frames ref_twin.py needs from the public KITTI raw zips (CC BY-NC-SA 3.0; never into the repository).

  python3 tools/streetview/ruler/fetch_kitti.py EXT/kitti      60 left colour frames of each of 2011_09_26 drives 0009, 0011, 0018

HTTP range requests on each zip's index, so about 140 MB is read instead of 1.3 GB.
"""
import io, os, struct, sys, zlib, zipfile, urllib.request, concurrent.futures as cf
OUT = sys.argv[1]; UA = {'User-Agent': 'doc-check/1.0'}
def rng(url, a, b):
    for _ in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers={**UA, 'Range': f'bytes={a}-{b}'}), timeout=120).read()
        except Exception as e: err = e
    raise err
for d in ('0009', '0011', '0018'):
    url = f'https://s3.eu-central-1.amazonaws.com/avg-kitti/raw_data/2011_09_26_drive_{d}/2011_09_26_drive_{d}_sync.zip'
    size = int(urllib.request.urlopen(urllib.request.Request(url, headers=UA, method='HEAD'), timeout=60).headers['Content-Length'])
    tail = rng(url, size - 4 * 1024 * 1024, size - 1)
    class F(io.RawIOBase):  # the index sits in the last megabytes: serve those from memory
        def __init__(s): s.p = 0
        def seekable(s): return True
        def readable(s): return True
        def tell(s): return s.p
        def seek(s, o, w=0): s.p = o if w == 0 else s.p + o if w == 1 else size + o; return s.p
        def read(s, n=-1):
            n = size - s.p if n < 0 else n; a = s.p - (size - len(tail)); assert a >= 0, 'index larger than the tail'; s.p += n; return tail[a:a + n]
    names = [i for i in zipfile.ZipFile(F()).infolist() if '/image_02/data/' in i.filename and i.filename.endswith('.png')]; names.sort(key=lambda i: i.filename)
    n = len(names); sel = names[2::max(1, n // 60)][:60]; print(d, 'frames', n, 'take', len(sel), flush=True)
    def get(i):
        p = os.path.join(OUT, i.filename)
        if os.path.exists(p): return 0
        raw = rng(url, i.header_offset, i.header_offset + 30 + 600 + i.compress_size); nl, el = struct.unpack('<HH', raw[26:30]); body = raw[30 + nl + el:30 + nl + el + i.compress_size]
        data = body if i.compress_type == 0 else zlib.decompressobj(-15).decompress(body); assert len(data) == i.file_size
        os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(data); return len(data)
    with cf.ThreadPoolExecutor(12) as ex: print(d, 'bytes', sum(ex.map(get, sel)), flush=True)
    open(os.path.join(OUT, f'frames_{d}.txt'), 'w').write(f'{n}\n' + '\n'.join(i.filename for i in sel))
print('kitti done')
