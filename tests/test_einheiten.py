"""Einheiten an Mini-Instanzen, von Hand gerechnet (DEMO-PLAYBOOK §1b): Übergangsblöcke, Erlang C, Gegner, Regelsuche, Ereignisse der Simulation."""

import numpy as np
import pytest

import sva_evaluation as E
import sva_kette as K
import sva_regeln as R
import sva_sim as S

# --- Übergangsblöcke der Kette --------------------------------------------------------------------------------------------------------------


def test_bloecke_sockel_1_deckel_2_bei_einer_anfrage():
    auf, innen, ab = K.bloecke(1, 0.5, 4.0, ("schwelle", 2, 1, 0))
    # Phasen s = 1 und 2; bei n = 1 ist das Soll 1: kein Anlauf; nach dem Bedienende bleibt nur ein Server (der zweite geht aus)
    assert np.array_equal(auf, 0.5 * np.eye(2))
    assert np.array_equal(innen, np.zeros((2, 2)))
    assert np.array_equal(ab, np.array([[1.0, 0.0], [1.0, 0.0]]))


def test_bloecke_sockel_1_deckel_2_bei_zwei_anfragen():
    auf, innen, ab = K.bloecke(2, 0.5, 4.0, ("schwelle", 2, 1, 0))
    # bei n = 2 ist das Soll 2: in Phase s = 1 läuft ein Server an (Rate 1/D = 0,25); beide Phasen bedienen und fallen auf Soll(1) = 1
    assert innen[0, 1] == pytest.approx(0.25) and innen[1, 0] == 0.0
    assert np.array_equal(ab, np.array([[1.0, 0.0], [2.0, 0.0]]))


def test_bloecke_wartefrist_hat_eine_frist_je_leerem_server():
    auf, innen, ab = K.bloecke(1, 1.0, 2.0, ("frist", 3, 0, 0.5))
    # Phasen s = 0..3, n = 1: Anlauf nur in Phase 0 (ein wartender, kein Server): Rate 1/D; leere Server: s - n je Phase mit Rate 0,5 je Server
    assert innen[0, 1] == pytest.approx(0.5)
    assert [innen[s, s - 1] for s in (1, 2, 3)] == [0.0, 0.5, 1.0]
    assert [ab[s, s] for s in (1, 2, 3)] == [1.0, 1.0, 1.0] and ab[0].sum() == 0.0


# --- Erlang C und Dauerlösungen --------------------------------------------------------------------------------------------------------------


def test_erlang_c_zwei_server_ein_angebot():
    assert K.erlang_c(2, 1.0) == pytest.approx(1 / 3, rel=1e-12)           # Hand: (1 / 2! * 2 / 1) / (1 + 1 + 1) = 1/3
    assert K.erlang_c(1, 0.5) == pytest.approx(0.5, rel=1e-12)             # M/M/1: Wartewahrscheinlichkeit = Auslastung


def test_dauerloesung_und_passend_bemessen_von_hand():
    assert K.dauerlosung(2, 1.0, 0.6) == (pytest.approx(1 / 3), pytest.approx(1.6))        # W = (1/3) / (2 - 1), P = 1 + 0,6 * 1
    assert K.dauerlosung(1, 1.0, 0.6) is None                                            # n <= lam
    assert K.passend_bemessen(5, 1.0, 0.1, 0.6)[0] == 3                                  # W(2) = 1/3 > 0,1 >= 1/22 = W(3)
    assert K.passend_bemessen(2, 1.0, 0.1, 0.6) is None                                  # mit zwei Servern nicht erreichbar


def test_gemischt_liegt_zwischen_den_beiden_dauerloesungen():
    P, anteil, W_unten = K.gemischt(3, 1.0, 0.1, 0.6)
    assert W_unten == pytest.approx(1 / 3) and anteil == pytest.approx(18 / 95)
    assert K.dauerlosung(2, 1.0, 0.6)[1] < P < K.dauerlosung(3, 1.0, 0.6)[1]
    assert K.gemischt(1, 0.5, 5.0, 0.6)[1:] == (0.0, None)                               # n = 1: es gibt keine kleinere Zahl


# --- Gegner und Regelsuche -------------------------------------------------------------------------------------------------------------------


def test_ersparnis_hat_den_gegner_im_nenner():
    assert R.ersparnis(8.0, 10.0) == pytest.approx(20.0) and R.ersparnis(12.0, 10.0) == pytest.approx(-20.0)


def test_beste_regel_waehlt_die_sparsamste_mit_gehaltener_vorgabe():
    z = [R.Zeile(("schwelle", 3, 3, 0), 0.04, 1.0, 2.0, 0.0),        # P = 1 + 0,6 * 2 = 2,2
         R.Zeile(("schwelle", 3, 2, 0), 0.09, 1.0, 1.0, 0.1),        # P = 1 + 0,6 + 0,1 = 1,7
         R.Zeile(("schwelle", 3, 0, 0), 0.30, 1.0, 0.0, 0.2)]        # P = 1,2, aber W über der Vorgabe 0,1
    P, zeile = R.beste_regel(z, 0.1, 0.6)
    assert P == pytest.approx(1.7) and zeile.regel == ("schwelle", 3, 2, 0)
    assert R.beste_regel(z, 0.01, 0.6) is None


def test_familie_und_regeltext():
    assert R.familie(("schwelle", 4, 4, 0)) == "Dauer" and R.familie(("schwelle", 4, 2, 0)) == "Sockel"
    assert R.familie(("frist", 4, 0, 0.1)) == "Frist" and R.familie(("frist", 4, 2, 0.1)) == "Frist mit Sockel"
    assert E.regel_text(("frist", 4, 2, 0.5), exakt=True) == "Wartefrist 2,0 mit Sockel 2 (Deckel 4)"
    assert E.regel_text(("frist", 4, 30.0, 8)) == "Wartefrist 30,0 mit Sockel 8 (Deckel 4)"


def test_zelle_enthaelt_die_dauerloesung_und_bricht_bei_ueberschrittener_vorgabe_ab():
    zeilen = R.zelle(3, 1.0, 1.0, 0.1)
    regeln = {z.regel for z in zeilen}
    assert ("schwelle", 3, 3, 0) in regeln and ("schwelle", 2, 2, 0) in regeln          # W(2) = 1/3 > 0,1: die erste Überschreitung wird noch mitgeführt
    assert all(z.W >= 0 for z in zeilen)
    assert len(R.zelle(3, 1.0, 1.0, 0.1, abbrechen=False)) > len(zeilen)


# --- Ereignisse der Simulation (Bearbeitungszeiten vorgegeben) -------------------------------------------------------------------------------


def test_sim_sofort_aus_mit_festem_anlauf_von_hand():
    # Ankünfte 1,0 / 1,5 / 6,0, Bearbeitung 2 / 1 / 1, Anlauf 1. Server läuft 1 bis 2 an, bedient 2 bis 4 und 4 bis 5, geht dann aus,
    # läuft ab 6 wieder an. Wartezeiten 1 + 2,5 + 1 -> 1,5; Fenster 1 bis 6: Anlauf 1 + arbeitend 3 -> Leistung 4 / 5.
    e = S.lauf(("schwelle", 1, 0, 0), [1.0, 1.5, 6.0], 1.0, 1, einschwing=0.0, dauern=[2.0, 1.0, 1.0])
    assert e["W"] == pytest.approx(1.5) and e["P"] == pytest.approx(0.8)
    assert e["arbeitend"] == pytest.approx(0.6) and e["p_warten"] == pytest.approx(1.0)


def test_sim_wartefrist_haelt_den_leeren_server_bis_zum_fristende():
    # Ankünfte 1 und 10, Bearbeitung je 1, Anlauf 1, Frist 3: Anlauf 1 bis 2, arbeiten 2 bis 3, leer 3 bis 6 (dann aus), neuer Anlauf ab 10.
    # Fenster 1 bis 10: Anlauf 1 + arbeitend 1 + leer 3 * 0,6 = 3,8 -> Leistung 3,8 / 9; Wartezeiten 1 und 1.
    e = S.lauf(("frist", 1, 3.0), [1.0, 10.0], 1.0, 1, einschwing=0.0, dauern=[1.0, 1.0])
    assert e["P"] == pytest.approx(3.8 / 9) and e["W"] == pytest.approx(1.0)


def test_sim_dauerloesung_wartet_nicht_bei_freiem_server():
    e = S.lauf(("schwelle", 2, 2, 0), [1.0, 1.1, 5.0], 1.0, 1, einschwing=0.0, dauern=[1.0, 1.0, 1.0])
    assert e["W"] == 0.0 and e["p_warten"] == 0.0


def test_sim_fahrplan_schaltet_zu_den_vorgegebenen_zeiten():
    # Fahrplan: Start mit 2 Servern, ab Zeit 10 nur einer (Periode 20). Ankünfte 5, 6, 12: bis 10 zwei Server leer (je 0,6),
    # ab 10 ein Server. Kein Anlauf, keine Wartezeit; Fenster 5 bis 12.
    regel = ("plan", [(10.0, 1), (20.0, 2)], 20.0)
    e = S.lauf(regel, [5.0, 6.0, 12.0], 1.0, 1, einschwing=0.0, dauern=[1.0, 1.0, 1.0])
    assert e["W"] == 0.0
    # arbeitend 3 (je eine Zeiteinheit); leer: 5..6 zwei Server -> 2 - 1 arbeitend = 1 leer... von Hand:
    # 5-6: 1 arbeitend + 1 leer; 6-7: 1 arbeitend + 1 leer; 7-10: 2 leer; 10-12: 1 leer (ein Server); 12: Bedienung bis 13 liegt hinter dem Fenster
    leer = 1 + 1 + 2 * 3 + 1 * 2
    assert e["P"] == pytest.approx((2 * 1 + 0.6 * leer) / 7)


def test_sim_gleicher_zufalls_seed_gibt_gleiches_ergebnis():
    ank = S.ankuenfte_konstant(3.0, 20000, np.random.default_rng([5, 1]))
    a = S.lauf(("frist", 6, 5.0), ank, 2.0, 7)
    b = S.lauf(("frist", 6, 5.0), ank, 2.0, 7)
    assert a["P"] == b["P"] and a["W"] == b["W"]


def test_messtabelle_ist_monoton_und_nutzt_die_dauerloesung():
    tab = S.messtabelle(10, 0.1, 0.6, K.passend_bemessen)
    assert tab[0] == 0 and len(tab) == 100
    assert all(a <= b for a, b in zip(tab, tab[1:]))
    assert tab[30] == K.passend_bemessen(10, 3.0, 0.1, 0.6)[0] == 6                      # Last 3: sechs Server (Befund der Dauerlösung)


# --- PDF ---------------------------------------------------------------------------------------------------------------------------------------------


def test_pdf_ist_ein_pdf_und_vertraegt_sonderzeichen():
    from sva_pdf_export import erzeuge_pdf, sauber

    assert sauber("−1,5 ≤ x – ä ö ü ß") == "-1,5 <= x - ä ö ü ß"
    pdf = erzeuge_pdf("Titel ä", [("Server", 10)], [["Strategie", "Leistung"], ["alle an", "8,00"]], ["Text mit −"])
    assert pdf[:5] == b"%PDF-" and len(pdf) > 1000
