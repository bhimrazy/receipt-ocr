# Contributing

Thanks for helping out.

- Open an issue first for anything bigger than a small fix, so we can agree on the approach.
- Keep pull requests focused: one change, with a short description of what and why.
- Run the tests and lint before pushing.
- Screenshots help for anything visible.

## Set up

1. Fork the repo and create a branch.

2. [Install uv](https://docs.astral.sh/uv/getting-started/installation/), then install the project and its dev tools:

   ```bash
   uv sync
   ```

## Test

```bash
uv run pytest tests/receipt_ocr
```

The Tesseract module needs [Tesseract](https://tesseract-ocr.github.io/tessdoc/Installation.html) installed and its own requirements:

```bash
uv pip install -r src/tesseract_ocr/requirements.txt
uv run pytest tests/tesseract_ocr
```

## Lint and format

```bash
uvx ruff check .
uvx ruff format .
```

[pre-commit.ci](https://pre-commit.ci) runs the hooks in `.pre-commit-config.yaml` on every pull request and pushes fixes when it can.

## Pull requests

Open the pull request against `main` and fill in the template. CI runs the tests on Linux, macOS and Windows for every supported Python version.
