
import io
import os

import pymupdf
import pytesseract
from PIL import Image


# Windows: Set TESSERACT_CMD to the executable path if required.
# Linux/Render: Tesseract is discovered automatically through PATH.
tesseract_cmd = os.getenv("TESSERACT_CMD")

if tesseract_cmd:
    pytesseract.pytesseract.tesseract_cmd = tesseract_cmd


def extract_text_using_ocr(contents: bytes):
    """
    Extract text from scanned PDF pages using Tesseract OCR.

    Args:
        contents: PDF file contents in bytes.

    Returns:
        extracted_text: Text extracted from all PDF pages.
        page_count: Total number of pages.
    """

    extracted_text = ""

    # Open the PDF safely and close it automatically.
    with pymupdf.open(stream=contents, filetype="pdf") as pdf_document:

        # Render PDF pages at 2x resolution for better OCR accuracy.
        matrix = pymupdf.Matrix(2, 2)

        page_count = len(pdf_document)

        for page_number, page in enumerate(pdf_document):

            pixmap = page.get_pixmap(
                matrix=matrix,
                alpha=False
            )

            image_bytes = pixmap.tobytes("png")

            with Image.open(io.BytesIO(image_bytes)) as image:

                page_text = pytesseract.image_to_string(
                    image,
                    lang="eng"
                )

            extracted_text += (
                f"\n--- Page {page_number + 1} ---\n"
                + page_text
                + "\n"
            )

    return extracted_text, page_count
