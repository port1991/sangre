#!/usr/bin/env python3
"""Builds the app icons and the embedded assets (data.blood).

Needs Pillow, fontTools and the DejaVu fonts. The fonts are subset to Latin,
Greek, Cyrillic and common symbols; see assets/DEJAVU-LICENSE.
"""
import base64, gzip, io, os
from PIL import Image
from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, "assets")
logo = Image.open(os.path.join(A, "sangre-logo.jpg")).convert("RGB")
# Square crop around the drop mark.
mark = logo.crop((252, 120, 772, 640))
os.makedirs(os.path.join(A, "icons"), exist_ok=True)
for s in (16, 32, 48, 64, 128, 256, 512):
    mark.resize((s, s), Image.LANCZOS).save(os.path.join(A, "icons", f"sangre-{s}.png"))

RANGES = [(0x20, 0x7E), (0xA0, 0x24F), (0x250, 0x2FF), (0x370, 0x3FF), (0x400, 0x4FF),
          (0x1E00, 0x1EFF), (0x2000, 0x206F), (0x2070, 0x20CF), (0x2100, 0x214F), (0x2150, 0x218F),
          (0x2190, 0x21FF), (0x2200, 0x22FF), (0x2300, 0x23FF), (0x2500, 0x25FF), (0x2600, 0x26FF),
          (0x2700, 0x27BF), (0xFFFD, 0xFFFD)]
CHARS = [c for a, b in RANGES for c in range(a, b + 1)]


def font(name):
    f = TTFont("/usr/share/fonts/truetype/dejavu/" + name)
    opts = subset.Options()
    opts.hinting = False
    opts.layout_features = []
    opts.drop_tables += ["GPOS", "GSUB", "GDEF", "kern", "MATH", "FFTM", "gasp", "prep", "fpgm", "cvt "]
    opts.notdef_outline = True
    opts.name_IDs = [0, 1, 2, 13, 14]
    s = subset.Subsetter(opts)
    s.populate(unicodes=CHARS)
    s.subset(f)
    buf = io.BytesIO()
    f.save(buf)
    return buf.getvalue()


def blob(b):
    return base64.b64encode(gzip.compress(bytes(b), 9, mtime=0)).decode()


faces = [font(n) for n in ("DejaVuSans.ttf", "DejaVuSans-Bold.ttf", "DejaVuSansMono.ttf")]
start = mark.resize((160, 160), Image.LANCZOS)
icon = mark.resize((48, 48), Image.LANCZOS)
with open(os.path.join(ROOT, "data.blood"), "w") as fh:
    fh.write("// Built by tools/make_assets.py. Fonts are subsets of DejaVu (assets/DEJAVU-LICENSE).\n")
    fh.write("namespace sangre.data\n\n")
    for name, data in zip(("SANS", "BOLD", "MONO"), faces):
        fh.write(f'pub const {name}: str = "{blob(data)}"\n\n')
    fh.write(f'pub const LOGO: str = "{blob(start.tobytes())}"\n\n')
    fh.write(f'pub const ICON: str = "{blob(icon.tobytes())}"\n')
print([len(f) for f in faces], os.path.getsize(os.path.join(ROOT, "data.blood")))
