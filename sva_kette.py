"""Exakter Rechenweg für die M/M/k-Schlange mit Anlaufzeit (Matrix-geometrische Methode) und die Dauerlösungen nach Erlang C.

Herkunft: eigene Neuschreibung nach dem Quasi-Geburts-Sterbe-Prozess (Neuts), ohne Abschneiden der Schlange: Ab der Ebene m + 1 sind die
Blöcke gleich, die Schlange dort ist matrix-geometrisch (pi_{L+j} = pi_L R^j); darunter wird ebenenweise eliminiert.

Ebene = Zahl der Anfragen n, Phase = Zahl der betriebsbereiten Server s in [t, m]. Zeiten in Bearbeitungszeiten (Mittel 1, exponentiell),
Anlaufzeit exponentiell mit Mittel D (feste Anlaufzeit rechnet `sva_sim.py`). Leistung in Einheiten eines arbeitenden Servers:
arbeitend 1, im Anlauf 1, leer p_leer, aus 0.

Regeln (Tupel):
  ("schwelle", m, t, r)  Soll = min(m, max(t, n + r)): fehlende Server laufen an, überzählige leere gehen sofort aus.
                         m = Deckel, t = Sockel, r = Reserve. t = m: m Server laufen immer (Dauerlösung).
  ("frist", m, t, theta) Anlauf nur für wartende Anfragen (bis m Server); jeder leere Server oberhalb des Sockels t geht nach einer
                         exponentiellen Wartefrist (Rate theta) aus.
"""

import math

import numpy as np


def bloecke(n, lam, D, regel):
    """Übergangsblöcke der Ebene n: (A_auf, A_innen ohne Diagonale, A_ab); Zeilen = Phase auf Ebene n."""
    art, m, t = regel[0], regel[1], regel[2]
    S = m - t + 1
    s = np.arange(t, m + 1)
    auf = np.eye(S) * lam
    innen = np.zeros((S, S))
    ab = np.zeros((S, S))
    if art == "schwelle":
        r = regel[3]
        ziel = min(m, max(t, n + r))
        anlauf = np.maximum(0, ziel - s)
        danach = np.minimum(s, min(m, max(t, n - 1 + r))) if n > 0 else s
        aus = np.zeros(S)
    else:
        theta = regel[3]
        anlauf = np.maximum(0, min(m, n) - s)
        danach = s
        # jeder leere Server hat eine eigene Frist; sie wirkt, solange mehr als t Server eingeschaltet sind
        aus = np.where(s > t, theta * np.maximum(0, s - n), 0.0)
    arbeitend = np.minimum(n, s)
    i = np.arange(S)
    hoch = (i + 1 < S) & (anlauf > 0)                  # Anlauf fertig: eine Phase höher
    innen[i[hoch], i[hoch] + 1] += anlauf[hoch] / D
    runter = (i > 0) & (aus > 0)                       # Wartefrist abgelaufen: eine Phase tiefer
    innen[i[runter], i[runter] - 1] += aus[runter]
    if n > 0:                                          # Bedienende: Ebene n-1, Phase danach
        fertig = arbeitend > 0
        ab[i[fertig], danach[fertig] - t] += arbeitend[fertig]
    return auf, innen, ab


def _innen_voll(auf, innen, ab):
    """Block mit Diagonale: minus die Summe aller Ausgangsraten."""
    return innen - np.diag(auf.sum(1) + innen.sum(1) + ab.sum(1))


def _raten_matrix(lam, A1, A2):
    """Minimale nichtnegative Lösung R von A0 + R A1 + R^2 A2 = 0.

    Oberhalb der Ebene m ändern sich die Phasen nur nach oben (Anlauf fertig), die Bedienraten stehen auf der Diagonale von A2: R ist eine
    obere Dreiecksmatrix und wird Nebendiagonale für Nebendiagonale ohne Iteration berechnet."""
    S = A1.shape[0]
    sig = np.diag(A2).copy()            # Bedienrate je Phase (= s)
    aus = -np.diag(A1)                  # lam + Anlaufrate + Bedienrate
    a = np.diag(A1, 1).copy()           # Anlaufrate Phase j -> j+1
    R = np.zeros((S, S))
    pos = sig > 0
    wurzel = np.where(pos, 0.0, lam / aus)
    wurzel[pos] = (aus[pos] - np.sqrt(aus[pos] ** 2 - 4.0 * lam * sig[pos])) / (2.0 * sig[pos])
    R[np.arange(S), np.arange(S)] = wurzel
    for abstand in range(1, S):
        for i in range(S - abstand):
            j = i + abstand
            innen_summe = R[i, i + 1:j] @ R[i + 1:j, j]
            zaehler = R[i, j - 1] * a[j - 1] + sig[j] * innen_summe
            R[i, j] = zaehler / (aus[j] - sig[j] * (wurzel[i] + wurzel[j]))
    return R


def loese(lam, D, regel, p_leer=0.6):
    """Langzeitmittel einer Regel bei Ankunftsrate lam und mittlerer Anlaufzeit D.

    Rückgabe (Dict) oder None, wenn der Deckel die Last nicht bewältigt (m <= lam):
    W mittlere Wartezeit, EN mittlere Zahl der Anfragen im System, arbeitend, leer, anlaufend (mittlere Zahl Server), P Leistung,
    p_warten Anteil der Anfragen, die warten müssen."""
    m, t = regel[1], regel[2]
    if m <= lam:
        return None
    L = m + 1                       # ab hier ebenenunabhängig
    auf, innen, ab = bloecke(L + 1, lam, D, regel)
    A1 = _innen_voll(auf, innen, ab)
    S = auf.shape[0]
    R = _raten_matrix(lam, A1, ab)
    u, i_, d_ = bloecke(L, lam, D, regel)
    M = _innen_voll(u, i_, d_) + R @ ab
    ebenen_faktor = [None] * (L + 1)
    folge_M = M
    ab_folge = d_
    for n in range(L, 0, -1):
        u_vor, i_vor, d_vor = bloecke(n - 1, lam, D, regel)
        ebenen_faktor[n] = u_vor @ np.linalg.inv(-folge_M)
        if n - 1 > 0:
            folge_M = _innen_voll(u_vor, i_vor, d_vor) + ebenen_faktor[n] @ ab_folge
            ab_folge = d_vor
        else:
            folge_M = _innen_voll(u_vor, i_vor, np.zeros((S, S))) + ebenen_faktor[n] @ ab_folge
    A = np.vstack([folge_M.T, np.ones(S)])
    b = np.zeros(S + 1)
    b[-1] = 1.0
    pi0 = np.linalg.lstsq(A, b, rcond=None)[0]
    ebenen = [pi0]
    for n in range(1, L + 1):
        ebenen.append(ebenen[-1] @ ebenen_faktor[n])
    F = np.linalg.inv(np.eye(S) - R)
    rest0 = ebenen[L] @ F                       # Masse ab Ebene L
    rest1 = ebenen[L] @ (L * F + R @ F @ F)     # Summe n * Masse ab Ebene L
    gesamt = sum(x.sum() for x in ebenen[:L]) + rest0.sum()
    s = np.arange(t, m + 1)
    EN = sum(n * ebenen[n].sum() for n in range(L)) + rest1.sum()
    arbeitend = leer = anlaufend = wartet = 0.0
    for n in range(L + 1):
        v = ebenen[n] if n < L else rest0       # für n >= L > m hängen arbeitend/leer nicht mehr von n ab
        b_ = np.minimum(n, s)
        arbeitend += v @ b_
        leer += v @ (s - b_)
        if regel[0] == "schwelle":
            anlaufend += v @ np.maximum(0, min(m, max(t, n + regel[3])) - s)
        else:
            anlaufend += v @ np.maximum(0, min(m, n) - s)
        wartet += v[n >= s].sum()
    arbeitend, leer, anlaufend, EN, wartet = (x / gesamt for x in (arbeitend, leer, anlaufend, EN, wartet))
    return dict(W=EN / lam - 1.0, EN=EN, arbeitend=arbeitend, leer=leer, anlaufend=anlaufend,
                P=arbeitend + p_leer * leer + anlaufend, p_warten=wartet)


def erlang_c(n, a):
    """Wahrscheinlichkeit, dass eine Anfrage warten muss (M/M/n, Angebot a = Ankunftsrate mal mittlere Bearbeitungszeit < n)."""
    B = 1.0
    for i in range(1, n + 1):
        B = a * B / (i + a * B)
    return B / (1 - a / n * (1 - B))


def dauerlosung(n, lam, p_leer):
    """n Server laufen immer: (mittlere Wartezeit, Leistung); None, wenn n <= lam."""
    if n <= lam:
        return None
    return erlang_c(n, lam) / (n - lam), lam + p_leer * (n - lam)


def passend_bemessen(k, lam, W_ziel, p_leer):
    """Kleinste Serverzahl n <= k, deren Dauerbetrieb die Wartevorgabe hält: (n, W, P), sonst None."""
    for n in range(int(math.floor(lam)) + 1, k + 1):
        W, P = dauerlosung(n, lam, p_leer)
        if W <= W_ziel + 1e-12:
            return n, W, P
    return None


def gemischt(n, lam, W_ziel, p_leer):
    """Selten zwischen n-1 und n Servern wechseln, ohne auf die Schlange zu schauen, bis das Langzeitmittel der Wartezeit genau W_ziel ist.

    Grenzwert beliebig seltenen Wechsels. Rückgabe (Leistung, Anteil der Zeit mit n-1 Servern, Wartezeit mit n-1 Servern oder None)."""
    W1, P1 = dauerlosung(n, lam, p_leer)
    unten = dauerlosung(n - 1, lam, p_leer)
    if unten is None:
        return P1, 0.0, None
    W0, P0 = unten
    anteil = min(1.0, max(0.0, (W_ziel - W1) / (W0 - W1)))
    return (1 - anteil) * P1 + anteil * P0, anteil, W0
