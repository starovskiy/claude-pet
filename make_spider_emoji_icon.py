from PIL import Image, ImageDraw, ImageFont

S = 256
font = ImageFont.truetype(r"C:\Windows\Fonts\seguiemj.ttf", 109)
im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
ImageDraw.Draw(im).text((S / 2, S / 2), "\U0001F577", font=font, embedded_color=True, anchor="mm")
im = im.crop(im.getbbox())
side = max(im.size)
sq = Image.new("RGBA", (side, side), (0, 0, 0, 0))
sq.paste(im, ((side - im.width) // 2, (side - im.height) // 2))
sq = sq.resize((256, 256), Image.LANCZOS)
sq.save("spider_emoji.ico", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
sq.save("spider_emoji_preview.png")
