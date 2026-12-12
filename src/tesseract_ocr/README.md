# Tesseract OCR module

A small OpenCV + [Tesseract](https://github.com/tesseract-ocr/tesseract) pipeline that finds a receipt in a photo, crops and straightens it, and returns the raw text. It returns plain text, not structured JSON, and it is not part of the `receipt-ocr` package on PyPI: it lives in this repo as an example and a standalone service.

![The Tesseract path in five steps: the original receipt photo, Canny edge detection, the receipt outline found, the cropped receipt, and the raw text Tesseract reads from it](https://raw.githubusercontent.com/bhimrazy/receipt-ocr/main/assets/tesseract-pipeline.jpg)

## Requirements

- Python 3.10 or newer
- [Tesseract](https://tesseract-ocr.github.io/tessdoc/Installation.html) on your `PATH` (not needed for Docker)
- Docker with Compose, to run it as a service

## Run locally

From a clone of the repo:

```bash
git clone https://github.com/bhimrazy/receipt-ocr.git
cd receipt-ocr

uv venv --python 3.12
source .venv/bin/activate  # Windows: .venv\Scripts\activate
uv pip install -r src/tesseract_ocr/requirements.txt

python src/tesseract_ocr/main.py -i path/to/receipt.jpg
```

`requirements.txt` holds exact versions with hashes, compiled from `requirements.in`. To change a dependency, edit `requirements.in` and regenerate the lock with the command at the top of that file.

Use a well-lit photo where all four edges of the receipt are visible, so the outline can be found:

<img src="https://raw.githubusercontent.com/bhimrazy/receipt-ocr/main/assets/receipt-outline.jpg" alt="A receipt photographed on a wooden table, with its detected outline drawn in green around all four edges" width="300">

## Run as a service

```bash
docker compose -f src/tesseract_ocr/docker-compose.yml up
```

The service listens on `http://localhost:8000`:

- `GET /health` returns `{"status": "ok"}`.
- `POST /ocr/` takes a receipt image as the `file` form field and returns `{"result": "<text>"}`.

```bash
curl -X POST "http://localhost:8000/ocr/" \
  -F "file=@path/to/receipt.jpg;type=image/jpeg"
```

## License

MIT, like the rest of the repo.

## References

- [Automatically OCR'ing Receipts and Scans](https://pyimagesearch.com/2021/10/27/automatically-ocring-receipts-and-scans/) (PyImageSearch)
