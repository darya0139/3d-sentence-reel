"""Cuts the speaker out: cutout.py clip.mp4 outdir gray(0/1) cropBottom first-last[,first-last...] part parts"""
import os
import sys
import cv2
import numpy as np
from rembg import new_session, remove

src, out, gray, crop = sys.argv[1], sys.argv[2], sys.argv[3] == '1', float(sys.argv[4])
want = sorted({f for r in sys.argv[5].split(',') for a, b in [map(int, r.split('-'))] for f in range(a, b + 1)})
part, parts = int(sys.argv[6]), int(sys.argv[7])
want = set(want[len(want) * part // parts:len(want) * (part + 1) // parts])
net = new_session('u2net_human_seg', providers=['CPUExecutionProvider'])


def guided(g, p, r, eps):
    """Snap the coarse mask to the edges in the picture."""
    b = lambda a: cv2.boxFilter(a, -1, (2 * r + 1, 2 * r + 1))
    mg, mp = b(g), b(p)
    a = (b(g * p) - mg * mp) / (b(g * g) - mg * mg + eps)
    return b(a) * g + b(mp - a * mg)


cap, i = cv2.VideoCapture(src), 0
while want and i <= max(want):
    ok, f = cap.read()
    if not ok:
        break
    p = f'{out}/{i:04d}.png'
    if i in want and not os.path.exists(p):
        m = np.asarray(remove(f[:, :, ::-1], session=net, only_mask=True)).astype(np.float32) / 255
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        a = np.clip((guided(g.astype(np.float32) / 255, m, 7, 1e-3) - .12) / .76, 0, 1)
        a[m < .03] = 0
        img = np.dstack([g, g, g] if gray else [f])
        h = round(f.shape[0] * (1 - crop))
        cv2.imwrite(p + '.tmp.png', np.dstack([img, (a * 255).astype(np.uint8)])[:h], [cv2.IMWRITE_PNG_COMPRESSION, 3])
        os.replace(p + '.tmp.png', p)
    i += 1
