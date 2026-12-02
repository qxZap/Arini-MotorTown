"""Real night sky maps for CrispSky (10 Nov 2026). Equirectangular, u = RA / 360, v = (90 - Dec) / 180, J2000.
  T_CrispStars.exr    4096x2048  star radiance (flux per square degree, flux 1 = magnitude 0), from the Yale Bright
                      Star Catalogue (data/bsc5.dat.gz, ~9100 stars to V 6.5), plus faint field stars to V 8.5 that
                      crowd toward the galactic plane
  T_CrispMilkyWay.exr 2048x1024  Milky Way surface brightness (peak ~1): galactic disc, bulge at Sagittarius, the
                      Great Rift dust lane, lumpy from 3D noise (no seam at RA 0)
    python crisp_sky/bake_sky.py [--self-test]"""
import gzip, math, sys
from pathlib import Path
import numpy as np
from scipy import ndimage
import OpenEXR

HERE = Path(__file__).resolve().parent
OUT = HERE / "maps"
# equatorial (J2000) -> galactic
R_GAL = np.array([[-0.0548755604, -0.8734370902, -0.4838350155],
                  [0.4941094279, -0.4448296300, 0.7469822445],
                  [-0.8676661490, -0.1980763734, 0.4559837762]])


def bsc(path=HERE / "data" / "bsc5.dat.gz"):
    """(ra deg, dec deg, V, B-V) per star with a position and magnitude."""
    out = []
    for ln in gzip.open(path, "rt", encoding="latin-1"):
        try:
            ra = (int(ln[75:77]) + int(ln[77:79]) / 60 + float(ln[79:83]) / 3600) * 15
            dec = (int(ln[84:86]) + int(ln[86:88]) / 60 + int(ln[88:90]) / 3600) * (-1 if ln[83] == "-" else 1)
            v = float(ln[102:107])
        except ValueError:
            continue                      # a handful of entries (novae, galaxies) carry no position or magnitude
        bv = ln[109:114].strip()
        out.append((ra, dec, v, float(bv) if bv else 0.6))
    return np.array(out)


def bv_rgb(bv):
    """B-V -> a star colour, halfway to white (the eye barely sees star colour)."""
    t = 4600 * (1 / (0.92 * bv + 1.7) + 1 / (0.92 * bv + 0.62))
    t = np.clip(t / 100, 10, 400)
    r = np.where(t <= 66, 1.0, np.clip(1.292936 * (t - 60) ** -0.1332047, 0, 1))
    g = np.where(t <= 66, np.clip(0.390082 * np.log(t) - 0.631841, 0, 1), np.clip(1.129891 * (t - 60) ** -0.0755148, 0, 1))
    b = np.where(t >= 66, 1.0, np.where(t <= 19, 0.0, np.clip(0.543207 * np.log(t - 10) - 1.196254, 0, 1)))
    c = np.stack([r, g, b], -1)
    c /= (c @ [0.2126, 0.7152, 0.0722])[..., None]   # unit luminance, so the colour never changes the brightness
    return 0.5 * c + 0.5


def to_gal(ra, dec):
    ra, dec = np.radians(ra), np.radians(dec)
    v = np.stack([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)], -1) @ R_GAL.T
    return np.degrees(np.arctan2(v[..., 1], v[..., 0])), np.degrees(np.arcsin(np.clip(v[..., 2], -1, 1)))


def splat(img, ra, dec, flux, col, sigma=0.75):
    """Add each star as a small gaussian, round on the SKY (wider in u toward the poles), in radiance units."""
    H, W = img.shape[:2]
    tex_deg2 = (360 / W) * (180 / H)
    for r, d, f, c in zip(ra, dec, flux, col):
        u, v = r / 360 * W, (90 - d) / 180 * H
        cd = max(math.cos(math.radians(d)), 0.02)
        sx = min(sigma / cd, 200.0)
        xs = np.arange(int(u - 3 * sx) - 1, int(u + 3 * sx) + 2)
        ys = np.arange(max(int(v - 3 * sigma) - 1, 0), min(int(v + 3 * sigma) + 2, H))
        gx = np.exp(-0.5 * ((xs + 0.5 - u) / sx) ** 2)
        gy = np.exp(-0.5 * ((ys + 0.5 - v) / sigma) ** 2)
        g = np.outer(gy, gx)
        g /= g.sum()
        img[np.ix_(ys, xs % W)] += (g * f / (tex_deg2 * cd))[..., None] * c


def sky_dirs(W, H):
    ra = (np.arange(W) + 0.5) / W * 360
    dec = 90 - (np.arange(H) + 0.5) / H * 180
    return np.meshgrid(ra, dec)


def noise3(p, seed, octaves=5, base=6):
    """fbm 0..1 at unit vectors p (...x3), sampled from random 3D grids: continuous across RA 0 and the poles."""
    rng = np.random.default_rng(seed)
    tot, amp, acc = np.zeros(p.shape[:-1]), 0.5, 0
    for o in range(octaves):
        n = base * 2 ** o
        grid = rng.random((n + 2,) * 3)
        q = (p * 0.5 + 0.5) * n + 0.5
        tot += amp * ndimage.map_coordinates(grid, [q[..., 0], q[..., 1], q[..., 2]], order=1, mode="wrap")
        acc += amp
        amp *= 0.55
    return tot / acc


def milky_way(W=2048, H=1024):
    ra, dec = sky_dirs(W, H)
    l, b = to_gal(ra, dec)
    r, d = np.radians(ra), np.radians(dec)
    p = np.stack([np.cos(d) * np.cos(r), np.cos(d) * np.sin(r), np.sin(d)], -1)
    thick = 3.5 + 6.5 * np.exp(-(l / 45) ** 2)
    disc = np.exp(-(b / thick) ** 2) * (0.5 + 0.5 * np.exp(-(l / 90) ** 2))   # Cygnus/Aquila nearly as bright as Sgr
    bulge = np.exp(-((l / 11) ** 2 + (b / 7) ** 2))
    # star clouds: the real band is clumps and gaps, not a tube
    n, fine = noise3(p, 1, octaves=6, base=8), noise3(p, 3, octaves=4, base=40)
    x = (n - 0.5) * 3.2 + 0.75
    lumpy = (np.log1p(np.exp(6 * x)) / 6) ** 1.3 * (0.65 + 0.7 * fine)   # softplus: gaps fade out, no hard rim
    patches = 1 - 0.55 * np.exp(-(b / 2.5) ** 2) * np.clip(noise3(p, 4, base=16) * 2.4 - 1.0, 0, 1)
    # Great Rift: dark lanes just north of the plane from Cygnus (l~80) down to Sagittarius
    rift = np.exp(-((b - 1.2) / 1.7) ** 2) * np.clip((80 - np.abs(l - 35)) / 45, 0, 1)
    dust = 1 - 0.55 * rift * np.clip(noise3(p, 2, base=10) * 1.8 - 0.3, 0, 1)
    i = (disc + 0.6 * bulge) * lumpy * dust * patches
    warm = np.clip(bulge * 1.5, 0, 1)[..., None]
    col = (1 - warm) * np.array([0.78, 0.84, 1.0]) + warm * np.array([1.0, 0.86, 0.68])
    # normalise to the bright band, not the single brightest knot: the core may clip, the disc must read
    return np.clip(i / np.percentile(i[i > 0.05 * i.max()], 90), 0, 2)[..., None] * col


def stars(W=4096, H=2048, seed=7):
    cat = bsc()
    img = np.zeros((H, W, 3), np.float32)
    splat(img, cat[:, 0], cat[:, 1], 10 ** (-0.4 * cat[:, 2]), bv_rgb(cat[:, 3]))
    # soft round halo, so bright stars read bigger (the eye's glare); faint ones' halos stay below black
    b = cat[:, 2] < 5.0
    splat(img, cat[b, 0], cat[b, 1], 1.4 * 10 ** (-0.4 * cat[b, 2]), bv_rgb(cat[b, 3]), sigma=2.2)   # 0.35 read as no glow (10 Nov)
    # faint field stars, V 6.5..8.5, number per magnitude x2.5 (roughly what the real counts do), toward the plane
    rng = np.random.default_rng(seed)
    n = 60000
    z, phi = rng.uniform(-1, 1, n), rng.uniform(0, 360, n)
    ra, dec = phi, np.degrees(np.arcsin(z))
    _, b = to_gal(ra, dec)
    keep = rng.random(n) < 0.25 + 0.75 * np.exp(-(b / 18) ** 2)
    m = 6.5 + 2.0 * (rng.random(keep.sum()) ** (1 / 2.0))
    splat(img, ra[keep], dec[keep], 10 ** (-0.4 * m), bv_rgb(rng.normal(0.6, 0.35, keep.sum())))
    return img, cat


def write_exr(path, img):
    path.parent.mkdir(parents=True, exist_ok=True)
    a = np.ascontiguousarray(img.astype(np.float16))
    with OpenEXR.File({"compression": OpenEXR.ZIP_COMPRESSION, "type": OpenEXR.scanlineimage},
                      {"R": a[..., 0].copy(), "G": a[..., 1].copy(), "B": a[..., 2].copy()}) as f:
        f.write(str(path))


def self_test():
    cat = bsc()
    assert len(cat) > 9000, len(cat)
    sirius = cat[np.argmin(cat[:, 2])]
    assert abs(sirius[0] - 101.29) < 0.1 and abs(sirius[1] + 16.72) < 0.1 and sirius[2] < -1.4, sirius
    l, b = to_gal(np.array([266.405]), np.array([-28.936]))   # Sgr A* -> galactic centre
    assert abs(((l[0] + 180) % 360) - 180) < 0.1 and abs(b[0]) < 0.1, (l, b)
    img = np.zeros((64, 128, 3), np.float32)
    splat(img, [100.0], [80.0], [1.0], np.ones((1, 3)))
    tex = (360 / 128) * (180 / 64)
    cd = np.cos(np.radians((90 - (np.arange(64) + 0.5) / 64 * 180)))[:, None]
    assert abs((img[..., 1] * tex * cd).sum() - 1.0) < 1e-3, "splat must conserve a star's flux"
    print("bake self-test ok")


if __name__ == "__main__":
    self_test()
    if "--self-test" in sys.argv:
        sys.exit()
    img, cat = stars()
    write_exr(OUT / "T_CrispStars.exr", img)
    write_exr(OUT / "T_CrispMilkyWay.exr", milky_way())
    print(f"{len(cat)} catalogue stars, star map peak {img.max():.1f}, written to {OUT}")
