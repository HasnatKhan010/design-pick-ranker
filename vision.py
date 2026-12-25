"""Fixed, inspectable visual encoder. Its weights never use preference labels."""
from io import BytesIO
import math

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

VERSION = "grid-edges-v1"
MIN_LESSONS = 3
MARGIN = 0.12


def decode(raw):
    try:
        with Image.open(BytesIO(raw), formats=("PNG", "JPEG")) as im:
            if im.width * im.height > 16_000_000:
                raise ValueError("Use at most 16 megapixels.")
            im.load()
            canvas = ImageOps.exif_transpose(im).convert("RGBA")
            background = Image.new("RGBA", canvas.size, "white")
            return Image.alpha_composite(background, canvas).convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, SyntaxError) as exc:
        raise ValueError("Choose a valid PNG or JPEG file.") from exc


def encode(image):
    """Average RGB, 6×4 local deviations and edge energy. All components are deterministic."""
    pixels = np.asarray(image.resize((120, 80), Image.Resampling.LANCZOS), dtype=float) / 255
    rgb = pixels.mean(axis=(0, 1))
    gray = pixels @ [0.299, 0.587, 0.114]
    dy, dx = np.gradient(gray)
    edge = np.hypot(dx, dy)
    patches = pixels.reshape(4, 20, 6, 20, 3).mean(axis=(1, 3)) - rgb
    texture = edge.reshape(4, 20, 6, 20).mean(axis=(1, 3))
    return np.r_[rgb, patches.ravel() * 0.65, texture.ravel() * 4.0].astype("<f4")


def direction(differences):
    if not differences:
        return None
    d = np.mean(differences, axis=0)
    length = np.linalg.norm(d)
    return d / length if length > 1e-7 else np.zeros_like(d)


def compare(a, b, vector, margin=MARGIN):
    if vector is None:
        return "defer"
    gap = float((a - b) @ vector)
    return "defer" if math.fabs(gap) < margin else ("A" if gap > 0 else "B")
