"""Orakel: untere Schranke durch ein lineares Programm (scipy `linprog`), kleine Serverzahl.

Das Programm kennt alle Regeln, die Zahl der Anfragen n und die Zahl der eingeschalteten Server s sehen und Anläufe starten oder leere Server ausschalten
dürfen (auch zufällige). Variablen je Zustand (n, s): x Zeitanteil, f Fluss „ein Anlauf wird fertig“ (0 <= f <= (k-s) x / D), g Fluss „ein leerer Server
wird ausgeschaltet“ (nur s > n). Leistung = Summe x (arbeitend + p leer) + D Summe f; Nebenbedingung: mittlere Zahl der Anfragen <= lam (1 + W*).
Abgewiesene Ankünfte an der Grenze N kosten 100 und halten die Schranke gültig. Keine Regel der App darf darunter liegen."""

import numpy as np
import pytest
from scipy import sparse
from scipy.optimize import linprog

import sva_kette as K
import sva_regeln as R

P_LEER = 0.6


def schranke(k, lam, D, W_ziel, N=60):
    S = k + 1
    nn = np.repeat(np.arange(N + 1), S)
    ss = np.tile(np.arange(S), N + 1)
    M = nn.size
    ids = np.arange(M)
    busy = np.minimum(nn, ss)
    zeilen, spalten, werte = [], [], []

    def eintrag(maske, zeile, spalte, wert):
        zeilen.append(zeile[maske])
        spalten.append(spalte[maske])
        werte.append(np.broadcast_to(wert, M)[maske].astype(float))

    hoch = nn < N
    eintrag(hoch, ids, ids, -lam)
    eintrag(hoch, ids + S, ids, lam)
    runter = busy > 0
    eintrag(runter, ids, ids, -busy)
    eintrag(runter, ids - S, ids, busy)
    anlauf = ss < k
    eintrag(anlauf, ids, M + ids, -1.0)
    eintrag(anlauf, ids + 1, M + ids, 1.0)
    aus = ss > nn
    eintrag(aus, ids, 2 * M + ids, -1.0)
    eintrag(aus, ids - 1, 2 * M + ids, 1.0)
    eintrag(np.ones(M, bool), np.full(M, M), ids, 1.0)
    A_eq = sparse.csr_matrix((np.concatenate(werte), (np.concatenate(zeilen), np.concatenate(spalten))), shape=(M + 1, 3 * M))
    b_eq = np.zeros(M + 1)
    b_eq[M] = 1.0
    A_ub = sparse.csr_matrix((np.concatenate([np.ones(M), -(k - ss) / D, nn.astype(float)]),
                              (np.concatenate([ids, ids, np.full(M, M)]), np.concatenate([M + ids, ids, ids]))), shape=(M + 1, 3 * M))
    b_ub = np.zeros(M + 1)
    b_ub[M] = lam * (1 + W_ziel)
    kosten = np.concatenate([busy + P_LEER * np.maximum(0, ss - nn) + 100.0 * lam * (nn == N), np.full(M, D), np.zeros(M)])
    obere = np.concatenate([np.full(M, np.inf), np.where(anlauf, np.inf, 0.0), np.where(aus, np.inf, 0.0)])
    res = linprog(kosten, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq, bounds=np.column_stack([np.zeros(3 * M), obere]), method="highs")
    assert res.status == 0, res.message
    x = res.x[:M]
    assert x[nn > 0.8 * N].sum() < 1e-6                         # die Grenze N wird praktisch nie erreicht: die Strafe verfälscht nichts
    return float(x @ (busy + P_LEER * np.maximum(0, ss - nn)) + D * res.x[M:2 * M].sum())


@pytest.mark.parametrize("k,last,D", [(4, 0.3, 1.0), (4, 0.5, 10.0), (5, 0.4, 0.3), (5, 0.5, 100.0)])
def test_keine_regel_liegt_unter_der_linearen_schranke(k, last, D):
    lam = round(k * last, 9)
    unten = schranke(k, lam, D, 0.1)
    assert unten >= lam - 1e-7                                   # jede Regel braucht mindestens die arbeitenden Server
    for z in R.zelle(k, lam, D, 0.1, abbrechen=False):
        if z.W <= 0.1 + 1e-9:
            assert z.leistung(P_LEER) >= unten - 1e-7, z.regel
    P_dauer = K.passend_bemessen(k, lam, 0.1, P_LEER)[2]
    assert unten <= P_dauer + 1e-9                               # die Dauerlösung ist eine zulässige Regel
