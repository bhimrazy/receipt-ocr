import pytest
from receipt_ocr import ReceiptParser


@pytest.fixture
def parser():
    return ReceiptParser()


@pytest.mark.parametrize(
    "response",
    [
        """```json
{
    "merchant_name": "Test Merchant",
    "total_amount": 10.00
}
```""",
        """```
{
    "merchant_name": "Test Merchant",
    "total_amount": 10.00
}
```""",
        """{
    "merchant_name": "Test Merchant",
    "total_amount": 10.00
}""",
    ],
)
def test_parse_valid_json(parser, response):
    parsed = parser.parse(response)
    assert parsed["merchant_name"] == "Test Merchant"
    assert parsed["total_amount"] == 10.00


def test_parse_invalid_json(parser):
    response = "not a valid json string"
    parsed = parser.parse(response)
    assert "error" in parsed


def test_parse_empty_string(parser):
    response = ""
    parsed = parser.parse(response)
    assert "error" in parsed


def test_parse_malformed_code_block(parser):
    response = """```json
{
    "merchant_name": "Test Merchant",
    "total_amount": 10.00
"""
    parsed = parser.parse(response)
    assert "error" in parsed


def test_parse_partial_json(parser):
    response = """{
    "merchant_name": "Test Merchant"
"""
    parsed = parser.parse(response)
    assert "error" in parsed


@pytest.mark.parametrize(
    "response",
    [
        '```JSON\n{"merchant_name": "Test Merchant"}\n```',
        '  ```json\n{"merchant_name": "Test Merchant"}```  \n',
        '```json {"merchant_name": "Test Merchant"} ```',
    ],
)
def test_parse_code_block_variants(parser, response):
    assert parser.parse(response) == {"merchant_name": "Test Merchant"}


def test_parse_none(parser):
    assert "error" in parser.parse(None)


@pytest.mark.parametrize(
    "response",
    [
        'Here is the data:\n```json\n{"merchant_name": "Test Merchant"}\n```',
        '```json\n{"merchant_name": "Test Merchant"}\n```\nLet me know if you need more.',
        'Sure. {"merchant_name": "Test Merchant"} Done.',
    ],
)
def test_parse_text_around_json(parser, response):
    assert parser.parse(response) == {"merchant_name": "Test Merchant"}


def test_parse_code_fence_inside_string(parser):
    response = '```json\n{"note": "use ``` for code"}\n```'
    assert parser.parse(response) == {"note": "use ``` for code"}
