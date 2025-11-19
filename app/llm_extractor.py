import asyncio

import instructor
from openai import OpenAI

from .config import get_settings
from .models import InvoiceData


_settings = get_settings()
_client = instructor.from_openai(
    OpenAI(
        base_url=f"{_settings.ollama_base_url}/v1",
        api_key=_settings.openai_api_key,
    )
)


async def extract_invoice_data(text: str) -> InvoiceData:
    def _call() -> InvoiceData:
        return _client.chat.completions.create(
            model=_settings.ollama_model,
            response_model=InvoiceData,
            messages=[
                {
                    "role": "system",
                    "content": "You extract structured invoice data from unstructured text.",
                },
                {
                    "role": "user",
                    "content": f"Extract structured invoice data from this invoice text. Return only valid data for the model.\n\n{text}",
                },
            ],
        )

    return await asyncio.to_thread(_call)
