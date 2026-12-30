
import io
import os

from PIL import Image, ImageDraw, ImageFont
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader


output_path = os.path.join(
    "sample_data",
    "scanned_invoice_004.pdf"
)

os.makedirs("sample_data", exist_ok=True)

# Create a high-resolution invoice image
image = Image.new("RGB", (1654, 2339), "white")
draw = ImageDraw.Draw(image)

font_path = "C:/Windows/Fonts/arial.ttf"
bold_font_path = "C:/Windows/Fonts/arialbd.ttf"

title_font = ImageFont.truetype(bold_font_path, 52)
heading_font = ImageFont.truetype(bold_font_path, 34)
normal_font = ImageFont.truetype(font_path, 28)

# Invoice heading
draw.text(
    (120, 100),
    "ABC TECHNOLOGIES PVT. LTD.",
    fill="black",
    font=title_font
)

draw.text(
    (120, 190),
    "TAX INVOICE",
    fill="black",
    font=heading_font
)

# Invoice details
invoice_lines = [
    "Vendor: ABC Technologies Pvt. Ltd.",
    "Invoice Number: INV-2026-004",
    "Purchase Order Number: PO-2026-001",
    "Invoice Date: 2026-12-25",
    "Due Date: 2027-01-24",
    "",
    "Bill To: InvoiceIQ Test Department",
    "",
    "Description: Software Development Services",
    "",
    "Subtotal: INR 90000.00",
    "GST: INR 9000.00",
    "Total Amount: INR 99000.00",
    "Currency: INR",
]

y = 330

for line in invoice_lines:
    draw.text(
        (120, y),
        line,
        fill="black",
        font=normal_font
    )
    y += 90

draw.text(
    (120, 1900),
    "Thank you for your business.",
    fill="black",
    font=normal_font
)

# Convert invoice image into an in-memory PNG
image_buffer = io.BytesIO()
image.save(image_buffer, format="PNG")
image_buffer.seek(0)

# Create an image-based PDF
pdf = canvas.Canvas(output_path, pagesize=A4)

pdf.drawImage(
    ImageReader(image_buffer),
    0,
    0,
    width=A4[0],
    height=A4[1]
)

pdf.save()

print(f"Scanned invoice created: {output_path}")
