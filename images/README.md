# Sample images

`receipt.jpg` is synthetic: an invented business ("Sample Bakery") with invented items, drawn and rendered as a phone-style photo by [`scripts/make_sample_images.py`](../scripts/make_sample_images.py). It shows no real business or person. It is covered by this repository's MIT licence.

The script also makes `assets/receipt-outline.jpg` and `assets/tesseract-pipeline.jpg` by running the Tesseract steps on this receipt. To regenerate all three (the result varies a little with the system font and the Tesseract version):

```bash
uv pip install -r src/tesseract_ocr/requirements.txt
uv run --no-sync python scripts/make_sample_images.py
```

Add only synthetic images, or images you have the right to publish under the MIT licence.
