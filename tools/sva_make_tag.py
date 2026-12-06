"""Tag und Nacht: Fahrplan mit und ohne Vorlauf gegen die beste Zustandsregel, schreibt `daten/tag.json`.

20 Server, Tageslast 15, Nachtlast 15 durch 2 oder 4, Tag und Nacht je 500 Bearbeitungszeiten (feste Dauern), feste Anlaufzeit 1, 10 oder 50.
Vorgabe: mittlere Wartezeit <= 0,1 für die Anfragen jeder Lage (je Lage, nicht über beide gemittelt). Bezug: die für den Tag bemessene Dauerlösung.
Abstimmen auf den Zufalls-Seeds 301 und 302 (W <= 0,97 mal Vorgabe), Prüfen auf 401 bis 406. Die Zustandsregel (Sockel mit Deckel oder Wartefrist) wird bei
Anlaufzeit >= 10 zusätzlich mit zehnfacher Lauflänge und von zwei Anfangszuständen geprüft (die drei sparsamsten Kandidaten der Reihe nach, der erste
gültige zählt); der Fahrplan kennt Zeitpunkt und Last jeder Lage, deshalb gibt es dort keinen zweiten Anfangszustand.
Aufruf: `python tools/sva_make_tag.py [--zwischen ORDNER]`, `--sammeln`, `--check`. Zwei Arbeiter."""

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

DATEI = WURZEL / "daten" / "tag.json"
KS, LH, ZIEL, P_LEER, H = 20, 15.0, 0.1, 0.6, 500.0
VERHAELTNISSE, DS = (2, 4), (1.0, 10.0, 50.0)
BEHAELTER = 10.0
LANG_FAKTOR = 10


def lauf(regel, ll, D, seed, perioden, anfang=None, profil=False):
    ank = S.ankuenfte_periodisch(LH, ll, H, perioden, np.random.default_rng([seed, 5]))
    grenzen = H * np.arange(1, 2 * perioden + 1)
    return S.lauf(regel, ank, D, seed, anlauf="fest", frist_art="fest", p_leer=P_LEER, einschwing=0.05, grenzen=grenzen, anfang=anfang,
                  profil=(2 * H, BEHAELTER) if profil else None)


def fahrplan(mh, ml, vorlauf):
    return ("plan", [(H, ml), (2 * H - vorlauf, mh)], 2 * H)       # Start: mh Server (letzter Eintrag)


def kurzform(regel):
    if regel[0] == "plan":
        return ["plan", regel[1][1][1], regel[1][0][1], round(2 * H - regel[1][1][0])]
    return list(regel)


def zelle(auftrag):
    v, D = auftrag
    t0 = time.time()
    ll = LH / v
    n_h = K.passend_bemessen(KS, LH, ZIEL, P_LEER)[0]
    n_l = K.passend_bemessen(KS, ll, ZIEL, P_LEER)[0]
    p_ab = int(200000 / ((LH + ll) * H))
    p_pr = int(400000 / ((LH + ll) * H))
    p_lang = LANG_FAKTOR * p_pr
    fam = {"Fahrplan ohne Vorlauf": [], "Fahrplan mit Vorlauf": [], "Zustandsregel": []}
    for mh in (n_h, n_h + 1):
        for ml in (n_l, n_l + 1, n_l + 2):
            fam["Fahrplan ohne Vorlauf"].append(fahrplan(mh, ml, 0))
            for vor in (D, 2 * D):
                fam["Fahrplan mit Vorlauf"].append(fahrplan(mh, ml, vor))
    for m in (n_h, n_h + 1, KS):
        for t in range(m, max(0, n_l - 6), -1):
            fam["Zustandsregel"].append(("schwelle", m, t, 0))
        for f in (0.3, 1.0, 3.0, 10.0, 30.0):
            fam["Zustandsregel"].append(("frist", m, f * D))
    dauer = [lauf(("schwelle", n_h, n_h, 0), ll, D, s, p_pr) for s in range(401, 407)]
    P_dauer = float(np.mean([x["P"] for x in dauer]))
    W_dauer = np.mean([x["W_lage"] for x in dauer], axis=0)
    ergebnis = {}
    for name, regeln in fam.items():
        bewertet = []
        for r in regeln:
            res = [lauf(r, ll, D, s, p_ab) for s in (301, 302)]
            W = max(np.mean([x["W_lage"] for x in res], axis=0))
            bewertet.append((float(np.mean([x["P"] for x in res])), W, r))
        gut = sorted((b for b in bewertet if b[1] <= 0.97 * ZIEL), key=lambda b: b[0])
        gut = gut[:3] if name == "Zustandsregel" else gut[:1]
        treffer, abgelehnt = None, []
        for _, _, r in gut:
            starts = (None, r[1]) if name == "Zustandsregel" and D >= 10.0 else (None,)
            perioden = p_lang if len(starts) > 1 else p_pr
            laeufe = [lauf(r, ll, D, s, perioden, anf, profil=(s == 401 and anf is None)) for s in range(401, 407 if len(starts) == 1 else 404)
                      for anf in starts]
            Wl = np.mean([x["W_lage"] for x in laeufe], axis=0)
            if perioden == p_lang:        # Bezug: Dauerlösung mit denselben Ankünften (gleicher Zufalls-Seed, gleiche Länge)
                bezug = [lauf(("schwelle", n_h, n_h, 0), ll, D, s, p_lang)["P"] for s in range(401, 404)]
            else:
                bezug = [x["P"] for x in dauer]
            d = np.array([100.0 * (1.0 - x["P"] / bezug[i // len(starts)]) for i, x in enumerate(laeufe)])
            halt = bool(Wl.max() <= ZIEL)
            grund = None
            if not halt and name == "Zustandsregel":
                grund = "Wartevorgabe verletzt"
            elif len(starts) > 1 and d.max() - d.min() > 2.0:
                grund = "zwei Zustände (Ersparnis streut zwischen Läufen)"
            if grund:
                abgelehnt.append(dict(regel=kurzform(r), grund=grund, d_laeufe=[round(float(x), 2) for x in d]))
                continue
            je_seed = [float(np.mean(d[i * len(starts):(i + 1) * len(starts)])) for i in range(len(d) // len(starts))]
            prof = next((x["profil"] for x in laeufe if "profil" in x), None)
            treffer = dict(regel=kurzform(r), W_lage=[float(x) for x in Wl], haelt=halt, spart_dauer=float(np.mean(je_seed)),
                           se=float(np.std(je_seed, ddof=1) / math.sqrt(len(je_seed))), lange_laeufe=perioden == p_lang, profil=prof)
            break
        ergebnis[name] = dict(treffer=treffer, abgelehnt=abgelehnt, geprueft=len(bewertet))
    prof_dauer = lauf(("schwelle", n_h, n_h, 0), ll, D, 401, p_pr, profil=True)["profil"]
    return dict(verhaeltnis=v, D=D, n_tag=n_h, n_nacht=n_l, P_dauer=P_dauer, W_dauer=[float(x) for x in W_dauer], profil_dauer=prof_dauer,
                familien=ergebnis, sekunden=round(time.time() - t0))


def name(a):
    return f"{a[0]}_{a[1]}.json"


AUFTRAEGE = [(v, D) for v in VERHAELTNISSE for D in DS]


def rechnen(zwischen):
    zwischen.mkdir(parents=True, exist_ok=True)
    offen = [a for a in AUFTRAEGE if not (zwischen / name(a)).exists()]
    with ProcessPoolExecutor(2) as ex:
        for erg in ex.map(zelle, offen):
            (zwischen / name((erg["verhaeltnis"], erg["D"]))).write_text(json.dumps(erg, ensure_ascii=False), encoding="utf-8")
            print(f"{erg['verhaeltnis']}:1 D={erg['D']}: {erg['sekunden']} s", flush=True)


def sammeln(zwischen):
    zeilen = [json.loads((zwischen / name(a)).read_text(encoding="utf-8")) for a in AUFTRAEGE]
    DATEI.write_text(json.dumps(dict(meta=dict(k=KS, tageslast=LH, phase=H, W_ziel=ZIEL, p_leer=P_LEER, behaelter=BEHAELTER), zeilen=zeilen),
                                ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(zeilen)} Zeilen -> {DATEI}")


def pruefen():
    """Fahrplan mit Vorlauf (billig, D = 1, Verhältnis 2) mit frischen Zufalls-Seeds im Band neu simulieren."""
    z = next(x for x in json.loads(DATEI.read_text(encoding="utf-8"))["zeilen"] if (x["verhaeltnis"], x["D"]) == (2, 1.0))
    t = z["familien"]["Fahrplan mit Vorlauf"]["treffer"]
    _, mh, ml, vor = t["regel"]
    ll = LH / 2
    d = []
    for s in (901, 902, 903):
        a = lauf(fahrplan(mh, ml, vor), ll, 1.0, s, 35)
        b = lauf(("schwelle", z["n_tag"], z["n_tag"], 0), ll, 1.0, s, 35)
        d.append(100.0 * (1.0 - a["P"] / b["P"]))
    assert abs(np.mean(d) - t["spart_dauer"]) < 0.3, (np.mean(d), t["spart_dauer"])
    return 1


if __name__ == "__main__":
    args = sys.argv[1:]
    ordner = Path(args[args.index("--zwischen") + 1]) if "--zwischen" in args else WURZEL / "daten" / "_zwischen_tag"
    if "--check" in args:
        print(f"{pruefen()} Zelle stimmt mit {DATEI.name} überein")
    elif "--sammeln" in args:
        sammeln(ordner)
    else:
        rechnen(ordner)
        sammeln(ordner)
