"""ycc_grid.py (runs on CT 185 in /work/fuse_chg, imports /work/fuse; env MED=5 BSC=14 BIL=4 JB=6 used 2026-12-23).
tcom-group diagonal grid on coloured (yellow) goods: undo the mark map plane by plane in Y/Cb/Cr (JPEG keeps colour at half
resolution, so the colour planes get a softer map and their own strength), then smooth what is left of the mark only on flat panels."""
import sys, os, json
sys.path.insert(0, '/work/fuse'); os.chdir('/work/fuse')
from run_single5 import *
import numpy as np, cv2
SIG=float(os.environ.get("SIG",4)); STD=float(os.environ.get("STD",5)); BIL=int(os.environ.get("BIL",3)); BSC=float(os.environ.get("BSC",10)); JB=float(os.environ.get("JB",4)); MED=int(os.environ.get("MED",0)); MSD=float(os.environ.get("MSD",3))
T = np.float32([[.114, .587, .299], [.5, -.331, -.169], [-.081, -.419, .5]])  # BGR -> Y, Cb, Cr (no offsets)
Ti = np.linalg.inv(T).astype(np.float32)
def tw(a): return a @ T.T
def fw(a): return a @ Ti.T
def corr(h, a, area):
    h = np.clip(h, -15, 15)[area]; a = a[area]; return float((h * a).sum() / np.sqrt((h * h).sum() * (a * a).sum() + 1e-6))
def clean(path, out):
    y = cv2.imread(path).astype(np.float32); g = y.mean(2)
    obj = cv2.GaussianBlur((y.min(2) < 235).astype(np.float32), (0, 0), 4) > .5
    if obj.sum() < 3000: obj = np.ones_like(obj)
    M = YM['g']; area = obj
    b = max((-hpc(y, warp(M, 0, 0, b), area), b) for b in (0, .5, .8, 1.1, 1.5))[1]
    dy, dx = max((-hpc(y, warp(M, dy, dx, b), area), dy, dx) for dy in (-.5, -.25, 0, .25, .5) for dx in (-.5, -.25, 0, .25, .5))[1:]
    if os.environ.get("FORCE"): b, dy, dx = map(float, os.environ["FORCE"].split(","))
    S = tw(y); info = ['b%.1f s%.2f,%.2f' % (b, dy, dx)]; P = []
    for ch, bb in ((0, (b,)), (1, (b + .8, b + 1.5, b + 2.2, b + 3)), (2, (b + .8, b + 1.5, b + 2.2, b + 3))):
        hp = hpf if ch == 0 else (lambda q: q - cv2.GaussianBlur(q, (0, 0), 8))
        best = None
        for b2 in bb:
            K, C = warp(M, dy, dx, b2); Cc = tw(C)[..., ch]; a = hp(np.clip(1 - K, 0, 1).astype(np.float32))
            for k in np.arange(-.5, 3.01, .05):
                Kk = 1 - k * (1 - K); U = (S[..., ch] - k * Cc) / np.maximum(Kk, .15)
                r = abs(corr(hp(U), a, area))
                if best is None or r < best[0]: best = (r, b2, k, U)
        P.append(best[3]); info.append('%s b%.1f k%.2f r%.3f' % ('YBR'[ch], best[1], best[2], best[0]))
    # local strength: what is left of the mark in each plane is regressed on the band-passed map in 24 px windows, edges of the goods left out
    K0, C0 = warp(M, dy, dx, b); A0 = np.clip(1 - K0, 0, 1).astype(np.float32)
    for ch in range(3):
        for sg in ((2.5, 8) if ch == 0 else (8,)):
            bl = (lambda q, s=sg: q - cv2.GaussianBlur(q, (0, 0), s))
            Ab = bl(cv2.GaussianBlur(A0, (0, 0), .01 + (0 if ch == 0 else 1.2)))
            for it in range(2):
                R = bl(P[ch]); kg = float((R * Ab)[area].sum() / ((Ab * Ab)[area].sum() + 1e-6))
                wgt = ((np.abs(R - kg * Ab) < 5) & area).astype(np.float32)
                kl = cv2.GaussianBlur(R * Ab * wgt, (0, 0), 24) / (cv2.GaussianBlur(Ab * Ab * wgt, (0, 0), 24) + 1e-4)
                P[ch] = P[ch] - np.clip(kl, -60, 60) * Ab
    F = fw(np.stack(P, 2))
    # flat panels: what is left inside the mark is replaced by the normalised average of the unmarked pixels around
    K, C = warp(M, dy, dx, b); al_ = np.clip(1 - K, 0, 1) + (np.abs(C).max(2) > 3) * .1
    mz = cv2.dilate((al_ > .01).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    w = (~mz).astype(np.float32); sm = np.zeros_like(F)
    for c in range(3):
        sm[..., c] = cv2.GaussianBlur(F[..., c] * w, (0, 0), SIG) / np.maximum(cv2.GaussianBlur(w, (0, 0), SIG), 1e-3)
    m1 = cv2.blur(F.mean(2) * w, (15, 15)) / np.maximum(cv2.blur(w, (15, 15)), 1e-3)
    m2 = cv2.blur((F.mean(2) ** 2) * w, (15, 15)) / np.maximum(cv2.blur(w, (15, 15)), 1e-3)
    flat = (np.sqrt(np.maximum(m2 - m1 * m1, 0)) < STD) & (cv2.blur(w, (15, 15)) > .15) & mz & (np.abs(F - sm).max(2) < 22)
    F[flat] = sm[flat]
    if BIL:
        B = np.clip(F, 0, 255).astype(np.float32)
        for _ in range(BIL): B = cv2.bilateralFilter(B, 9, BSC, 5)
        F[mz] = B[mz]
    if MED:
        U8 = np.clip(F, 0, 255).astype(np.uint8); Md = cv2.medianBlur(U8, MED).astype(np.float32); g = Md.mean(2)
        m1 = cv2.blur(g, (15, 15)); sd = np.sqrt(np.maximum(cv2.blur(g * g, (15, 15)) - m1 * m1, 0))
        fl = mz & (sd < MSD); F[fl] = Md[fl]
    if JB:
        Yc = cv2.cvtColor(np.clip(F, 0, 255).astype(np.uint8), cv2.COLOR_BGR2YCrCb).astype(np.float32)
        G = Yc[..., 0].copy()
        for c in (1, 2): Yc[..., c] = np.where(mz, cv2.ximgproc.jointBilateralFilter(G, Yc[..., c], -1, JB, 12), Yc[..., c])
        F = cv2.cvtColor(Yc.round().clip(0, 255).astype(np.uint8), cv2.COLOR_YCrCb2BGR).astype(np.float32)
    F = np.clip(F, 0, 255)
    F, _ = fuse5.finish(F, mz) if 'fuse5' in globals() else (F, 0)
    cv2.imwrite(out, F.round().clip(0, 255).astype(np.uint8)); return ' '.join(info) + ' flat%d' % int(flat.sum())
if __name__ == '__main__':
    import fuse5
    globals()['fuse5'] = fuse5
    for i in sys.argv[1:]:
        print(i, clean('img/%s.jpg' % i, '/work/fuse_chg/out/%s.png' % i), flush=True)
