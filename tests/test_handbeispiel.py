"""Handbeispiele H1 bis H3 mit exakten Brüchen (`fractions`) gegen den Rechenweg der App und die Simulation.

Die Handrechnung nutzt nur Erwartungswerte (Erneuerungszyklus, Erlang C); sie steht in der App im Tab „Von Hand“. Die Ganzzahlen und Brüche werden exakt
verglichen, Gleitkommazahlen des Rechenwegs mit relativer Toleranz 1e-9, die Simulation im Band."""

import math
from fractions import Fraction as F

import numpy as np
import pytest

import sva_kette as K
import sva_sim as S

P = F(3, 5)


def erlang_c_bruch(n, a):
    kopf = sum(F(a**i, math.factorial(i)) for i in range(n))
    letzt = F(a**n, math.factorial(n)) * F(n, n - a)
    return letzt / (kopf + letzt)


def dauer_bruch(n, a):
    return erlang_c_bruch(n, a) / (n - a), a + P * (n - a)


@pytest.mark.parametrize("D,P_hand,W_zufaellig,W_fest", [(1, F(2, 3), 2, F(11, 6)), (4, F(5, 6), 5, F(11, 3))])
def test_h1_ein_server_sofort_aus(D, P_hand, W_zufaellig, W_fest):
    lam = F(1, 2)
    aus = 1 / lam                                  # leer und aus: Warten auf die nächste Anfrage
    wartend = 1 + lam * D                          # Anfragen am Ende des Anlaufs
    belegt = wartend / (1 - lam)                   # jede zieht eine Bedienperiode der Länge 1/(1 - lam) nach sich
    zyklus = aus + D + belegt
    assert (D + belegt) / zyklus == P_hand
    assert belegt / zyklus == lam                  # arbeitend im Mittel = Last
    assert lam / (1 - lam) + D == W_zufaellig
    assert lam / (1 - lam) + (2 * D + lam * D * D) / (2 * (1 + lam * D)) == W_fest
    e = K.loese(0.5, float(D), ("schwelle", 1, 0, 0))
    assert e["P"] == pytest.approx(float(P_hand), rel=1e-9) and e["W"] == pytest.approx(W_zufaellig, rel=1e-9)
    ank = [S.ankuenfte_konstant(0.5, 200000, np.random.default_rng([s, 1])) for s in range(901, 905)]
    sims = [S.lauf(("schwelle", 1, 0, 0), a, float(D), s, anlauf="fest", p_leer=0.6) for s, a in zip(range(901, 905), ank)]
    assert abs(np.mean([x["P"] for x in sims]) - float(P_hand)) < 0.01
    assert abs(np.mean([x["W"] for x in sims]) - float(W_fest)) < 0.08


def test_h1_dauerlaeufer_und_grenze():
    lam = F(1, 2)
    assert lam + P * (1 - lam) == F(4, 5) and lam / (1 - lam) == 1
    d_grenze = P / (lam * (1 - P))
    assert d_grenze == 3                                         # Abschalten spart genau dann, wenn lam * D < p / (1 - p)
    assert lam + (1 - lam) * lam * d_grenze / (1 + lam * d_grenze) == F(4, 5)
    for D, spart in ((2.0, True), (4.0, False)):
        assert (K.loese(0.5, D, ("schwelle", 1, 0, 0))["P"] < 0.8) == spart


def test_h2_womit_vergleichen():
    W2, P2 = dauer_bruch(2, 1)
    W3, P3 = dauer_bruch(3, 1)
    assert (W2, P2) == (F(1, 3), F(8, 5)) and (W3, P3) == (F(1, 22), F(11, 5))
    ziel = F(1, 10)
    assert W2 > ziel >= W3
    anteil = (ziel - W3) / (W2 - W3)
    P_mix = (1 - anteil) * P3 + anteil * P2
    assert anteil == F(18, 95) and P_mix == F(991, 475)
    assert (1 - anteil) * W3 + anteil * W2 == ziel               # Vorgabe im Langzeitmittel genau erreicht
    P_alle = 1 + P * 4                                           # fünf Server laufen alle
    obergrenze = (P3 - 1) / P3                                   # Leerlaufanteil der Dauerlösung
    assert P_alle == F(17, 5) and obergrenze == F(6, 11)
    assert 1 - P3 / P_alle == F(6, 17) and 1 - P_mix / P3 == F(54, 1045)     # 35,3 % gegen alle an, weitere 5,2 % durch Mischen
    assert K.passend_bemessen(5, 1.0, 0.1, 0.6)[0] == 3
    assert K.gemischt(3, 1.0, 0.1, 0.6)[0] == pytest.approx(float(P_mix), rel=1e-9)
    assert K.gemischt(3, 1.0, 0.1, 0.6)[1] == pytest.approx(float(anteil), rel=1e-9)
    for n, (W, Pw) in ((2, (W2, P2)), (3, (W3, P3))):
        assert K.dauerlosung(n, 1.0, 0.6) == (pytest.approx(float(W), rel=1e-9), pytest.approx(float(Pw), rel=1e-9))
        e = K.loese(1.0, 7.0, ("schwelle", n, n, 0))
        assert e["W"] == pytest.approx(float(W), rel=1e-9) and e["P"] == pytest.approx(float(Pw), rel=1e-9)


def test_h3_bekannte_wechselnde_last():
    ziel = F(1, 10)
    W3b, _ = dauer_bruch(3, 2)
    W4b, P4b = dauer_bruch(4, 2)
    assert (W3b, W4b) == (F(4, 9), F(2, 23)) and W3b > ziel >= W4b
    fest = (dauer_bruch(4, 1)[1] + P4b) / 2
    bekannt = (dauer_bruch(3, 1)[1] + P4b) / 2
    assert dauer_bruch(4, 1)[1] == F(14, 5) and P4b == F(16, 5) and fest == 3 and bekannt == F(27, 10)
    anteil = (ziel - W4b) / (W3b - W4b)
    assert anteil == F(27, 740) and float(fest - anteil * P) == pytest.approx(2.978, abs=5e-4)
    for c in (1, 2):
        assert (1 - anteil) * dauer_bruch(4, c)[0] + anteil * dauer_bruch(3, c)[0] <= ziel
    assert float(1 - bekannt / fest) == pytest.approx(0.10)
