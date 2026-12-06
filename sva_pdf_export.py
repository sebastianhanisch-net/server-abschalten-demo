"""PDF-Zusammenfassung des Ergebnisses (fpdf2, Kernschrift; Umlaute gehen, Gedankenstrich und Sonderzeichen nicht)."""

from fpdf import FPDF

ERSATZ = {"−": "-", "≤": "<=", "≥": ">=", "–": "-", "—": "-", "€": "EUR", "**": "", " ": " "}


def sauber(text):
    for a, b in ERSATZ.items():
        text = text.replace(a, b)
    return text.encode("latin-1", "replace").decode("latin-1")


def erzeuge_pdf(titel, einstellungen, tabelle, verdikte):
    """PDF als Bytes. einstellungen: [(Name, Wert)], tabelle: [Kopfzeile, Zeile, ...] (Texte), verdikte: [Text]."""
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_font("Helvetica", "B", 14)
    pdf.multi_cell(0, 8, sauber(titel), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    pdf.multi_cell(0, 5, sauber("Anwendungsbeispiel, keine Beratung. Alle Daten sind erfunden (erfundener Online-Dienst)."), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 6, "Einstellungen", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    for name, wert in einstellungen:
        pdf.cell(0, 5, sauber(f"{name}: {wert}"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 6, "Ergebnis", new_x="LMARGIN", new_y="NEXT")
    breite = 190 / max(1, len(tabelle[0]))
    for i, zeile in enumerate(tabelle):
        pdf.set_font("Helvetica", "B" if i == 0 else "", 8)
        for zelle in zeile:
            pdf.cell(breite, 5, sauber(str(zelle))[:34], border=1)
        pdf.ln()
    pdf.ln(3)
    pdf.set_font("Helvetica", "", 10)
    for text in verdikte:
        pdf.multi_cell(0, 5, sauber(text), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1)
    return bytes(pdf.output())
