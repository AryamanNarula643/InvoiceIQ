
import io
import pymupdf
import pytesseract

from PIL import Image


# Configure the Tesseract executable on Windows
pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)


def extract_text_using_ocr(contents: bytes):
    """
    Extract text from scanned PDF pages using Tesseract OCR.

    Args:
        contents: PDF file contents in bytes.

    Returns:
        extracted_text: Text extracted from all PDF pages.
        page_count: Total number of pages.
    """

    pdf_document = pymupdf.open(
        stream=contents,
        filetype="pdf"
    )

    extracted_text = ""

    # Render PDF pages at 2x resolution for better OCR accuracy
    matrix = pymupdf.Matrix(2, 2)

    for page_number, page in enumerate(pdf_document):

        pixmap = page.get_pixmap(
            matrix=matrix,
            alpha=False
        )

        image_bytes = pixmap.tobytes("png")

        image = Image.open(
            io.BytesIO(image_bytes)
        )

        page_text = pytesseract.image_to_string(
            image,
            lang="eng"
        )

        extracted_text += (
            f"\n--- Page {page_number + 1} ---\n"
            + page_text
            + "\n"
        )

    page_count = len(pdf_document)

    pdf_document.close()

    return extracted_text, page_count
