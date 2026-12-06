import math
from PIL import Image, ImageDraw

S = 1024
im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
INK, RED, BLUE = (20, 20, 22, 255), (212, 31, 43, 255), (29, 63, 156, 255)
d.rounded_rectangle((0, 0, S - 1, S - 1), radius=200, fill=(236, 236, 240, 255))
cx, cy = S / 2, S / 2 + 40

# 8 legs (4 per side), two-segment
for side in (-1, 1):
    for i, (dy, kx, ky, fx, fy) in enumerate([
        (-60, 190, -230, 360, -250),
        (-20, 250, -120, 420, -90),
        (25, 250, 20, 420, 110),
        (65, 190, 140, 340, 290),
    ]):
        pts = [(cx + side * 70, cy + dy), (cx + side * kx, cy + ky), (cx + side * fx, cy + fy)]
        d.line(pts, fill=INK, width=34, joint="curve")
        for p in pts[1:]:
            d.ellipse((p[0] - 17, p[1] - 17, p[0] + 17, p[1] + 17), fill=INK)

# abdomen + head
d.ellipse((cx - 150, cy - 40, cx + 150, cy + 330), fill=RED, outline=INK, width=26)
d.ellipse((cx - 105, cy - 190, cx + 105, cy + 30), fill=BLUE, outline=INK, width=26)
# hourglass
d.polygon([(cx - 45, cy + 90), (cx + 45, cy + 90), (cx, cy + 190)], fill=INK)
d.polygon([(cx - 45, cy + 290), (cx + 45, cy + 290), (cx, cy + 190)], fill=INK)
# eyes
for ex, ey, r in ((cx - 42, cy - 110, 30), (cx + 42, cy - 110, 30), (cx - 14, cy - 50, 16), (cx + 14, cy - 50, 16)):
    d.ellipse((ex - r, ey - r, ex + r, ey + r), fill="white", outline=INK, width=8)
    d.ellipse((ex - r / 2, ey - r / 2 + 3, ex + r / 2, ey + r / 2 + 3), fill=INK)
im.save("spider_bug.ico", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
im.resize((256, 256), Image.LANCZOS).save("spider_bug_preview.png")
