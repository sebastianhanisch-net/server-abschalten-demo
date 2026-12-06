"""Feste Anlaufzeit: Abstimmen und Bewerten der Schaltregeln mit der Ereignissimulation, schreibt `daten/fest.json`.

Vorgehen je Zelle (k, Last, Anlaufzeit), Wartevorgabe 0,1, Leerlaufleistung 0,6:
  1. Abstimmen auf den Zufalls-Seeds 301 bis 304 (kurze Läufe): Sockel mit Deckel, Wartefrist, Wartefrist mit Sockel; gewählt wird nur, was
     W <= 0,97 mal Vorgabe hält. Je Familie bleiben die drei sparsamsten Kandidaten.
  2. Prüfen auf den Zufalls-Seeds 401 bis 404 mit zehnfacher Lauflänge bei Anlaufzeit >= 10 und von zwei Anfangszuständen (alle Server des Deckels an
     oder nur der Sockel). Ein Kandidat gilt nur, wenn das Mittel der Wartezeit die Vorgabe hält, kein einzelner Lauf sie um mehr als 5 % überschreitet
     und sich die Ersparnis über alle Läufe um höchstens 2 Prozentpunkte unterscheidet. Der erste gültige Kandidat je Familie wird berichtet; ungültige
     werden mit Grund gezählt. Ersparnis = gepaarte Differenz gegen die Dauerlösung mit denselben Ankünften.
Aufruf: `python tools/sva_make_fest.py [--zwischen ORDNER] [--zellen k:last:D ...]` rechnet (Zwischenergebnisse je Zelle im Ordner) und sammelt nach `daten/fest.json`;
`--sammeln` sammelt nur; `--check` prüft zwei billige Zellen mit frischen Zufalls-Seeds im Band. Zwei Arbeiter."""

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

DATEI = WURZEL / "daten" / "fest.json"
ZIEL, P_LEER = 0.1, 0.6
ZELLEN = [(10, last, D) for last in (0.3, 0.5, 0.7) for D in (0.1, 1.0, 10.0, 100.0)] + [(30, last, D) for last in (0.3, 0.5) for D in (1.0, 10.0)]
FRISTEN = (100.0, 30.0, 17.0, 10.0, 5.5, 3.0, 1.7, 1.0, 0.55, 0.3, 0.17, 0.1)   # Vielfache der Anlaufzeit
ABSTIMMEN = {0.1: 60000, 1.0: 60000, 10.0: 80000, 100.0: 150000}               # Zahl der Anfragen je Abstimmlauf
PRUEFEN_KURZ = 200000                                                           # Anfragen je Prüflauf bei Anlaufzeit <= 1
LANG_FAKTOR = 10                                                                # Anlaufzeit >= 10: zehnfache Länge der Abstimmung
TUNE, EVAL = (301, 302, 303, 304), (401, 402, 403, 404)
KANDIDATEN_JE_FAMILIE = 3
MAX_UEBERSCHREITUNG, MAX_SPREIZUNG = 1.05, 2.0


def lauf(regel, lam, D, seed, anzahl, anfang=None):
    ank = S.ankuenfte_konstant(lam, anzahl, np.random.default_rng([seed, 1]))
    e = S.lauf(regel, ank, D, seed, anlauf="fest", p_leer=P_LEER, anfang=anfang)
    return e["W"], e["P"]


def kandidaten(k, n, D):
    """Regeln der drei Familien in der Reihenfolge von sicher nach aggressiv: [(Familie, [Regeln])]."""
    schritt = 1 if k <= 10 else 2
    deckel = sorted({n, min(k, n + schritt), min(k, n + 3 * schritt), k})
    sockel_werte = sorted({max(1, n - j * max(1, n // 4)) for j in (1, 2, 3)})
    fam = {"Sockel": [], "Frist": [], "Frist mit Sockel": []}
    for m in deckel:
        fam["Sockel"].append([("schwelle", m, t, 0) for t in range(m, -1, -schritt)])
        fam["Frist"].append([("frist", m, f * D) for f in FRISTEN])
        for s in sockel_werte:
            if s < m:
                fam["Frist mit Sockel"].append([("frist", m, f * D, s) for f in FRISTEN])
    return fam


def zelle(job):
    k, last, D = job
    t_start = time.time()
    lam = last * k
    n, W_dauer, P_dauer = K.passend_bemessen(k, lam, ZIEL, P_LEER)
    P_gemischt = K.gemischt(n, lam, ZIEL, P_LEER)[0]
    n_ab = ABSTIMMEN[D]
    lang = D >= 10.0
    n_pruef = LANG_FAKTOR * ABSTIMMEN[D] if lang else PRUEFEN_KURZ
    cache = {}

    def abstimmen(regel):
        if regel not in cache:
            res = [lauf(regel, lam, D, s, n_ab) for s in TUNE]
            cache[regel] = (float(np.mean([r[0] for r in res])), float(np.mean([r[1] for r in res])))
        return cache[regel]

    basis = abstimmen(("schwelle", n, n, 0))
    gewaehlt = {}
    for familie, folgen in kandidaten(k, n, D).items():
        gut = []
        for folge in folgen:
            for regel in folge:
                W, P = abstimmen(regel)
                if W <= 0.97 * ZIEL and P < basis[1] - 1e-9:
                    gut.append((P, regel))
                if W > 1.5 * ZIEL:
                    break
        gut = sorted(set(gut))[:KANDIDATEN_JE_FAMILIE]
        gewaehlt[familie] = gut
    # Dauerlösung als Bezug: gleiche Ankünfte wie die Regeln
    dauer = {s: lauf(("schwelle", n, n, 0), lam, D, s, n_pruef) for s in EVAL}
    ergebnis = {}
    for familie, gut in gewaehlt.items():
        abgelehnt, treffer = [], None
        for P_ab, regel in gut:
            lauf_werte = []                      # (Seed, Start, W, d)
            grund = None
            for s in EVAL:
                for start_name, anfang in (("alle_an", regel[1]), ("sockel", None)):
                    W, P = lauf(regel, lam, D, s, n_pruef, anfang)
                    lauf_werte.append((s, start_name, W, 100.0 * (1.0 - P / dauer[s][1]), P))
                    if W > 1.15 * ZIEL:
                        grund = "Wartevorgabe verletzt"
                        break
                if grund:
                    break
            if grund is None:
                Ws = np.array([x[2] for x in lauf_werte])
                ds = np.array([x[3] for x in lauf_werte])
                if Ws.mean() > ZIEL:
                    grund = "Wartevorgabe im Mittel verletzt"
                elif Ws.max() > MAX_UEBERSCHREITUNG * ZIEL:
                    grund = "Wartevorgabe in einem Lauf verletzt"
                elif ds.max() - ds.min() > MAX_SPREIZUNG:
                    grund = "zwei Zustände (Ersparnis streut zwischen Läufen)"
            if grund:
                abgelehnt.append(dict(regel=list(regel), grund=grund, abstimm_spart=100.0 * (1.0 - P_ab / basis[1]),
                                      W_laeufe=[round(x[2], 4) for x in lauf_werte], d_laeufe=[round(x[3], 2) for x in lauf_werte]))
                continue
            Ps = np.array([x[4] for x in lauf_werte])
            je_seed = [np.mean([x[3] for x in lauf_werte if x[0] == s]) for s in EVAL]
            treffer = dict(regel=list(regel), W=float(Ws.mean()), W_max=float(Ws.max()), spart_dauer=float(np.mean(je_seed)),
                           se=float(np.std(je_seed, ddof=1) / math.sqrt(len(je_seed))),
                           spart_dauer_start={nm: float(np.mean([x[3] for x in lauf_werte if x[1] == nm])) for nm in ("alle_an", "sockel")},
                           spart_gemischt=100.0 * (1.0 - float(Ps.mean()) / P_gemischt), abstimm_spart=100.0 * (1.0 - P_ab / basis[1]))
            break
        ergebnis[familie] = dict(gueltig=treffer, abgelehnt=abgelehnt, kandidaten=len(gut))
    # Sofort aus (für Vergleich, nur Wartezeit und Leistung)
    so = [lauf(("schwelle", k, 0, 0), lam, D, s, n_pruef) for s in EVAL]
    return dict(k=k, last=last, D=D, n=n, W_dauer=W_dauer, P_dauer=P_dauer, P_gemischt=P_gemischt, anfragen_pruef=n_pruef,
                anfragen_abstimm=n_ab, zufalls_seeds_abstimm=list(TUNE), zufalls_seeds_pruef=list(EVAL), lang=lang,
                dauer_sim=dict(W=float(np.mean([dauer[s][0] for s in EVAL])), P=float(np.mean([dauer[s][1] for s in EVAL]))),
                sofort_aus=dict(W=float(np.mean([x[0] for x in so])), P=float(np.mean([x[1] for x in so]))),
                familien=ergebnis, regeln_abgestimmt=len(cache), sekunden=round(time.time() - t_start))


def name(job):
    k, last, D = job
    return f"{k}_{last}_{D}.json"


def rechnen(zellen, zwischen):
    zwischen.mkdir(parents=True, exist_ok=True)
    offen = [z for z in zellen if not (zwischen / name(z)).exists()]
    t0 = time.time()
    with ProcessPoolExecutor(2) as ex:
        for erg in ex.map(zelle, offen):
            (zwischen / name((erg["k"], erg["last"], erg["D"]))).write_text(json.dumps(erg, ensure_ascii=False), encoding="utf-8")
            print(f"Zelle k={erg['k']} Last={erg['last']} D={erg['D']}: {erg['sekunden']} s", flush=True)
    print(f"{len(offen)} Zellen gerechnet, {time.time() - t0:.0f} s")


def sammeln(zwischen):
    zellen = [json.loads((zwischen / name(z)).read_text(encoding="utf-8")) for z in ZELLEN]
    daten = dict(meta=dict(beschreibung="Feste Anlaufzeit, Simulation; Wartevorgabe 0,1, Leerlaufleistung 0,6; Ersparnis in Prozent der Dauerlösung",
                           zellen=len(zellen)), zellen=zellen)
    DATEI.parent.mkdir(exist_ok=True)
    DATEI.write_text(json.dumps(daten, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(zellen)} Zellen -> {DATEI}")


def pruefen(proben=((10, 0.5, 1.0), (10, 0.3, 0.1))):
    """Simuliert die gespeicherte beste Regel zweier billiger Zellen mit frischen Zufalls-Seeds und vergleicht im Band (4 Standardfehler)."""
    daten = json.loads(DATEI.read_text(encoding="utf-8"))["zellen"]
    n_geprueft = 0
    for k, last, D in proben:
        z = next(c for c in daten if (c["k"], c["last"], c["D"]) == (k, last, D))
        gueltig = [f["gueltig"] for f in z["familien"].values() if f["gueltig"]]
        assert gueltig, (k, last, D)
        g = max(gueltig, key=lambda f: f["spart_dauer"])
        regel = tuple(g["regel"])
        d = []
        for s in (901, 902, 903, 904):
            Wr, Pr = lauf(regel, last * k, D, s, 150000)
            Wd, Pd = lauf(("schwelle", z["n"], z["n"], 0), last * k, D, s, 150000)
            d.append(100.0 * (1.0 - Pr / Pd))
        se = max(float(np.std(d, ddof=1) / math.sqrt(len(d))), 0.05)
        assert abs(np.mean(d) - g["spart_dauer"]) <= 4 * math.hypot(se, max(g["se"], 0.05)), (k, last, D, np.mean(d), g["spart_dauer"])
        n_geprueft += 1
    return n_geprueft


if __name__ == "__main__":
    args = sys.argv[1:]
    ordner = Path(args[args.index("--zwischen") + 1]) if "--zwischen" in args else WURZEL / "daten" / "_zwischen"
    if "--check" in args:
        print(f"{pruefen()} Zellen stimmen im Band mit {DATEI.name} überein")
    elif "--sammeln" in args:
        sammeln(ordner)
    else:
        zl = [tuple(float(x) if i else int(x) for i, x in enumerate(a.split(":"))) for a in args if ":" in a] or ZELLEN
        rechnen(zl, ordner)
        if zl == ZELLEN:
            sammeln(ordner)
