"""Orakel für die Regelsuche: Aufzählung aller Einstellungen ohne Abkürzung gegen die Suche mit Abbruch (`sva_regeln.zelle`).

Die Suche bricht ab, sobald die Wartezeit die Vorgabe überschreitet. Das ist nur richtig, wenn die Wartezeit mit dem Sockel fällt und mit der
Fristrate steigt. Die Bezugsrechnung zählt auf kleinen Serverzahlen jede Einstellung der Menge auf (eigene Schleifen über Deckel, Sockel und Fristraten,
eigene Auswahl des Minimums) und vergleicht die beste Regel samt Leistung."""

import itertools
import math

import pytest

import sva_kette as K
import sva_regeln as R

P_LEER = 0.6


def beste_aufgezaehlt(k, lam, D, W_ziel):
    """Kleinste Leistung aller Einstellungen der Menge mit W <= W_ziel, ohne jede Abkürzung."""
    kandidaten = []
    for m in range(int(math.floor(lam)) + 1, k + 1):
        for t in range(0, m + 1):
            kandidaten.append(("schwelle", m, t, 0))
        for theta in R.FRISTRATEN:
            kandidaten.append(("frist", m, 0, theta))
    schritt = max(1, k // R.SOCKEL_ABSTAND)
    for t, theta in itertools.product(range(schritt, k, schritt), R.FRISTRATEN):
        kandidaten.append(("frist", k, t, theta))
    beste = None
    for regel in kandidaten:
        e = K.loese(lam, D, regel, P_LEER)
        if e["W"] <= W_ziel + 1e-9 and (beste is None or e["P"] < beste[0]):
            beste = (e["P"], regel)
    return beste


@pytest.mark.parametrize("k,lam,D,W_ziel", [(4, 1.5, 1.0, 0.1), (5, 2.0, 10.0, 0.1), (5, 1.0, 0.1, 0.5), (7, 3.0, 3.0, 0.02)])
def test_suche_mit_abbruch_findet_dasselbe_minimum_wie_die_vollstaendige_aufzaehlung(k, lam, D, W_ziel):
    P_bezug, _ = beste_aufgezaehlt(k, lam, D, W_ziel)
    P, _ = R.beste_regel(R.zelle(k, lam, D, W_ziel), W_ziel, P_LEER)
    assert P == pytest.approx(P_bezug, rel=1e-9)


@pytest.mark.parametrize("k,lam,D", [(4, 1.5, 1.0), (5, 2.0, 10.0)])
def test_ohne_abbruch_enthaelt_die_zeilenliste_jede_aufgezaehlte_regel(k, lam, D):
    regeln = {z.regel for z in R.zelle(k, lam, D, 0.1, abbrechen=False)}
    for m in range(int(math.floor(lam)) + 1, k + 1):
        assert all(("schwelle", m, t, 0) in regeln for t in range(0, m + 1))
        assert all(("frist", m, 0, th) in regeln for th in R.FRISTRATEN)


def test_wartezeit_faellt_mit_dem_sockel_und_steigt_mit_der_fristrate():
    """Die Voraussetzung des Abbruchs, gemessen an einer Zelle."""
    lam, D = 3.0, 3.0
    w_sockel = [K.loese(lam, D, ("schwelle", 8, t, 0))["W"] for t in range(8, -1, -1)]
    assert all(a <= b + 1e-12 for a, b in zip(w_sockel, w_sockel[1:]))
    w_frist = [K.loese(lam, D, ("frist", 8, 0, th))["W"] for th in R.FRISTRATEN]
    assert all(a <= b + 1e-9 for a, b in zip(w_frist, w_frist[1:]))
