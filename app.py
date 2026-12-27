"""Server abschalten? Es hängt davon ab, womit man vergleicht - interaktive Fall-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Ein erfundener Online-Dienst mit k Servern: Wie viel spart Abschalten leerer Server, wenn der Anlauf Zeit braucht, und gegen welchen Gegner
(alle an, passend bemessene Dauerlösung, gemischt) wird gerechnet? Aufbau und Regeln stehen im DEMO-PLAYBOOK.md (§2).

Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import pandas as pd
import streamlit as st

import sva_constants as C
import sva_daten as DA
import sva_evaluation as E
import sva_kette as K
import sva_regeln as R
import sva_visualization as V
from sva_layout import dunkles_design, kopf_css
from sva_pdf_export import erzeuge_pdf
from sva_presets import bounds, init_session_state_defaults, load_permalink_settings, sidebar_presets, sync_query_params

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Server abschalten? Es hängt davon ab, womit man vergleicht – Sebastian Hanisch", layout="wide")

KOMMA = lambda x: f"{x:g}".replace(".", ",")  # noqa: E731
GEGNER_SCHLUESSEL = {"alle an": "P_alle", "passend bemessen": "P_dauer", "gemischt": "P_gemischt"}
GEGNER_ERKLAERUNG = {
    "alle an": "**Alle an:** Alle k Server laufen immer. Das ist der schwache Gegner: Er verschwendet Strom und ist deshalb leicht zu schlagen.",
    "passend bemessen": ("**Passend bemessen (englisch Static Provisioning):** die kleinste Zahl n von Servern, die im Dauerbetrieb die Wartevorgabe "
                         "hält (Erlang C, siehe [mmc-queue-demo](https://github.com/sebastian-hanisch/mmc-queue-demo)); die übrigen Server bleiben "
                         "dauerhaft aus. Das ist der Hauptgegner."),
    "gemischt": ("**Gemischt:** Man wechselt selten zwischen n−1 und n Servern, ohne auf die Schlange zu schauen, bis die Wartezeit im Langzeitmittel "
                 "genau der Vorgabe entspricht. Das ist ein Grenzwert (beliebig seltener Wechsel) und kein Betriebsplan: Während der Abschnitte "
                 "mit n−1 Servern liegt die Wartezeit über der Vorgabe."),
}
MISCH_ZELLEN = sorted({(z["k"], z["last"]) for z in DA.mischen_zeilen()})


@st.cache_data(show_spinner=False)
def _zelle(k, last, D, W):
    return R.zelle(k, round(last * k, 9), D, W)


@st.cache_data(show_spinner=False)
def _sofort_reihe(k, last, p):
    return [(d, R.sofort_aus(k, round(last * k, 9), d, p)["P"]) for d in C.D_OPTIONEN]


def _vergleich(k, last, D, W, p):
    """Ergebnis der Gegner und der besten Regel; None, wenn die Vorgabe mit k Servern nicht erreichbar ist."""
    lam = round(last * k, 9)
    if K.passend_bemessen(k, lam, W, p) is None:
        return None, ()
    zeilen = _zelle(k, last, D, W)
    return R.vergleich(k, lam, D, W, p, zeilen), zeilen


def _tabelle(v, W):
    """Zeilen der Ergebnistabelle (Texte in deutscher Schreibweise)."""
    def ze(name, P, Wt, gegen):
        return {"Strategie": name, "Leistung": E.zahl(P, 2), "mittlere Wartezeit": E.zahl(Wt, 3), "Ersparnis der besten Regel": gegen}

    return [
        ze("alle an", v["P_alle"], v["W_alle"], E.ersparnis_text(v["spart_alle"])),
        ze(f"passend bemessen ({v['n']} Server)", v["P_dauer"], v["W_dauer"], E.ersparnis_text(v["spart_dauer"])),
        ze("gemischt (Grenzwert)", v["P_gemischt"], W, E.ersparnis_text(v["spart_gemischt"])),
        ze("sofort aus" + (" – Vorgabe verletzt" if v["W_sofort"] > W else ""), v["P_sofort"], v["W_sofort"], E.ersparnis_text(100.0 * (1.0 - v["P_beste"] / v["P_sofort"]))),
        ze("beste Regel: " + E.regel_text(v["regel"], exakt=True), v["P_beste"], v["W_beste"], "–"),
        {"Strategie": "Obergrenze der Ersparnis gegen passend bemessen", "Leistung": "", "mittlere Wartezeit": "",
         "Ersparnis der besten Regel": E.prozent(v["obergrenze"])},
    ]


# --- Seitenkopf ---------------------------------------------------------------------------------------------------------------------------
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🖥️ Server abschalten? Es hängt davon ab, womit man vergleicht")
st.markdown(
    """
Ein erfundener **Online-Dienst** betreibt eigene **Server**. Leere Server verbrauchen Strom, aber ein ausgeschalteter Server braucht beim Wiederanlaufen Zeit (die **Anlaufzeit**), und währenddessen warten Anfragen.
Die Demo fragt, **wie viel Abschalten spart und womit man vergleicht**: Gegen „alle Server an“ sieht die beste geprüfte Regel gut aus, gegen eine **passend bemessene, dauerhaft laufende Serverzahl** oft nicht.

*Anwendungsbeispiel, keine Beratung: Dienst und Zahlen sind erfunden.* Weiter unten stehen die **Kernfragen** mit den Experimenten und der Expander **🔧 Wie wir das erreichen – vollständiger Methodenvergleich**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/server-abschalten-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Ein Online-Dienst betreibt mehrere Server. Leere Server verbrauchen Strom, aber ein ausgeschalteter Server braucht Zeit zum Hochfahren, und währenddessen warten Anfragen. Wie viel das Abschalten spart, hängt davon ab, **womit man vergleicht**. Gegen „alle Server dauerhaft an“ kann eine gute Schaltregel stark aussehen. Gegen genau so viele dauerhaft laufende Server, wie die Wartevorgabe verlangt, bleibt oft viel weniger übrig, vor allem bei langem Anlauf. Und selten zwischen zwei Serverzahlen zu wechseln, ohne auf die Warteschlange zu schauen, kann sparsamer sein als die geprüften Schaltregeln. Die Demo stellt diese Vergleiche nebeneinander. Dienst und Zahlen sind erfunden.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/server-abschalten-erklaert.html)
        """
    )
# erklaerseite:einfach:end
st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Server und Last**")
    k = st.slider("Server k", *bounds("k_slider"), key="k_slider", help="Wie viele Server der Dienst besitzt (mehr Server: längere Rechenzeit).")
    last = st.select_slider("Auslastung bei „alle an“", options=C.LAST_OPTIONEN, key="last_slider", format_func=KOMMA,
                            help="Last je Server, wenn alle k Server laufen: Anfragen je Bearbeitungszeit geteilt durch k.")
    st.markdown("**Anlauf und Strom**")
    D = st.select_slider("Anlaufzeit (Bearbeitungszeiten)", options=C.D_OPTIONEN, key="d_slider", format_func=KOMMA,
                         help="Mittlere Dauer, bis ein eingeschalteter Server bereit ist.")
    p = st.select_slider("Leerlaufleistung", options=C.P_OPTIONEN, key="p_slider", format_func=KOMMA,
                         help="Leistung eines leeren Servers im Verhältnis zu einem arbeitenden (1 = gleich viel).")
    st.markdown("**Vorgabe**")
    W = st.select_slider("Wartevorgabe (Bearbeitungszeiten)", options=C.W_OPTIONEN, key="w_slider", format_func=KOMMA,
                         help="Obergrenze der mittleren Wartezeit im Langzeitmittel.")

sync_query_params({"k_slider": int(k), "last_slider": last, "d_slider": D, "p_slider": p, "w_slider": W})

lam = round(last * k, 9)
with st.spinner("Rechne die Regelsuche …"):
    v, zeilen = _vergleich(int(k), last, D, W, p)

# --- Ergebnis -----------------------------------------------------------------------------------------------------------------------------
st.markdown("## 🎯 Ergebnis")
if v is None:
    st.warning(E.nicht_erreichbar_text(int(k), last, W))
else:
    m1, m2, m3, m4 = st.columns(4)

    def delta(x, name):
        return f"{x:+.2f}".replace(".", ",") + f" gegen {name}"

    # Delta immer „mein Wert minus Referenz“; die Farbe regelt delta_color="inverse" (Vorzeichen-Falle, DEMO-PLAYBOOK §2).
    m1.metric("Alle an", E.zahl(v["P_alle"], 2), delta="Referenz", delta_color="off")
    m2.metric(f"Passend bemessen ({v['n']} Server)", E.zahl(v["P_dauer"], 2), delta=delta(v["P_dauer"] - v["P_alle"], "alle an"), delta_color="inverse")
    m3.metric("Gemischt (Grenzwert)", E.zahl(v["P_gemischt"], 2), delta=delta(v["P_gemischt"] - v["P_dauer"], "passend bemessen"), delta_color="inverse")
    m4.metric("Beste Schaltregel", E.zahl(v["P_beste"], 2), delta=delta(v["P_beste"] - v["P_dauer"], "passend bemessen"), delta_color="inverse")
    st.plotly_chart(V.fig_haupt(zeilen, v, lam, W, p), width="stretch", key="main_chart")
    st.caption("Leistung in Einheiten eines arbeitenden Servers (kleiner ist besser). Jede Linie zeigt die sparsamsten geprüften Einstellungen einer Regelfamilie "
               "je erreichter mittlerer Wartezeit; rechts der gestrichelten Linie wird die Wartevorgabe verletzt. Die gepunktete Linie ist die Last selbst: "
               "weniger als die arbeitenden Server brauchen kann keine Regel.")
    st.dataframe(pd.DataFrame(_tabelle(v, W)), hide_index=True, width="stretch")
    # PDF erst nach Klick erzeugen (DEMO-PLAYBOOK §1c)
    pdf_key = (int(k), last, D, p, W)
    if st.button("📄 PDF erstellen", key="pdf_start"):
        art, text = E.verdict_gegner(v, int(k))
        pdf = erzeuge_pdf(
            "Server abschalten? Es hängt davon ab, womit man vergleicht",
            [("Server", int(k)), ("Auslastung", KOMMA(last)), ("Anlaufzeit", KOMMA(D)), ("Leerlaufleistung", KOMMA(p)), ("Wartevorgabe", KOMMA(W))],
            [["Strategie", "Leistung", "Wartezeit", "Ersparnis der besten Regel"]] + [[r["Strategie"], r["Leistung"], r["mittlere Wartezeit"], r["Ersparnis der besten Regel"]] for r in _tabelle(v, W)],
            [text],
        )
        st.session_state["pdf"] = (pdf_key, pdf)
    if st.session_state.get("pdf", (None, None))[0] == pdf_key:
        st.download_button("⬇️ PDF herunterladen", data=st.session_state["pdf"][1], file_name="server-abschalten.pdf", mime="application/pdf", key="pdf_dl")

# --- Kernfragen -----------------------------------------------------------------------------------------------------------------------------
st.markdown("## ❓ Kernfragen")
st.markdown(
    "1. **Spart sofortiges Abschalten Strom?**  2. **Wie viel spart die beste Schaltregel, und gegen wen?**  "
    "3. **Was ändert sich, wenn die Last unbekannt ist oder einem Tagesgang folgt?**"
)
st.info("Die Wartevorgabe gilt im Langzeitmittel; in einzelnen Abschnitten darf länger gewartet werden.")
REITER = ["Womit vergleichen?", "Wann lohnt Schalten?", "Last unbekannt", "Tag und Nacht"]
reiter = st.radio("Experimente", REITER, horizontal=True, key="reiter", label_visibility="collapsed")


def reiter_a():
    st.subheader("🔌 Einfach sofort abschalten?")
    if v is None:
        st.warning(E.nicht_erreichbar_text(int(k), last, W))
        return
    c1, c2 = st.columns(2)
    c1.plotly_chart(V.fig_sofort_aus(v, W), width="stretch", key="chart_sofort")
    c2.plotly_chart(V.fig_sofort_ueber_D(_sofort_reihe(int(k), last, p), v["P_alle"], D), width="stretch", key="chart_sofort_d")
    st.caption("Links: Leistung und mittlere Wartezeit W bei der gewählten Anlaufzeit. Rechts: Leistung von „sofort aus“ über die Anlaufzeit; liegt die Linie "
               "über der gestrichelten, kostet das Abschalten mehr Strom als gar nichts zu tun.")
    art, text = E.verdict_sofort_aus(int(k), last, D, p, W, v["P_sofort"], v["W_sofort"], v["P_alle"])
    getattr(st, art)(text)

    st.subheader("⚖️ Gegen wen wird gespart?")
    gegner = st.selectbox("Gegner hervorheben", list(GEGNER_SCHLUESSEL), index=1, key="gegner")
    st.markdown(GEGNER_ERKLAERUNG[gegner])
    st.plotly_chart(V.fig_ersparnisse(v, gegner), width="stretch", key="chart_gegner")
    art, text = E.verdict_gegner(v, int(k))
    getattr(st, art)(text)
    st.markdown("**Wie selten muss „gemischt“ wechseln?** Vorgerechnet (exakte Kette, zufällige Anlaufzeit, Wartevorgabe 0,1, Leerlaufleistung 0,6): "
                "Ersparnis gegen passend bemessen, wenn zwischen n−1 und n Servern mit einer mittleren Zykluslänge von Z Bearbeitungszeiten gewechselt wird.")
    gewaehlt = (int(k), last) if (int(k), last) in MISCH_ZELLEN else (10, 0.5)
    auswahl = st.selectbox("Zelle (Server, Auslastung)", MISCH_ZELLEN, index=MISCH_ZELLEN.index(gewaehlt), key="misch_zelle",
                           format_func=lambda z: f"{z[0]} Server, Auslastung {KOMMA(z[1])}")
    zz = [z for z in DA.mischen_zeilen() if (z["k"], z["last"]) == auswahl]
    st.plotly_chart(V.fig_mischen(zz), width="stretch", key="chart_mischen")
    st.caption("Gepunktet: der Grenzwert beliebig seltenen Wechsels je Anlaufzeit. Unter null liegt eine Linie, wenn häufiges Wechseln schlechter ist als gar nicht zu wechseln. "
               "Bei Anlaufzeit 100 und einem Zyklus von 100 Bearbeitungszeiten wird die Wartevorgabe in einigen Zellen auch dann verfehlt, wenn fast immer n Server laufen; "
               "diese Punkte gelten dann nicht.")


def reiter_b():
    st.subheader("🗺️ Karte: Wann lohnt Schalten?")
    st.caption("Vorgerechnet für Wartevorgabe 0,1 und Leerlaufleistung 0,6 (zufällige Anlaufzeit, exakte Rechnung); die Regler der Seitenleiste wirken hier nur über den Marker.")
    c1, c2 = st.columns(2)
    kk = c1.select_slider("Server", options=C.KARTE_KS, value=min(C.KARTE_KS, key=lambda x: abs(x - int(k))), key="karte_k")
    gegner = c2.selectbox("Gegner", list(GEGNER_SCHLUESSEL), index=1, key="karte_gegner")
    werte = {}
    for d in C.D_OPTIONEN:
        for ls in C.LAST_OPTIONEN:
            f = DA.karte_fall(kk, ls, d, 0.1, 0.6)
            werte[(d, ls)] = None if f is None else R.ersparnis(f["P_beste"], f[GEGNER_SCHLUESSEL[gegner]])
    marker = (D, last) if kk == int(k) and W == 0.1 and p == 0.6 else None
    st.plotly_chart(V.fig_karte(werte, C.D_OPTIONEN, C.LAST_OPTIONEN, marker), width="stretch", key="chart_karte")
    art, text = E.verdict_karte(gegner, kk, werte, C.D_OPTIONEN)
    getattr(st, art)(text)
    st.caption("Leere Felder: Die Wartevorgabe ist mit so wenigen Servern auch bei „alle an“ nicht erreichbar.")

    st.subheader("⏱️ Feste statt zufälliger Anlaufzeit")
    zellen = DA.fest_zellen()
    labels = [(z["k"], z["last"], z["D"]) for z in zellen]
    start = (int(k), last, D) if (int(k), last, D) in labels else (10, 0.5, 1.0)
    wahl = st.selectbox("Zelle (Server, Auslastung, Anlaufzeit)", labels, index=labels.index(start), key="fest_zelle",
                        format_func=lambda z: f"{z[0]} Server, Auslastung {KOMMA(z[1])}, Anlaufzeit {KOMMA(z[2])}")
    zelle = DA.fest_zelle(*wahl)
    f = DA.karte_fall(zelle["k"], zelle["last"], zelle["D"], 0.1, 0.6)
    zuf = dict(spart_dauer=R.ersparnis(f["P_beste"], f["P_dauer"]), spart_gemischt=R.ersparnis(f["P_beste"], f["P_gemischt"]))
    st.plotly_chart(V.fig_fest(zuf, zelle), width="stretch", key="chart_fest")
    art, text = E.verdict_fest(zelle, zuf["spart_dauer"])
    getattr(st, art)(text)
    zeilen_t = []
    for fam, erg in zelle["familien"].items():
        g = erg["gueltig"]
        zeilen_t.append({"Familie": fam, "gültige Einstellung": E.regel_text(g["regel"]) if g else "keine", "Ersparnis gegen passend bemessen":
                         (f"{E.zahl(g['spart_dauer'])} ± {E.zahl(g['se'], 2)} %" if g else "–"), "verworfen": len(erg["abgelehnt"]),
                         "Kandidaten geprüft": erg["kandidaten"]})
    st.dataframe(pd.DataFrame(zeilen_t), hide_index=True, width="stretch")
    lang = zelle["lang"]
    st.caption(f"Simulation, Wartevorgabe 0,1, Leerlaufleistung 0,6; abgestimmt auf {len(zelle['zufalls_seeds_abstimm'])} Zufalls-Seeds, geprüft auf "
               f"{len(zelle['zufalls_seeds_pruef'])} anderen mit je {zelle['anfragen_pruef']:,} Anfragen".replace(",", ".") +
               (" (zehnfache Länge der Abstimmung) von zwei Anfangszuständen." if lang else " von zwei Anfangszuständen."))
    verworfen = [(fam, a) for fam, erg in zelle["familien"].items() for a in erg["abgelehnt"]]
    if verworfen:
        with st.expander(f"Verworfene Einstellungen ({len(verworfen)})"):
            for fam, a in verworfen:
                st.markdown(f"* {fam}: {E.regel_text(a['regel'])} – {a['grund']} (auf kurzen Läufen schien sie {E.zahl(a['abstimm_spart'])} % zu sparen)")


def reiter_c():
    st.subheader("❔ Last nur ungefähr bekannt")
    c1, c2, c3 = st.columns(3)
    welt = c1.radio("Anlaufzeit", ["fest", "zufällig"], key="last_welt", horizontal=True, format_func=lambda x: {"fest": "fest (simuliert)", "zufällig": "zufällig (exakt)"}[x])
    spanne = c2.select_slider("Last bekannt auf ±", options=["20", "40"], value="40", key="last_spanne", format_func=lambda x: f"{x} %")
    d = c3.select_slider("Anlaufzeit", options=[1.0, 10.0, 100.0], value=10.0, key="last_d", format_func=KOMMA)
    z = DA.last_zeile(welt, spanne, d)
    st.caption("30 Server, geplante Last 15, wahre Last 0,6 bis 1,4 mal (±40 %) bzw. 0,8 bis 1,2 mal (±20 %) der geplanten, über lange Zeit konstant; eine Einstellung muss "
               "die Vorgabe 0,1 bei jeder dieser Lasten halten. Leistung im Mittel über fünf Lagen. „Last bekannt“ ist nur Maßstab, keine Regel.")
    col1, col2 = st.columns(2)
    col1.plotly_chart(V.fig_last(z), width="stretch", key="chart_last")
    col2.plotly_chart(V.fig_last_wartezeit(z, 0.1), width="stretch", key="chart_last_w")
    art, text = E.verdict_last(z)
    getattr(st, art)(text)
    if z["frist"]:
        st.caption(f"Gewählte Wartefrist: {E.regel_text(z['frist']['regel'], exakt=(welt == 'zufällig'))}."
                   + (f" Messregel: Last aus den letzten {E.zahl(z['mess']['fenster'], 0)} Bearbeitungszeiten geschätzt, Zuschlag {z['mess']['zuschlag']}." if z["mess"] else ""))


def reiter_d():
    st.subheader("🌗 Tag und Nacht")
    c1, c2 = st.columns(2)
    v_ = c1.radio("Verhältnis Tag : Nacht", [2, 4], key="tag_v", horizontal=True, format_func=lambda x: f"{x} : 1")
    d = c2.select_slider("Anlaufzeit", options=[1.0, 10.0, 50.0], value=10.0, key="tag_d", format_func=KOMMA)
    z = DA.tag_zeile(v_, d)
    st.caption(f"20 Server, Tageslast 15, Nachtlast {KOMMA(15 / v_)}; Tag und Nacht je 500 Bearbeitungszeiten, feste Anlaufzeit; die Wartevorgabe 0,1 gilt für jede Lage. "
               f"Bezug: die für den Tag bemessene Dauerlösung ({z['n_tag']} Server). Geprüft werden nur wenige Kandidaten: beim Fahrplan 19 oder 20 Server am Tag und nachts "
               f"die passende Zahl ({z['n_nacht']}) bis diese Zahl plus 2; „Vorgabe bei keinem geprüften Kandidaten erreicht“ gilt nur für sie, mit mehr Nachtservern kann auch ein Fahrplan ohne Vorlauf die Vorgabe halten.")
    st.plotly_chart(V.fig_tag(z), width="stretch", key="chart_tag")
    zeilen_t = [{"Verfahren": "Dauerlösung (Bezug)", "Einstellung": f"{z['n_tag']} Server", "Ersparnis": "–",
                 "Wartezeit Tag / Nacht": f"{E.zahl(z['W_dauer'][0], 3)} / {E.zahl(z['W_dauer'][1], 3)}"}]
    for fam, erg in z["familien"].items():
        t = erg["treffer"]
        if t is None:
            zeilen_t.append({"Verfahren": fam, "Einstellung": "Vorgabe bei keinem geprüften Kandidaten erreicht", "Ersparnis": "–", "Wartezeit Tag / Nacht": "–"})
        else:
            zeilen_t.append({"Verfahren": fam, "Einstellung": E.regel_text(t["regel"]), "Ersparnis": f"{E.zahl(t['spart_dauer'])} ± {E.zahl(t['se'], 2)} %" + ("" if t["haelt"] else " (Vorgabe verletzt)"),
                             "Wartezeit Tag / Nacht": f"{E.zahl(t['W_lage'][0], 3)} / {E.zahl(t['W_lage'][1], 3)}"})
    st.dataframe(pd.DataFrame(zeilen_t), hide_index=True, width="stretch")
    art, text = E.verdict_tag(z)
    getattr(st, art)(text)


{"Womit vergleichen?": reiter_a, "Wann lohnt Schalten?": reiter_b, "Last unbekannt": reiter_c, "Tag und Nacht": reiter_d}[reiter]()

st.markdown("---")

# --- Methodenvergleich ---------------------------------------------------------------------------------------------------------------------
with st.expander("🔧 Wie wir das erreichen – vollständiger Methodenvergleich"):
    tab_verf, tab_hand, tab_ann = st.tabs(["Verfahren im Vergleich", "Von Hand", "Annahmen und Grenzen"])
    with tab_verf:
        st.markdown(
            """
| Name in der App | Regel | Rolle |
|---|---|---|
| alle an | Alle k Server laufen immer. | schwacher Gegner |
| passend bemessen (englisch Static Provisioning) | Die kleinste Zahl n von Servern, deren mittlere Wartezeit nach Erlang C die Vorgabe hält, läuft dauerhaft, der Rest ist aus. Erlang C: Formel für die Wartezeit bei n Servern ([mmc-queue-demo](https://github.com/sebastian-hanisch/mmc-queue-demo), [square-root-staffing-demo](https://github.com/sebastian-hanisch/square-root-staffing-demo)). | Hauptgegner |
| gemischt | Selten zwischen n−1 und n Servern wechseln, ohne auf die Schlange zu schauen, bis die mittlere Wartezeit im Langzeitmittel genau die Vorgabe ist. | zweiter Gegner (Grenzwert) |
| sofort aus (englisch Instant Off) | Jeder leere Server geht sofort aus, bei Bedarf läuft einer an. | naive Regel |
| Sockel mit Deckel | Soll = kleinerer Wert aus Deckel und dem größeren von Sockel und Zahl der Anfragen im System. | Schaltregel |
| Wartefrist (englisch Delayed Off) | Ein leerer Server geht erst nach einer Frist aus, solange mehr als der Sockel an sind (Frist exponentiell verteilt in der Rechnung, fest in der Simulation). Die Regel entspricht dem Prinzip „mieten oder kaufen“ eines einzelnen Servers ([ski-rental-demo](https://github.com/sebastian-hanisch/ski-rental-demo)), hier mit Schlange und vielen Servern. | Schaltregel |
| Messregel | Schätzt alle Fenster/20 Bearbeitungszeiten die Last aus den Ankünften des letzten Fensters und stellt die passende Serverzahl (plus Zuschlag) ein; keine reine Zustandsregel. | Regel bei unbekannter Last |
| Fahrplan (mit Vorlauf) | Feste Uhrzeiten für Tag und Nacht; „mit Vorlauf“ heißt: die zusätzlichen Server starten eine Anlaufzeit vor Tagesbeginn. Setzt voraus, dass Zeitpunkt und Last je Lage bekannt sind ([time-varying-arrivals-demo](https://github.com/sebastian-hanisch/time-varying-arrivals-demo) rechnet die Besetzung ohne Anlauf). | Regel für bekannten Tagesgang |
| Untergrenze der Leistung | Jede Regel braucht mindestens die arbeitenden Server, also die Last selbst; daraus folgt die Obergrenze der Ersparnis gegen passend bemessen. | Schranke |

„Beste Regel“ heißt: die sparsamste Einstellung aus Dauerlösung, Sockel mit Deckel und Wartefrist (mit und ohne Sockel), die die Vorgabe hält. Das ist nicht das Optimum über alle Regeln.
Der Vergleich mit einer passend gewählten festen Serverzahl ist nicht neu (Gandhi, Gupta, Harchol-Balter und Kozuch 2010, dort NEVEROFF, gemessen am Produkt aus Leistung und Antwortzeit); hier ist die anschauliche Gegenüberstellung der Gegner der Beitrag, nicht ein neues Ergebnis.
"""
        )
    with tab_hand:
        st.markdown("**Ein Server, eine halbe Anfrage je Bearbeitungszeit (λ = 1/2), Leerlauf p = 3/5.** Immer an: Leistung λ + p(1−λ) = 4/5, mittlere Wartezeit λ/(1−λ) = 1.")
        st.markdown("Sofort aus mit zufälligem Anlauf der mittleren Dauer D = 1: Leistung λ + (1−λ)·λD/(1+λD) = 2/3, mittlere Wartezeit 1 + D = 2. Mit D = 4 sind es 5/6 > 4/5 und 5: Abschalten kostet dann Strom.")
        st.latex(r"\lambda D < \frac{p}{1-p} \;\Longleftrightarrow\; \text{Abschalten spart Strom (ein Server, sofort aus)}\qquad(\lambda = \tfrac12,\ p = \tfrac35:\ D < 3)")
        st.markdown("**Womit vergleichen (λ = 1, fünf Server, Wartevorgabe 1/10).** Alle an: 1 + 4·3/5 = 17/5 = 3,4. Drei Server genügen (Wartezeit 1/22; mit zwei wären es 1/3): Leistung 11/5 = 2,2, "
                    "das sind 35,3 % weniger als alle an, ohne irgendetwas zu schalten. Gemischt: der Anteil 18/95 der Zeit mit zwei Servern gibt Leistung 991/475 ≈ 2,086, weitere 5,2 %. "
                    "Mehr als 6/11 = 54,5 % gegen die drei Server ist unmöglich, weil jede Regel mindestens λ = 1 braucht.")
        st.markdown("**Bekannte wechselnde Last (λ = 1 oder 2, je zur Hälfte, lange Abschnitte).** Dauerhaft vier Server: 3,0. Gemischt auf die große Last bemessen: 2,978. Nach Fahrplan mit drei bzw. vier Servern: 2,7, also 10 % weniger.")
        st.caption("Die Handrechnung steht als exakte Bruchrechnung in tests/test_handbeispiel.py und stimmt mit der Rechnung der App überein.")
    with tab_ann:
        st.markdown(C.ANNAHMEN_MARKDOWN)

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/server-abschalten-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind $k$ Server, die Ankunftsrate $\lambda$, die mittlere Anlaufzeit $D$, die Leerlaufleistung $p$ und die Wartevorgabe $W^*$. Gesucht ist, wie viel Leistung eine Schaltregel gegenüber verschiedenen Vergleichslösungen spart.

| Symbol | Bedeutung |
|---|---|
| $k$ | Zahl der Server |
| $\lambda$ | Anfragen je mittlerer Bearbeitungszeit |
| $D$ | mittlere Anlaufzeit in Bearbeitungszeiten |
| $p$ | Leistung eines leeren Servers (arbeitender Server: 1) |
| $W^*$ | höchste erlaubte mittlere Wartezeit |
| $n$ | passend bemessene Zahl dauerhaft laufender Server |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/server-abschalten-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zum Thema: [IT-Systeme und Rechenzentren](https://sebastianhanisch.net/it-systeme-rechenzentren-optimierung.html)."
)
