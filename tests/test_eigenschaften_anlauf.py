"""Eigenschaften, die für jede Zelle gelten müssen (keine Zahl aus einer Messung): Schranken, Monotonie, Linearität, Wiederholbarkeit.

Die Zellen sind klein und liegen quer über Serverzahl, Auslastung, Anlaufzeit und Wartevorgabe."""

import numpy as np
import pytest

import sva_kette as K
import sva_regeln as R
import sva_sim as S

ZELLEN = [(4, 0.3, 1.0, 0.1), (5, 0.5, 0.1, 0.1), (6, 0.4, 10.0, 0.5), (8, 0.5, 3.0, 0.1), (10, 0.7, 1.0, 0.1), (10, 0.5, 100.0, 0.1)]


def _fall(k, last, D, W, p=0.6):
    lam = round(k * last, 9)
    zeilen = R.zelle(k, lam, D, W)
    return lam, zeilen, R.vergleich(k, lam, D, W, p, zeilen)


@pytest.mark.parametrize("k,last,D,W", ZELLEN)
def test_schranken_und_reihenfolge_der_gegner(k, last, D, W):
    lam, zeilen, v = _fall(k, last, D, W)
    if v is None:
        pytest.skip("Vorgabe mit k Servern nicht erreichbar")
    assert lam - 1e-9 <= v["P_beste"] <= v["P_dauer"] + 1e-9                # die beste Regel braucht mindestens die Last und nie mehr als passend bemessen
    assert v["P_gemischt"] <= v["P_dauer"] + 1e-9 and v["P_dauer"] <= v["P_alle"] + 1e-9
    assert v["W_beste"] <= W + 1e-9 and v["W_dauer"] <= W + 1e-9
    assert v["spart_dauer"] <= v["obergrenze"] + 1e-9                       # Ersparnis höchstens Leerlaufanteil der passend bemessenen Lösung
    assert v["spart_alle"] >= v["spart_dauer"] - 1e-9
    assert v["spart_gemischt"] <= v["spart_dauer"] + 1e-9


@pytest.mark.parametrize("k,last,D,W", ZELLEN[:4])
def test_leistung_ist_linear_in_der_leerlaufleistung(k, last, D, W):
    lam, zeilen, _ = _fall(k, last, D, W)
    for z in zeilen[:: max(1, len(zeilen) // 12)]:
        P3, P6, P9 = (z.leistung(p) for p in (0.3, 0.6, 0.9))
        assert P6 - P3 == pytest.approx(P9 - P6, rel=1e-9, abs=1e-12)
        assert P6 - P3 == pytest.approx(0.3 * z.leer, rel=1e-9, abs=1e-12)


def test_mehr_vorhandene_server_verschlechtern_die_geschachtelten_familien_nie():
    """Dauerlösung, Sockel mit Deckel und Wartefrist ohne Sockel sind geschachtelt (Deckel 1 bis k); Wartefrist mit Sockel hängt vom Deckel k ab und ist es nicht."""
    lam = 2.0
    letzte = np.inf
    for k in range(5, 11):
        zeilen = [z for z in R.zelle(k, lam, 1.0, 0.1) if R.familie(z.regel) != "Frist mit Sockel"]
        P, _ = R.beste_regel(zeilen, 0.1, 0.6)
        assert P <= letzte + 1e-9
        letzte = P


def test_grosse_anlaufzeit_naehert_sich_der_dauerloesung_und_kleine_dem_ideal():
    lam, k = 5.0, 10
    P = {D: R.beste_regel(R.zelle(k, lam, D, 0.1), 0.1, 0.6)[0] for D in (0.01, 0.1, 1.0, 10.0, 100.0)}
    assert all(P[a] <= P[b] + 1e-9 for a, b in ((0.01, 0.1), (0.1, 1.0), (1.0, 10.0), (10.0, 100.0)))     # längerer Anlauf spart in dieser Zelle nie mehr (im Raster gibt es vereinzelt Ausnahmen, siehe test_claims)
    assert P[0.01] < K.passend_bemessen(k, lam, 0.1, 0.6)[2]
    assert P[100.0] <= K.passend_bemessen(k, lam, 0.1, 0.6)[2] + 1e-9


def test_gleicher_zufalls_seed_gibt_dasselbe_ergebnis_ein_anderer_nicht():
    ank = S.ankuenfte_konstant(3.0, 30000, np.random.default_rng([11, 1]))
    a = S.lauf(("schwelle", 6, 3, 0), ank, 1.0, 5)
    b = S.lauf(("schwelle", 6, 3, 0), ank, 1.0, 5)
    c = S.lauf(("schwelle", 6, 3, 0), ank, 1.0, 6)
    assert (a["P"], a["W"]) == (b["P"], b["W"]) and (a["P"], a["W"]) != (c["P"], c["W"])
