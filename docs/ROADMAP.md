# Roadmap

Where `receipt-ocr` is heading, in four milestones. Each milestone has an exit condition. The decisions behind it are recorded at the end.

Scope stays the same: a small, self-hosted Python library and CLI. You bring your own model key, and it turns a receipt image into JSON that follows your schema. A [hosted app](https://receipt-ocr.bhimraj.com.np) exists for people who don't want to run anything. The library doesn't depend on it.

## M0: Stable CI and releases

**Done when:** every workflow is green on `main` and on a fresh Dependabot PR, no bot PR is older than 14 days, and a release can't reach PyPI without the maintainer's approval.

| Item                                                                                                                                     | Status                                      |
| ---------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------- |
| Pin the Tesseract service's dependencies with hashes (#90's test failures)                                                               | done, #93                                   |
| Keep Docker base images on their Python minor version (#90's build failures)                                                             | done, #94; Dependabot replaced #90 with #99 |
| Test Python 3.14, which the classifiers already list                                                                                     | done, #95                                   |
| Fail the release build when the tag doesn't match `__version__`; 7-day cooldown; pin twine                                               | done, #98                                   |
| Update actions (#84) and openai/pytest (#100, which replaced #87); close #86 so pre-commit.ci regenerates it                             | done                                        |
| #99 (uv 0.13.14 image): uv was released 2026-12-10, so it waits until 2026-12-17 for the 7-day cooldown                                  | waiting                                     |
| Pin hatchling for uv builds (`build-constraint-dependencies`) and the dev group                                                          | next                                        |
| Build the app image from this repo's code. Today `app/` installs `receipt-ocr` 0.3.1 from PyPI, so its Docker test checks an old release | next                                        |
| Make the Tesseract compose health check use Python instead of `curl`, which the slim image doesn't have                                  | next                                        |
| Close the stale draft #14; file an issue for its useful ideas (score contour candidates, fall back to the full image)                    | maintainer                                  |
| Required reviewer on the `pypi` environment and a ruleset on `main` (repo settings)                                                      | maintainer, Decision 1                      |
| Daily check: weekly, locked, from repo code, skipped cleanly without the secret                                                          | next, Decision 6                            |
| Publish the app image to GHCR, hardened and credited to #52's author                                                                     | next, Decision 5                            |

## M1: Docs and images

**Done when:** every image in the repo has a recorded source and licence, the link check passes, and the README sections below exist.

- **One image folder.** Move README images and sample receipts under `docs/images/`, with a `docs/images/README.md` that lists the source and licence of each file. Test fixtures move to `tests/fixtures/`. Workflows, tests and both sub-READMEs refer to `images/receipt.jpg`, so they move in the same PR.
- **Synthetic sample receipts.** Replace the current samples with receipts we generate ourselves: an invented shop, invented items, rendered and photographed or rendered only. `images/paper-cash-sell-receipt-vector-23876532.jpg` looks like a stock-site file and should go. The photographed samples show a real business's details. See Decision 7.
- **"Try the hosted app"**: a short section near the top with one or two screenshots made from the synthetic receipts.
- **Clear sections** for Providers, CLI, Python library, FastAPI service and Tesseract service. The Tesseract module isn't in the PyPI wheel, so the README and PyPI keywords should say it's a repo-only example.
- **Project files:** `CHANGELOG.md` (backfilled from 0.2.2), `CONTRIBUTING.md`, `SECURITY.md`, and a support policy covering which Python versions are supported and how deprecations work.
- **Cross-links:** add a `Hosted app` entry to `project.urls`; the hosted app links back to this repo as its open-source core.
- **Site region:** the README part between `<!-- site:start -->` and `<!-- site:end -->` is meant for the project page on bhimraj.com.np, which doesn't read it yet. Keep the markers and the `##` headings stable, and use absolute URLs (#96), until that reader exists.

## M2: Release 0.5 (library quality)

**Done when:** code written for 0.4 runs unchanged (warnings allowed), a clean install works alongside the newest `openai`, and the maintainer approves the release.

Ordered by user impact:

1. **Faster and concurrent processing (#29).** The server calls the blocking client inside `async def`, so it handles one request at a time. Use `def` endpoints or an async client. Then add `AsyncReceiptProcessor` and `process_batch(images, concurrency=n)`.
2. **Upright, smaller images.** Apply `ImageOps.exif_transpose` so phone photos aren't sent sideways, and send JPEG instead of PNG for photos. Make `max_size` reachable from `process_receipt`.
3. **A standard default schema and a tighter prompt.** See "Output schema" below.
4. **Errors that raise.** Add a `ReceiptParseError` instead of returning `{"error": ...}`, and fix the code-fence slice that can cut the closing `}`. See Decision 2.
5. **Typed results.** Accept a pydantic model as the schema (optional extra) and return a validated instance. Keep dict schemas working. Export `DEFAULT_SCHEMA` once: today it's defined in both `cli.py` and `app/server.py`, and neither has `item_total`.
6. **Request options.** `timeout`, `max_retries` and `temperature` as parameters (temperature is hard-coded to 0.2 today).
7. **Packaging.** Ship `py.typed`. Use version ranges for runtime dependencies (Decision 3), and add a CI job that installs the lowest allowed versions (`uv sync --resolution lowest-direct`) next to the locked newest ones. Drop Python 3.10 (Decision 4).

### Output schema

The default schema and prompt today:

- The system prompt always shows a fixed example (`merchant_name`, `item_total` and so on), even when the caller passes their own schema, which pulls those fields into custom output.
- Nothing tells the model to return `null` for values that aren't printed, so it may invent them. Dates, times, currencies and amounts have no format rules, and European number formats (`1.234,56`) aren't mentioned.
- The default is a pseudo-schema (`{"field": "string"}`), not JSON Schema, so it can't be used with `response_format_type="json_schema"` and `strict: true`.
- It has no currency, receipt number, seller tax ID, subtotal, tax, discount, service charge or payment method. It's defined twice (`cli.py`, `app/server.py`).

Plan (Decision 9):

- **A v2 default schema written as JSON Schema**, with field meanings taken from **EN 16931**, the European e-invoice semantic model that Peppol BIS Billing 3.0 also uses. Field names stay plain English; the docs list the matching business term (BT) for each.

  | Field                      | EN 16931      | Format                                |
  | -------------------------- | ------------- | ------------------------------------- |
  | `document_number`          | BT-1          | as printed                            |
  | `issue_date`               | BT-2          | ISO 8601 `YYYY-MM-DD`                 |
  | `issue_time`               | none          | 24-hour `HH:MM[:SS]`                  |
  | `currency`                 | BT-5          | ISO 4217 code, `null` if not shown    |
  | `seller.name`              | BT-27 / BT-28 | as printed                            |
  | `seller.tax_id`            | BT-31         | as printed                            |
  | `seller.address`           | BG-5          | as printed                            |
  | `line_items[].description` | BT-153        | as printed                            |
  | `line_items[].quantity`    | BT-129        | number                                |
  | `line_items[].unit_price`  | BT-146        | number                                |
  | `line_items[].line_total`  | BT-131        | number                                |
  | `subtotal`                 | BT-106        | number                                |
  | `discount_total`           | BT-107        | number, positive                      |
  | `charge_total`             | BT-108        | number (service charge and similar)   |
  | `tax_total`                | BT-110        | number                                |
  | `tip`                      | none          | number                                |
  | `total`                    | BT-112        | number                                |
  | `payment_method`           | BT-81 (means) | free text, for example `cash`, `card` |

  Every field is nullable and required, which matches OpenAI's strict structured-output rules. The current schema stays available as `LEGACY_SCHEMA`.

- **Prompt rules:** extract only what is printed; use `null` when a value is missing or unreadable; don't compute values that aren't on the receipt; amounts as plain numbers with `.` for decimals, whatever the printed format; dates and currency as above. Show an example only when the default schema is used.

- **Check it with the benchmark harness** (M3) before changing the default: count made-up values and missing values, per receipt.

- **Export it:** `from receipt_ocr import DEFAULT_SCHEMA`, used by the CLI and the app.

## M3: Research

Each item ships only with a short written result on public data.

| Option                         | What                                                                                                                                                                                       | Recommendation                                                                                                                                                                                                                   |
| ------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Benchmark harness**          | Score typed fields per receipt (amounts in minor units, ISO dates, normalised merchant), match line items one-to-one, and count made-up values separately from missing ones.               | **Do first.** The other research items need it to show they help. Start with CORD (CC BY 4.0). Check the licence of SROIE, WildReceipt and the others before using them. Don't commit dataset images; download them at run time. |
| **Upright and crop step (#4)** | Optional preprocessing: orientation check (Tesseract OSD or a PP-OCR classifier) plus a more forgiving crop than the strict four-point transform.                                          | **Do second**, behind a flag, measured with the harness.                                                                                                                                                                         |
| **Date-parsing tests**         | Dates in brackets after another date, hyphenated month names, two-digit years, and digits misread inside month names (`OC1`, `N0V`).                                                       | **Do alongside M2.** These are cheap and catch real model output.                                                                                                                                                                |
| **Local OCR extra**            | `receipt-ocr[local]` using the PP-OCRv5 mobile ONNX models (Apache-2.0) through `onnxruntime`, or RapidOCR. Text goes to a text-only model, or to a regex extractor for fully offline use. | **Prototype after the harness.** The onnxruntime wheel matrix is the main risk. It could later replace the Tesseract example.                                                                                                    |
| **Native providers**           | Anthropic and Gemini SDKs next to the OpenAI-compatible one.                                                                                                                               | **Wait for demand.** OpenAI-compatible endpoints already reach most hosted and local models (OpenRouter, Gemini's compatible endpoint, Ollama, vLLM). Add a native provider only when a feature needs it.                        |
| **OCRia-nano**                 | A small OCR model from LlamaIndex. Its licence restricts use in competing OCR products but allows evaluation and benchmarking.                                                             | **Benchmark comparator only**, installed by the user. Never a dependency or default.                                                                                                                                             |
| **DocLang export**             | LF AI & Data page-transcription format (Apache-2.0, v0.12). It isn't an extraction schema.                                                                                                 | **Watch.** Revisit when it's stable and someone asks.                                                                                                                                                                            |

Model choice and cost: the package stays model-agnostic. The README should give guidance on choosing a model: small hosted vision models for cost, larger ones for hard photos, and local open-weight vision models through Ollama or vLLM for privacy. The figures should come from the benchmark harness rather than claims.

## Decisions

Recorded 2026-12-12. The chosen option is marked; the alternatives are kept for context.

### 1. Release gate

A published GitHub release goes straight to PyPI today. The `pypi` environment has no reviewers and `main` is unprotected.

- **A. Required reviewer on the `pypi` environment, plus a ruleset on `main` (no force push, PRs required). Chosen.** One click per release, and the tag check from #98 catches mismatched releases.
- B. Required reviewer only.
- C. Leave as is.

### 2. Parser failures

- **A. In 0.5, warn and keep returning the error dict (`strict=False` by default); in 0.6, raise `ReceiptParseError` by default. Chosen.** Existing callers get one release of warning.
- B. Raise from 0.5.
- C. Keep the error dict.

### 3. Runtime dependency pins

`openai==3.29`, `pillow==12.3` and `python-dotenv==1.2.4` are exact, so the package can't be installed next to another `openai` version.

- **A. Ranges in `[project]`, with exact versions in `uv.lock` for CI, plus a CI job on the lowest allowed versions. Chosen.**
- B. Keep exact pins.

### 4. Python floor

Python 3.10 reaches end of life in October 2026, and the newest FastAPI patch releases have already dropped it.

- **A. Drop 3.10 in 0.5, support 3.11 to 3.14. Chosen.**
- B. Keep 3.10 until 0.6.

### 5. Docker image on GHCR (#52)

The contributor's workflow needs SHA-pinned actions, job-level permissions, a release-only trigger, multi-arch builds, provenance, and no cache in the release build.

- A. Ask the contributor for those changes; if there's no reply in two weeks, rework it.
- **B. Rework it now in a new PR that credits the contributor. Publish only the app image, built from repo source, gated like PyPI. Chosen.**
- C. Decline: no official image.

### 6. Daily live-model check

It installs from PyPI without a lockfile or cooldown, then runs with the API key, every day.

- **A. Weekly, from the locked repo code, with a 7-day cooldown, skipped cleanly when the secret is missing. Chosen.**
- B. Run it only before releases (`workflow_dispatch`).
- C. Keep it daily.

### 7. Sample receipts

- **A. Replace all samples with synthetic receipts and record their source. Chosen.**
- B. Keep the photographed ones with the business details blurred, and remove the stock-vector file.

### 8. Tesseract module

- **A. Keep it as a repo-only example now; consider a `[tesseract]` or `[local]` extra once the M3 local OCR work shows results. Chosen.**
- B. Move it into its own repo.
- C. Ship it in the wheel now.

### 9. Default output schema

- **A. Add the EN 16931-aligned v2 schema and the tighter prompt in 0.5 as an opt-in (`schema="v2"`); make it the default in 0.6 after the benchmark. Chosen.**
- B. Make v2 the default in 0.5.
- C. Keep the current schema; only fix the prompt.
