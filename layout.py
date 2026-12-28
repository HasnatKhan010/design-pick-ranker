"""Frozen PCA projection of layout contrast plus three global color channels."""
from functools import lru_cache
from hashlib import sha256
from io import BytesIO

import numpy as np
from PIL import Image

from train_layout import TARGET

DIGEST = "3d5dd9544bfd980087458a48e785df59c90fd53192dca0a61ce82f17f074c277"
VERSION = "layout-pca-v1"
MARGIN = 0.16  # Frozen from docs/development.json before final scoring.


@lru_cache(maxsize=1)
def weights():
    raw = TARGET.read_bytes()
    if sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Restore layout-v1.npy from the release before using this encoder.")
    matrix = np.load(BytesIO(raw), allow_pickle=False)
    matrix.flags.writeable = False
    return matrix


def encode(image):
    rgb = np.asarray(image.resize((18,12), Image.Resampling.LANCZOS), dtype=float) / 255
    gray = (rgb @ [0.299,0.587,0.114]).ravel()
    model = weights()
    projected = model[1:] @ (gray-gray.mean()-model[0])
    return np.r_[rgb.mean(axis=(0,1)),projected*.45].astype("<f4")
