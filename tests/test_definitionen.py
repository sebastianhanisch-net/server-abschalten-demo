"""Definitionen der Kennzahlen, jeweils aus den Annahmen neu bestimmt.

* Wartezeit: in der Simulation direkt je Anfrage (Beginn der Bearbeitung minus Ankunft), in der Kette über das Gesetz von Little (W = EN/lam − 1).
* Arbeitende Server im Mittel = Last (jede Anfrage braucht im Mittel eine Bearbeitungszeit).
* Leistung = arbeitend + p · leer + im Anlauf; Anteil wartender Anfragen = Erlang C bei Dauerbetrieb."""

import numpy as np
import pytest

import sva_kette as K
import sva_sim as S


@pytest.mark.parametrize("regel,lam,D", [(("schwelle", 4, 2, 0), 2.0, 1.0), (("schwelle", 3, 0, 0), 1.0, 3.0), (("frist", 5, 0, 0.5), 2.0, 2.0)])
def test_arbeitende_server_im_mittel_gleich_last(regel, lam, D):
    e = K.loese(lam, D, regel)
    assert e["arbeitend"] == pytest.approx(lam, rel=1e-9)
    assert e["P"] == pytest.approx(e["arbeitend"] + 0.6 * e["leer"] + e["anlaufend"], rel=1e-12)


@pytest.mark.parametrize("n,lam", [(2, 1.0), (5, 3.0), (9, 7.0)])
def test_anteil_wartender_anfragen_bei_dauerbetrieb_ist_erlang_c(n, lam):
    assert K.loese(lam, 5.0, ("schwelle", n, n, 0))["p_warten"] == pytest.approx(K.erlang_c(n, lam), rel=1e-9)


def test_gesetz_von_little_in_der_simulation():
    """Direkt gemessene Wartezeit gegen die aus der mittleren Zahl im System über Little (dort: Zeitmittel der Zahl im System)."""
    lam, D, regel = 3.0, 1.0, ("schwelle", 6, 3, 0)
    ank = S.ankuenfte_konstant(lam, 400000, np.random.default_rng([21, 1]))
    e = S.lauf(regel, ank, D, 21, anlauf="exp", grenzen=[1e18])
    assert e["W"] == pytest.approx(e["L_lage"][0] / lam - 1.0, rel=0.03, abs=0.01)
    assert e["W"] == pytest.approx(K.loese(lam, D, regel)["W"], rel=0.05, abs=0.01)


def test_simulation_und_kette_zaehlen_die_leistung_gleich():
    lam, D, regel = 3.0, 2.0, ("schwelle", 5, 3, 0)
    e = K.loese(lam, D, regel)
    runs = [S.lauf(regel, S.ankuenfte_konstant(lam, 300000, np.random.default_rng([s, 1])), D, s, anlauf="exp") for s in (31, 32)]
    assert np.mean([r["arbeitend"] for r in runs]) == pytest.approx(lam, rel=0.01)
    assert np.mean([r["P"] for r in runs]) == pytest.approx(e["P"], rel=0.01)
