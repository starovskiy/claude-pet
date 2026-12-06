import math
from PIL import Image, ImageDraw

S = 1024
im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
RED, DARK, WEB = (212, 31, 43, 255), (26, 26, 26, 255), (122, 16, 16, 255)

# rounded dark-blue background tile
d.rounded_rectangle((0, 0, S - 1, S - 1), radius=200, fill=(29, 63, 156, 255))
# head
d.ellipse((130, 90, S - 130, S - 70), fill=RED, outline=DARK, width=22)
cx, cy = S / 2, S / 2 + 10
rx, ry = 380, 420
for ang in range(0, 180, 30):
    a = math.radians(ang)
    d.line((cx - rx * math.cos(a), cy - ry * math.sin(a), cx + rx * math.cos(a), cy + ry * math.sin(a)), fill=WEB, width=8)
for k in (0.3, 0.55, 0.8):
    d.ellipse((cx - rx * k, cy - ry * k, cx + rx * k, cy + ry * k), outline=WEB, width=8)
# eyes
for sx in (-1, 1):
    pts = [(cx + sx * 60, cy + 110), (cx + sx * 300, cy - 90), (cx + sx * 330, cy + 40), (cx + sx * 110, cy + 190)]
    d.polygon(pts, fill="white", outline=DARK)
    d.line(pts + [pts[0]], fill=DARK, width=18, joint="curve")
im.save("spider.ico", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
im.resize((256, 256), Image.LANCZOS).save("spider_preview.png")
