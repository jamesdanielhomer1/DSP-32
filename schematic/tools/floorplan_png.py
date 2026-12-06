"""Tint the rendered top view by zone and add a legend: out/pcb_floorplan.png (for the spec and reviews)."""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
im = Image.open(os.path.join(ROOT, "out", "pcb_top.png")).convert("RGBA")
k = im.size[0] / 36.0 * 25.4 / 25.4  # px per mm (render is 36 mm wide)
W, L = 30.5, 68.5
ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
d = ImageDraw.Draw(ov)
zones = [(0, 20.5, (70, 130, 220, 40), "A  digital, RF, power entry"),
         (20.5, 30.4, (230, 180, 40, 45), "B  interface, LDOs, clocks"),
         (30.4, 44.7, (60, 170, 90, 45), "C  analog: L cell | R cell"),
         (44.7, L, (200, 80, 160, 35), "D  ESD, Kelvin ties, jacks")]
for y0, y1, col, _ in zones:
    d.rectangle([0, y0 * k, W * k, y1 * k], fill=col)
d.rectangle([0, 18.4 * k, 3.2 * k, 24.4 * k], outline=(220, 40, 40, 255), width=3)
d.line([15.25 * k, 30.4 * k, 15.25 * k, 44.7 * k], fill=(60, 120, 60, 200), width=2)
im = Image.alpha_composite(im, ov)
# legend panel on the right
out = Image.new("RGBA", (im.size[0] + int(19 * k), im.size[1]), (255, 255, 255, 255))
out.paste(im, (0, 0))
d = ImageDraw.Draw(out)
try:
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", int(1.0 * k))
    fb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", int(1.1 * k))
except OSError:
    f = fb = ImageFont.load_default()
x = im.size[0] + int(0.8 * k)
y = int(1.5 * k)
d.text((x, y), "Rev A floorplan, top face", font=fb, fill="black"); y += int(1.8 * k)
for line in ("30.5 x 68.5 mm, 0.8 mm, 4 layers", "all parts on the top face", "tracks not routed yet"):
    d.text((x, y), line, font=f, fill=(60, 60, 60)); y += int(1.4 * k)
y += int(1.0 * k)
for y0, y1, col, name in zones:
    d.rectangle([x, y, x + int(1.2 * k), y + int(1.2 * k)], fill=col[:3] + (120,), outline=(90, 90, 90))
    d.text((x + int(1.8 * k), y), name, font=f, fill="black"); y += int(1.7 * k)
d.rectangle([x, y, x + int(1.2 * k), y + int(1.2 * k)], outline=(220, 40, 40), width=3)
d.text((x + int(1.8 * k), y), "antenna keep-out, all layers", font=f, fill="black"); y += int(2.4 * k)
for line in ("H1-H3: M3 holes, NPTH 3.2 mm,", "  no outer copper under the head", "FID1-3: assembly fiducials",
             "L2: solid ground, never cut", "L3: power runs in ground fill", "L4: ground fill + test pads"):
    d.text((x, y), line, font=f, fill=(40, 40, 40)); y += int(1.4 * k)
out.convert("RGB").save(os.path.join(ROOT, "out", "pcb_floorplan.png"))
print(out.size)
