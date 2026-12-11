# Matumizi (dev tu, inahitaji numpy + Pillow): python tools/terrain_fetch.py <folder>  (inachapisha X0 X1 Y0 Y1)
#   kisha: python tools/terrain_render.py <folder> static/maps/tz-relief.webp 2.2 X0 X1 Y0 Y1
# Data: Terrain Tiles (AWS Open Data, Mapzen; SRTM na vyanzo vingine) - inahitaji kutaja chanzo.
# Ramani halisi ya Northern Tanzania kutoka data ya miinuko (Terrarium, AWS Open Data).
# Pato lina mpangilio ule ule wa SVG ya routes.py: x=(lon-34.4)/2.6*390, y=(-2.0-lat)/2.2*460.
import math, sys
import numpy as np
from PIL import Image, ImageFilter

TILES, OUT, SCALE = sys.argv[1], sys.argv[2], float(sys.argv[3])
Z = 10
X0, X1, Y0, Y1 = (int(v) for v in sys.argv[4:8])
# Eneo la picha katika units za SVG
UX0, UY0, UW, UH = -150, -90, 690, 610

mosaic = np.zeros(((Y1 - Y0 + 1) * 256, (X1 - X0 + 1) * 256), dtype=np.float32)
for x in range(X0, X1 + 1):
    for y in range(Y0, Y1 + 1):
        a = np.asarray(Image.open(f"{TILES}/{Z}_{x}_{y}.png").convert("RGB"), dtype=np.float32)
        mosaic[(y - Y0) * 256:(y - Y0 + 1) * 256, (x - X0) * 256:(x - X0 + 1) * 256] = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768

w, h = int(UW * SCALE), int(UH * SCALE)
u = UX0 + (np.arange(w) + .5) / SCALE
v = UY0 + (np.arange(h) + .5) / SCALE
lon = 34.4 + u / 390 * 2.6
lat = -2.0 - v / 460 * 2.2
n = 2 ** Z * 256
px = (lon + 180) / 360 * n - X0 * 256
py = (1 - np.arcsinh(np.tan(np.radians(lat))) / math.pi) / 2 * n - Y0 * 256
PX, PY = np.meshgrid(px, py)
x0 = np.clip(np.floor(PX).astype(int), 0, mosaic.shape[1] - 2); y0 = np.clip(np.floor(PY).astype(int), 0, mosaic.shape[0] - 2)
fx, fy = PX - x0, PY - y0
el = (mosaic[y0, x0] * (1 - fx) * (1 - fy) + mosaic[y0, x0 + 1] * fx * (1 - fy)
      + mosaic[y0 + 1, x0] * (1 - fx) * fy + mosaic[y0 + 1, x0 + 1] * fx * fy)
el = np.maximum(el, 0)

# Hillshade (mwanga kutoka kaskazini-magharibi)
mpp = 2.6 / 390 * 111320 / SCALE        # mita kwa pixel (takriban)
gy, gx = np.gradient(el, mpp)
slope = np.arctan(np.hypot(gx, gy) * 1.6)
aspect = np.arctan2(-gx, gy)
az, alt = math.radians(315), math.radians(42)
shade = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)
shade = np.clip(shade, 0, 1)

stops = [(400, "#d3deaa"), (800, "#e6e4b6"), (1100, "#efe2b0"), (1400, "#ead59f"), (1700, "#d8cf93"),
         (2100, "#b2c583"), (2600, "#8fb170"), (3200, "#7e9a66"), (3900, "#ada594"), (4700, "#e6e2dc"), (5600, "#ffffff")]
hx = lambda c: [int(c[i:i + 2], 16) for i in (1, 3, 5)]
xs = np.array([s for s, _ in stops], dtype=np.float32)
cols = np.array([hx(c) for _, c in stops], dtype=np.float32)
rgb = np.stack([np.interp(el, xs, cols[:, i]) for i in range(3)], axis=-1)
light = (0.8 + 0.62 * (shade - 0.55))[..., None]
rgb = rgb * np.clip(light, 0.5, 1.12)

# Maziwa: maeneo tambarare kabisa kwenye bonde (Natron ~610m, Manyara ~960m, Eyasi ~1030m)
img_el = Image.fromarray(el.astype(np.float32), mode="F")
k = max(5, int(SCALE * 3) | 1)
rng = np.asarray(img_el.filter(ImageFilter.MaxFilter(k)), dtype=np.float32) - np.asarray(img_el.filter(ImageFilter.MinFilter(k)), dtype=np.float32)
water = (rng < 2.5) & (el < 1100)
wm = Image.fromarray((water * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(1.2))
wa = (np.asarray(wm, dtype=np.float32) / 255)[..., None]
lake = np.array(hx("#8ec3d6"), dtype=np.float32)
rgb = rgb * (1 - wa) + lake * wa

out = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
out.save(OUT, "WEBP", quality=72, method=6)
print(out.size, f"water px={int(water.sum())}")
