"""Orakel für den exakten Rechenweg und die Simulation (unabhängige Bezugsrechnung).

1. Die Kette (`sva_kette.loese`, matrix-geometrisch, ohne Abschneiden) gegen eine dichte Gleichgewichtsrechnung auf der abgeschnittenen Zustandsmenge
   (n, s) mit `numpy.linalg.solve`: andere Methode, Zustand für Zustand aufgeschrieben, ohne Blockstruktur.
2. Die Ereignissimulation (`sva_sim.lauf`, eigene Zähler und Ereignisliste) gegen die Kette im Band (andere Methode, andere Datenstruktur).
3. Die Dauerlösung gegen die Kette mit Sockel = Deckel und gegen die M/M/n-Formel mit Fakultäten."""

import math

import numpy as np
import pytest

import sva_kette as K
import sva_sim as S

ABSCHNITT = 160          # Anfragen im System, ab hier schneidet die Bezugsrechnung ab (Last <= 0,6: Rest unter 1e-30)


def bezug(lam, D, regel, p_leer=0.6):
    """Gleichgewicht der Zustände (n, s) mit n <= ABSCHNITT; Rückgabe W, P wie `K.loese`."""
    art, m, t = regel[0], regel[1], regel[2]
    s_werte = list(range(t, m + 1))
    index = {(n, s): i for i, (n, s) in enumerate((n, s) for n in range(ABSCHNITT + 1) for s in s_werte)}
    Q = np.zeros((len(index), len(index)))

    def ziel(n):
        return min(m, max(t, n + regel[3])) if art == "schwelle" else min(m, n)

    for (n, s), i in index.items():
        if n < ABSCHNITT:
            Q[i, index[(n + 1, s)]] += lam
        anlauf = max(0, ziel(n) - s)
        if anlauf and s < m:
            Q[i, index[(n, s + 1)]] += anlauf / D
        if art == "frist" and s > t and s > n:
            Q[i, index[(n, s - 1)]] += regel[3] * (s - n)
        if n > 0 and min(n, s) > 0:
            s_neu = min(s, ziel(n - 1)) if art == "schwelle" else s
            Q[i, index[(n - 1, s_neu)]] += min(n, s)
    Q -= np.diag(Q.sum(axis=1))
    A = np.vstack([Q.T, np.ones(len(index))])
    b = np.zeros(len(index) + 1)
    b[-1] = 1.0
    pi = np.linalg.lstsq(A, b, rcond=None)[0]
    EN = sum(pi[i] * n for (n, s), i in index.items())
    arbeit = sum(pi[i] * min(n, s) for (n, s), i in index.items())
    leer = sum(pi[i] * (s - min(n, s)) for (n, s), i in index.items())
    start = sum(pi[i] * max(0, ziel(n) - s) for (n, s), i in index.items())
    return EN / lam - 1.0, arbeit + p_leer * leer + start


@pytest.mark.parametrize("lam,D,regel", [
    (1.5, 1.0, ("schwelle", 3, 0, 0)),
    (1.5, 4.0, ("schwelle", 3, 1, 0)),
    (1.2, 0.3, ("schwelle", 4, 2, 1)),
    (2.0, 2.0, ("schwelle", 4, 4, 0)),
    (1.5, 1.0, ("frist", 4, 0, 0.5)),
    (1.5, 5.0, ("frist", 4, 0, 0.05)),
    (1.5, 2.0, ("frist", 5, 2, 0.3)),
    (2.5, 0.5, ("frist", 5, 1, 3.0)),
])
def test_kette_stimmt_mit_der_dichten_gleichgewichtsrechnung(lam, D, regel):
    W, P = bezug(lam, D, regel)
    e = K.loese(lam, D, regel)
    assert e["W"] == pytest.approx(W, rel=1e-6, abs=1e-9)
    assert e["P"] == pytest.approx(P, rel=1e-8)


@pytest.mark.parametrize("n,lam", [(2, 1.0), (4, 2.5), (7, 5.0), (12, 9.0)])
def test_dauerloesung_stimmt_mit_der_formel_mit_fakultaeten_und_der_kette(n, lam):
    kopf = sum(lam**i / math.factorial(i) for i in range(n))
    letzt = lam**n / math.factorial(n) * n / (n - lam)
    W = letzt / (kopf + letzt) / (n - lam)
    erg = K.dauerlosung(n, lam, 0.6)
    assert erg[0] == pytest.approx(W, rel=1e-10) and erg[1] == pytest.approx(lam + 0.6 * (n - lam), rel=1e-12)
    assert K.loese(lam, 3.0, ("schwelle", n, n, 0))["W"] == pytest.approx(W, rel=1e-6)       # Sockel = Deckel: die Anlaufzeit spielt keine Rolle


@pytest.mark.parametrize("lam,D,regel,sim_regel", [
    (1.5, 2.0, ("schwelle", 3, 1, 0), ("schwelle", 3, 1, 0)),
    (3.0, 1.0, ("frist", 8, 0, 0.5), ("frist", 8, 2.0)),
    (3.0, 4.0, ("frist", 8, 3, 0.25), ("frist", 8, 4.0, 3)),
])
def test_simulation_mit_zufaelliger_anlaufzeit_liegt_im_band_um_die_kette(lam, D, regel, sim_regel):
    e = K.loese(lam, D, regel)
    runs = []
    for seed in (601, 602, 603):
        ank = S.ankuenfte_konstant(lam, 400000, np.random.default_rng([seed, 1]))
        runs.append(S.lauf(sim_regel, ank, D, seed, anlauf="exp", frist_art="exp"))
    assert np.mean([r["W"] for r in runs]) == pytest.approx(e["W"], rel=0.05, abs=0.01)
    assert np.mean([r["P"] for r in runs]) == pytest.approx(e["P"], rel=0.01)
    assert np.mean([r["p_warten"] for r in runs]) == pytest.approx(e["p_warten"], abs=0.01)
