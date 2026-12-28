"""Original synthetic images only. No user data, sample covers or test families."""
from pathlib import Path
import hashlib

import numpy as np

SEED = 804
TARGET = Path(__file__).with_name("layout-v1.npy")


def train():
    rng = np.random.default_rng(SEED)
    y,x = np.mgrid[:12,:18]
    designs = []
    for _ in range(512):
        image = np.zeros((12,18))
        for _ in range(rng.integers(2,8)):
            cx,cy = rng.uniform([0,0],[18,12])
            w,h = rng.uniform([1,1],[9,7])
            if rng.random() < .5:
                mask = ((x-cx)/w)**2 + ((y-cy)/h)**2 < 1
            else:
                mask = (abs(x-cx)<w) & (abs(y-cy)<h)
            image[mask] = rng.uniform(-1,1)
        designs.append((image-image.mean()).ravel())
    designs = np.array(designs)
    mean = designs.mean(axis=0)
    _,_,axes = np.linalg.svd(designs-mean, full_matrices=False)
    basis = axes[:32]
    basis *= np.sign(basis[np.arange(32),np.abs(basis).argmax(axis=1)])[:,None]
    return np.vstack([mean,basis]).astype("<f4")


if __name__ == "__main__":
    # Inspect rebuilds separately so reproducing training cannot replace the release weights.
    output = TARGET.with_name("layout-rebuilt.npy")
    np.save(output, train())
    print(output, hashlib.sha256(output.read_bytes()).hexdigest())
