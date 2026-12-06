"""Verdikte (reine Funktionen: Art und Text) und Kennzahlen. Jede Zahl im Text kommt aus dem übergebenen Ergebnis."""

import sva_constants as C

MINUS = "−"


def zahl(x, stellen=1):
    """Deutsche Schreibweise: Dezimalkomma, echtes Minuszeichen."""
    s = f"{x:.{stellen}f}"
    if s.startswith("-"):
        s = s[1:] if float(s) == 0.0 else MINUS + s[1:]      # „−0,0“ gibt es nicht
    return s.replace(".", ",")


def prozent(x, stellen=1):
    return f"{zahl(x, stellen)} %"


def ersparnis_text(x, stellen=1):
    """Ersparnis als Prozentzahl; Unterschiede unter 0,5 % heißen „praktisch gleich“ (Setzung der App)."""
    if abs(x) < C.UNTERSCHIED_GLEICH:
        return f"praktisch gleich ({prozent(x, stellen)})"
    return prozent(x, stellen)


def _anlauf(D):
    return zahl(D, 1) if D < 1 else zahl(D, 0 if float(D).is_integer() else 1)


# --- Reiter A: Womit vergleichen? -----------------------------------------------------------------------------------------------------------

def verdict_sofort_aus(k, last, D, p_leer, W_ziel, P_aus, W_aus, P_alle):
    """Kernfrage 1: Spart sofortiges Abschalten Strom? Art: success (weniger Strom, Vorgabe gehalten), sonst warning."""
    mehr = P_aus > P_alle
    gehalten = W_aus <= W_ziel
    kopf = (f"Bei {k} Servern, Auslastung {zahl(last)}, Anlaufzeit {_anlauf(D)} (zufällig) und Leerlauf {zahl(p_leer)} braucht sofortiges Abschalten "
            f"**{zahl(P_aus, 2)}** Server-Einheiten, {'mehr' if mehr else 'weniger'} als alle an (**{zahl(P_alle, 2)}**), und die mittlere Wartezeit "
            f"ist **{zahl(W_aus, 2)}** bei einer Vorgabe von {zahl(W_ziel, 2)}.")
    if mehr:
        return "warning", kopf + " Das Abschalten kostet hier Strom und Wartezeit."
    if not gehalten:
        return "warning", kopf + " Es spart Strom, verletzt aber die Wartevorgabe."
    return "success", kopf + " Es spart Strom und hält die Wartevorgabe."


def verdict_gegner(v, k):
    """Kernfrage 2: Wie viel spart die beste Schaltregel, und gegen wen? `v` ist das Ergebnis von `sva_regeln.vergleich`."""
    teil = (f"Dieselbe Regel spart **{ersparnis_text(v['spart_alle'])}** gegen alle an, **{ersparnis_text(v['spart_dauer'])}** gegen die passend "
            f"bemessene Lösung ({v['n']} Server) und **{ersparnis_text(v['spart_gemischt'])}** gegen gemischt; mehr als "
            f"{prozent(v['obergrenze'])} kann keine Regel gegen passend bemessen sparen.")
    extra = []
    if v["spart_gemischt"] < -C.UNTERSCHIED_GLEICH:
        extra.append("Gemischt ist hier sparsamer als jede geprüfte Schaltregel.")
    if v["n"] == k:
        extra.append("Alle an ist hier schon die passende Zahl.")
    art = "success" if v["spart_dauer"] >= C.SCHWELLE_LOHNT else "info"
    return art, " ".join([teil] + extra)


def nicht_erreichbar_text(k, last, W_ziel):
    return (f"Mit {k} Servern bei Auslastung {zahl(last)} ist die Wartevorgabe {zahl(W_ziel, 2)} nicht erreichbar, auch wenn alle Server laufen. "
            "Dann gibt es nichts zu vergleichen: Die App zeigt keine Zahl.")


# --- Reiter B: Wann lohnt Schalten? ---------------------------------------------------------------------------------------------------------

def zaehle_karte(werte, ds):
    """`werte`: {(D, Last): Ersparnis oder None}. Rückgabe (Felder mit Wert, Felder über der Schwelle, größte Anlaufzeit unter diesen)."""
    gueltig = {key: x for key, x in werte.items() if x is not None}
    ueber = [key for key, x in gueltig.items() if x > C.SCHWELLE_LOHNT]
    return len(gueltig), len(ueber), (max(D for D, _ in ueber) if ueber else None)


def verdict_karte(gegner, k, werte, ds):
    n, n_ueber, d_max = zaehle_karte(werte, ds)
    if n_ueber == 0:
        return "info", f"Gegen {gegner} spart die beste Regel bei {k} Servern in keinem von {n} Feldern mehr als 1 %."
    text = f"Gegen {gegner} spart die beste Regel bei {k} Servern in {n_ueber} von {n} Feldern mehr als 1 %"
    text += f"; alle liegen bei Anlaufzeit ≤ {_anlauf(d_max)}." if d_max < max(ds) else "."
    return "success", text


def beste_fest(zelle):
    """Gültige Regel mit der größten Ersparnis über die Familien: (Familie, Treffer) oder None."""
    ok = [(fam, f["gueltig"]) for fam, f in zelle["familien"].items() if f["gueltig"]]
    return max(ok, key=lambda x: x[1]["spart_dauer"]) if ok else None


def verdict_fest(zelle, spart_zufaellig):
    """E4: Mit fester statt zufälliger Anlaufzeit. `spart_zufaellig`: Ersparnis der besten Regel gegen passend bemessen bei zufälliger Anlaufzeit."""
    D = _anlauf(zelle["D"])
    b = beste_fest(zelle)
    abgelehnt = sum(len(f["abgelehnt"]) for f in zelle["familien"].values())
    if b is None:
        extra = f" ({abgelehnt} geprüfte Einstellungen wurden verworfen)" if abgelehnt else ""
        return "info", (f"Mit fester Anlaufzeit {D} hält keine geprüfte Schaltregel die Wartevorgabe und spart gegen passend bemessen zugleich{extra}; "
                        f"mit zufälliger Anlaufzeit sind es {prozent(spart_zufaellig)}.")
    fam, t = b
    return "success" if t["spart_dauer"] >= C.SCHWELLE_LOHNT else "info", (
        f"Mit fester Anlaufzeit {D} spart die beste gültige Regel ({fam}) **{zahl(t['spart_dauer'])} ± {zahl(t['se'], 2)} %** gegen passend bemessen "
        f"statt {prozent(spart_zufaellig)} mit zufälliger.")


# --- Reiter C: Last unbekannt --------------------------------------------------------------------------------------------------------------

def verdict_last(z):
    """E5: `z` ist eine Zeile aus last.json."""
    s = z["spanne"]
    frist, mess = z["frist"], z["mess"]
    if frist is None:
        return "warning", (f"Bei Anlaufzeit {_anlauf(z['D'])} hält keine geprüfte Wartefrist-Einstellung die Vorgabe bei jeder Last der Spanne ±{s} %; "
                           f"es bleibt die auf die größte Last bemessene Lösung ({zahl(z['P_passend'], 2)}).")
    a = 100.0 * (1.0 - frist["P"] / z["P_passend"])
    b = 100.0 * (1.0 - frist["P"] / z["P_gemischt"])
    text = (f"Ist die Last nur auf ±{s} % bekannt (aber über lange Zeit konstant), spart die Wartefrist **{ersparnis_text(a)}** gegen die auf die "
            f"größte Last bemessene Lösung und **{ersparnis_text(b)}** gegen deren gemischte Variante.")
    if mess is not None:
        text += (f" Wer die Last aus den letzten {zahl(mess['fenster'], 0)} Bearbeitungszeiten schätzt, braucht {zahl(mess['P'], 2)} statt "
                 f"{zahl(frist['P'], 2)}.")
    else:
        text += " Eine Messregel hielt die Vorgabe in dieser Zelle nicht."
    return ("success" if a >= C.SCHWELLE_LOHNT else "info"), text


# --- Reiter D: Tag und Nacht ---------------------------------------------------------------------------------------------------------------

def verdict_tag(z):
    """E6: `z` ist eine Zeile aus tag.json."""
    fam = z["familien"]
    plan = fam["Fahrplan mit Vorlauf"]["treffer"]
    zust = fam["Zustandsregel"]["treffer"]
    D = _anlauf(z["D"])
    a = zahl(plan["spart_dauer"]) + " %" if plan else "keine gültige Einstellung"
    if zust:
        b = f"{zahl(zust['spart_dauer'])} %" + ("" if zust["haelt"] else " und verletzt die Vorgabe")
    else:
        b = "0,0 % (keine geprüfte Zustandsregel hält die Vorgabe unter der Dauerlösung)"
    return "success" if plan and plan["spart_dauer"] >= C.SCHWELLE_LOHNT else "info", (
        f"Der Fahrplan mit {D} Bearbeitungszeiten Vorlauf spart **{a}** gegen die Tageslösung; die beste Zustandsregel {b}. "
        "Das setzt voraus, dass Beginn und Last jeder Lage bekannt sind.")


def regel_text(regel, exakt=False):
    """Lesbarer Name einer Regel. exakt=True: Wartefrist als Rate (Rechnung), sonst als feste Frist in Bearbeitungszeiten (Simulation)."""
    art = regel[0]
    if art == "plan":
        vor = f", Vorlauf {zahl(regel[3], 0)}" if regel[3] else ", ohne Vorlauf"
        return f"Fahrplan mit {regel[1]} Servern am Tag und {regel[2]} nachts{vor}"
    if art == "schwelle":
        return f"Dauerlösung mit {regel[1]} Servern" if regel[1] == regel[2] else f"Sockel {regel[2]} mit Deckel {regel[1]}"
    frist = 1.0 / regel[3] if exakt else regel[2]
    sockel = regel[2] if exakt else (regel[3] if len(regel) > 3 else 0)
    fristtext = f"Wartefrist {zahl(frist, 1 if frist < 100 else 0)}"
    return f"{fristtext} mit Sockel {sockel} (Deckel {regel[1]})" if sockel else f"{fristtext} (Deckel {regel[1]})"
