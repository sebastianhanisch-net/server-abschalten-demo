"""Unbekannte Last: fünf Strategien bei k = 30, geplanter Last 15 und wahrer Last c mal 15 (über lange Zeit konstant), schreibt `daten/last.json`.

Eine Einstellung muss die Wartevorgabe 0,1 bei jedem c einer Spanne halten (±20 %: c in 0,8 bis 1,2; ±40 %: c in 0,6 bis 1,4, je fünf Werte).
Leistung = Mittel über die fünf Lagen. Strategien: (1) passend bemessen auf die größte Last, (2) gemischt auf die größte Last (Grenzwert),
(3) Wartefrist mit Sockel (beste geprüfte Einstellung), (4) Messregel (schätzt die Last aus den letzten Ankünften und stellt die passende Serverzahl ein),
(5) Maßstab „Last bekannt“ (nur Bezug, keine Regel).
Zwei Welten: zufällige Anlaufzeit (Wartefrist exakt per Matrix-geometrischer Methode, Messregel simuliert) und feste Anlaufzeit (beides simuliert).
Simulierte Einstellungen: Abstimmen auf den Zufalls-Seeds 301 bis 303, Prüfen auf 401 bis 403; bei Anlaufzeit >= 10 mit zehnfacher Lauflänge und von zwei
Anfangszuständen (alle 30 Server an oder die Zahl der Regel). Gültig nur, wenn je Lage das Mittel der Wartezeit die Vorgabe hält, kein Lauf sie um mehr als
5 % überschreitet und die Leistung zwischen den Läufen einer Lage um höchstens 2 % streut.
Aufruf: `python tools/sva_make_last.py [--zwischen ORDNER]`, `--sammeln`, `--check`. Zwei Arbeiter."""

import json
import math
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

import sva_kette as K  # noqa: E402
import sva_sim as S  # noqa: E402

DATEI = WURZEL / "daten" / "last.json"
KS, LAST, ZIEL, P_LEER = 30, 15.0, 0.1, 0.6
SPANNEN = {"20": [0.8, 0.9, 1.0, 1.1, 1.2], "40": [0.6, 0.8, 1.0, 1.2, 1.4]}
DS = (1.0, 10.0, 100.0)
SOCKEL = (4, 8, 12, 16, 20)
VIELFACHE = (0.3, 1.0, 2.0, 4.5, 12.0)
FENSTER, ZUSCHLAEGE = (100.0, 300.0, 1000.0), (0, 1)
THETAS = [float(x) for x in np.logspace(-4, 2, 25)]
TUNE, EVAL = (301, 302, 303), (401, 402, 403)
ANFRAGEN_ABSTIMMEN, ANFRAGEN_KURZ, LANG_FAKTOR = 120000, 200000, 10


def exakt_frist(D, faktoren):
    """Beste Wartefrist mit Sockel in der zufälligen Welt: Wartezeit bei jedem c gleichzeitig <= Vorgabe, Leistung = Mittel über c."""
    beste = None
    for t in range(0, KS, 2):
        for theta in THETAS:
            regel = ("frist", KS, t, theta)
            ps, ok = [], True
            for c in sorted(faktoren, reverse=True):
                e = K.loese(c * LAST, D, regel)
                if e is None or e["W"] > ZIEL + 1e-9:
                    ok = False
                    break
                ps.append(e["P"])
            if not ok:
                break                                   # größere theta halten die Vorgabe nicht mehr
            if beste is None or np.mean(ps) < beste[0]:
                beste = (float(np.mean(ps)), regel)
    gitter = np.arange(min(faktoren), max(faktoren) + 1e-9, 0.05)
    w_zw = max(K.loese(c * LAST, D, beste[1])["W"] for c in gitter)
    ws = [K.loese(c * LAST, D, beste[1])["W"] for c in faktoren]
    return beste[0], list(beste[1]), ws, float(w_zw)


def lauf_c(regel, c, D, seed, anzahl, welt, anfang=None):
    ank = S.ankuenfte_konstant(c * LAST, anzahl, np.random.default_rng([seed, 1]))
    art = "fest" if welt == "fest" else "exp"
    e = S.lauf(regel, ank, D, seed, anlauf=art, frist_art=art, p_leer=P_LEER, einschwing=0.15, anfang=anfang)
    return e["W"], e["P"]


def pruefen_regel(erzeuge, faktoren, D, welt, lang):
    """Prüft eine Einstellung auf den Prüf-Seeds von zwei Anfangszuständen. erzeuge(c) -> (Regel, Anfang des zweiten Zustands)."""
    anzahl = LANG_FAKTOR * ANFRAGEN_KURZ if lang else ANFRAGEN_KURZ
    P_c, W_c, grund = [], [], None
    for c in faktoren:
        regel, zweiter = erzeuge(c)
        laeufe = [lauf_c(regel, c, D, s, anzahl, welt, anf) for s in EVAL for anf in (None, zweiter)]
        W = np.array([x[0] for x in laeufe])
        P = np.array([x[1] for x in laeufe])
        if W.mean() > ZIEL:
            grund = f"Wartevorgabe bei c = {c} im Mittel verletzt"
        elif W.max() > 1.05 * ZIEL:
            grund = f"Wartevorgabe bei c = {c} in einem Lauf verletzt"
        elif (P.max() - P.min()) / P.mean() > 0.02:
            grund = f"zwei Zustände bei c = {c} (Leistung streut zwischen Läufen)"
        P_c.append([float(P[2 * j:2 * j + 2].mean()) for j in range(len(EVAL))])      # je Seed Mittel über beide Anfangszustände
        W_c.append(float(W.mean()))
        if grund:
            return None, grund
    je_seed = [float(np.mean([p[j] for p in P_c])) for j in range(len(EVAL))]
    return dict(P=float(np.mean(je_seed)), se=float(np.std(je_seed, ddof=1) / math.sqrt(len(EVAL))), W_je_c=W_c), None


def fest_frist(D, faktoren, welt, lang):
    """Frist mit Sockel in der festen Welt: abstimmen (kurz), dann die drei sparsamsten Kandidaten prüfen."""
    ergebnisse = []
    for sockel in SOCKEL:
        for v in VIELFACHE:
            regel = ("frist", KS, v * D, sockel)
            res = [[lauf_c(regel, c, D, s, ANFRAGEN_ABSTIMMEN, welt) for s in TUNE] for c in faktoren]
            w_max = max(np.mean([r[0] for r in rc]) for rc in res)
            p = float(np.mean([r[1] for rc in res for r in rc]))
            ergebnisse.append((p, w_max, regel))
    gut = sorted(x for x in ergebnisse if x[1] <= 0.97 * ZIEL)[:3]
    abgelehnt = []
    for p, _, regel in gut:
        erg, grund = pruefen_regel(lambda c, regel=regel: (regel, KS), faktoren, D, welt, lang)
        if erg:
            return dict(regel=list(regel), abgestimmt=len(ergebnisse), **erg), abgelehnt
        abgelehnt.append(dict(regel=list(regel), grund=grund))
    return None, abgelehnt


def messregel(D, faktoren, welt, lang):
    tab = S.messtabelle(KS, ZIEL, P_LEER, K.passend_bemessen)
    ergebnisse = []
    for fenster in FENSTER:
        for plus in ZUSCHLAEGE:
            def erzeuge(c, fenster=fenster, plus=plus):
                n0 = min(KS, tab[int(c * LAST * 10 + 0.5)] + plus)
                return ("messen", fenster, fenster / 20, tab, plus, n0), KS
            res = [[lauf_c(erzeuge(c)[0], c, D, s, ANFRAGEN_ABSTIMMEN, welt) for s in TUNE] for c in faktoren]
            w_max = max(np.mean([r[0] for r in rc]) for rc in res)
            p = float(np.mean([r[1] for rc in res for r in rc]))
            ergebnisse.append((p, w_max, fenster, plus, erzeuge))
    gut = sorted((x for x in ergebnisse if x[1] <= 0.97 * ZIEL), key=lambda x: x[0])[:3]
    abgelehnt = []
    for p, _, fenster, plus, erzeuge in gut:
        erg, grund = pruefen_regel(erzeuge, faktoren, D, welt, lang)
        if erg:
            return dict(fenster=fenster, zuschlag=plus, abgestimmt=len(ergebnisse), **erg), abgelehnt
        abgelehnt.append(dict(fenster=fenster, zuschlag=plus, grund=grund))
    return None, abgelehnt


def job(auftrag):
    welt, spanne, D = auftrag
    t0 = time.time()
    faktoren = SPANNEN[spanne]
    cmax = max(faktoren)
    n, _, _ = K.passend_bemessen(KS, cmax * LAST, ZIEL, P_LEER)
    P_passend = float(np.mean([K.dauerlosung(n, c * LAST, P_LEER)[1] for c in faktoren]))
    anteil = K.gemischt(n, cmax * LAST, ZIEL, P_LEER)[1]
    P_gemischt = P_passend - anteil * P_LEER
    P_bekannt = float(np.mean([K.passend_bemessen(KS, c * LAST, ZIEL, P_LEER)[2] for c in faktoren]))
    lang = D >= 10.0
    out = dict(welt=welt, spanne=spanne, D=D, faktoren=faktoren, n_passend=n, P_passend=P_passend, P_gemischt=P_gemischt, P_bekannt=P_bekannt,
               W_passend_je_c=[K.dauerlosung(n, c * LAST, P_LEER)[0] for c in faktoren], lang=lang)
    if welt == "zufällig":
        P, regel, ws, w_zw = exakt_frist(D, faktoren)
        out["frist"] = dict(regel=regel, P=P, se=0.0, W_je_c=ws, W_zwischen_max=w_zw)
        out["frist_abgelehnt"] = []
    else:
        out["frist"], out["frist_abgelehnt"] = fest_frist(D, faktoren, welt, lang)
    out["mess"], out["mess_abgelehnt"] = messregel(D, faktoren, "fest" if welt == "fest" else "exp", lang)
    out["sekunden"] = round(time.time() - t0)
    return out


AUFTRAEGE = [(w, s, D) for w in ("fest", "zufällig") for s in SPANNEN for D in DS]


def name(a):
    return f"{a[0]}_{a[1]}_{a[2]}.json".replace("ä", "ae")


def rechnen(zwischen):
    zwischen.mkdir(parents=True, exist_ok=True)
    offen = [a for a in AUFTRAEGE if not (zwischen / name(a)).exists()]
    with ProcessPoolExecutor(2) as ex:
        for erg in ex.map(job, offen):
            (zwischen / name((erg["welt"], erg["spanne"], erg["D"]))).write_text(json.dumps(erg, ensure_ascii=False), encoding="utf-8")
            print(f"{erg['welt']} ±{erg['spanne']} D={erg['D']}: {erg['sekunden']} s", flush=True)


def sammeln(zwischen):
    zeilen = [json.loads((zwischen / name(a)).read_text(encoding="utf-8")) for a in AUFTRAEGE]
    DATEI.write_text(json.dumps(dict(meta=dict(k=KS, last=LAST, W_ziel=ZIEL, p_leer=P_LEER, fenster=list(FENSTER)), zeilen=zeilen),
                                ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(zeilen)} Zeilen -> {DATEI}")


def pruefen():
    """Exakte Teile neu rechnen (passend, gemischt, bekannt, Wartefrist der zufälligen Welt) und vergleichen; die Messregel im Band."""
    zeilen = json.loads(DATEI.read_text(encoding="utf-8"))["zeilen"]
    n = 0
    for z in zeilen:
        if z["welt"] != "zufällig" or z["D"] != 1.0:
            continue
        P, regel, _, _ = exakt_frist(z["D"], z["faktoren"])
        assert abs(P - z["frist"]["P"]) < 1e-7 and regel == z["frist"]["regel"], (z["spanne"], P)
        n += 1
    return n


if __name__ == "__main__":
    args = sys.argv[1:]
    ordner = Path(args[args.index("--zwischen") + 1]) if "--zwischen" in args else WURZEL / "daten" / "_zwischen_last"
    if "--check" in args:
        print(f"{pruefen()} Zeilen stimmen mit {DATEI.name} überein")
    elif "--sammeln" in args:
        sammeln(ordner)
    else:
        rechnen(ordner)
        sammeln(ordner)
