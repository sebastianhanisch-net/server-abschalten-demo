"""Regelsuche und Gegner: Welche Schaltregel spart wie viel, und gegen wen?

Herkunft: eigene Neuschreibung. Die Suche kürzt ab, sobald die mittlere Wartezeit die Vorgabe überschreitet (die Wartezeit fällt mit dem
Sockel und steigt mit der Fristrate; `tests/test_oracle_suche.py` zählt auf kleinen Serverzahlen alles ohne Abbruch auf und vergleicht).

Regelmenge: Dauerlösung mit m Servern (Sockel = Deckel), Sockel mit Deckel (Soll = min(Deckel, max(Sockel, Anfragen))), Wartefrist ohne Sockel
(Deckel m) und Wartefrist mit Sockel (Deckel k). „Beste Regel“ heißt die sparsamste Einstellung dieser Menge, die die Wartevorgabe hält;
das ist nicht das Optimum über alle Regeln."""

import math
from dataclasses import dataclass

import numpy as np

import sva_kette as K

FRISTRATEN = tuple(float(x) for x in np.logspace(-4, 3, 36))   # Rate theta der exponentiellen Wartefrist
SOCKEL_ABSTAND = 10                                            # Wartefrist mit Sockel: Sockel in Schritten von max(1, k // 10)


@dataclass(frozen=True)
class Zeile:
    """Eine geprüfte Einstellung: Regel und ihre Langzeitmittel (die Leistung folgt aus p_leer, ohne neue Rechnung)."""
    regel: tuple
    W: float
    arbeitend: float
    leer: float
    anlaufend: float

    def leistung(self, p_leer):
        return self.arbeitend + p_leer * self.leer + self.anlaufend


def familie(regel):
    """Dauer (Sockel = Deckel), Sockel (mit Deckel), Frist (ohne Sockel) oder Frist mit Sockel."""
    if regel[0] == "frist":
        return "Frist mit Sockel" if regel[2] > 0 else "Frist"
    return "Dauer" if regel[1] == regel[2] else "Sockel"


def _zeile(lam, D, regel):
    e = K.loese(lam, D, regel)
    return Zeile(regel, float(e["W"]), float(e["arbeitend"]), float(e["leer"]), float(e["anlaufend"]))


def zelle(k, lam, D, W_max, abbrechen=True):
    """Alle geprüften Einstellungen mit Wartezeit bis W_max (Tupel von Zeile).

    abbrechen=False zählt ohne Abkürzung auf (nur für Gegenproben mit kleinem k): dann werden alle Einstellungen bis zum Rand berechnet."""
    zeilen = []

    def hinzu(regel):
        z = _zeile(lam, D, regel)
        zeilen.append(z)
        return z

    for m in range(int(math.floor(lam)) + 1, k + 1):
        for t in range(m, -1, -1):                 # t = m ist die Dauerlösung mit m Servern
            if hinzu(("schwelle", m, t, 0)).W > W_max and abbrechen:
                break
        for theta in FRISTRATEN:
            if hinzu(("frist", m, 0, theta)).W > W_max and abbrechen:
                break
    schritt = max(1, k // SOCKEL_ABSTAND)
    for t in range(schritt, k, schritt):
        for theta in FRISTRATEN:
            if hinzu(("frist", k, t, theta)).W > W_max and abbrechen:
                break
    return tuple(zeilen)


def sofort_aus(k, lam, D, p_leer):
    """Jeder leere Server geht sofort aus, Anlauf bei Bedarf: Dict wie `K.loese` plus Leistung."""
    e = K.loese(lam, D, ("schwelle", k, 0, 0), p_leer)
    return dict(P=float(e["P"]), W=float(e["W"]))


def beste_regel(zeilen, W_ziel, p_leer):
    """Sparsamste Zeile mit W <= W_ziel: (Leistung, Zeile) oder None."""
    ok = [(z.leistung(p_leer), i) for i, z in enumerate(zeilen) if z.W <= W_ziel + 1e-9]
    if not ok:
        return None
    P, i = min(ok)
    return P, zeilen[i]


def vergleich(k, lam, D, W_ziel, p_leer, zeilen):
    """Alle Gegner und die beste Regel für eine Einstellung; None, wenn die Vorgabe mit k Servern nicht erreichbar ist.

    Ersparnisse in Prozent des jeweiligen Gegners (Gegner im Nenner). Alle Leistungen in Einheiten eines arbeitenden Servers."""
    st = K.passend_bemessen(k, lam, W_ziel, p_leer)
    if st is None:
        return None
    n, W_st, P_st = st
    P_mix, anteil, W_unten = K.gemischt(n, lam, W_ziel, p_leer)
    P_alle = lam + p_leer * (k - lam)
    P_best, z = beste_regel(zeilen, W_ziel, p_leer)
    P_best = min(P_best, P_st)               # die Dauerlösung mit n Servern gehört immer zur Menge
    so = sofort_aus(k, lam, D, p_leer)
    return dict(n=n, W_dauer=W_st, P_dauer=P_st, P_gemischt=P_mix, anteil_unten=anteil, W_unten=W_unten, P_alle=P_alle, W_alle=K.dauerlosung(k, lam, p_leer)[0],
                P_beste=P_best, regel=z.regel, W_beste=z.W, P_sofort=so["P"], W_sofort=so["W"],
                obergrenze=100.0 * (1.0 - lam / P_st),
                spart_alle=ersparnis(P_best, P_alle), spart_dauer=ersparnis(P_best, P_st), spart_gemischt=ersparnis(P_best, P_mix))


def ersparnis(P, P_gegner):
    """Ersparnis in Prozent des Gegners: positiv = die Regel braucht weniger Leistung als der Gegner."""
    return 100.0 * (1.0 - P / P_gegner)


def wechselregel_text(regel):
    """Lesbare Beschreibung einer Regel für Tabellen und Verdikte."""
    art, m, t = regel[0], regel[1], regel[2]
    if art == "schwelle":
        if m == t:
            return f"Dauerlösung mit {m} Servern"
        return f"Sockel {t} mit Deckel {m}"
    mittel = 1.0 / regel[3]
    if t > 0:
        return f"Wartefrist {mittel:.3g} mit Sockel {t} (Deckel {m})"
    return f"Wartefrist {mittel:.3g} (Deckel {m})"
