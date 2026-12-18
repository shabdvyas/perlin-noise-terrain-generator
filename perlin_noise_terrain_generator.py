"""Perlin noise terrain with fractal octaves and biomes."""
import math
import random

class Perlin:
    def __init__(self, seed=1):
        rng = random.Random(seed)
        perm = list(range(256)); rng.shuffle(perm)
        self.p = perm * 2
        self.grad = [(math.cos(a), math.sin(a))
                     for a in (rng.uniform(0, 2 * math.pi) for _ in range(256))]
    @staticmethod
    def fade(t):
        return t * t * t * (t * (t * 6 - 15) + 10)
    def noise(self, x, y):
        xi, yi = int(math.floor(x)) & 255, int(math.floor(y)) & 255
        xf, yf = x - math.floor(x), y - math.floor(y)
        u, v = self.fade(xf), self.fade(yf)
        def dot(ix, iy, dx, dy):
            g = self.grad[self.p[self.p[ix] + iy]]
            return g[0] * dx + g[1] * dy
        top = dot(xi, yi, xf, yf) * (1 - u) + dot(xi + 1, yi, xf - 1, yf) * u
        bot = dot(xi, yi + 1, xf, yf - 1) * (1 - u) + \
            dot(xi + 1, yi + 1, xf - 1, yf - 1) * u
        return top * (1 - v) + bot * v
    def fbm(self, x, y, octaves=5, lacunarity=2.0, gain=0.5):
        total, amp, freq, norm = 0.0, 1.0, 1.0, 0.0
        for _ in range(octaves):
            total += amp * self.noise(x * freq, y * freq)
            norm += amp; amp *= gain; freq *= lacunarity
        return total / norm

BIOMES = [(-0.35, "~", "deep water"), (-0.12, "-", "shallow water"),
          (0.0, ".", "sand"), (0.18, ",", "grassland"),
          (0.32, "T", "forest"), (0.45, "^", "mountain"),
          (9.9, "*", "snow peak")]

def biome(height):
    for limit, ch, name in BIOMES:
        if height < limit:
            return ch, name
    return "*", "snow peak"

def heightmap(width=72, height=28, seed=8, scale=0.055):
    perlin = Perlin(seed)
    return [[perlin.fbm(x * scale, y * scale * 1.6) for x in range(width)]
            for y in range(height)]

def render(grid):
    return "\n".join("".join(biome(h)[0] for h in row) for row in grid)

def stats(grid):
    flat = [h for row in grid for h in row]
    counts = {}
    for h in flat:
        counts[biome(h)[1]] = counts.get(biome(h)[1], 0) + 1
    land = sum(1 for h in flat if h >= -0.12) / len(flat)
    return {"min": min(flat), "max": max(flat),
            "mean": sum(flat) / len(flat), "land_fraction": land,
            "biomes": counts}

def moisture_map(width=72, height=28, seed=99, scale=0.04):
    """Second noise field: wet lowlands become forest, dry become desert."""
    perlin = Perlin(seed)
    return [[perlin.fbm(x * scale + 40, y * scale * 1.6) for x in range(width)]
            for y in range(height)]

def biome_with_moisture(height, moisture):
    if height < -0.12:
        return "~"
    if height < 0.0:
        return "."
    if height < 0.18:
        return "T" if moisture > 0.08 else ("," if moisture > -0.12 else "d")
    if height < 0.38:
        return "T" if moisture > 0.0 else "^"
    return "*"

def render_with_moisture(heights, moisture):
    return "\n".join("".join(biome_with_moisture(h, m)
                             for h, m in zip(hrow, mrow))
                     for hrow, mrow in zip(heights, moisture))

def cross_section(grid, row):
    """Height profile of one row as a sparkline-style string."""
    chars = " .:-=+*#%@"
    return "".join(chars[max(0, min(len(chars) - 1,
                                    int((h + 0.5) * len(chars))))]
                   for h in grid[row])

if __name__ == "__main__":
    grid = heightmap()
    print(render(grid))
    s = stats(grid)
    print(f"\nHeight min={s['min']:.2f} max={s['max']:.2f} mean={s['mean']:.2f}")
    print(f"Land fraction: {s['land_fraction']:.1%}")
    for name, count in sorted(s["biomes"].items(), key=lambda kv: -kv[1]):
        print(f"  {name:<14} {count} cells")
