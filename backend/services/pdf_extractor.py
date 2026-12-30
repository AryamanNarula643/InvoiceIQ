
import pymupdf


def extract_text_from_pdf(contents: bytes):
    """
    Extract text from an uploaded PDF.

    Args:
        contents: PDF file contents in bytes.

    Returns:
        extracted_text: Text extracted from all pages.
        page_count: Total number of pages.
    """

    pdf_document = pymupdf.open(
        stream=contents,
        filetype="pdf"
    )

    extracted_text = ""

    for page in pdf_document:
        extracted_text += page.get_text() + "\n"

    page_count = len(pdf_document)
    pdf_document.close()

    return extracted_text, page_count
    