"""Erzeugt die Tabellen der README aus den Daten in `daten/` (dieselben Auswertungsfunktionen wie die App); `tests/test_claims.py` prüft, dass die README sie wörtlich enthält.

Aufruf: `python tools/sva_readme_tabellen.py` druckt alle Tabellen; `--einsetzen` ersetzt die Marken @@TABELLE@@, @@LAST@@ und @@TAG@@ in `README.md`."""

import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

import sva_daten as DA  # noqa: E402
import sva_evaluation as E  # noqa: E402
import sva_regeln as R  # noqa: E402

Z = E.zahl


def tabelle_grundfall():
    zeilen = ["| Auslastung | Anlaufzeit | gegen alle an | gegen passend bemessen | gegen gemischt | fest: gegen passend bemessen | fest: gegen gemischt |",
              "|---|---|---|---|---|---|---|"]
    for last in (0.3, 0.5, 0.7):
        for D in (0.1, 1.0, 10.0, 100.0):
            f = DA.karte_fall(10, last, D, 0.1, 0.6)
            z = DA.fest_zelle(10, last, D)
            b = E.beste_fest(z)
            a = [R.ersparnis(f["P_beste"], f[s]) for s in ("P_alle", "P_dauer", "P_gemischt")]
            if b:
                fd = b[1]["spart_dauer"]
                fm = R.ersparnis(z["P_dauer"] * (1 - fd / 100), z["P_gemischt"])
                fest = f"{Z(fd)} ± {Z(b[1]['se'], 2)} | {Z(fm)}"
            else:
                fest = "0 | –"
            zeilen.append(f"| {Z(last)} | {Z(D, 0 if D >= 1 else 1)} | {Z(a[0])} | {Z(a[1])} | {Z(a[2])} | {fest} |")
    return "\n".join(zeilen)


def tabelle_last(welt):
    zeilen = ["| Anlaufzeit | Spanne | passend zur größten Last | gemischt zur größten Last | Wartefrist mit Sockel (Ersparnis gegen passend / gemischt) | "
              "Messregel (Ersparnis gegen passend / gemischt) | Maßstab „Last bekannt“ |", "|---|---|---|---|---|---|---|"]
    for D in (1.0, 10.0, 100.0):
        for sp in ("20", "40"):
            z = DA.last_zeile(welt, sp, D)
            fr, m = z["frist"], z["mess"]
            ftxt = "keine gültige Einstellung" if fr is None else f"{Z(fr['P'], 2)} ({Z(100 * (1 - fr['P'] / z['P_passend']))} % / {Z(100 * (1 - fr['P'] / z['P_gemischt']))} %)"
            mtxt = "keine gültige Einstellung" if m is None else f"{Z(m['P'], 2)} ({Z(100 * (1 - m['P'] / z['P_passend']))} % / {Z(100 * (1 - m['P'] / z['P_gemischt']))} %)"
            zeilen.append(f"| {Z(D, 0)} | ±{sp} % | {Z(z['P_passend'], 2)} ({z['n_passend']} Server) | {Z(z['P_gemischt'], 2)} | {ftxt} | {mtxt} | {Z(z['P_bekannt'], 2)} |")
    return "\n".join(zeilen)


def tabelle_tag():
    zeilen = ["| Tag : Nacht | Anlaufzeit | Fahrplan ohne Vorlauf | Fahrplan mit Vorlauf | beste Zustandsregel |", "|---|---|---|---|---|"]
    for v in (2, 4):
        for D in (1.0, 10.0, 50.0):
            z = DA.tag_zeile(v, D)
            zellen = []
            for fam in ("Fahrplan ohne Vorlauf", "Fahrplan mit Vorlauf", "Zustandsregel"):
                t = z["familien"][fam]["treffer"]
                if t is None:
                    zellen.append("Vorgabe bei keinem geprüften Fahrplan erreicht" if fam != "Zustandsregel" else "keine gültige Einstellung")
                elif t["spart_dauer"] == 0.0:
                    zellen.append("0 (keine geprüfte Zustandsregel besser als die Tageslösung)")
                else:
                    zellen.append(f"{Z(t['spart_dauer'])} ± {Z(t['se'], 2)} %" + ("" if t["haelt"] else " (Vorgabe verletzt)"))
            zeilen.append(f"| {v} : 1 | {Z(D, 0)} | " + " | ".join(zellen) + " |")
    return "\n".join(zeilen)


if __name__ == "__main__":
    tabellen = {"@@TABELLE@@": tabelle_grundfall(), "@@LAST@@": None, "@@TAG@@": None}
    if "--einsetzen" in sys.argv:
        pfad = WURZEL / "README.md"
        text = pfad.read_text(encoding="utf-8")
        text = text.replace("@@TABELLE@@", tabelle_grundfall())
        text = text.replace("@@TABELLE_LAST_FEST@@", tabelle_last("fest")).replace("@@TABELLE_LAST_ZUFALL@@", tabelle_last("zufällig"))
        text = text.replace("@@TABELLE_TAG@@", tabelle_tag())
        pfad.write_text(text, encoding="utf-8", newline="\n")
    else:
        print(tabelle_grundfall(), "\n", tabelle_last("fest"), "\n", tabelle_last("zufällig"))
        try:
            print(tabelle_tag())
        except Exception as e:  # noqa: BLE001
            print("Tag noch nicht gerechnet:", e)
