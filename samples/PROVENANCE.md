# Sample artwork and encoder

The eight included PNG files are original, programmatically drawn layout fixtures created for this project. All client names, event copy and design briefs are fictional. The source in `artwork.py` defines the geometry, lettering, palettes and family IDs before generating variants. No photographs, downloaded covers or external model weights are included.

The rendered samples use DejaVu Sans and DejaVu Serif. The fonts themselves are not bundled. The app uses the included PNG files. Regenerating them or running the synthetic benchmark requires the regular and bold DejaVu Sans fonts and regular DejaVu Serif font installed on the system or available to Pillow. On Debian or Ubuntu the package is `fonts-dejavu-core`. The benchmark produces additional layouts in memory.

## Frozen learned encoder

The optional `layout-pca-v1` model and its training code are original to Design Pick and distributed under the repository MIT license. Its training source is `train_layout.py`, Git blob `ab4b2780dcb0c942743dac0c68e3c21f66208148`. The exact `layout-v1.npy` SHA-256 is `3d5dd9544bfd980087458a48e785df59c90fd53192dca0a61ce82f17f074c277`. The operator loads this file locally with pickle disabled after checking the digest. No installation beyond the base requirements or external model download is needed.

Seed 804 creates 512 original 18×12 grayscale images of overlapping ellipses and rectangles. This training set contains no fonts, outside assets, benchmark designs or customer records. PCA learns 32 orthogonal directions of spatial contrast. Each encoding combines the corresponding projections with three mean color channels. Run `python train_layout.py` to rebuild a separate copy. Numerical libraries can differ in their last bits. The release artifact remains fixed.

Run `python artwork.py` to regenerate the named samples. This overwrites the eight numbered sample PNG files. Existing databases keep the bytes they imported at initialization. To load new fixtures, point `STUDIO_DB` at a new file.

The built-in encoder is the fixed, hand-engineered function in `vision.py`. It has no pretrained checkpoint and no third-party model weights to license. To add a learned model, first record its exact identifier, immutable revision, license text, required attribution, network behavior and allowed redistribution in this file. Obtain approved files directly from the model publisher, keep them outside Git unless redistribution terms permit inclusion and assign a distinct feature-cache version. Import only images you have permission to use and share.
