"""Ereignissimulation der Server-Farm mit Anlaufzeit (für feste Anlaufzeit, Tagesgang und Messregel).

Herkunft: eigene Neuschreibung. Anders als die exakte Rechnung in `sva_kette.py` gibt es hier keine einzelnen Serverobjekte, sondern Zähler
für arbeitende, leere und anlaufende Server; die Wartezeit wird je Anfrage direkt als Beginn minus Ankunft gemessen (nicht über das Gesetz
von Little). Zufall über numpy `default_rng` mit festem Zufalls-Seed (Band-Tests, keine bitgleichen Ziffern: die Ziehung der Exponentialverteilung
verwendet die C-Bibliothek).

Regeln (Tupel):
  ("schwelle", m, t, r)  Soll = min(m, max(t, n + r)); überzählige leere Server gehen sofort aus.
  ("frist", m, frist[, sockel])
                         Anlauf nur für wartende Anfragen (bis m Server); ein leerer Server geht nach `frist` aus (fest oder exponentiell,
                         je nach `frist_art`), solange mehr als `sockel` Server an sind. Der zuletzt frei gewordene Server wird zuerst genommen.
  ("plan", folge, periode)
                         folge = [(Zeitpunkt, Serverzahl), ...] je Periode; zu jeder Zeit sollen so viele Server an sein
                         (überzählige gehen nach dem Bedienende aus).
  ("messen", fenster, takt, tabelle, zuschlag, start)
                         alle `takt` Zeiteinheiten die Last schätzen (Ankünfte im letzten Fenster) und tabelle[10 * Last] + zuschlag Server einschalten.
"""

import heapq
from bisect import bisect_right
from collections import deque

import numpy as np

UNENDLICH = float("inf")


def ankuenfte_konstant(lam, anzahl, rng):
    """Poisson-Ankünfte mit konstanter Rate: Zeitpunkte von `anzahl` Anfragen."""
    return np.cumsum(rng.exponential(1.0 / lam, anzahl))


def ankuenfte_periodisch(lam_hoch, lam_tief, halb, perioden, rng):
    """Periodisch: zuerst `halb` Zeiteinheiten Hochlast, dann `halb` Zeiteinheiten Schwachlast (Poisson, gleichmäßig verteilt in der Lage)."""
    teile = []
    for p in range(perioden):
        for j, lam in enumerate((lam_hoch, lam_tief)):
            start = (2 * p + j) * halb
            n = rng.poisson(lam * halb)
            teile.append(np.sort(rng.uniform(start, start + halb, n)))
    return np.concatenate(teile)


def lauf(regel, ank, D, seed, anlauf="fest", frist_art="fest", p_leer=0.6, einschwing=0.1, abbrechen=True, grenzen=None, anfang=None,
         profil=None, dauern=None):
    """Ein Lauf. Rückgabe (Dict): P Leistung, W mittlere Wartezeit, W_lage (je Lastlage), p_warten, L_lage, ggf. profil.

    anlauf: "fest" oder "exp" (exponentiell mit Mittel D); frist_art: "fest" oder "exp". einschwing: Anteil der Anfragen, die nicht gezählt werden
    (der Start ist leer). grenzen: Zeitpunkte, an denen die Lastlage wechselt (Lage 0 zuerst); dann wird je Lage ausgewertet.
    anfang: Zahl der Server, die zu Beginn an (und leer) sind; sonst der Sockel der Regel. profil: (Periode, Behälterbreite) für das mittlere
    Bild der eingeschalteten Server über eine Periode.
    dauern: Bearbeitungszeiten je Anfrage vorgeben (Handrechnung in den Tests); sonst exponentiell mit Mittel 1."""
    ank = ank.tolist() if hasattr(ank, "tolist") else list(ank)
    N = len(ank)
    rng = np.random.default_rng([seed, 7])
    dauer = rng.exponential(1.0, N).tolist() if dauern is None else list(dauern)
    puffer = []

    def expo():
        nonlocal puffer
        if not puffer:
            puffer = rng.exponential(1.0, 65536).tolist()
        return puffer.pop()

    art = regel[0]
    schlange = deque()
    belegt = []               # Heap der Fertigstellungszeiten
    anlaeufe = deque()        # fest: Fertigzeiten in Startreihenfolge; exp: nur die Anzahl zählt
    leer = deque()            # Zeitpunkt, seit dem der Server leer ist (rechts = zuletzt frei)
    m = t = r = 0
    frist = UNENDLICH
    sockel = 0
    plan = None
    naechster_plan = UNENDLICH
    naechste_messung = UNENDLICH
    soll_jetzt = 0
    if art == "schwelle":
        m, t, r = regel[1], regel[2], regel[3]
        start_an = min(m, max(t, r))
    elif art == "frist":
        m, frist = regel[1], regel[2]
        sockel = regel[3] if len(regel) > 3 else 0
        start_an = sockel
    elif art == "plan":
        plan, periode = regel[1], regel[2]
        soll_jetzt = plan[-1][1]
        for wann, n_ in plan:
            if wann <= 0:
                soll_jetzt = n_
        plan_ereignisse = [(wann, n_) for wann, n_ in plan if wann > 0]
        plan_index, plan_runde = 0, 0
        naechster_plan = plan_ereignisse[0][0] if plan_ereignisse else UNENDLICH
        start_an = soll_jetzt
    elif art == "messen":
        fenster, takt, tabelle, zuschlag = regel[1], regel[2], regel[3], regel[4]
        soll_jetzt = regel[5]
        start_an = soll_jetzt
        naechste_messung = takt
        juengste = deque()
    else:
        raise ValueError(art)
    if anfang is not None:
        start_an = anfang
    for _ in range(start_an):
        leer.append(0.0)

    t0 = ank[int(einschwing * N)]
    t_ende = ank[-1]
    jetzt = 0.0
    f_arbeit = f_leer = f_anlauf = 0.0
    warten = [0.0, 0.0]
    zaehler = [0, 0]
    gewartet = 0
    erste = int(np.searchsorted(ank, t0))
    kanten = [] if grenzen is None else [float(x) for x in grenzen]
    n_kante = 0
    flaeche = [0.0, 0.0]
    laenge = [0.0, 0.0]
    if profil is not None:
        p_periode, p_breite = profil
        n_beh = int(round(p_periode / p_breite))
        pr_an = np.zeros(n_beh)
        pr_anlauf = np.zeros(n_beh)
        pr_zeit = np.zeros(n_beh)

    def buche(j, start):
        nonlocal gewartet
        if j < erste:
            return
        ph = 0 if grenzen is None else bisect_right(kanten, ank[j]) % 2
        warten[ph] += start - ank[j]
        zaehler[ph] += 1
        if start > ank[j]:
            gewartet += 1

    def beginne(j, jetzt_):
        heapq.heappush(belegt, jetzt_ + dauer[j])
        buche(j, jetzt_)

    def ziel(n_sys):
        if art == "schwelle":
            x = n_sys + r
            if x < t:
                x = t
            return m if x > m else x
        return soll_jetzt

    def regeln(jetzt_):
        n_sys = len(belegt) + len(schlange)
        an = len(belegt) + len(leer)
        if art == "frist":
            brauche = min(m, n_sys) - an
        else:
            z = ziel(n_sys)
            while an > z and leer:
                leer.popleft()
                an -= 1
            brauche = z - an
        if brauche < 0:
            brauche = 0
        habe = len(anlaeufe)
        while habe < brauche:
            anlaeufe.append(jetzt_ + D)
            habe += 1
        if abbrechen:
            while habe > brauche:
                anlaeufe.pop()
                habe -= 1

    i = 0
    while i < N or schlange or belegt:
        t_a = ank[i] if i < N else UNENDLICH
        t_d = belegt[0] if belegt else UNENDLICH
        if anlaeufe:
            t_s = anlaeufe[0] if anlauf == "fest" else jetzt + expo() * D / len(anlaeufe)
        else:
            t_s = UNENDLICH
        t_aus = UNENDLICH
        if art == "frist" and leer and len(belegt) + len(leer) > sockel:
            if frist_art == "fest":
                t_aus = max(jetzt, leer[0] + frist)
            else:
                t_aus = jetzt + expo() * frist / len(leer)
        t_neu = min(t_a, t_d, t_s, t_aus, naechster_plan if i < N else UNENDLICH, naechste_messung if i < N else UNENDLICH)
        if t_neu == UNENDLICH:
            break
        lo = jetzt if jetzt > t0 else t0
        hi = t_neu if t_neu < t_ende else t_ende
        if hi > lo:
            dt = hi - lo
            f_arbeit += dt * len(belegt)
            f_leer += dt * len(leer)
            f_anlauf += dt * len(anlaeufe)
            if kanten:
                while n_kante < len(kanten) and kanten[n_kante] <= jetzt:
                    n_kante += 1
                ph = n_kante % 2
                flaeche[ph] += dt * (len(belegt) + len(schlange))
                laenge[ph] += dt
            if profil is not None:
                b = int(((lo + hi) * 0.5 % p_periode) / p_breite)
                pr_an[b] += dt * (len(belegt) + len(leer))
                pr_anlauf[b] += dt * len(anlaeufe)
                pr_zeit[b] += dt
        jetzt = t_neu
        if jetzt >= t_ende and i >= N and not schlange and not belegt:
            break
        if t_neu == t_a:
            if art == "messen":
                juengste.append(jetzt)
            if leer:
                leer.pop()
                beginne(i, jetzt)
            else:
                schlange.append(i)
            i += 1
            regeln(jetzt)
        elif t_neu == t_d:
            heapq.heappop(belegt)
            if schlange:
                beginne(schlange.popleft(), jetzt)
            else:
                leer.append(jetzt)
            regeln(jetzt)
        elif t_neu == t_s:
            anlaeufe.popleft()
            if schlange:
                beginne(schlange.popleft(), jetzt)
            else:
                leer.append(jetzt)
            regeln(jetzt)
        elif t_neu == t_aus:
            leer.popleft()
        elif t_neu == naechster_plan:
            soll_jetzt = plan_ereignisse[plan_index][1]
            plan_index += 1
            if plan_index == len(plan_ereignisse):
                plan_index = 0
                plan_runde += 1
            naechster_plan = plan_runde * periode + plan_ereignisse[plan_index][0]
            regeln(jetzt)
        else:
            while juengste and juengste[0] < jetzt - fenster:
                juengste.popleft()
            rate = len(juengste) / min(fenster, jetzt)
            soll_jetzt = tabelle[min(len(tabelle) - 1, int(rate * 10 + 0.5))] + zuschlag
            naechste_messung += takt
            regeln(jetzt)

    spanne = t_ende - t0
    gesamt = zaehler[0] + zaehler[1]
    erg = dict(P=(f_arbeit + p_leer * f_leer + f_anlauf) / spanne,
               W=(warten[0] + warten[1]) / gesamt,
               W_lage=[warten[j] / zaehler[j] if zaehler[j] else float("nan") for j in (0, 1)],
               arbeitend=f_arbeit / spanne, p_warten=gewartet / gesamt,
               L_lage=[flaeche[j] / laenge[j] if laenge[j] else float("nan") for j in (0, 1)])
    if profil is not None:
        zeit = np.where(pr_zeit > 0, pr_zeit, 1.0)
        erg["profil"] = dict(an=(pr_an / zeit).tolist(), anlauf=(pr_anlauf / zeit).tolist())
    return erg


def messtabelle(k, W_ziel, p_leer, passend):
    """Tabelle der Messregel: Index x = 10 mal geschätzte Last, Wert = passend bemessene Serverzahl (höchstens k).

    `passend(k, lam, W_ziel, p_leer)` liefert (n, W, P) oder None (Last zu hoch: dann alle k Server)."""
    tab = [0]
    for x in range(1, 10 * k):
        erg = passend(k, max(0.1, x / 10), W_ziel, p_leer)
        tab.append(erg[0] if erg else k)
    return tab
