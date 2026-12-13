"""Planche contact d'un dossier de captures. Usage : python3 sheet.py DOSSIER SORTIE.jpg [prefixe]"""
import os, sys
from PIL import Image, ImageDraw
d, out = sys.argv[1], sys.argv[2]; pre = sys.argv[3] if len(sys.argv) > 3 else ''
fs = sorted(f for f in os.listdir(d) if f.endswith('.png') and f.startswith(pre))
ims = [Image.open(os.path.join(d, f)).convert('RGB') for f in fs]
w = 360; h = max(int(w * i.height / i.width) for i in ims); cols = 4 if ims[0].width > ims[0].height else 7
S = Image.new('RGB', (cols * w, ((len(ims) + cols - 1) // cols) * (h + 18)), (20, 20, 20)); D = ImageDraw.Draw(S)
for k, (f, i) in enumerate(zip(fs, ims)):
    x, y = (k % cols) * w, (k // cols) * (h + 18); S.paste(i.resize((w, int(w * i.height / i.width))), (x, y + 18)); D.text((x + 4, y + 3), f[:-4], fill=(230, 230, 230))
S.save(out, quality=85)
