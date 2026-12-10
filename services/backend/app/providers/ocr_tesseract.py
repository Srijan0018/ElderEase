"""Local Tesseract OCR provider (optional).

Only used when the `tesseract` binary and the required language traineddata are
installed. Missing language packs are reported instead of silently pretending
to read Kannada/Hindi. PDF input needs an external rasteriser (`pdftoppm`).
"""

from __future__ import annotations

import logging
import shutil
import subprocess
import tempfile
from pathlib import Path

from app.core.config import settings
from app.providers.base import OcrResult, ProviderError, ProviderUnavailable

logger = logging.getLogger(__name__)

LANG_PARAM = {"kn": "kan+eng", "hi": "hin+eng", "en": "eng", "auto": "eng+hin+kan"}


def tesseract_available() -> bool:
    return shutil.which(settings.tesseract_command) is not None


def installed_languages() -> list[str]:
    if not tesseract_available():
        return []
    try:
        result = subprocess.run(
            [settings.tesseract_command, "--list-langs"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return []
    lines = [line.strip() for line in (result.stdout or "").splitlines()]
    return [line for line in lines[1:] if line and " " not in line]


class TesseractOcrProvider:
    name = "tesseract"

    def __init__(self) -> None:
        if not tesseract_available():
            raise ProviderUnavailable(
                "Local Tesseract OCR is not installed on this server, so it is unavailable."
            )

    async def extract(self, *, content: bytes, mime_type: str, language: str) -> OcrResult:
        if not mime_type.startswith("image/"):
            raise ProviderError(
                "Local OCR accepts images only. Install the Google Vision provider to scan PDF files."
            )
        wanted = LANG_PARAM.get(language, "eng")
        available = installed_languages()
        usable = [code for code in wanted.split("+") if code in available]
        warnings: list[str] = []
        if not usable:
            raise ProviderError(
                "Tesseract is installed but none of the required language packs are present "
                f"({', '.join(wanted.split('+'))}). Install tesseract-ocr language data or use another OCR provider."
            )
        if len(usable) != len(wanted.split("+")):
            warnings.append(
                "Some language packs are missing in Tesseract; text in those scripts may be inaccurate."
            )

        suffix = ".png" if "png" in mime_type else ".jpg"
        with tempfile.TemporaryDirectory() as tmp:
            input_path = Path(tmp) / f"document{suffix}"
            input_path.write_bytes(content)
            try:
                result = subprocess.run(
                    [
                        settings.tesseract_command,
                        str(input_path),
                        "stdout",
                        "-l",
                        "+".join(usable),
                        "--psm",
                        "6",
                    ],
                    capture_output=True,
                    text=True,
                    timeout=60,
                    check=False,
                )
            except (OSError, subprocess.SubprocessError) as exc:
                raise ProviderError("Local OCR failed to run.") from exc
            if result.returncode != 0:
                logger.warning("Tesseract exited with %s", result.returncode)
                raise ProviderError("The document could not be read by the local OCR engine.")
            text = (result.stdout or "").strip()

        if not text:
            raise ProviderError("No text was found. Try a clearer photo with even lighting.")
        return OcrResult(
            text=text[:20000],
            provider=self.name,
            language=language,
            simulated=False,
            warnings=warnings,
        )
