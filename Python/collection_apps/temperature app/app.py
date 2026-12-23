from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox

from openpyxl import load_workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import PatternFill
from openpyxl.utils import get_column_letter


TEMPERATUR_SPALTEN = ("L", "M", "N", "O")
GRENZWERT = 90
ERSTE_DATENZEILE = 2  # Zeile 1 enthält die Überschriften


def mark_temperature_rows(input_path: str, output_path: str) -> str:
    """Markiert im aktiven Tabellenblatt alle Zeilen mit einer Temperatur > 90."""
    source = Path(input_path)
    target = Path(output_path)

    if source.suffix.lower() not in {".xlsx", ".xlsm"}:
        raise ValueError("Bitte eine .xlsx- oder .xlsm-Datei auswählen.")
    if source.resolve() == target.resolve():
        raise ValueError("Bitte einen anderen Dateinamen wählen, um das Original zu erhalten.")
    if target.suffix.lower() != source.suffix.lower():
        raise ValueError("Die Ausgabedatei muss dieselbe Dateiendung wie das Original haben.")

    # Bei .xlsm-Dateien auch vorhandene Makros erhalten.
    wb = load_workbook(source, keep_vba=source.suffix.lower() == ".xlsm")
    try:
        # Nur das aktive Tabellenblatt bearbeiten.
        ws = wb.active

        if ws.max_column < 15:
            raise ValueError("Das aktive Tabellenblatt enthält nicht alle Spalten L bis O.")
        if ws.max_row < ERSTE_DATENZEILE:
            raise ValueError("Das aktive Tabellenblatt enthält keine Datenzeilen.")

        # Den gesamten Datenbereich von Spalte A bis zur letzten verwendeten
        # Spalte einfärben; die Überschriften bleiben unverändert.
        last_col = get_column_letter(ws.max_column)
        data_range = f"A{ERSTE_DATENZEILE}:{last_col}{ws.max_row}"

        green_fill = PatternFill(
            fill_type="solid",
            start_color="FFC6EFCE",
            end_color="FFC6EFCE",
        )

        # IFERROR ignoriert leere bzw. ungültige Werte.
        # 1* wandelt auch als Text gespeicherte Zahlen um, sofern Excel
        # sie gemäß seinen Regionseinstellungen als Zahl erkennt.
        conditions = [
            f"IFERROR(1*${col}{ERSTE_DATENZEILE},0)>{GRENZWERT}"
            for col in TEMPERATUR_SPALTEN
        ]
        formula = f"OR({','.join(conditions)})"

        # Die Spalten sind durch $ fixiert, die Zeilennummer ist relativ.
        # Excel prüft somit für jede Zeile genau deren Spalten L, M, N und O.
        ws.conditional_formatting.add(
            data_range,
            FormulaRule(formula=[formula], fill=green_fill),
        )

        wb.save(target)
        return ws.title
    finally:
        wb.close()


def main():
    root = tk.Tk()
    root.withdraw()

    try:
        # 1. Excel-Datei auswählen
        input_path = filedialog.askopenfilename(
            parent=root,
            title="Excel-Datei mit Temperaturwerten auswählen",
            filetypes=[("Excel-Dateien", "*.xlsx *.xlsm")],
        )
        if not input_path:
            return

        source = Path(input_path)

        # 2. Speicherort für die bearbeitete Excel-Datei auswählen
        output_path = filedialog.asksaveasfilename(
            parent=root,
            title="Markierte Excel-Datei speichern",
            initialdir=str(source.parent),
            initialfile=f"{source.stem}_markiert{source.suffix}",
            defaultextension=source.suffix,
            filetypes=[("Excel-Datei", f"*{source.suffix}")],
        )
        if not output_path:
            return

        # 3. Bedingte Formatierung hinzufügen und Datei speichern
        sheet_name = mark_temperature_rows(input_path, output_path)

        messagebox.showinfo(
            "Erfolgreich gespeichert",
            f"Tabellenblatt: {sheet_name}\n\n"
            f"Alle Zeilen mit mindestens einem Temperaturwert > {GRENZWERT} "
            f"in L, M, N oder O werden grün markiert.\n\n"
            f"Datei gespeichert unter:\n{output_path}",
            parent=root,
        )
        print(f"Datei gespeichert unter: {output_path}")

    except Exception as exc:
        messagebox.showerror("Fehler", str(exc), parent=root)
        print(f"Abbruch: {exc}")

    finally:
        root.destroy()


if __name__ == "__main__":
    main()
