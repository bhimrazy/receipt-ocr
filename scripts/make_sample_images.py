"""Generate the synthetic sample receipt and the Tesseract figures.

Writes images/receipt.jpg, assets/receipt-outline.jpg and
assets/tesseract-pipeline.jpg. The receipt is drawn from scratch for an
invented business, so no real receipt is published.

Needs Tesseract and the Tesseract module's requirements:

    uv pip install -r src/tesseract_ocr/requirements.txt
    uv run --no-sync python scripts/make_sample_images.py
"""

from pathlib import Path

import cv2
import imutils
import numpy as np
import pytesseract
from imutils.perspective import four_point_transform
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SEED = 7

MONO_FONTS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/System/Library/Fonts/Menlo.ttc",
    "/System/Library/Fonts/Courier.ttc",
    "C:/Windows/Fonts/consola.ttf",
]
SANS_FONTS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    "C:/Windows/Fonts/arial.ttf",
]

# 34 columns; amounts are right-aligned so the columns line up
WIDTH = 34
LINES = [
    ("title", "SAMPLE BAKERY"),
    ("center", "1 Demo Lane, Sampletown"),
    ("center", "Tel 555-0100"),
    ("blank", ""),
    ("text", "Date: 12/12/2026    Time: 08:42"),
    ("text", "Order: 0042         Till: 1"),
    ("rule", ""),
    ("text", f"{'Item':<16}{'Qty':>4}{'Price':>7}{'Total':>7}"),
    ("rule", ""),
    ("text", f"{'Sourdough':<16}{'1':>4}{'4.20':>7}{'4.20':>7}"),
    ("text", f"{'Croissant':<16}{'2':>4}{'2.50':>7}{'5.00':>7}"),
    ("text", f"{'Flat white':<16}{'1':>4}{'3.30':>7}{'3.30':>7}"),
    ("rule", ""),
    ("text", f"{'Subtotal':<27}{'12.50':>7}"),
    ("text", f"{'Tax 8%':<27}{'1.00':>7}"),
    ("bold", f"{'TOTAL':<27}{'13.50':>7}"),
    ("rule", ""),
    ("text", f"{'Cash':<27}{'20.00':>7}"),
    ("text", f"{'Change':<27}{'6.50':>7}"),
    ("blank", ""),
    ("center", "Thank you, see you soon!"),
    ("blank", ""),
    ("small", "Sample receipt for testing."),
    ("small", "Not a real business."),
]


def load_font(candidates, size):
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    # A proportional fallback would break the receipt's columns
    raise SystemExit(f"None of these fonts was found: {candidates}")


def draw_receipt():
    """The receipt paper, flat and straight, as an RGB image."""
    font = load_font(MONO_FONTS, 26)
    title = load_font(MONO_FONTS, 40)
    small = load_font(MONO_FONTS, 21)
    char_w = font.getlength("0")
    margin = 44
    width = int(char_w * WIDTH + 2 * margin)
    line_h = 36

    height = margin * 2 + line_h * (len(LINES) + 1)
    paper = Image.new("RGB", (width, height), (247, 245, 238))
    draw = ImageDraw.Draw(paper)
    y = margin
    for kind, text in LINES:
        ink = (40, 40, 44)
        if kind == "title":
            x = (width - title.getlength(text)) / 2
            draw.text((x, y), text, font=title, fill=ink)
            y += line_h + 16
            continue
        if kind == "rule":
            draw.text((margin, y), "-" * WIDTH, font=font, fill=ink)
        elif kind in ("center", "small"):
            f = small if kind == "small" else font
            x = (width - f.getlength(text)) / 2
            draw.text(
                (x, y), text, font=f, fill=(90, 90, 96) if kind == "small" else ink
            )
        elif kind == "bold":
            # Thermal printers fake bold with a second pass
            draw.text((margin, y), text, font=font, fill=ink)
            draw.text((margin + 1, y), text, font=font, fill=ink)
        else:
            draw.text((margin, y), text, font=font, fill=ink)
        y += line_h
    return paper


def wood_surface(size, rng):
    """A dark wood-like table top, grain running top to bottom."""
    w, h = size

    # Grain: 1D noise across x at a few scales, bent slowly along y
    def smooth_noise(n, scale):
        coarse = rng.normal(0, 1, n // scale + 2)
        return np.interp(np.arange(n) / scale, np.arange(coarse.size), coarse)

    span = w + 200
    profile = (
        smooth_noise(span, 120) * 0.6
        + smooth_noise(span, 18) * 0.3
        + smooth_noise(span, 3) * 0.12
    )
    yy, xx = np.mgrid[0:h, 0:w]
    bend = 40 * np.sin(yy / 260.0) + 25 * np.sin(yy / 97.0 + 1.3)
    idx = np.clip((xx + 100 + bend).astype(int), 0, span - 1)
    tone = 0.5 + 0.3 * profile[idx] + rng.normal(0, 0.03, (h, w))

    base = np.zeros((h, w, 3), dtype=np.float32)
    for i, c in enumerate((112, 72, 40)):
        base[..., i] = c * (0.75 + 0.4 * tone)
    # Light from the top left
    base *= (1.1 - 0.35 * (xx / w + yy / h) / 2)[..., None]
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))


def photograph(paper, rng):
    """Lay the paper on a table at a slight angle, as a phone photo."""
    canvas = (1200, 1600)
    table = wood_surface(canvas, rng)
    pw, ph = paper.size
    scale = 1150 / ph
    pw, ph = int(pw * scale), int(ph * scale)
    paper = paper.resize((pw, ph), Image.LANCZOS)

    # Paper corners on the table: slightly rotated, slight perspective
    cx, cy = canvas[0] / 2, canvas[1] / 2
    corners = np.array(
        [[-pw / 2, -ph / 2], [pw / 2, -ph / 2], [pw / 2, ph / 2], [-pw / 2, ph / 2]]
    )
    angle = np.deg2rad(-2)
    rot = np.array([[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]])
    dst = corners @ rot.T + [cx, cy]
    dst[0] += [-10, 6]
    dst[1] += [12, -4]
    src = np.float32([[0, 0], [pw, 0], [pw, ph], [0, ph]])
    matrix = cv2.getPerspectiveTransform(src, np.float32(dst))

    paper_rgb = np.asarray(paper)
    warped = cv2.warpPerspective(paper_rgb, matrix, canvas, flags=cv2.INTER_LINEAR)
    mask = cv2.warpPerspective(
        np.full((ph, pw), 255, np.uint8), matrix, canvas, flags=cv2.INTER_LINEAR
    )

    table_rgb = np.asarray(table).astype(np.float32)
    # Soft shadow below and right of the paper
    shadow = cv2.GaussianBlur(np.roll(mask, (14, 10), axis=(0, 1)), (0, 0), 14)
    table_rgb *= (1 - 0.45 * shadow / 255.0)[..., None]

    alpha = (mask / 255.0)[..., None]
    # Uneven light across the paper
    yy, xx = np.mgrid[0 : canvas[1], 0 : canvas[0]]
    light = (1.02 - 0.08 * (xx / canvas[0] + yy / canvas[1]) / 2)[..., None]
    photo = table_rgb * (1 - alpha) + warped.astype(np.float32) * light * alpha
    photo += rng.normal(0, 3, photo.shape)
    image = Image.fromarray(np.clip(photo, 0, 255).astype(np.uint8))
    return image.filter(ImageFilter.GaussianBlur(0.6))


def pipeline(path):
    """The steps of src/tesseract_ocr/main.py, keeping each stage's image."""
    img_orig = cv2.imread(str(path))
    image = imutils.resize(img_orig.copy(), width=500)
    ratio = img_orig.shape[1] / float(image.shape[1])
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edged = cv2.Canny(blurred, 75, 200)

    cnts = imutils.grab_contours(
        cv2.findContours(edged.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    )
    receipt_cnt = None
    for c in sorted(cnts, key=cv2.contourArea, reverse=True):
        approx = cv2.approxPolyDP(c, 0.02 * cv2.arcLength(c, True), True)
        if len(approx) == 4:
            receipt_cnt = approx
            break
    if receipt_cnt is None:
        raise SystemExit("No receipt outline found; adjust the photo.")

    outline = image.copy()
    cv2.drawContours(outline, [receipt_cnt], -1, (0, 220, 0), 2)
    receipt = four_point_transform(img_orig, receipt_cnt.reshape(4, 2) * ratio)
    text = pytesseract.image_to_string(
        cv2.cvtColor(receipt, cv2.COLOR_BGR2RGB), config="--psm 6"
    )

    def to_pil(a):
        if a.ndim == 2:
            return Image.fromarray(a).convert("RGB")
        return Image.fromarray(cv2.cvtColor(a, cv2.COLOR_BGR2RGB))

    return {
        "original": to_pil(image),
        "edges": to_pil(edged),
        "outline": to_pil(outline),
        "cropped": to_pil(receipt),
        "text": text,
    }


def pipeline_figure(stages):
    """Five panels in a row: original, edges, outline, cropped, text."""
    panel_h = 520
    gap = 70
    label_font = load_font(SANS_FONTS, 26)
    text_font = load_font(MONO_FONTS, 15)

    panels = []
    for key in ("original", "edges", "outline", "cropped"):
        img = stages[key]
        w = int(img.width * panel_h / img.height)
        panels.append(img.resize((w, panel_h), Image.LANCZOS))

    lines = [line for line in stages["text"].splitlines() if line.strip()]
    text_w = 380
    text_panel = Image.new("RGB", (text_w, panel_h), (255, 255, 255))
    d = ImageDraw.Draw(text_panel)
    d.rectangle([0, 0, text_w - 1, panel_h - 1], outline=(210, 210, 215))
    for i, line in enumerate(lines[: (panel_h - 24) // 19]):
        d.text((14, 12 + i * 19), line[:44], font=text_font, fill=(30, 30, 34))
    panels.append(text_panel)

    labels = [
        "1. Photo",
        "2. Canny edges",
        "3. Outline found",
        "4. Cropped and straightened",
        "5. Tesseract text",
    ]
    total_w = sum(p.width for p in panels) + gap * (len(panels) - 1) + 80
    total_h = panel_h + 120
    fig = Image.new("RGB", (total_w, total_h), (255, 255, 255))
    d = ImageDraw.Draw(fig)
    x = 40
    for i, (panel, label) in enumerate(zip(panels, labels)):
        fig.paste(panel, (x, 30))
        lw = d.textlength(label, font=label_font)
        d.text(
            (x + (panel.width - lw) / 2, panel_h + 52),
            label,
            font=label_font,
            fill=(40, 40, 44),
        )
        x += panel.width
        if i < len(panels) - 1:
            y = 30 + panel_h // 2
            d.line([(x + 14, y), (x + gap - 14, y)], fill=(140, 140, 150), width=3)
            d.polygon(
                [(x + gap - 14, y), (x + gap - 26, y - 8), (x + gap - 26, y + 8)],
                fill=(140, 140, 150),
            )
            x += gap
    return fig


def main():
    rng = np.random.default_rng(SEED)

    photo = photograph(draw_receipt(), rng)
    receipt_path = ROOT / "images" / "receipt.jpg"
    photo.save(receipt_path, quality=85, optimize=True)

    stages = pipeline(receipt_path)
    stages["outline"].save(
        ROOT / "assets" / "receipt-outline.jpg", quality=85, optimize=True
    )
    pipeline_figure(stages).save(
        ROOT / "assets" / "tesseract-pipeline.jpg", quality=85, optimize=True
    )
    print(stages["text"])


if __name__ == "__main__":
    main()
