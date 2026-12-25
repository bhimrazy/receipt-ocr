<div align="center">

# Receipt OCR

**Turn receipt photos into structured JSON with vision LLMs.**

Open source and MIT licensed. A CLI, a Python library and a FastAPI service, running on your own API key with OpenAI, Gemini, Groq and others.

[![Build Status](https://github.com/bhimrazy/receipt-ocr/actions/workflows/receipt-ocr.yml/badge.svg)](https://github.com/bhimrazy/receipt-ocr/actions/workflows/receipt-ocr.yml)
[![Code Coverage](https://codecov.io/gh/bhimrazy/receipt-ocr/branch/main/graph/badge.svg)](https://codecov.io/gh/bhimrazy/receipt-ocr)
[![PyPI](https://img.shields.io/pypi/v/receipt-ocr)](https://pypi.org/project/receipt-ocr/)
[![Python versions](https://img.shields.io/pypi/pyversions/receipt-ocr)](https://pypi.org/project/receipt-ocr/)
[![License](https://img.shields.io/github/license/bhimrazy/receipt-ocr)](https://github.com/bhimrazy/receipt-ocr/blob/main/LICENSE)

<p>
<a href="https://receipt-ocr.bhimraj.com.np/?utm_source=readme&utm_medium=referral&utm_campaign=receipt-ocr-oss&utm_content=banner">
  <picture>
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/bhimrazy/receipt-ocr/main/assets/hosted-app-banner-light.svg">
    <img src="https://raw.githubusercontent.com/bhimrazy/receipt-ocr/main/assets/hosted-app-banner.svg" alt="ReceiptOCR, a separate hosted web app: a sample receipt next to the fields read from it. Free plan, 50 scans a month, no card." width="720">
  </picture>
</a>
</p>

</div>

<!-- site:start -->
Receipt OCR is a Python library and CLI that turns a photo of a receipt into structured JSON: merchant, address, date, time, total and line items. It sends the image to a vision model through an OpenAI-compatible API (OpenAI, Gemini, Groq and others), and also runs as a small FastAPI service. This repo also holds a separate Tesseract module that reads raw text without an LLM.

Prefer not to install anything? [ReceiptOCR](https://receipt-ocr.bhimraj.com.np) is a separate hosted app with a free plan.

## Quick start

Needs Python 3.11 or later and an API key.

```bash
pip install receipt-ocr
export OPENAI_API_KEY="your_openai_api_key_here"
receipt-ocr path/to/receipt.jpg
```

The model defaults to `gpt-6-luna`. Set `OPENAI_MODEL` to use another one.

## Features

- Structured JSON from a receipt photo, with a default schema or your own
- OpenAI-compatible providers: OpenAI, Gemini, Groq, or another endpoint set with `OPENAI_BASE_URL`
- A CLI, a Python API, and a FastAPI service with a Dockerfile
- A Tesseract module for raw text, with its own CLI and Docker service (in this repo, not the pip package)

## Usage

### Providers

Set these in your shell. The CLI also reads a `.env` file in the folder you run it from; the Python library does not load `.env`. Any provider with an OpenAI-compatible Chat Completions API works, as long as the model accepts images.

- **OpenAI** ([API keys](https://platform.openai.com/api-keys)):

  ```bash
  OPENAI_API_KEY="your_openai_api_key_here"
  OPENAI_MODEL="gpt-6-luna"
  ```

- **Gemini** ([API keys](https://aistudio.google.com/app/apikey)):

  ```bash
  OPENAI_API_KEY="your_gemini_api_key_here"
  OPENAI_BASE_URL="https://generativelanguage.googleapis.com/v1beta/openai/"
  OPENAI_MODEL="gemini-3.8-flash"
  ```

- **Groq** ([API keys](https://console.groq.com/keys)). Other options are on [Groq's vision models](https://console.groq.com/docs/vision) page:

  ```bash
  OPENAI_API_KEY="your_groq_api_key_here"
  OPENAI_BASE_URL="https://api.groq.com/openai/v1"
  OPENAI_MODEL="qwen/qwen3.8-27b"
  ```

- **Telnyx** ([API keys](https://portal.telnyx.com/#/app/api-keys)). Other options are on [Telnyx's models](https://developers.telnyx.com/docs/inference/models) page:

  ```bash
  OPENAI_API_KEY="your_telnyx_api_key_here"
  OPENAI_BASE_URL="https://api.telnyx.com/v2/ai/openai"
  OPENAI_MODEL="Qwen/Qwen3.8-27B"
  ```

Model names change often. Check the provider's model list if a request fails with "model not found".

### CLI

```bash
receipt-ocr images/receipt.jpg
```

Options: `--schema_path` for a custom JSON schema file, `--temperature` to set the sampling temperature, and `--model`, `--api_key` and `--base_url` to override the environment.

Sample output for [`images/receipt.jpg`](https://github.com/bhimrazy/receipt-ocr/blob/main/images/receipt.jpg), a synthetic receipt; exact values vary by model:

```json
{
    "merchant_name": "SAMPLE BAKERY",
    "merchant_address": "1 Demo Lane, Sampletown",
    "transaction_date": "2026-12-12",
    "transaction_time": "08:42",
    "total_amount": 13.5,
    "line_items": [
        {
            "item_name": "Sourdough",
            "item_quantity": 1,
            "item_price": 4.2
        },
        {
            "item_name": "Croissant",
            "item_quantity": 2,
            "item_price": 2.5
        },
        {
            "item_name": "Flat white",
            "item_quantity": 1,
            "item_price": 3.3
        }
    ]
}
```

### Python

```python
from receipt_ocr.processors import ReceiptProcessor
from receipt_ocr.providers import OpenAIProvider

provider = OpenAIProvider()  # reads OPENAI_API_KEY and OPENAI_BASE_URL
# or: OpenAIProvider(api_key="...", base_url="...")
processor = ReceiptProcessor(provider)

json_schema = {
    "merchant_name": "string",
    "merchant_address": "string",
    "transaction_date": "string",
    "transaction_time": "string",
    "total_amount": "number",
    "line_items": [
        {
            "item_name": "string",
            "item_quantity": "number",
            "item_price": "number",
        }
    ],
}

result = processor.process_receipt("path/to/receipt.jpg", json_schema, "gpt-6-luna")
print(result)
```

`process_receipt` also takes `response_format_type`:

- `"json_object"` (default): JSON mode
- `"json_schema"`: structured outputs; pass a full JSON Schema
- `"text"`: no JSON mode, for providers that reject it. The prompt still asks for JSON, and the reply is parsed as JSON.

It also takes `temperature`. The library sends it only when you set it, because some models reject any value other than their default. Versions before 0.5 always sent `0.2`; pass `temperature=0.2` to keep that.

```python
result = processor.process_receipt(
    "path/to/receipt.jpg",
    json_schema,
    "gpt-6-luna",
    response_format_type="json_object",
)
```

<details>
<summary>A full JSON Schema for <code>json_schema</code></summary>

With `response_format_type="json_schema"`, pass a real JSON Schema, not the simple dictionary above. The library adds the OpenAI request wrapper.

```python
json_schema = {
  "type": "object",
  "properties": {
    "merchant_name": {"type": "string"},
    "merchant_address": {"type": "string"},
    "transaction_date": {"type": "string"},
    "transaction_time": {"type": "string"},
    "total_amount": {"type": "number"},
    "line_items": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "item_name": {"type": "string"},
          "item_quantity": {"type": "number"},
          "item_price": {"type": "number"}
        },
        "required": ["item_name", "item_quantity", "item_price"],
        "additionalProperties": False
      }
    }
  },
  "required": [
    "merchant_name",
    "merchant_address",
    "transaction_date",
    "transaction_time",
    "total_amount",
    "line_items"
  ],
  "additionalProperties": False
}
```

See OpenAI's [structured outputs guide](https://developers.openai.com/api/docs/guides/structured-outputs).

</details>

### Web service

The [FastAPI service in `app/`](https://github.com/bhimrazy/receipt-ocr/tree/main/app) wraps the same processor. From a clone of this repo:

```bash
cp app/.env.example app/.env   # then set OPENAI_API_KEY, and OPENAI_BASE_URL and OPENAI_MODEL if needed
docker compose -f app/docker-compose.yml up
```

Endpoints:

- `GET /health`: health check
- `POST /ocr/`: a receipt image (`file`, up to 5 MB) and an optional `json_schema` form field

```bash
curl http://localhost:8000/health

# Default schema
curl -X POST "http://localhost:8000/ocr/" \
  -F "file=@images/receipt.jpg"

# Custom schema
curl -X POST "http://localhost:8000/ocr/" \
  -F "file=@images/receipt.jpg" \
  -F 'json_schema={"merchant": "string", "total": "number"}'
```

Interactive API docs are at `http://localhost:8000/docs` while the service runs.

## How it works

The `receipt_ocr` package (`src/receipt_ocr/`) resizes the image to at most 1080 px on its longest side, sends it to the model with a prompt built from your schema, and parses the JSON in the reply.

![The Tesseract path in five steps: the original receipt photo, Canny edge detection, the receipt outline found, the cropped receipt, and the raw text Tesseract reads from it](https://raw.githubusercontent.com/bhimrazy/receipt-ocr/main/assets/tesseract-pipeline.jpg)

The `tesseract_ocr` module (`src/tesseract_ocr/`) takes the steps in the image above: it finds the receipt's outline with OpenCV edge detection, crops and straightens it, and runs Tesseract on the result. It returns raw text, not JSON. More in [its README](https://github.com/bhimrazy/receipt-ocr/blob/main/src/tesseract_ocr/README.md).

Run it locally (needs [Tesseract](https://tesseract-ocr.github.io/tessdoc/Installation.html) and `pip install -r src/tesseract_ocr/requirements.txt`):

```bash
python src/tesseract_ocr/main.py -i images/receipt.jpg
```

Use a well-lit photo where all four edges of the receipt are visible, so the outline can be found:

<img src="https://raw.githubusercontent.com/bhimrazy/receipt-ocr/main/assets/receipt-outline.jpg" alt="A sample receipt on a wooden table, with its detected outline drawn in green around all four edges" width="300">

Or run it as a service and post an image to `http://localhost:8000/ocr/`. It uses the same port as the web service above, so stop that one first:

```bash
docker compose -f src/tesseract_ocr/docker-compose.yml up

curl -X POST "http://localhost:8000/ocr/" \
  -F "file=@images/receipt.jpg;type=image/jpeg"
```

<!-- site:end -->

## Troubleshooting

- **API key errors:** check that `OPENAI_API_KEY` is set and that the account has credit. The provider's dashboard shows the key's status.

- **Model not found:** check `OPENAI_MODEL` against your provider's model list, for example [OpenAI's models](https://developers.openai.com/api/docs/models). Providers retire models often.

- **Poor results:** use a sharp, well-lit photo taken straight on, with the whole receipt in frame.

- **Installation fails:** upgrade pip first with `pip install --upgrade pip`.

- **Docker errors:** check that Docker is running and that port 8000 is free.

For more help, start a [GitHub Discussion](https://github.com/bhimrazy/receipt-ocr/discussions) to ask questions, or create a [new issue](https://github.com/bhimrazy/receipt-ocr/issues) if you found a bug.

## Contributing

Contributions are welcome. See [CONTRIBUTING.md](https://github.com/bhimrazy/receipt-ocr/blob/main/CONTRIBUTING.md) for setup, tests and linting.

## Background

Receipt OCR started in December 2023 as a notebook experiment with Gemini, shared in [this LinkedIn post](https://www.linkedin.com/feed/update/urn:li:activity:7145860319150505984/). It has since grown into a CLI, a Python library and an API.

## Star History

<a href="https://star-history.com/#bhimrazy/receipt-ocr&type=Date">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=bhimrazy/receipt-ocr&type=Date&theme=dark" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/svg?repos=bhimrazy/receipt-ocr&type=Date" />
   <img alt="Star History Chart" src="https://api.star-history.com/svg?repos=bhimrazy/receipt-ocr&type=Date" />
 </picture>
</a>

## License

This project is licensed under the terms of the MIT license.
