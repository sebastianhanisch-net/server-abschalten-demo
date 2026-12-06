"""Wie selten muss man zwischen n-1 und n Servern wechseln, damit „gemischt“ erreicht wird? Schreibt `daten/mischen.json`.

Der Betreiber wechselt, ohne auf die Schlange zu schauen: im Abschnitt A sollen n-1 Server an sein, im Abschnitt B n Server. Die Dauern der Abschnitte
sind exponentiell mit Mittel a mal Z bzw. (1-a) mal Z (Z = mittlere Zykluslänge in Bearbeitungszeiten). Anlaufzeit exponentiell mit Mittel D, Anlauf
kostet volle Leistung, Leerlaufleistung 0,6, Wartevorgabe 0,1. Der Anteil a wird so gewählt (Bisektion), dass das Langzeitmittel der Wartezeit genau die
Vorgabe ist. Rechenweg: die gemeinsame Markov-Kette aus Abschnitt, Zahl der Anfragen (bis 700) und Zustand des n-ten Servers, dünn besetzt gelöst.
Ausgabe je Zelle: Ersparnis gegen die Dauerlösung mit n Servern für Z = 1e2 bis 1e5, der Grenzwert beliebig seltenen Wechsels und die beste Schaltregel
(aus `daten/karte.json`). Aufruf: `python tools/sva_make_mischen.py`, `--check` rechnet zwei Zellen neu."""

import json
import sys
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.sparse.linalg import spsolve

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

import sva_kette as K  # noqa: E402

DATEI = WURZEL / "daten" / "mischen.json"
ZIEL, P_LEER, N = 0.1, 0.6, 700
ZELLEN = [(5, 0.3), (5, 0.5), (10, 0.3), (10, 0.5), (10, 0.7), (30, 0.5), (30, 0.7)]
DS = (1.0, 10.0, 100.0)
ZYKLEN = (1e2, 1e3, 1e4, 1e5)


def kette(lam, n, D, a, Z):
    """(mittlere Wartezeit, mittlere Leistung) des Wechselbetriebs."""
    raten = (1.0 / (a * Z), 1.0 / ((1 - a) * Z))      # Verlassen von Abschnitt A bzw. B

    def idx(modus, q, hoch):
        return (modus * (N + 1) + q) * 2 + hoch

    groesse = 2 * (N + 1) * 2
    zeilen, spalten, werte = [], [], []

    def kante(i, j, r):
        zeilen.append(i)
        spalten.append(j)
        werte.append(r)

    leistung = np.zeros(groesse)
    anfragen = np.zeros(groesse)
    for modus in (0, 1):
        for q in range(N + 1):
            for hoch in (0, 1):
                i = idx(modus, q, hoch)
                s = n - 1 + hoch
                arbeitend = min(q, s)
                anfragen[i] = q
                leistung[i] = arbeitend + P_LEER * (s - arbeitend) + (1.0 if modus == 1 and hoch == 0 else 0.0)
                if q < N:
                    kante(i, idx(modus, q + 1, hoch), lam)
                if arbeitend:
                    neu = hoch
                    if modus == 0 and hoch == 1 and q - 1 < n:
                        neu = 0
                    kante(i, idx(modus, q - 1, neu), arbeitend)
                if modus == 1 and hoch == 0:
                    kante(i, idx(1, q, 1), 1.0 / D)
                anderer = 1 - modus
                neu = hoch
                if anderer == 0 and hoch == 1 and q < n:
                    neu = 0
                kante(i, idx(anderer, q, neu), raten[modus])
    G = sparse.csr_matrix((werte, (zeilen, spalten)), shape=(groesse, groesse))
    Q = (G - sparse.diags(np.asarray(G.sum(1)).ravel())).T.tocsr()
    # Bilanzgleichung des Zustands 0 durch die Normierung ersetzen
    behalte = np.ones(groesse)
    behalte[0] = 0.0
    Q = sparse.diags(behalte) @ Q + sparse.csr_matrix(([1.0], ([0], [0])), shape=(groesse, groesse))
    rhs = np.zeros(groesse)
    rhs[0] = 1.0
    pi = spsolve(Q.tocsc(), rhs)
    pi /= pi.sum()
    assert pi[anfragen > 0.9 * N].sum() < 1e-8, "Abschneidung der Schlange zu klein"
    return float(pi @ anfragen) / lam - 1.0, float(pi @ leistung)


def zelle(k, last, D):
    lam = last * k
    n, _, P_dauer = K.passend_bemessen(k, lam, ZIEL, P_LEER)
    P_grenz, anteil_grenz, _ = K.gemischt(n, lam, ZIEL, P_LEER)
    reihe = []
    for Z in ZYKLEN:
        lo, hi = 1e-4, 0.999
        for _ in range(40):
            mitte = 0.5 * (lo + hi)
            if kette(lam, n, D, mitte, Z)[0] > ZIEL:
                hi = mitte
            else:
                lo = mitte
        W, P = kette(lam, n, D, lo, Z)
        reihe.append(dict(Z=Z, spart=100.0 * (1.0 - P / P_dauer), anteil_unten=lo, W=W))
    return dict(k=k, last=last, D=D, n=n, reihe=reihe, grenzwert=100.0 * (1.0 - P_grenz / P_dauer), anteil_grenz=anteil_grenz)


def rechnen():
    karte = json.loads((WURZEL / "daten" / "karte.json").read_text(encoding="utf-8"))
    sp = karte["spalten"]
    idx = {(f[0], f[1], f[2], f[3], f[4]): dict(zip(sp, f)) for f in karte["faelle"]}
    zeilen = []
    for k, last in ZELLEN:
        for D in DS:
            z = zelle(k, last, D)
            f = idx[(k, last, D, ZIEL, P_LEER)]
            z["beste_regel"] = 100.0 * (1.0 - f["P_beste"] / f["P_dauer"])
            zeilen.append(z)
            print(k, last, D, [round(r["spart"], 2) for r in z["reihe"]], round(z["grenzwert"], 2), flush=True)
    DATEI.write_text(json.dumps(dict(meta=dict(W_ziel=ZIEL, p_leer=P_LEER, abschneidung=N), zeilen=zeilen), ensure_ascii=False,
                                separators=(",", ":")), encoding="utf-8")
    print(f"{len(zeilen)} Zellen -> {DATEI}")


def pruefen():
    zeilen = json.loads(DATEI.read_text(encoding="utf-8"))["zeilen"]
    n = 0
    for k, last, D in ((5, 0.5, 10.0), (10, 0.3, 100.0)):
        alt = next(z for z in zeilen if (z["k"], z["last"], z["D"]) == (k, last, D))
        neu = zelle(k, last, D)
        for a, b in zip(neu["reihe"], alt["reihe"]):
            assert abs(a["spart"] - b["spart"]) < 1e-6, (k, last, D, a, b)
        n += 1
    return n


if __name__ == "__main__":
    if "--check" in sys.argv:
        print(f"{pruefen()} Zellen stimmen mit {DATEI.name} überein")
    else:
        rechnen()
