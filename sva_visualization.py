"""Plotly-Abbildungen (alle Achsen fest: `fixedrange`, damit Touch-Scrollen nicht am Diagramm hängen bleibt)."""

import math

import plotly.graph_objects as go

import sva_constants as C
import sva_regeln as R

MINUS = "−"


def _fest(fig, x_titel, y_titel, hoehe=380, legende=True):
    fig.update_layout(height=hoehe, margin=dict(l=50, r=20, t=30, b=50), showlegend=legende,
                      legend=dict(orientation="h", y=-0.25, x=0), xaxis_title=x_titel, yaxis_title=y_titel)
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _prozent_text(x):
    s = f"{x:.1f}".replace(".", ",")
    return (MINUS + s[1:] if s.startswith("-") else s) + " %"


def kante(zeilen, p_leer, art):
    """Nicht dominierte Punkte (W aufsteigend, Leistung strikt fallend) einer Familie: [(W, P)]."""
    pts = sorted((z.W, z.leistung(p_leer)) for z in zeilen if R.familie(z.regel) == art)
    out, best = [], math.inf
    for W, P in pts:
        if P < best - 1e-12:
            out.append((W, P))
            best = P
    return out


def fig_haupt(zeilen, v, lam, W_ziel, p_leer):
    """Leistung gegen mittlere Wartezeit aller geprüften Einstellungen, Linie bei der Vorgabe, Marken für die Gegner."""
    fig = go.Figure()
    farben = {"Dauer": "#2F6B65", "Sockel": "#6aa84f", "Frist": "#8e7cc3", "Frist mit Sockel": "#e69f00"}
    namen = {"Dauer": "Dauerlösung mit m Servern", "Sockel": "Sockel mit Deckel", "Frist": "Wartefrist", "Frist mit Sockel": "Wartefrist mit Sockel"}
    xs = [W_ziel, v["W_sofort"], v["W_dauer"]]
    for art in ("Dauer", "Sockel", "Frist", "Frist mit Sockel"):
        pts = kante(zeilen, p_leer, art)
        if pts:
            fig.add_trace(go.Scatter(x=[a for a, _ in pts], y=[b for _, b in pts], mode="lines+markers", name=namen[art],
                                     line=dict(color=farben[art], width=1.5), marker=dict(size=4), opacity=0.7))
            xs += [a for a, _ in pts]
    marken = [
        ("alle an", v["W_alle"], v["P_alle"], "square"),
        ("passend bemessen", v["W_dauer"], v["P_dauer"], "diamond"),
        ("gemischt", W_ziel, v["P_gemischt"], "triangle-up"),
        ("sofort aus", v["W_sofort"], v["P_sofort"], "x"),
        ("beste Regel", v["W_beste"], v["P_beste"], "star"),
    ]
    for name, W, P, symbol in marken:
        fig.add_trace(go.Scatter(x=[W], y=[P], mode="markers", name=name, marker=dict(size=13, symbol=symbol, color=C.FARBEN[name],
                                                                                         line=dict(width=1, color="white"))))
        xs.append(W)
    fig.add_vline(x=W_ziel, line=dict(color="gray", dash="dash"))
    fig.add_annotation(x=math.log10(W_ziel), y=1.0, yref="paper", text="Wartevorgabe", showarrow=False, xanchor="left", yanchor="top",
                       font=dict(size=11, color="gray"))
    fig.add_hline(y=lam, line=dict(color=C.FARBEN["Obergrenze"], dash="dot"))
    fig.add_annotation(x=0, xref="paper", y=lam, text="Untergrenze: die Last selbst", showarrow=False, xanchor="left", yanchor="bottom",
                       font=dict(size=11, color=C.FARBEN["Obergrenze"]))
    lo, hi = min(xs), max(xs)
    fig.update_xaxes(type="log", range=[math.log10(lo) - 0.15, math.log10(hi) + 0.15])
    return _fest(fig, "mittlere Wartezeit (Bearbeitungszeiten, logarithmisch)", "Leistung (Einheiten eines arbeitenden Servers)", hoehe=430)


def fig_sofort_aus(v, W_ziel):
    """Balken: Leistung von sofort aus, alle an und passend bemessen; Beschriftung mit der mittleren Wartezeit."""
    namen = ["sofort aus", "alle an", "passend bemessen"]
    P = [v["P_sofort"], v["P_alle"], v["P_dauer"]]
    W = [v["W_sofort"], v["W_alle"], v["W_dauer"]]
    fig = go.Figure(go.Bar(x=namen, y=P, marker_color=[C.FARBEN[n] for n in namen],
                           text=[f"{p:.2f}".replace(".", ",") + f"<br>W = {w:.2f}".replace(".", ",") for p, w in zip(P, W)], textposition="outside"))
    fig.update_yaxes(range=[0, max(P) * 1.25])
    return _fest(fig, "", "Leistung (Einheiten eines arbeitenden Servers)", hoehe=330, legende=False)


def fig_sofort_ueber_D(reihe, P_alle, D_jetzt):
    """Linie: Leistung von sofort aus über die Anlaufzeit gegen die Leistung von alle an (waagerecht)."""
    ds = [d for d, _ in reihe]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=ds, y=[p for _, p in reihe], mode="lines+markers", name="sofort aus", line=dict(color=C.FARBEN["sofort aus"])))
    fig.add_trace(go.Scatter(x=[min(ds), max(ds)], y=[P_alle, P_alle], mode="lines", name="alle an", line=dict(color=C.FARBEN["alle an"], dash="dash")))
    fig.add_vline(x=D_jetzt, line=dict(color="gray", dash="dot"))
    fig.update_xaxes(type="log")
    return _fest(fig, "Anlaufzeit (Bearbeitungszeiten, logarithmisch)", "Leistung", hoehe=330)


def fig_ersparnisse(v, hervor):
    """Drei Ersparnisse der besten Regel nebeneinander; der gewählte Gegner ist kräftig, dazu die Obergrenze gegen passend bemessen."""
    namen = ["alle an", "passend bemessen", "gemischt"]
    werte = [v["spart_alle"], v["spart_dauer"], v["spart_gemischt"]]
    fig = go.Figure(go.Bar(x=namen, y=werte, marker_color=[C.FARBEN[n] for n in namen], opacity=1.0,
                           marker_line_width=[3 if n == hervor else 0 for n in namen], marker_line_color="black",
                           text=[_prozent_text(w) for w in werte], textposition="outside"))
    fig.add_trace(go.Scatter(x=["passend bemessen"], y=[v["obergrenze"]], mode="markers", name="Obergrenze gegen passend bemessen",
                             marker=dict(symbol="line-ew", size=40, line=dict(width=3, color=C.FARBEN["Obergrenze"]))))
    fig.update_yaxes(range=[min(0, min(werte)) * 1.3 - 3, max(max(werte), v["obergrenze"]) * 1.2 + 3])
    return _fest(fig, "Gegner", "Ersparnis der besten Regel (% des Gegners)", hoehe=340)


def fig_mischen(zeilen_zelle):
    """Ersparnis von „gemischt“ gegen die mittlere Zykluslänge, je Anlaufzeit eine Linie; gestrichelt der Grenzwert."""
    fig = go.Figure()
    farben = {1.0: "#2F6B65", 10.0: "#e69f00", 100.0: "#c0504d"}
    for z in zeilen_zelle:
        zs = [r["Z"] for r in z["reihe"]]
        fig.add_trace(go.Scatter(x=zs, y=[r["spart"] for r in z["reihe"]], mode="lines+markers", name=f"Anlaufzeit {z['D']:g}".replace(".", ","),
                                 line=dict(color=farben.get(z["D"])), marker=dict(size=7)))
        fig.add_hline(y=z["grenzwert"], line=dict(color=farben.get(z["D"]), dash="dot", width=1))
    fig.add_hline(y=0, line=dict(color="gray", width=1))
    fig.update_xaxes(type="log")
    return _fest(fig, "mittlere Zykluslänge des Wechsels (Bearbeitungszeiten, logarithmisch)", "Ersparnis gegen passend bemessen (%)", hoehe=330)


def fig_karte(matrix, ds, lasten, aktuell=None, titel=""):
    """Heatmap: Zeilen = Auslastung, Spalten = Anlaufzeit, Farbe = Ersparnis; leere Felder = Vorgabe nicht erreichbar."""
    z = [[matrix.get((d, last)) for d in ds] for last in lasten]
    text = [[("" if x is None else _prozent_text(x)) for x in row] for row in z]
    zmax = max([x for row in z for x in row if x is not None] + [1.0])
    zmin = min([x for row in z for x in row if x is not None] + [0.0])
    fig = go.Figure(go.Heatmap(z=z, x=[f"{d:g}".replace(".", ",") for d in ds], y=[f"{las:g}".replace(".", ",") for las in lasten], text=text,
                               texttemplate="%{text}", colorscale="YlGnBu", zmin=min(zmin, 0.0), zmax=zmax, hoverongaps=False,
                               colorbar=dict(title="%", thickness=12)))
    if aktuell is not None:
        d, last = aktuell
        fig.add_trace(go.Scatter(x=[f"{d:g}".replace(".", ",")], y=[f"{last:g}".replace(".", ",")], mode="markers", name="aktuelle Wahl",
                                 marker=dict(symbol="square-open", size=34, line=dict(width=3, color="#c0504d"))))
    fig.update_xaxes(type="category")
    fig.update_yaxes(type="category")
    return _fest(fig, "Anlaufzeit (Bearbeitungszeiten)", "Auslastung", hoehe=400)


def fig_fest(zeile_zuf, zelle_fest):
    """Balken: Ersparnis der besten Regel gegen passend bemessen und gegen gemischt, zufällige gegen feste Anlaufzeit."""
    import sva_evaluation as E
    b = E.beste_fest(zelle_fest)
    fest = [b[1]["spart_dauer"], b[1]["spart_gemischt"]] if b else [0.0, 0.0]
    err = [b[1]["se"], 0.0] if b else [0.0, 0.0]
    zuf = [zeile_zuf["spart_dauer"], zeile_zuf["spart_gemischt"]]
    fig = go.Figure()
    fig.add_trace(go.Bar(name="zufällige Anlaufzeit (exakt)", x=["gegen passend bemessen", "gegen gemischt"], y=zuf, marker_color="#4c78a8",
                         text=[_prozent_text(x) for x in zuf], textposition="outside"))
    fig.add_trace(go.Bar(name="feste Anlaufzeit (simuliert)", x=["gegen passend bemessen", "gegen gemischt"], y=fest, marker_color="#e69f00",
                         error_y=dict(type="data", array=err, visible=True), text=[_prozent_text(x) for x in fest], textposition="outside"))
    allv = zuf + fest
    fig.update_yaxes(range=[min(0, min(allv)) * 1.3 - 2, max(allv) * 1.25 + 2])
    return _fest(fig, "", "Ersparnis der besten gültigen Regel (%)", hoehe=340)


def fig_last(z, p_leer=0.6):
    """Balken: Leistung der fünf Strategien bei unbekannter Last."""
    namen = ["passend bemessen", "gemischt", "Wartefrist", "Messregel", "Last bekannt"]
    P = [z["P_passend"], z["P_gemischt"], z["frist"]["P"] if z["frist"] else None, z["mess"]["P"] if z["mess"] else None, z["P_bekannt"]]
    farben = ["#2F6B65", "#4c78a8", "#e69f00", "#9467bd", "#7f7f7f"]
    xs = [n for n, p in zip(namen, P) if p is not None]
    ys = [p for p in P if p is not None]
    fig = go.Figure(go.Bar(x=xs, y=ys, marker_color=[f for f, p in zip(farben, P) if p is not None],
                           text=[f"{p:.2f}".replace(".", ",") for p in ys], textposition="outside"))
    fig.update_yaxes(range=[min(ys) * 0.7, max(ys) * 1.06])
    return _fest(fig, "", "mittlere Leistung über die Lagen (Einheiten eines arbeitenden Servers)", hoehe=340, legende=False)


def fig_last_wartezeit(z, W_ziel):
    """Mittlere Wartezeit je wahrer Last für die Strategien mit Regel."""
    fig = go.Figure()
    cs = [f"{c:g}".replace(".", ",") for c in z["faktoren"]]
    fig.add_trace(go.Scatter(x=cs, y=z["W_passend_je_c"], mode="lines+markers", name="passend bemessen", line=dict(color="#2F6B65")))
    if z["frist"]:
        fig.add_trace(go.Scatter(x=cs, y=z["frist"]["W_je_c"], mode="lines+markers", name="Wartefrist", line=dict(color="#e69f00")))
    if z["mess"]:
        fig.add_trace(go.Scatter(x=cs, y=z["mess"]["W_je_c"], mode="lines+markers", name="Messregel", line=dict(color="#9467bd")))
    fig.add_hline(y=W_ziel, line=dict(color="gray", dash="dash"))
    fig.update_yaxes(rangemode="tozero")
    return _fest(fig, "wahre Last als Vielfaches der geplanten", "mittlere Wartezeit", hoehe=340)


def fig_tag(z, periode=1000.0):
    """Mittlere Zahl eingeschalteter Server über eine Periode (Tag, dann Nacht) für die Dauerlösung, den Fahrplan mit Vorlauf und die Zustandsregel."""
    fig = go.Figure()
    breite = periode / len(z["profil_dauer"]["an"])
    xs = [(i + 0.5) * breite for i in range(len(z["profil_dauer"]["an"]))]
    fig.add_vrect(x0=periode / 2, x1=periode, fillcolor="rgba(120,120,160,0.12)", line_width=0)
    fig.add_trace(go.Scatter(x=xs, y=z["profil_dauer"]["an"], mode="lines", name="Dauerlösung", line=dict(color=C.FARBEN["passend bemessen"], width=2)))
    for fam, farbe in (("Fahrplan mit Vorlauf", "#e69f00"), ("Zustandsregel", "#4c78a8")):
        t = z["familien"][fam]["treffer"]
        if t and t.get("profil"):
            fig.add_trace(go.Scatter(x=xs, y=t["profil"]["an"], mode="lines", name=fam, line=dict(color=farbe, width=2)))
    fig.add_annotation(x=periode * 0.25, y=1.0, yref="paper", text="Tag", showarrow=False, yanchor="top")
    fig.add_annotation(x=periode * 0.75, y=1.0, yref="paper", text="Nacht", showarrow=False, yanchor="top")
    fig.update_yaxes(rangemode="tozero")
    return _fest(fig, "Zeit innerhalb einer Periode (Bearbeitungszeiten)", "eingeschaltete Server (Mittel über viele Perioden)", hoehe=340)
