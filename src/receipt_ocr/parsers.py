import json
import re

# A reply wrapped in a Markdown code block, with or without a language tag
_CODE_BLOCK = re.compile(r"^```[a-zA-Z]*\s*\n?(.*?)\s*```$", re.DOTALL)


class ReceiptParser:
    """Parser for the LLM's response."""

    def parse(self, response: str) -> dict:
        """Parse the LLM's response and return a JSON object."""
        response = (response or "").strip()
        match = _CODE_BLOCK.match(response)
        if match:
            response = match.group(1)
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return {"error": "The LLM's response was not valid JSON."}
