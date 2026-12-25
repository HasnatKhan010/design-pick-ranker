"""Original geometric fixtures. Family is assigned before drawing any variants."""
from functools import lru_cache
from math import cos, pi, sin
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

# background, ink, principal shape, secondary
PALETTES = [
    ("#f1eedf", "#182e26", "#244f3b", "#97bd6a"),
    ("#ff542c", "#201d22", "#271f27", "#ffd8a8"),
    ("#232948", "#fbefde", "#b9a7fb", "#f37a5b"),
    ("#f3c1cf", "#4b1730", "#a01837", "#fd643e"),
    ("#d2dfec", "#132537", "#164bbf", "#8eb6da"),
    ("#eacf47", "#172125", "#312e28", "#f47639"),
    ("#f4f2ee", "#272320", "#ff512c", "#2c2825"),
    ("#0e433c", "#f3ecd6", "#dcff9c", "#3b9982"),
]
NAMES = [
    ("Forma", "Studies in structure"), ("Pulse", "Festival of sound"), ("Orbit", "Objects in motion"),
    ("Field", "Ways of seeing"), ("Shift", "Design in practice"), ("Index", "The annual review"),
    ("Frame", "Creative direction"), ("Loop", "Process and play"), ("Phase", "Moving identities"),
    ("Echo", "Culture and form"), ("Grid", "Spatial systems"), ("Folio", "Selected works"),
    ("Flow", "Fluid geometry"), ("Scale", "Notes on proportion"), ("Range", "Visual contrasts"),
    ("Focus", "New perspectives"), ("Angle", "Light and shadow"), ("Trace", "Design methods"),
]


@lru_cache(maxsize=20)
def font(size, serif=False, bold=False):
    candidates = [
        ("DejaVuSerif" if serif else "DejaVuSans") + ("-Bold" if bold else "") + ".ttf",
        ("georgiab.ttf" if bold else "georgia.ttf") if serif else ("arialbd.ttf" if bold else "arial.ttf"),
    ]
    for filename in candidates:
        try:
            return ImageFont.truetype(filename, size)
        except OSError:
            continue
    raise OSError(f"No suitable font found among {candidates}.")


def render(family, variant, balanced=True):
    """Create an exact 3:2 test pattern with independent palette and layout changes."""
    title, subtitle = NAMES[family % len(NAMES)]
    # Pair variants with the same palette and motif, but opposite layouts.
    color = (family + (variant // 2 if balanced else variant) * 3) % len(PALETTES)
    bg, ink, fg, alt = PALETTES[color]
    image = Image.new("RGB", (1200, 800), bg)
    draw = ImageDraw.Draw(image)
    def label(x, y, value, size, serif=False, bold=False, align="lt", fill=ink):
        draw.text((x, y), value, font=font(size, serif, bold), anchor=align, fill=fill)
    def disk(cx, cy, r, fill):
        draw.ellipse((cx-r, cy-r, cx+r, cy+r), fill=fill)
    def motif(cx, cy, radius, kind):
        if kind == 0:
            for j in range(4):
                for k in range(2):
                    x = cx-radius + k*radius
                    y = cy-radius + j*radius/2
                    draw.pieslice([x, y-radius/2, x+radius, y+radius/2], 0, 180, fill=alt if j+k==3 else fg)
        elif kind == 1:
            for j in range(22):
                angle = j*pi/11
                points = [(cx+radius*d*cos(angle+a), cy+radius*d*sin(angle+a))
                          for a, d in ((0,0.12), (0,1), (0.136,1), (0.136,0.12))]
                draw.polygon(points, fill=fg)
            disk(cx, cy, radius*0.22, alt)
            disk(cx, cy, radius*0.09, ink)
        elif kind == 2:
            for i in range(13):
                disk(cx, cy-radius*i/16, radius*(1-i/16), [fg,bg][i%2])
            disk(cx, cy-radius*0.75, radius*0.25, alt)
        elif kind == 3:
            for i in range(5):
                x = cx-radius + 0.36*i*radius
                y = cy-radius+0.21*i*radius
                draw.polygon([(x,y+radius*0.4),(x+radius*0.42,y),(x+radius*0.42,y+radius),
                              (x,y+radius*1.4)], fill=fg if i%2 else alt)
        elif kind == 4:
            for i in range(5):
                for j in range(5):
                    disk(cx+radius*(i-2)*0.41, cy+radius*(j-2)*0.41,
                         radius*(0.19 if (i+j)%2 else 0.10), alt if i==j else fg)
        else:
            for i in range(9):
                a = i*2*pi/9
                disk(cx + radius*0.59*cos(a),cy + radius*0.59*sin(a), radius*0.41,fg)
            disk(cx,cy,radius*0.38,alt)
    compact = (family + variant) % 2 == 0
    kind = (family + 2 * (variant // 2 if balanced else variant)) % 6
    if compact:
        draw.line((52, 104, 1148, 104), fill=ink, width=2)
        label(54, 48, "NORTHLINE     /     WORKSHOP SERIES", 21, bold=True)
        label(1148, 48, f"VOL.  {family+1:02d}", 21, bold=True, align="rt")
        motif(853, 420, 265, kind)
        label(42, 235, title, 153, serif=True)
        label(53, 414, subtitle, 38)
        label(53, 715, f"18 JUN     —     STUDIO {variant+1:02d}", 22, bold=True)
        label(1147, 715, f"({family+1:02d} / {variant+1:02d})", 22, align="rt")
    else:
        motif(975, 386, 422, kind)
        label(49, 54, "N / L", 42, bold=True)
        label(47, 143, subtitle.upper(), 24, bold=True)
        size = min(185, int(49000 / font(100, bold=True).getlength(title)))
        label(34, 295, title, size, bold=True)
        label(48, 678, "18—21 JUN", 44, bold=True)
        label(49, 744, "DESIGN ASSEMBLY   /   2026", 19, bold=True)
    return image


def generate(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for family in range(8):
        image = render(family, 0)
        image.save(folder / f"{family:02d}-{NAMES[family][0]}.png")


if __name__ == "__main__":
    generate(Path(__file__).parent / "samples")
