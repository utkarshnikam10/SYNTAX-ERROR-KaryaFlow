"""A text PDF for the single-line draft produced by the supported billing workflow."""

from textwrap import wrap


def pdf_string(text):
    # PDF literal strings require escaping delimiters and control characters.
    text = " ".join(str(text).split())
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_invoice_pdf(invoice):
    heading = "VOID INVOICE DRAFT" if invoice.status == "void" else "INVOICE DRAFT"
    lines = [
        (27, heading),
        (11, "KaryaFlow  /  Manufacturing operations"),
        (12, f"Job {invoice.order.number}"),
        (11, f"Draft ID {invoice.pk}"),
        (11, f"Customer: {invoice.customer_name}"),
    ]
    for line in invoice.items.all():
        lines.extend(
            [
                (12, line.product_name),
                (11, f"{line.quantity} units at INR {line.unit_rate:,.2f}"),
            ]
        )
    lines.extend(
        [
            (15, f"Subtotal   INR {invoice.subtotal:,.2f}"),
            (10, "For review only. No GST tax invoice was issued."),
        ]
    )
    commands = ["0.04 0.09 0.08 rg", "48 747 500 1 re f"]
    y = 780
    for size, text in lines:
        for row in wrap(text, width=56 if size >= 15 else 77):
            commands.append(f"BT /F1 {size} Tf 48 {y} Td ({pdf_string(row)}) Tj ET")
            y -= size + 8
        y -= 12
    stream = "\n".join(commands).encode("cp1252", errors="replace")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Count 1 /Kids [3 0 R] >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(stream)} >>\nstream\n".encode() + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
    ]
    pdf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = []
    for index, obj in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf += f"{index} 0 obj\n".encode() + obj + b"\nendobj\n"
    start = len(pdf)
    pdf += b"xref\n0 6\n0000000000 65535 f \n"
    for offset in offsets:
        pdf += f"{offset:010} 00000 n \n".encode()
    pdf += f"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n".encode()
    return bytes(pdf)
