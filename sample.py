from reportlab.pdfgen.canvas import Canvas


def generate(path="web/invoice.pdf", qty=120):
    c = Canvas(path, pagesize=(490, 580), invariant=True)
    c.setFont("Helvetica-Bold", 22)
    c.drawString(35, 513, "RECHNUNG")
    c.setFont("Helvetica", 12)
    for i, (k, v) in enumerate(
        dict(
            Lieferant="Example Industrial Components GmbH",
            Rechnungsnummer="INV-2026-1042",
            Datum="14.12.2026",
            Bestellung="4500001842",
            Artikel="Industriesensor",
            Menge=str(qty),
            Einzelpreis="100,00",
            Netto=f"{qty * 100:,}".replace(",", ".") + ",00",
            Waehrung="EUR",
        ).items()
    ):
        c.drawString(35, 450 - i * 39, k)
        c.drawRightString(455, 450 - i * 39, v)
    c.save()


if __name__ == "__main__":
    generate()
