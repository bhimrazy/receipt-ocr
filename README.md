# Receipt OCR Engine

[![Build Status](https://github.com/bhimrazy/receipt-ocr/actions/workflows/receipt-ocr.yml/badge.svg)](https://github.com/bhimrazy/receipt-ocr/actions/workflows/receipt-ocr.yml)
[![Code Coverage](https://codecov.io/gh/bhimrazy/receipt-ocr/branch/main/graph/badge.svg)](https://codecov.io/gh/bhimrazy/receipt-ocr)
[![PyPI](https://img.shields.io/pypi/v/receipt-ocr)](https://pypi.org/project/receipt-ocr/)
[![Python versions](https://img.shields.io/pypi/pyversions/receipt-ocr)](https://pypi.org/project/receipt-ocr/)
[![License](https://img.shields.io/github/license/bhimrazy/receipt-ocr)](https://github.com/bhimrazy/receipt-ocr/blob/main/LICENSE)

> **Don't want to run it yourself?** [ReceiptOCR](https://receipt-ocr.bhimraj.com.np/?utm_source=readme&utm_medium=referral&utm_campaign=receipt-ocr-oss&utm_content=text) is the hosted app: upload receipts, review the fields, export CSV. Free for 50 scans a month, no card needed.

<a href="https://receipt-ocr.bhimraj.com.np/?utm_source=readme&utm_medium=referral&utm_campaign=receipt-ocr-oss&utm_content=banner">
  <img src="https://raw.githubusercontent.com/bhimrazy/receipt-ocr/main/assets/hosted-app-banner.svg" alt="ReceiptOCR, the hosted web app: a sample receipt and the fields read from it. Start free." width="100%">
</a>

<!-- site:start -->
Receipt OCR turns a photo of a receipt into structured JSON: merchant, address, date, time, total and line items. It sends the image to a vision model through any OpenAI-compatible API, and it works as a CLI, a Python library or a small web service. A separate Tesseract module reads the raw text without an LLM.

Prefer not to install anything? The hosted app, [ReceiptOCR](https://receipt-ocr.bhimraj.com.np), reads receipts in the browser.

![The Tesseract path in five steps: the original receipt photo, Canny edge detection, the receipt outline found, the cropped receipt, and the raw text Tesseract reads from it](https://raw.githubusercontent.com/bhimrazy/receipt-ocr/main/assets/tesseract-pipeline.jpg)

## Features

- Structured JSON from a receipt photo, with a default schema or your own
- Any OpenAI-compatible provider: OpenAI, Gemini, Groq, or another endpoint set with `OPENAI_BASE_URL`
- A CLI, a Python API, and a FastAPI service with a Dockerfile
- A Tesseract module for raw text, with its own CLI and Docker service

## Quick start

Needs Python 3.10 or later and an API key.

```bash
pip install receipt-ocr
export OPENAI_API_KEY="your_openai_api_key_here"
receipt-ocr path/to/receipt.jpg
```

The model defaults to `gpt-6-luna`. Set `OPENAI_MODEL` to use another one.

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

Model names change often. Check the provider's model list if a request fails with "model not found".

### CLI

```bash
receipt-ocr images/receipt.jpg
```

Options: `--schema_path` for a custom JSON schema file, `--temperature` to set the sampling temperature, and `--model`, `--api_key` and `--base_url` to override the environment.

Sample output for [`images/receipt.jpg`](https://github.com/bhimrazy/receipt-ocr/blob/main/images/receipt.jpg):

```json
{
  "merchant_name": "Saathimart.com",
  "merchant_address": "Narephat, Kathmandu",
  "transaction_date": "2024-05-07",
  "transaction_time": "09:09:00",
  "total_amount": 185.0,
  "line_items": [
    {
      "item_name": "COLGATE DENTAL",
      "item_quantity": 1,
      "item_price": 95.0,
      "item_total": 95.0
    },
    {
      "item_name": "PATANJALI ANTI",
      "item_quantity": 1,
      "item_price": 70.0,
      "item_total": 70.0
    },
    {
      "item_name": "GODREJ NO 1 SOAP",
      "item_quantity": 1,
      "item_price": 20.0,
      "item_total": 20.0
    }
  ]
}
```

### Python

```python
from receipt_ocr.processors import ReceiptProcessor
from receipt_ocr.providers import OpenAIProvider

# Without arguments, the provider reads OPENAI_API_KEY and OPENAI_BASE_URL
provider = OpenAIProvider(api_key="your_api_key", base_url="your_base_url")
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

The `tesseract_ocr` module (`src/tesseract_ocr/`) takes the steps in the image above: it finds the receipt's outline with OpenCV edge detection, crops and straightens it, and runs Tesseract on the result. It returns raw text, not JSON. More in [its README](https://github.com/bhimrazy/receipt-ocr/blob/main/src/tesseract_ocr/README.md).

Run it locally (needs [Tesseract](https://tesseract-ocr.github.io/tessdoc/Installation.html) and `pip install -r src/tesseract_ocr/requirements.txt`):

```bash
python src/tesseract_ocr/main.py -i images/receipt.jpg
```

Use a well-lit photo where all four edges of the receipt are visible, so the outline can be found:

<img src="https://raw.githubusercontent.com/bhimrazy/receipt-ocr/main/assets/receipt-outline.jpg" alt="A receipt photographed on a wooden table, with its detected outline drawn in green around all four edges" width="300">

Or run it as a service and post an image to `http://localhost:8000/ocr/`:

```bash
docker compose -f src/tesseract_ocr/docker-compose.yml up

curl -X POST "http://localhost:8000/ocr/" \
  -F "file=@images/paper-cash-sell-receipt-vector-23876532.jpg;type=image/jpeg"
```

<!-- site:end -->

## Troubleshooting

**Common Issues and Solutions:**

- **API Key Errors:** Ensure your `OPENAI_API_KEY` is set correctly and has sufficient credits. Check the provider's dashboard for key status.

- **Model Not Found:** Verify the `OPENAI_MODEL` matches available models for your provider. For OpenAI, check https://developers.openai.com/api/docs/models.

- **Poor OCR Results:** Use high-quality, well-lit images. Ensure receipt text is clear and not skewed.

- **Installation Issues:** If `pip install receipt-ocr` fails, try `pip install --upgrade pip` first.

- **Docker Issues:** Ensure Docker is running and port 8000 is free.

For more help, start a [GitHub Discussion](https://github.com/bhimrazy/receipt-ocr/discussions) to ask questions, or create a [new issue](https://github.com/bhimrazy/receipt-ocr/issues) if you found a bug.

## Contributing

We welcome contributions to the Receipt OCR Engine! To contribute, please follow these steps:

1.  **Fork the repository** and clone it to your local machine.
2.  **Create a new branch** for your feature or bug fix.
3.  **Set up your development environment**:

    ```bash
    # Navigate to the project root
    cd receipt-ocr

    # Install uv
    curl -LsSf https://astral.sh/uv/install.sh | sh # OR pip install uv

    # Create and activate a virtual environment
    uv venv --python=3.12
    source .venv/bin/activate  # For Windows, use .venv\Scripts\activate

    # Install development and test dependencies
    uv sync --all-extras --dev
    uv pip install -e.
    
    # Optional: Install requirements for the tesseract_ocr module
    uv pip install -r src/tesseract_ocr/requirements.txt
    ```

4.  **Make your changes** and ensure they adhere to the project's coding style.
5.  **Run tests** to ensure your changes haven't introduced any regressions:
    ```bash
    # Run tests for the receipt_ocr module
    uv run pytest tests/receipt_ocr
    
    # Run tests for the tesseract_ocr module  
    uv run pytest tests/tesseract_ocr
    ```
6.  **Run linting and formatting checks**:
    ```bash
    uvx ruff check .
    uvx ruff format .
    ```
7.  **Commit your changes** with a clear and concise commit message.
8.  **Push your branch** to your forked repository.
9.  **Open a Pull Request** to the `main` branch of the upstream repository, describing your changes in detail.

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
