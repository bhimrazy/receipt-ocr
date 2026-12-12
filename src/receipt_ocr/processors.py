from typing import Any, Dict, Optional, Union

from PIL import Image

from receipt_ocr.parsers import ReceiptParser
from receipt_ocr.providers import OpenAIProvider


class ReceiptProcessor:
    """Process a receipt image and return a structured JSON object."""

    def __init__(
        self,
        provider: Optional[OpenAIProvider] = None,
        parser: Optional[ReceiptParser] = None,
    ):
        """Initialize the receipt processor."""
        self.provider = provider or OpenAIProvider()
        self.parser = parser or ReceiptParser()

    def process_receipt(
        self,
        image_path: Union[str, bytes, Image.Image],
        json_schema: Dict[str, Any],
        model: Optional[str] = None,
        response_format_type: Optional[str] = None,
        temperature: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Process a receipt image and return a structured JSON object.

        Args:
            image_path: Path to the receipt image, or its bytes, or a PIL image.
            json_schema: JSON schema defining the expected output structure.
            model: Optional model name to use for the LLM.
            response_format_type: Optional response format type. Supported: "json_object", "json_schema", "text".
            temperature: Optional sampling temperature. Not sent when None, so the model's default applies.

        Returns:
            Dict containing the parsed receipt data.
        """
        # Passed only when set, so custom providers with the older
        # get_response signature keep working.
        extra = {} if temperature is None else {"temperature": temperature}
        response = self.provider.get_response(
            image_path, json_schema, model, response_format_type, **extra
        )
        choice = response.choices[0]
        if not choice.message.content:
            reason = getattr(choice.message, "refusal", None) or (
                f"finish_reason={getattr(choice, 'finish_reason', None)}"
            )
            return {"error": f"The model returned no content ({reason})."}
        return self.parser.parse(choice.message.content)
