# Old plans of Paris (1790) and Versailles (1763) from the Harvard Map Collection, reprojected to the map's own
# coordinates (ETRS89-LAEA, EPSG:3035, km, y pointing down) and cut to the inside of each plan's frame.
import sys, json, math, numpy as np, rasterio
from rasterio.warp import reproject, Resampling, transform as wtransform
from rasterio.transform import from_origin
from PIL import Image, ImageDraw
PLANS = {
  # file, angle the sheet was turned to read it straight (degrees), the frame's inside in that turned quarter-size image
  'paris1790': ('G5834_P3_1790_M6.tif', 22.75, (630, 660, 1926, 1592), 2.5),
  'versailles1763': ('G5834_V4E63_1763_M6_SDE.tif', 22.25, (790, 874, 2430, 2175), 1.2),
}
out = {}
for key, (f, ang, (x0, y0, x1, y1), res) in PLANS.items():
    d = rasterio.open(f); Wi, Hi = d.width / 4, d.height / 4
    a = math.radians(ang); c, s = math.cos(a), math.sin(a)
    # size of the turned image (PIL expand)
    Wo = abs(Wi * c) + abs(Hi * s); Ho = abs(Wi * s) + abs(Hi * c)
    def back(xr, yr):      # a point of the turned image -> pixel of the source raster
        X, Y = xr - Wo / 2, yr - Ho / 2
        x = X * c - Y * s; y = X * s + Y * c
        return ((x + Wi / 2) * 4, (y + Hi / 2) * 4)
    poly = [back(*p) for p in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]]
    # the frame as a mask on the source
    m = Image.new('L', (d.width, d.height), 0); ImageDraw.Draw(m).polygon(poly, fill=255)
    rgba = np.concatenate([d.read(), np.asarray(m)[None]], 0)
    # corners in the map's coordinates
    xs, ys = zip(*[d.transform * p for p in poly])
    ex, ny = wtransform(d.crs, 'EPSG:3035', list(xs), list(ys))
    L, R, B, T = min(ex), max(ex), min(ny), max(ny)
    W = int(math.ceil((R - L) / res)); H = int(math.ceil((T - B) / res))
    dst = np.zeros((4, H, W), np.uint8)
    reproject(rgba, dst, src_transform=d.transform, src_crs=d.crs, dst_transform=from_origin(L, T, res, res), dst_crs='EPSG:3035', resampling=Resampling.bilinear)
    img = Image.fromarray(np.moveaxis(dst, 0, -1), 'RGBA')
    img.save(f'{key}.webp', quality=72, method=6)
    out[key] = {'x': round(L / 1000, 4), 'y': round(-T / 1000, 4), 'w': round(W * res / 1000, 4), 'h': round(H * res / 1000, 4), 'px': [W, H]}
    print(key, out[key])
json.dump(out, open('plans.json', 'w'), indent=1)
