# Inapakua tiles za Terrarium (AWS Open Data, elevation-tiles-prod) kwa eneo la ramani.
import math, os, sys, urllib.request
Z = 10
W, E, N, S = 33.3, 38.1, -1.35, -4.65   # eneo zima la picha (Kilimanjaro imo)
def tile(lon, lat):
    n = 2 ** Z
    x = (lon + 180) / 360 * n
    y = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
    return int(x), int(y)
x0, y0 = tile(W, N); x1, y1 = tile(E, S)
out = sys.argv[1]
for x in range(x0, x1 + 1):
    for y in range(y0, y1 + 1):
        p = f"{out}/{Z}_{x}_{y}.png"
        if not os.path.exists(p):
            urllib.request.urlretrieve(f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{x}/{y}.png", p)
print(x0, x1, y0, y1, (x1 - x0 + 1) * (y1 - y0 + 1))
