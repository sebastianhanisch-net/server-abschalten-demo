"""AppTest über alle vier Reiter: jede Auswahl jedes Reiters, jede Voreinstellung und die Randwerte der Regler in jedem Reiter laufen ohne Fehler.

Der Reiter-Umschalter rechnet nur die gewählte Ansicht; ohne diesen Test würden die drei anderen Reiter nie ausgeführt."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import sva_constants as C
import sva_daten as DA

APP = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))
REITER = ["Womit vergleichen?", "Wann lohnt Schalten?", "Last unbekannt", "Tag und Nacht"]


def _app(reiter):
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.run()
    at.radio(key="reiter").set_value(reiter).run()
    assert not at.exception, (reiter, [str(e) for e in at.exception])
    return at


@pytest.mark.parametrize("reiter", REITER)
def test_jeder_reiter_zeigt_ein_verdikt_und_kein_fehler(reiter):
    at = _app(reiter)
    meldungen = [*at.success, *at.info, *at.warning]
    assert meldungen and not at.error


@pytest.mark.parametrize("reiter", REITER)
@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jede_voreinstellung_in_jedem_reiter(reiter, name):
    at = _app(reiter)
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception, (reiter, name, [str(e) for e in at.exception])


def _widget(at, art, key):
    return getattr(at, art)(key=key)


# Rohwerte der Optionen (Auswahlfelder mit `format_func` zeigen dem Test nur die Texte, `set_value` verlangt den Rohwert)
OPTIONEN = {
    "gegner": ["alle an", "passend bemessen", "gemischt"],
    "misch_zelle": sorted({(z["k"], z["last"]) for z in DA.mischen_zeilen()}),
    "karte_k": list(C.KARTE_KS),
    "karte_gegner": ["alle an", "passend bemessen", "gemischt"],
    "fest_zelle": [(z["k"], z["last"], z["D"]) for z in DA.fest_zellen()],
    "last_welt": ["fest", "zufällig"],
    "last_spanne": ["20", "40"],
    "last_d": [1.0, 10.0, 100.0],
    "tag_v": [2, 4],
    "tag_d": [1.0, 10.0, 50.0],
}
WIDGETS = {
    "Womit vergleichen?": [("selectbox", "gegner"), ("selectbox", "misch_zelle")],
    "Wann lohnt Schalten?": [("select_slider", "karte_k"), ("selectbox", "karte_gegner"), ("selectbox", "fest_zelle")],
    "Last unbekannt": [("radio", "last_welt"), ("select_slider", "last_spanne"), ("select_slider", "last_d")],
    "Tag und Nacht": [("radio", "tag_v"), ("select_slider", "tag_d")],
}


@pytest.mark.parametrize("reiter", REITER)
def test_jede_option_jedes_reiterreglers(reiter):
    at = _app(reiter)
    for art, key in WIDGETS[reiter]:
        for wert in OPTIONEN[key]:
            _widget(at, art, key).set_value(wert)
            at.run()
            assert not at.exception, (reiter, key, wert, [str(e) for e in at.exception])
            assert not at.error


@pytest.mark.parametrize("reiter", REITER)
@pytest.mark.parametrize("rand", ["min", "max"])
def test_randwerte_der_seitenleiste_in_jedem_reiter(reiter, rand):
    at = _app(reiter)
    raender = {"k_slider": (C.K_MIN, C.K_MAX), "last_slider": (C.LAST_OPTIONEN[0], C.LAST_OPTIONEN[-1]), "d_slider": (C.D_OPTIONEN[0], C.D_OPTIONEN[-1]),
               "p_slider": (C.P_OPTIONEN[0], C.P_OPTIONEN[-1]), "w_slider": (C.W_OPTIONEN[0], C.W_OPTIONEN[-1])}
    for key, (unten, oben) in raender.items():
        w = at.sidebar.slider(key=key) if key == "k_slider" else at.sidebar.select_slider(key=key)
        w.set_value(unten if rand == "min" else oben)
        at.run()
        assert not at.exception, (reiter, key, rand, [str(e) for e in at.exception])
