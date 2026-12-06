"""Rechnet das Gitter der exakten Fälle vor (zufällige Anlaufzeit, Matrix-geometrische Methode) und schreibt `daten/karte.json`.

Inhalt: je Fall (k, Last, Anlaufzeit, Wartevorgabe, Leerlaufleistung) die Leistung der Gegner und der besten Schaltregel.
  * Teilgitter: k in {5, 10, 30}, Last {0,3; 0,5; 0,7; 0,9}, Anlaufzeit {0,1; 1; 10; 100}, alle Wartevorgaben und Leerlaufleistungen
    (Tabellen der README, Befunde zu Gegner, Leerlaufleistung und Serverzahl).
  * Karte: k in {5, 10, 30}, Last 0,2 bis 0,9, Anlaufzeit {0,1; 0,3; 1; 3; 10; 30; 100}, Wartevorgabe 0,1, Leerlaufleistung 0,6.
Aufruf: `python tools/sva_make_karte.py` schreibt die Datei, `--check` rechnet drei Zellen neu und vergleicht (Ausgang 1 bei Abweichung).
Zwei Arbeiter, rund 3 bis 6 Minuten."""

import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

import sva_regeln as R  # noqa: E402

DATEI = WURZEL / "daten" / "karte.json"
KS = (5, 10, 30)
LASTEN_TEIL = (0.3, 0.5, 0.7, 0.9)
DS_TEIL = (0.1, 1.0, 10.0, 100.0)
VORGABEN = (0.02, 0.1, 0.5)
LEERLAUF = (0.3, 0.6, 0.9)
LASTEN_KARTE = (0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9)
DS_KARTE = (0.1, 0.3, 1.0, 3.0, 10.0, 30.0, 100.0)
SPALTEN = ["k", "last", "D", "W_ziel", "p_leer", "n", "P_dauer", "P_gemischt", "P_alle", "P_beste", "W_beste", "regel", "P_sofort", "W_sofort"]


def fall(k, last, D, W_ziel, p_leer, zeilen):
    """Eine Datenzeile oder None (Vorgabe mit k Servern nicht erreichbar)."""
    lam = last * k
    v = R.vergleich(k, lam, D, W_ziel, p_leer, zeilen)
    if v is None:
        return None
    return [k, last, D, W_ziel, p_leer, v["n"], v["P_dauer"], v["P_gemischt"], v["P_alle"], v["P_beste"], v["W_beste"], list(v["regel"]),
            v["P_sofort"], v["W_sofort"]]


def zelle_job(job):
    k, last, D, teil = job
    lam = last * k
    t0 = time.time()
    if teil:
        zeilen = R.zelle(k, lam, D, max(VORGABEN))
        faelle = [fall(k, last, D, w, p, zeilen) for w in VORGABEN for p in LEERLAUF]
    else:
        zeilen = R.zelle(k, lam, D, 0.1)
        faelle = [fall(k, last, D, 0.1, 0.6, zeilen)]
    return [f for f in faelle if f is not None], len(zeilen), time.time() - t0


def jobs():
    teil = {(k, last, D) for k in KS for last in LASTEN_TEIL for D in DS_TEIL}
    karte = {(k, last, D) for k in KS for last in LASTEN_KARTE for D in DS_KARTE}
    liste = [(k, last, D, True) for (k, last, D) in sorted(teil, reverse=True)]
    liste += [(k, last, D, False) for (k, last, D) in sorted(karte - teil, reverse=True)]
    return liste


def runde(x):
    if isinstance(x, float):
        return round(x, 9)
    if isinstance(x, list):
        return [runde(y) for y in x]
    return x


def rechnen():
    t0 = time.time()
    with ProcessPoolExecutor(2) as ex:
        ergebnisse = list(ex.map(zelle_job, jobs()))
    faelle = [runde(f) for erg, _, _ in ergebnisse for f in erg]
    faelle.sort(key=lambda f: (f[0], f[3], f[4], f[2], f[1]))
    ketten = sum(n for _, n, _ in ergebnisse)
    daten = dict(meta=dict(zellen=len(ergebnisse), ketten=ketten, faelle=len(faelle), sekunden=round(time.time() - t0),
                           beschreibung="Zufällige (exponentielle) Anlaufzeit, exakte Rechnung; Leistung in Einheiten eines arbeitenden Servers"),
                 spalten=SPALTEN, faelle=faelle)
    DATEI.parent.mkdir(exist_ok=True)
    DATEI.write_text(json.dumps(daten, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(ergebnisse)} Zellen, {ketten} Ketten, {len(faelle)} Fälle, {time.time() - t0:.0f} s -> {DATEI}")


def pruefen(proben=((5, 0.5, 1.0, True), (10, 0.3, 10.0, True), (10, 0.4, 3.0, False))):
    """Rechnet Zellen neu und vergleicht mit der Datei (relative Toleranz 1e-7). Rückgabe: Zahl der geprüften Fälle."""
    gespeichert = json.loads(DATEI.read_text(encoding="utf-8"))["faelle"]
    index = {tuple(f[:5]): f for f in gespeichert}
    n = 0
    for job in proben:
        neu, _, _ = zelle_job(job)
        for f in neu:
            alt = index[tuple(f[:5])]
            for a, b, name in zip(f[5:], alt[5:], SPALTEN[5:]):
                if isinstance(a, list):
                    assert len(a) == len(b) and a[:3] == b[:3] and all(abs(x - y) <= 1e-8 * max(1.0, abs(y)) for x, y in zip(a[3:], b[3:])), (job, name, a, b)      # die Datei rundet die Fristrate
                else:
                    assert abs(a - b) <= 1e-7 * max(1.0, abs(b)), (job, name, a, b)
            n += 1
    return n


if __name__ == "__main__":
    if "--check" in sys.argv:
        print(f"{pruefen()} Fälle stimmen mit {DATEI.name} überein")
    else:
        rechnen()
