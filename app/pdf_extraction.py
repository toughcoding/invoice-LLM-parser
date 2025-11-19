from pathlib import Path
from typing import Union

import asyncio
from pypdf import PdfReader


async def extract_text(path: Union[str, Path]) -> str:
    file_path = Path(path)

    def _read() -> str:
        reader = PdfReader(str(file_path))
        parts = []
        for page in reader.pages:
            text = page.extract_text() or ""
            parts.append(text)
        return "\n".join(parts)

    return await asyncio.to_thread(_read)
