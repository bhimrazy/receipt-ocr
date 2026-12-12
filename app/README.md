# Receipt OCR API

A [FastAPI](https://fastapi.tiangolo.com/) service that wraps the [`receipt-ocr`](https://pypi.org/project/receipt-ocr/) package: post a receipt image, get structured JSON back from any OpenAI-compatible vision model.

## Run with Docker

From the repo root:

```bash
cp app/.env.example app/.env   # then set OPENAI_API_KEY, and OPENAI_BASE_URL and OPENAI_MODEL if needed
docker compose -f app/docker-compose.yml up
```

## Run without Docker

The service reads its settings from environment variables and does not load `.env` itself, so export them first:

```bash
cd app
uv sync --locked

export OPENAI_API_KEY="your_api_key"
# Optional:
# export OPENAI_BASE_URL="https://api.openai.com/v1"
# export OPENAI_MODEL="gpt-6-luna"

uv run fastapi run server.py --port 8000
```

| Variable | Required | Default |
|---|---|---|
| `OPENAI_API_KEY` | yes | |
| `OPENAI_BASE_URL` | no | the OpenAI API |
| `OPENAI_MODEL` | no | the `receipt-ocr` package default; `.env.example` sets `gpt-6-luna` |

## Endpoints

- `GET /`: service info and the list of endpoints
- `GET /health`: returns `{"status": "ok", "service": "receipt-ocr-api"}`
- `POST /ocr/`: a receipt image as `file` (any `image/*` type, up to 5 MB) and an optional `json_schema` form field holding a JSON string

```bash
curl http://localhost:8000/health

# Default schema
curl -X POST "http://localhost:8000/ocr/" \
  -F "file=@path/to/receipt.jpg"

# Custom schema
curl -X POST "http://localhost:8000/ocr/" \
  -F "file=@path/to/receipt.jpg" \
  -F 'json_schema={"merchant": "string", "total": "number"}'
```

With the default schema the response looks like this:

```json
{
  "merchant_name": "Store Name",
  "merchant_address": "123 Main St",
  "transaction_date": "2024-01-01",
  "transaction_time": "12:30",
  "total_amount": 25.99,
  "line_items": [
    {
      "item_name": "Product Name",
      "item_quantity": 1,
      "item_price": 25.99
    }
  ]
}
```

Errors: `400` for a non-image file or invalid `json_schema`, `413` for an image over 5 MB, `500` if the model call fails.

Interactive API docs are at `http://localhost:8000/docs` while the service runs.

## Files

```
app/
├── server.py           # FastAPI application
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── pyproject.toml
└── uv.lock
```

## License

MIT, like the rest of the repo.
