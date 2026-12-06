"""Verdikte und Zahlenformate an von Hand gesetzten Werten: jede Schwelle und jede genannte Zahl steht hier.

Ein Verdikt ist eine reine Funktion (Art, Text) und bekommt fertige Zeilen, nicht Zufalls-Seeds. So prüft der Test die Grenzen (praktisch gleich unter
0,5 %, „lohnt“ ab 1 %) und die Zahlen im Text direkt."""

import pytest

import sva_evaluation as ev


def _v(**kw):
    basis = dict(n=4, spart_alle=30.0, spart_dauer=5.0, spart_gemischt=-3.0, obergrenze=12.5)
    basis.update(kw)
    return basis


def test_zahl_und_prozent_in_deutscher_schreibweise():
    assert ev.zahl(3.14159, 2) == "3,14" and ev.zahl(10.0, 0) == "10"
    assert ev.zahl(-2.5) == "−2,5" and ev.prozent(-0.04) == "0,0 %"           # kein „−0,0“
    assert ev.prozent(5.25, 1) in ("5,2 %", "5,3 %")


def test_praktisch_gleich_gilt_unter_einem_halben_prozent():
    assert ev.ersparnis_text(0.49) == "praktisch gleich (0,5 %)"
    assert ev.ersparnis_text(-0.49) == "praktisch gleich (−0,5 %)"
    assert ev.ersparnis_text(0.5) == "0,5 %" and ev.ersparnis_text(-0.5) == "−0,5 %"
    assert ev.ersparnis_text(12.34) == "12,3 %"


def test_sofort_aus_zweige():
    art, text = ev.verdict_sofort_aus(10, 0.5, 1.0, 0.6, 0.1, P_aus=5.5, W_aus=0.05, P_alle=7.0)
    assert art == "success" and "**5,50**" in text and "weniger als alle an (**7,00**)" in text and "hält die Wartevorgabe" in text
    art, text = ev.verdict_sofort_aus(10, 0.5, 1.0, 0.6, 0.1, P_aus=7.5, W_aus=0.5, P_alle=7.0)
    assert art == "warning" and "mehr als alle an" in text and "kostet hier Strom und Wartezeit" in text
    art, text = ev.verdict_sofort_aus(10, 0.5, 1.0, 0.6, 0.1, P_aus=6.0, W_aus=0.5, P_alle=7.0)
    assert art == "warning" and "verletzt aber die Wartevorgabe" in text
    assert ev.verdict_sofort_aus(10, 0.5, 1.0, 0.6, 0.1, P_aus=6.0, W_aus=0.1, P_alle=7.0)[0] == "success"       # genau die Vorgabe gilt als gehalten


def test_gegner_nennt_alle_drei_ersparnisse_und_die_obergrenze():
    art, text = ev.verdict_gegner(_v(), 10)
    assert art == "success"
    assert "**30,0 %** gegen alle an" in text and "**5,0 %** gegen die passend bemessene Lösung (4 Server)" in text and "**−3,0 %** gegen gemischt" in text
    assert "mehr als 12,5 % kann keine Regel" in text
    assert "Gemischt ist hier sparsamer" in text and "Alle an ist hier schon die passende Zahl" not in text


def test_gegner_schwelle_lohnt_ab_einem_prozent_und_hinweise():
    assert ev.verdict_gegner(_v(spart_dauer=1.0), 10)[0] == "success"
    assert ev.verdict_gegner(_v(spart_dauer=0.99), 10)[0] == "info"
    _, text = ev.verdict_gegner(_v(n=10, spart_gemischt=-0.4), 10)
    assert "Alle an ist hier schon die passende Zahl" in text and "Gemischt ist hier sparsamer" not in text       # −0,4 % ist praktisch gleich


def test_karte_zaehlt_felder_ueber_der_schwelle():
    ds = (0.1, 1.0, 10.0)
    werte = {(0.1, 0.3): 4.0, (1.0, 0.3): 1.01, (10.0, 0.3): 0.9, (0.1, 0.5): None, (1.0, 0.5): 1.0, (10.0, 0.5): -2.0}
    assert ev.zaehle_karte(werte, ds) == (5, 2, 1.0)
    art, text = ev.verdict_karte("passend bemessen", 10, werte, ds)
    assert art == "success" and "in 2 von 5 Feldern mehr als 1 %" in text and "Anlaufzeit ≤ 1" in text
    art, text = ev.verdict_karte("alle an", 10, {(0.1, 0.3): 0.2, (1.0, 0.3): None}, ds)
    assert art == "info" and "in keinem von 1 Feldern" in text
    _, text = ev.verdict_karte("alle an", 10, {(10.0, 0.3): 7.0}, ds)
    assert text.endswith("Feldern mehr als 1 %.")                                 # die größte Anlaufzeit liegt im Feld: kein Zusatz


def _zelle(familien, D=100.0):
    return dict(D=D, familien=familien)


def test_fest_ohne_gueltige_regel_nennt_die_zahl_der_verworfenen():
    z = _zelle({"Dauer": dict(gueltig=None, abgelehnt=[1, 2]), "Frist": dict(gueltig=None, abgelehnt=[3])})
    art, text = ev.verdict_fest(z, 4.2)
    assert art == "info" and "hält keine geprüfte Schaltregel" in text and "(3 geprüfte Einstellungen wurden verworfen)" in text and "4,2 %" in text
    assert "verworfen" not in ev.verdict_fest(_zelle({"Dauer": dict(gueltig=None, abgelehnt=[])}), 4.2)[1]


def test_fest_waehlt_die_familie_mit_der_groessten_ersparnis():
    z = _zelle({"Frist": dict(gueltig=dict(spart_dauer=2.0, se=0.3), abgelehnt=[]), "Sockel": dict(gueltig=dict(spart_dauer=6.94, se=0.21), abgelehnt=[]),
                "Dauer": dict(gueltig=None, abgelehnt=[])}, D=10.0)
    assert ev.beste_fest(z)[0] == "Sockel"
    art, text = ev.verdict_fest(z, 8.0)
    assert art == "success" and "**6,9 ± 0,21 %**" in text and "(Sockel)" in text and "statt 8,0 % mit zufälliger" in text and "Anlaufzeit 10 " in text
    z["familien"]["Sockel"]["gueltig"]["spart_dauer"] = 0.9
    z["familien"]["Frist"]["gueltig"]["spart_dauer"] = 0.8
    assert ev.verdict_fest(z, 8.0)[0] == "info"


def test_last_ohne_gueltige_frist_bleibt_bei_der_bemessung_auf_die_groesste_last():
    art, text = ev.verdict_last(dict(D=100.0, spanne=40, frist=None, mess=None, P_passend=7.5, P_gemischt=7.3))
    assert art == "warning" and "±40 %" in text and "(7,50)" in text and "Anlaufzeit 100" in text


def test_last_nennt_ersparnis_gegen_passend_und_gemischt_und_die_messregel():
    z = dict(D=10.0, spanne=20, frist=dict(P=9.0), mess=dict(P=9.5, fenster=100.0), P_passend=10.0, P_gemischt=9.5)
    art, text = ev.verdict_last(z)
    assert art == "success" and "±20 %" in text and "**10,0 %** gegen die auf die größte Last bemessene Lösung" in text and "**5,3 %** gegen deren gemischte" in text
    assert "letzten 100 Bearbeitungszeiten" in text and "9,50 statt 9,00" in text
    z["mess"] = None
    assert "Eine Messregel hielt die Vorgabe in dieser Zelle nicht." in ev.verdict_last(z)[1]
    z["frist"]["P"] = 9.95                                                        # 0,5 % gegen passend
    assert ev.verdict_last(z)[0] == "info"


def test_tag_fahrplan_gegen_zustandsregel():
    fam = {"Fahrplan mit Vorlauf": dict(treffer=dict(spart_dauer=9.0)), "Zustandsregel": dict(treffer=dict(spart_dauer=1.5, haelt=True))}
    art, text = ev.verdict_tag(dict(D=1.0, familien=fam))
    assert art == "success" and "Vorlauf spart **9,0 %** gegen die Tageslösung" in text and "Zustandsregel 1,5 %." in text and "Beginn und Last jeder Lage bekannt" in text
    fam["Zustandsregel"]["treffer"]["haelt"] = False
    assert "1,5 % und verletzt die Vorgabe" in ev.verdict_tag(dict(D=1.0, familien=fam))[1]
    fam["Zustandsregel"]["treffer"] = None
    assert "0,0 % (keine geprüfte Zustandsregel hält die Vorgabe unter der Dauerlösung)" in ev.verdict_tag(dict(D=1.0, familien=fam))[1]
    fam["Fahrplan mit Vorlauf"]["treffer"] = None
    art, text = ev.verdict_tag(dict(D=1.0, familien=fam))
    assert art == "info" and "keine gültige Einstellung" in text


def test_regeltext_der_familien():
    assert ev.regel_text(("schwelle", 5, 5, 0)) == "Dauerlösung mit 5 Servern"
    assert ev.regel_text(("schwelle", 8, 3, 0)) == "Sockel 3 mit Deckel 8"
    assert ev.regel_text(("frist", 8, 0, 0.25), exakt=True) == "Wartefrist 4,0 (Deckel 8)"
    assert ev.regel_text(("frist", 8, 2.0)) == "Wartefrist 2,0 (Deckel 8)"
    assert ev.regel_text(("frist", 30, 1000.0, 3)) == "Wartefrist 1000 mit Sockel 3 (Deckel 30)"
    assert ev.regel_text(("plan", 9, 4, 0)) == "Fahrplan mit 9 Servern am Tag und 4 nachts, ohne Vorlauf"
    assert ev.regel_text(("plan", 9, 4, 2.0)) == "Fahrplan mit 9 Servern am Tag und 4 nachts, Vorlauf 2"
