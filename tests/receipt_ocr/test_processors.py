import pytest
from unittest.mock import MagicMock
from receipt_ocr import ReceiptProcessor, OpenAIProvider, ReceiptParser
from receipt_ocr.providers import LLMProvider


@pytest.fixture
def mock_provider():
    provider = MagicMock(spec=OpenAIProvider)
    return provider


@pytest.fixture
def mock_parser():
    parser = MagicMock(spec=ReceiptParser)
    return parser


@pytest.fixture
def processor(mock_provider, mock_parser):
    return ReceiptProcessor(provider=mock_provider, parser=mock_parser)


def test_process_receipt_success(
    processor, mock_provider, mock_parser, mock_chat_completion
):
    # Arrange
    mock_provider.get_response.return_value = mock_chat_completion
    mock_parser.parse.return_value = {"merchant_name": "Test Merchant", "total": 10.00}

    json_schema = {
        "type": "object",
        "properties": {
            "merchant_name": {"type": "string"},
            "total": {"type": "number"},
        },
    }

    # Act
    result = processor.process_receipt("dummy_path.png", json_schema, "gpt-4o")

    # Assert
    mock_provider.get_response.assert_called_once_with(
        "dummy_path.png", json_schema, "gpt-4o", None
    )
    mock_parser.parse.assert_called_once_with(
        '{"merchant_name": "Test Merchant", "total": 10.00}'
    )
    assert result == {"merchant_name": "Test Merchant", "total": 10.00}


def test_process_receipt_parser_error(
    processor, mock_provider, mock_parser, mock_chat_completion_error
):
    # Arrange
    mock_provider.get_response.return_value = mock_chat_completion_error
    mock_parser.parse.return_value = {"error": "Invalid JSON"}

    json_schema = {"type": "object"}

    # Act
    result = processor.process_receipt("dummy_path.png", json_schema, "gpt-4o")

    # Assert
    assert result == {"error": "Invalid JSON"}


def test_process_receipt_with_minimal_schema(
    processor, mock_provider, mock_parser, mock_chat_completion
):
    # Arrange
    mock_provider.get_response.return_value = mock_chat_completion
    mock_parser.parse.return_value = {"key": "value"}

    json_schema = {"type": "object", "properties": {"key": {"type": "string"}}}

    # Act
    result = processor.process_receipt("dummy_path.png", json_schema, "gpt-4o")

    # Assert
    assert result == {"key": "value"}


def test_process_receipt_passes_temperature_only_when_set(
    processor, mock_provider, mock_chat_completion
):
    mock_provider.get_response.return_value = mock_chat_completion

    processor.process_receipt("dummy_path.png", {}, "gpt-6-luna")
    processor.process_receipt("dummy_path.png", {}, "gpt-6-luna", temperature=0.2)

    first, second = mock_provider.get_response.call_args_list
    assert first.kwargs == {}
    assert second.kwargs == {"temperature": 0.2}


def test_process_receipt_with_old_provider_signature(mock_chat_completion):
    class OldProvider(LLMProvider):
        def get_response(self, image, json_schema, model, response_format_type=None):
            return mock_chat_completion

    result = ReceiptProcessor(provider=OldProvider()).process_receipt("x.png", {})

    assert result == {"merchant_name": "Test Merchant", "total": 10.00}


def _reply(content, refusal=None, finish_reason="stop"):
    choice = MagicMock()
    choice.message.content = content
    choice.message.refusal = refusal
    choice.finish_reason = finish_reason
    response = MagicMock()
    response.choices = [choice]
    return response


@pytest.mark.parametrize(
    ("reply", "error"),
    [
        (
            _reply(None, refusal="I can't help with that."),
            "The model returned no content (I can't help with that.).",
        ),
        (
            _reply("", finish_reason="length"),
            "The model returned no content (finish_reason=length).",
        ),
    ],
)
def test_process_receipt_no_content(
    processor, mock_provider, mock_parser, reply, error
):
    mock_provider.get_response.return_value = reply

    assert processor.process_receipt("dummy_path.png", {}) == {"error": error}
    mock_parser.parse.assert_not_called()
