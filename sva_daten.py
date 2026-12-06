"""Vorgerechnete Daten aus `daten/*.json` (erzeugt von `tools/sva_make_*.py`, jeweils mit `--check`)."""

import json
from functools import cache
from pathlib import Path

DATEN = Path(__file__).resolve().parent / "daten"


@cache
def _laden(name):
    return json.loads((DATEN / name).read_text(encoding="utf-8"))


@cache
def _karte_index():
    d = _laden("karte.json")
    return {tuple(f[:5]): dict(zip(d["spalten"], f)) for f in d["faelle"]}


def karte_fall(k, last, D, W_ziel, p_leer):
    """Vorgerechneter Fall (Dict) oder None (nicht im Gitter oder Vorgabe nicht erreichbar)."""
    return _karte_index().get((k, round(last, 6), D, W_ziel, p_leer))


def karte_faelle():
    return list(_karte_index().values())


def karte_meta():
    return _laden("karte.json")["meta"]


def fest_zellen():
    return _laden("fest.json")["zellen"]


def fest_zelle(k, last, D):
    return next((z for z in fest_zellen() if (z["k"], z["last"], z["D"]) == (k, last, D)), None)


def last_zeilen():
    return _laden("last.json")["zeilen"]


def last_zeile(welt, spanne, D):
    return next((z for z in last_zeilen() if (z["welt"], z["spanne"], z["D"]) == (welt, spanne, D)), None)


def last_meta():
    return _laden("last.json")["meta"]


def tag_zeilen():
    return _laden("tag.json")["zeilen"]


def tag_zeile(verhaeltnis, D):
    return next((z for z in tag_zeilen() if (z["verhaeltnis"], z["D"]) == (verhaeltnis, D)), None)


def tag_meta():
    return _laden("tag.json")["meta"]


def mischen_zeilen():
    return _laden("mischen.json")["zeilen"]
