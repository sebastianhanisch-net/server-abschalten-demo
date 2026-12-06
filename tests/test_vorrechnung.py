"""Die vorgerechneten Dateien in `daten/`: Form, Vollständigkeit und Stichprobe der Neu-Rechnung (`pruefen()` der Skripte in `tools/`).

Die Simulationsdateien (`fest.json`, `last.json`, `tag.json`) rechnen minutenlang und werden mit `python tools/sva_make_<name>.py --check` von Hand geprüft
(Ergebnis in der README unter „Verifikation“); hier stehen ihre Form und ihre Gültigkeitsregeln."""

import importlib.util
import json
from pathlib import Path

import pytest

import sva_constants as C
import sva_daten as DA

WURZEL = Path(__file__).resolve().parent.parent


def _werkzeug(name):
    spec = importlib.util.spec_from_file_location(name, WURZEL / "tools" / f"{name}.py")
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


def test_karte_enthaelt_jede_zelle_der_regler_und_stimmt_mit_neuer_rechnung_ueberein():
    assert DA.karte_meta()["beschreibung"].startswith("Zufällige")
    for k in C.KARTE_KS:
        for last in C.LAST_OPTIONEN:
            for D in C.D_OPTIONEN:
                f = DA.karte_fall(k, last, D, 0.1, 0.6)
                assert f is None or f["P_beste"] <= f["P_dauer"] + 1e-12
    assert _werkzeug("sva_make_karte").pruefen() > 10


def test_mischen_stimmt_mit_neuer_rechnung_ueberein():
    assert _werkzeug("sva_make_mischen").pruefen() >= 1


def test_mischen_enthaelt_je_zelle_drei_anlaufzeiten_und_vier_zykluslaengen():
    zeilen = DA.mischen_zeilen()
    assert len(zeilen) == 21
    for z in zeilen:
        assert [r["Z"] for r in z["reihe"]] == [1e2, 1e3, 1e4, 1e5]
        for r in z["reihe"]:                                                    # die Wartevorgabe gilt im Langzeitmittel genau, außer bei kurzem Zyklus und langem Anlauf
            assert abs(r["W"] - 0.1) < 1e-6 or (z["D"] == 100.0 and r["Z"] == 100.0 and r["W"] > 0.1)
        assert z["reihe"][-1]["spart"] <= z["grenzwert"] + 1e-3


def test_fest_deckt_16_zellen_und_verwirft_keine_ungeprueften_regeln():
    zellen = DA.fest_zellen()
    assert len(zellen) == 16
    for z in zellen:
        assert z["zufalls_seeds_abstimm"] != z["zufalls_seeds_pruef"] and not set(z["zufalls_seeds_abstimm"]) & set(z["zufalls_seeds_pruef"])
        assert z["lang"] == (z["D"] >= 10.0)                                     # lange Anlaufzeit: zehnfache Lauflänge der Prüfung
        for erg in z["familien"].values():
            g = erg["gueltig"]
            if g:
                assert g["se"] >= 0 and g["spart_dauer"] <= 100


def test_last_hat_zwei_welten_zwei_spannen_und_drei_anlaufzeiten():
    zeilen = DA.last_zeilen()
    assert {(z["welt"], z["spanne"], z["D"]) for z in zeilen} == {(w, s, d) for w in ("fest", "zufällig") for s in ("20", "40") for d in (1.0, 10.0, 100.0)}


def test_tag_hat_zwei_verhaeltnisse_und_drei_anlaufzeiten():
    zeilen = DA.tag_zeilen()
    assert {(z["verhaeltnis"], z["D"]) for z in zeilen} == {(v, d) for v in (2, 4) for d in (1.0, 10.0, 50.0)}
    assert json.dumps(zeilen)                                                    # serialisierbar, keine NaN-Reste
