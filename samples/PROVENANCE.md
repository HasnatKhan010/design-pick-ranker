# Sample artwork and encoder

The eight included PNG files are original, programmatically drawn layout fixtures created for this project. All client names, event copy and design briefs are fictional. The source in `artwork.py` defines the geometry, lettering, palettes and family IDs before generating variants. No photographs, downloaded covers or external model weights are included.

The rendered samples use DejaVu Sans and DejaVu Serif. The fonts themselves are not bundled. The app uses the included PNG files. Regenerating them or running the synthetic benchmark requires the regular and bold DejaVu Sans fonts and regular DejaVu Serif font installed on the system or available to Pillow. On Debian or Ubuntu the package is `fonts-dejavu-core`. The benchmark produces additional layouts in memory.

Run `python artwork.py` to regenerate the named samples. This overwrites the eight numbered sample PNG files. Existing databases keep the bytes they imported at initialization. To load new fixtures, point `STUDIO_DB` at a new file.

The built-in encoder is the fixed, hand-engineered function in `vision.py`. It has no pretrained checkpoint and no third-party model weights to license. To add a learned model, first record its exact identifier, immutable revision, license text, required attribution, network behavior and allowed redistribution in this file. Obtain approved files directly from the model publisher, keep them outside Git unless redistribution terms permit inclusion and assign a distinct feature-cache version. Import only images you have permission to use and share.
