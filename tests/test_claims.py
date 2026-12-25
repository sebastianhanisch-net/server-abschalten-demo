"""Jede Zahl der README („Befunde“) wird hier aus den vorgerechneten Daten bzw. der exakten Rechnung neu gebildet, mit denselben Auswertungsfunktionen wie in der App.

Exakte Rechnung: Gleitkommazahlen auf die in der README genannte Stelle gerundet. Simulation: die Zahlen stehen in `daten/*.json` (Zufalls-Seeds 301 bis 304 abgestimmt,
401 bis 404 bzw. 401 bis 406 geprüft); dort gilt ein Band von zwei Standardfehlern, und das Band-Prüfen der Läufe selbst übernimmt `--check` der Skripte (`tools/`)."""

import numpy as np
import pytest

import sva_daten as DA
import sva_evaluation as E
import sva_kette as K
import sva_regeln as R

TEIL_LASTEN, TEIL_DS = (0.3, 0.5, 0.7, 0.9), (0.1, 1.0, 10.0, 100.0)


def _faelle():
    out = []
    for f in DA.karte_faelle():
        f = dict(f)
        f["s_alle"] = R.ersparnis(f["P_beste"], f["P_alle"])
        f["s_dauer"] = R.ersparnis(f["P_beste"], f["P_dauer"])
        f["s_mix"] = R.ersparnis(f["P_beste"], f["P_gemischt"])
        f["mix_gegen_dauer"] = R.ersparnis(f["P_gemischt"], f["P_dauer"])
        out.append(f)
    return out


FAELLE = _faelle()
TEIL = [f for f in FAELLE if f["last"] in TEIL_LASTEN and f["D"] in TEIL_DS]


def _fall(k, last, D, W=0.1, p=0.6):
    return next(f for f in FAELLE if (f["k"], f["last"], f["D"], f["W_ziel"], f["p_leer"]) == (k, last, D, W, p))


def _median(menge, schluessel):
    return float(np.median([f[schluessel] for f in menge]))


# --- Befund 1: sofort aus -----------------------------------------------------------------------------------------------------------------------

def test_sofort_aus_verbraucht_ab_langem_anlauf_mehr_als_alle_an():
    zellen = [f for f in TEIL if f["W_ziel"] == 0.1 and f["p_leer"] == 0.6]
    assert len(zellen) == 32                                                  # 48 Zellen des Gitters, 16 davon mit unerreichbarer Vorgabe
    mehr = {D: sum(f["P_sofort"] > f["P_alle"] for f in zellen if f["D"] == D) for D in TEIL_DS}
    assert mehr == {0.1: 0, 1.0: 0, 10.0: 5, 100.0: 8} and sum(mehr.values()) == 13
    assert sum(f["W_sofort"] > f["W_ziel"] + 1e-9 for f in zellen) == 26


# --- Befund 2: der Gegner entscheidet -----------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("D,alle,dauer,mix,ueber1", [(0.1, 33.1, 15.8, 12.0, 69), (1.0, 21.5, 5.0, 2.1, 45), (10.0, 16.7, 1.3, -1.1, 0), (100.0, 16.6, 0.5, -1.9, 0)])
def test_mediane_je_anlaufzeit(D, alle, dauer, mix, ueber1):
    z = [f for f in TEIL if f["D"] == D]
    assert len(z) == 72
    assert [round(_median(z, s), 1) for s in ("s_alle", "s_dauer", "s_mix")] == [alle, dauer, mix]
    assert sum(f["s_mix"] > 1 for f in z) == ueber1


@pytest.mark.parametrize("D,gross,uebrig", [(0.1, 64, 0), (1.0, 55, 4), (10.0, 46, 20), (100.0, 46, 26)])
def test_von_den_faellen_mit_viel_gegen_alle_an_bleibt_gegen_passend_wenig_uebrig(D, gross, uebrig):
    hoch = [f for f in TEIL if f["D"] == D and f["s_alle"] > 10]
    assert len(hoch) == gross and sum(f["s_dauer"] <= 1 for f in hoch) == uebrig


# --- Befund 3: gemischt -------------------------------------------------------------------------------------------------------------------------

def test_gemischt_ist_selbst_ein_gewinn_und_wartet_in_den_abschnitten_laenger():
    assert round(_median(TEIL, "mix_gegen_dauer"), 1) == 3.0 and round(max(f["mix_gegen_dauer"] for f in TEIL), 1) == 18.3
    assert sum(f["mix_gegen_dauer"] > 1 for f in TEIL) == 220                 # 55 je Anlaufzeit, die Anlaufzeit ändert gemischt nicht
    faktoren = []
    for f in TEIL:
        lam = round(f["last"] * f["k"], 9)
        W_unten = K.dauerlosung(f["n"] - 1, lam, f["p_leer"])
        if W_unten is not None and f["D"] == 1.0:
            faktoren.append(W_unten[0] / f["W_ziel"])
    assert (round(float(np.median(faktoren)), 2), round(max(faktoren), 2)) == MEDIAN_MAX_FAKTOR


MEDIAN_MAX_FAKTOR = (1.56, 2.95)


def test_wechsel_muss_selten_sein():
    zeilen = DA.mischen_zeilen()
    d100 = [z for z in zeilen if z["D"] == 100.0]
    assert len(d100) == 7
    anteile = [z["reihe"][2]["spart"] / z["grenzwert"] for z in d100]            # Zykluslänge 10 000
    assert (round(100 * min(anteile), 1), round(100 * max(anteile), 1)) == (92.6, 98.0)
    assert sum(z["reihe"][0]["spart"] < 0 for z in d100) == 6                    # Zykluslänge 100: schlechter als gar nicht zu wechseln
    assert all(z["reihe"][3]["spart"] / z["grenzwert"] > 0.99 for z in zeilen)    # Zykluslänge 100 000
    assert sum(z["reihe"][0]["W"] > 0.1 + 1e-6 for z in d100) == 4          # bei Zykluslänge 100 ist die Vorgabe in 4 der 7 Zellen auch beim kleinsten gerechneten Anteil verfehlt


# --- Befund 8 und 9: Leerlaufleistung und Serverzahl ---------------------------------------------------------------------------------------------

@pytest.mark.parametrize("D,p,wert", [(1.0, 0.3, 2.1), (1.0, 0.6, 6.1), (1.0, 0.9, 10.2), (100.0, 0.3, 0.1), (100.0, 0.6, 1.1), (100.0, 0.9, 1.8)])
def test_median_nach_leerlaufleistung(D, p, wert):
    z = [f for f in TEIL if f["D"] == D and f["p_leer"] == p and f["W_ziel"] == 0.1]
    assert len(z) == 8 and round(_median(z, "s_dauer"), 1) == wert


def test_grosse_serverzahl_hilft_dem_gegner():
    assert [round(_fall(k, 0.5, 1.0)["s_dauer"], 1) for k in (5, 10, 30)] == [10.2, 8.5, 3.4]


def test_grosse_serverzahl_hilft_nicht_in_jeder_zelle():
    """Gegenbeispiel aus Befund 9: die ganzzahlige Rundung der passenden Serverzahl lässt die Ersparnis nicht stetig mit k fallen."""
    assert [round(_fall(k, 0.2, 3.0)["s_dauer"], 1) for k in (5, 10, 30)] == [6.0, 0.7, 2.1]


def test_laengerer_anlauf_spart_im_raster_vereinzelt_mehr_als_kuerzerer():
    """Ehrliche Grenzen: 6 benachbarte Anlaufzeit-Paare (alle 30 auf 100), in denen die beste Leistung sinkt, um höchstens 1,3 %."""
    ds = sorted({f["D"] for f in FAELLE})
    nach = {(f["k"], f["last"], f["D"], f["W_ziel"], f["p_leer"]): f["P_beste"] for f in FAELLE}
    ausnahmen = []
    for (k, last, D, W, p), P in nach.items():
        i = ds.index(D)
        if i + 1 < len(ds) and (k, last, ds[i + 1], W, p) in nach and nach[(k, last, ds[i + 1], W, p)] < P - 1e-9:
            ausnahmen.append((D, ds[i + 1], 100 * (1 - nach[(k, last, ds[i + 1], W, p)] / P)))
    assert len(ausnahmen) == 6 and all(a[:2] == (30.0, 100.0) for a in ausnahmen)
    assert round(max(a[2] for a in ausnahmen), 1) == 1.3
    kurz, lang = _fall(5, 0.3, 30.0), _fall(5, 0.3, 100.0)
    assert (round(kurz["P_beste"], 3), round(kurz["W_beste"], 3)) == (2.823, 0.087)
    assert (round(lang["P_beste"], 3), round(lang["W_beste"], 4)) == (2.788, 0.0998)


# --- Voreinstellungen und Ergebnistabelle des Grundfalls --------------------------------------------------------------------------------------

@pytest.mark.parametrize("k,last,D,alle,dauer,mix", [(10, 0.5, 1.0, 22.2, 8.5, 5.0), (10, 0.5, 0.1, 33.4, 21.7, 18.7), (30, 0.5, 100.0, 28.0, 0.7, -1.6),
                                                      (10, 0.3, 1.0, 43.9, 15.8, 6.6), (10, 0.7, 10.0, 1.0, 1.0, -0.5)])
def test_voreinstellungen_zeigen_die_genannten_ersparnisse(k, last, D, alle, dauer, mix):
    f = _fall(k, last, D)
    assert [round(f[s], 1) for s in ("s_alle", "s_dauer", "s_mix")] == [alle, dauer, mix]


def test_beispiel_langer_anlauf_sofort_aus():
    f = _fall(30, 0.5, 100.0)
    assert (round(f["P_sofort"], 2), round(f["P_alle"], 2), round(f["W_sofort"], 2)) == (28.72, 24.0, 5.19)


TABELLE = {  # (Last, D): gegen alle an, gegen passend bemessen, gegen gemischt
    (0.3, 0.1): (55.2, 32.7, 25.4), (0.3, 1.0): (43.9, 15.8, 6.6), (0.3, 10.0): (38.3, 7.4, -2.7), (0.3, 100.0): (36.5, 4.8, -5.6),
    (0.5, 0.1): (33.4, 21.7, 18.7), (0.5, 1.0): (22.2, 8.5, 5.0), (0.5, 10.0): (16.5, 1.7, -2.0), (0.5, 100.0): (16.2, 1.4, -2.3),
    (0.7, 0.1): (12.8, 12.8, 11.4), (0.7, 1.0): (3.6, 3.6, 2.1), (0.7, 10.0): (1.0, 1.0, -0.5), (0.7, 100.0): (0.7, 0.7, -0.8),
}


@pytest.mark.parametrize("last,D", list(TABELLE))
def test_ergebnistabelle_des_grundfalls(last, D):
    f = _fall(10, last, D)
    assert tuple(round(f[s], 1) for s in ("s_alle", "s_dauer", "s_mix")) == TABELLE[(last, D)]


# --- Karte ---------------------------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("k,gegner,felder,ueber,d_max", [(10, "alle an", 42, 39, 100.0), (10, "passend bemessen", 42, 33, 100.0), (10, "gemischt", 42, 18, 1.0),
                                                           (30, "gemischt", 49, 21, 1.0), (5, "gemischt", 28, 13, 3.0)])
def test_karte_zaehlt_felder_ueber_einem_prozent(k, gegner, felder, ueber, d_max):
    schluessel = {"alle an": "s_alle", "passend bemessen": "s_dauer", "gemischt": "s_mix"}[gegner]
    z = [f for f in FAELLE if f["k"] == k and f["W_ziel"] == 0.1 and f["p_leer"] == 0.6]
    werte = {(f["D"], f["last"]): f[schluessel] for f in z}
    n, n_ueber, dm = E.zaehle_karte(werte, (0.1, 0.3, 1.0, 3.0, 10.0, 30.0, 100.0))
    assert (n, n_ueber, dm) == (felder, ueber, d_max)


# --- feste Anlaufzeit (Befund 5) und die Korrektur der Planzahl ---------------------------------------------------------------------------------

def _fest(k, last, D):
    z = DA.fest_zelle(k, last, D)
    f = DA.karte_fall(k, last, D, 0.1, 0.6)
    b = E.beste_fest(z)
    return z, f, b


def test_bei_last_03_und_anlaufzeit_100_haelt_keine_regel_die_vorgabe():
    z, f, b = _fest(10, 0.3, 100.0)
    assert b is None and z["lang"] is True
    assert sum(len(x["abgelehnt"]) for x in z["familien"].values()) == 3
    assert all(a["grund"] == "Wartevorgabe verletzt" for x in z["familien"].values() for a in x["abgelehnt"])


def test_bei_last_03_und_anlaufzeit_10_hat_die_wartefrist_6_9_prozent():
    z, f, b = _fest(10, 0.3, 10.0)
    assert b[0] == "Frist" and round(b[1]["spart_dauer"], 1) == 6.9 and round(b[1]["se"], 1) == 0.2
    assert round(R.ersparnis(f["P_beste"], f["P_dauer"]), 1) == 7.4


def test_fest_spart_in_jeder_zelle_weniger_als_zufaellig_und_selten_mehr_als_ein_prozent():
    zellen = DA.fest_zellen()
    assert len(zellen) == 16
    ueber_dauer = ueber_mix = kleiner = 0
    for z in zellen:
        f = DA.karte_fall(z["k"], z["last"], z["D"], 0.1, 0.6)
        b = E.beste_fest(z)
        fd = b[1]["spart_dauer"] if b else 0.0
        kleiner += fd < R.ersparnis(f["P_beste"], f["P_dauer"])
        ueber_dauer += fd > 1
        if b:
            ueber_mix += R.ersparnis(z["P_dauer"] * (1 - fd / 100), z["P_gemischt"]) > 1
    assert (kleiner, ueber_dauer, ueber_mix) == (16, 7, 3)


def test_fest_zelle_auslastung_05_anlaufzeit_1_liegt_je_nach_bezug_auf_der_schwelle():
    """Befund 5: 0,98 % mit der exakten Dauerlösung als Bezug, 1,03 % mit der simulierten Leistung der Dauerlösung."""
    z = next(z for z in DA.fest_zellen() if (z["k"], z["last"], z["D"]) == (10, 0.5, 1.0))
    b = E.beste_fest(z)
    assert round(R.ersparnis(z["P_dauer"] * (1 - b[1]["spart_dauer"] / 100), z["P_gemischt"]), 2) == 0.98
    assert round(b[1]["spart_gemischt"], 2) == 1.03


def test_passend_bemessen_in_der_simulation_stimmt_mit_der_rechnung():
    for z in DA.fest_zellen():
        assert z["dauer_sim"]["P"] == pytest.approx(z["P_dauer"], rel=0.003)
        assert z["dauer_sim"]["W"] == pytest.approx(z["W_dauer"], rel=0.1, abs=0.005)


# --- Befund 6: unbekannte Last ------------------------------------------------------------------------------------------------------------------

def _ersp(a, b):
    return 100.0 * (1.0 - a / b)


def test_unbekannte_last_messregel_haelt_die_vorgabe_und_spart_unabhaengig_von_der_anlaufzeit():
    zeilen = DA.last_zeilen()
    assert len(zeilen) == 12 and all(z["mess"] is not None for z in zeilen)
    assert all(max(z["mess"]["W_je_c"]) <= 0.1 for z in zeilen)
    assert round(min(min(z["mess"]["W_je_c"]) for z in zeilen), 2) == 0.06 and round(max(max(z["mess"]["W_je_c"]) for z in zeilen), 2) == 0.09
    a20 = [_ersp(z["mess"]["P"], z["P_passend"]) for z in zeilen if z["spanne"] == "20"]
    a40 = [_ersp(z["mess"]["P"], z["P_passend"]) for z in zeilen if z["spanne"] == "40"]
    assert (round(min(a20), 1), round(max(a20), 1)) == (10.1, 10.2) and (round(min(a40), 1), round(max(a40), 1)) == (17.9, 18.0)
    assert (round(min(z["mess"]["P"] for z in zeilen), 2), round(max(z["mess"]["P"] for z in zeilen), 2)) == (17.22, 17.26)
    assert {z["P_bekannt"] for z in zeilen} == {17.28}


def test_unbekannte_last_wartefrist_feste_anlaufzeit():
    z = {(s, D): DA.last_zeile("fest", s, D) for s in ("20", "40") for D in (1.0, 10.0, 100.0)}
    ersp = {k: _ersp(v["frist"]["P"], v["P_passend"]) for k, v in z.items() if v["frist"]}
    assert [round(ersp[k], 1) for k in (("20", 1.0), ("20", 10.0), ("40", 1.0), ("40", 10.0))] == [6.8, 4.3, 15.1, 12.9]
    assert z[("20", 100.0)]["frist"] is None and z[("40", 100.0)]["frist"] is None
    assert all(len(v["frist_abgelehnt"]) == 3 and v["lang"] for k, v in z.items() if k[1] == 100.0)


def test_unbekannte_last_wartefrist_zufaellige_anlaufzeit():
    zeilen = [DA.last_zeile("zufällig", s, D) for s in ("20", "40") for D in (1.0, 10.0, 100.0)]
    gegen_passend = [_ersp(z["frist"]["P"], z["P_passend"]) for z in zeilen]
    gegen_gemischt = [_ersp(z["frist"]["P"], z["P_gemischt"]) for z in zeilen]
    assert (round(min(gegen_passend), 1), round(max(gegen_passend), 1)) == (4.2, 18.7)
    assert (round(min(gegen_gemischt), 1), round(max(gegen_gemischt), 1)) == (2.7, 17.9)
    assert max(z["frist"]["W_zwischen_max"] for z in zeilen) < 0.1003                  # zwischen den fünf Lasten liegt die Wartezeit höchstens bei 0,1002
    assert sum(z["frist"]["W_zwischen_max"] > 0.1 for z in zeilen) == 1


def test_unbekannte_last_wartefrist_spart_zufaellig_nur_bei_anlaufzeit_1_mehr_als_die_messregel():
    for s in ("20", "40"):
        for D in (1.0, 10.0, 100.0):
            z = DA.last_zeile("zufällig", s, D)
            assert (z["frist"]["P"] < z["mess"]["P"]) == (D == 1.0), (s, D)
            z = DA.last_zeile("fest", s, D)
            if z["frist"]:
                assert z["frist"]["P"] > z["mess"]["P"], (s, D)
    a = [_ersp(DA.last_zeile("zufällig", s, 1.0)[k]["P"], DA.last_zeile("zufällig", s, 1.0)["P_passend"]) for k in ("frist", "mess") for s in ("20", "40")]
    assert [round(x, 1) for x in a] == [11.0, 18.7, 10.2, 18.0]


def test_unbekannte_last_passend_und_gemischt_zur_groessten_last_sind_exakt():
    """Leistung = Mittel über die fünf Lasten = 15 + 0,6 (Serverzahl − 15), weil arbeitende Server im Mittel die Last sind (mittlere Last aller Lagen 15)."""
    for sp, n, lam in (("20", 22, 18.0), ("40", 25, 21.0)):
        z = DA.last_zeile("fest", sp, 1.0)
        n_, _, _ = K.passend_bemessen(30, lam, 0.1, 0.6)
        assert z["n_passend"] == n == n_
        assert z["P_passend"] == pytest.approx(15.0 + 0.6 * (n - 15.0), rel=1e-12)
        anteil = K.gemischt(n, lam, 0.1, 0.6)[1]
        assert z["P_gemischt"] == pytest.approx(15.0 + 0.6 * (n - anteil - 15.0), rel=1e-9)


# --- Befund 7: Tag und Nacht ---------------------------------------------------------------------------------------------------------------------

TAG = {  # (Verhältnis, D): ohne Vorlauf, mit Vorlauf, Zustandsregel (None = Vorgabe nicht erreicht)
    (2, 1.0): (15.3, 15.2, 15.2), (2, 10.0): (13.2, 14.8, 8.9), (2, 50.0): (None, 12.7, 0.0),
    (4, 1.0): (23.7, 23.7, 23.2), (4, 10.0): (None, 23.0, 2.7), (4, 50.0): (None, 19.8, 0.0),
}


@pytest.mark.parametrize("v,D", list(TAG))
def test_tag_und_nacht_ersparnisse(v, D):
    z = DA.tag_zeile(v, D)
    ist = tuple(None if z["familien"][f]["treffer"] is None else round(z["familien"][f]["treffer"]["spart_dauer"], 1)
                for f in ("Fahrplan ohne Vorlauf", "Fahrplan mit Vorlauf", "Zustandsregel"))
    assert ist == TAG[(v, D)]
    assert z["n_tag"] == 19 and all(t["treffer"] is None or t["treffer"]["haelt"] for t in z["familien"].values())


def test_tag_bezug_ist_die_fuer_den_tag_bemessene_dauerloesung_und_der_fahrplan_haelt_je_lage():
    for z in DA.tag_zeilen():
        assert z["n_tag"] == K.passend_bemessen(20, 15.0, 0.1, 0.6)[0] == 19
        assert z["n_nacht"] == K.passend_bemessen(20, 15.0 / z["verhaeltnis"], 0.1, 0.6)[0]
        mittel = 0.5 * (15.0 + 15.0 / z["verhaeltnis"])                          # mittlere Last über Tag und Nacht
        assert z["P_dauer"] == pytest.approx(mittel + 0.6 * (19 - mittel), rel=0.01)
        for fam in ("Fahrplan ohne Vorlauf", "Fahrplan mit Vorlauf"):
            t = z["familien"][fam]["treffer"]
            assert t is None or max(t["W_lage"]) <= 0.1


def test_tag_zustandsregel_bei_vier_zu_eins_und_anlaufzeit_10_haelt_die_vorgabe_knapp():
    t = DA.tag_zeile(4, 10.0)["familien"]["Zustandsregel"]["treffer"]
    assert round(t["W_lage"][0], 4) == 0.0995 and t["lange_laeufe"] is True
    assert E.verdict_tag(DA.tag_zeile(4, 10.0))[0] == "success" and "2,7 %" in E.verdict_tag(DA.tag_zeile(4, 10.0))[1]


# --- Tabellen der README ------------------------------------------------------------------------------------------------------------------------

def test_die_readme_enthaelt_die_tabellen_aus_den_daten_woertlich():
    from pathlib import Path
    import importlib.util

    wurzel = Path(__file__).resolve().parent.parent
    spec = importlib.util.spec_from_file_location("sva_readme_tabellen", wurzel / "tools" / "sva_readme_tabellen.py")
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    readme = (wurzel / "README.md").read_text(encoding="utf-8")
    for tabelle in (modul.tabelle_grundfall(), modul.tabelle_last("fest"), modul.tabelle_last("zufällig"), modul.tabelle_tag()):
        assert tabelle in readme
