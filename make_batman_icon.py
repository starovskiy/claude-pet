from PIL import Image, ImageDraw

S = 1024
im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
d.rounded_rectangle((0, 0, S - 1, S - 1), radius=200, fill=(20, 20, 24, 255))
# yellow oval
d.ellipse((80, 200, S - 80, S - 200), fill=(255, 205, 0, 255), outline=(10, 10, 10, 255), width=24)
# bat silhouette
cx, cy = S / 2, S / 2
pts = [
    (cx, cy - 70),                       # head top centre
    (cx + 28, cy - 150), (cx + 52, cy - 80),   # right ear
    (cx + 120, cy - 105),
    (cx + 230, cy - 150), (cx + 340, cy - 95),  # right wing top
    (cx + 300, cy - 20), (cx + 260, cy + 40),
    (cx + 215, cy + 5), (cx + 165, cy + 60),
    (cx + 120, cy + 10), (cx + 70, cy + 80),
    (cx + 30, cy + 25), (cx, cy + 120),
    (cx - 30, cy + 25), (cx - 70, cy + 80),
    (cx - 120, cy + 10), (cx - 165, cy + 60),
    (cx - 215, cy + 5), (cx - 260, cy + 40),
    (cx - 300, cy - 20), (cx - 340, cy - 95),
    (cx - 230, cy - 150), (cx - 120, cy - 105),
    (cx - 52, cy - 80), (cx - 28, cy - 150),
]
d.polygon(pts, fill=(10, 10, 10, 255))
im.save("batman.ico", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
im.resize((256, 256), Image.LANCZOS).save("batman_preview.png")
