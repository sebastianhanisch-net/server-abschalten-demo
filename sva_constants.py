"""Konstanten: Regler-Grenzen, feste Annahmen, Farben und Presets."""

# --- Regler der Seitenleiste ---------------------------------------------------------------------------------------------------------------
K_MIN, K_MAX, DEFAULT_K = 5, 30, 10                     # Server; Rechenaufwand der Regelsuche wächst etwa mit k^2 (k = 30: rund 1,5 s bei W* = 0,1)
LAST_OPTIONEN = (0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9)  # Auslastung = Last / Serverzahl bei „alle an“
DEFAULT_LAST = 0.5
D_OPTIONEN = (0.1, 0.3, 1.0, 3.0, 10.0, 30.0, 100.0)      # Anlaufzeit in Bearbeitungszeiten
DEFAULT_D = 1.0
P_OPTIONEN = (0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9)           # Leerlaufleistung eines Servers (Anteil der Leistung eines arbeitenden)
DEFAULT_P = 0.6
W_OPTIONEN = (0.02, 0.1, 0.5)                              # Wartevorgabe: mittlere Wartezeit in Bearbeitungszeiten
DEFAULT_W = 0.1

# --- feste Annahmen -----------------------------------------------------------------------------------------------------------------------
UNTERSCHIED_GLEICH = 0.5      # Unterschiede unter 0,5 % heißen in der App „praktisch gleich“ (Setzung)
SCHWELLE_LOHNT = 1.0          # „spart mehr als 1 %“ in der Karte
KARTE_KS = (5, 10, 30)

# --- Farben -------------------------------------------------------------------------------------------------------------------------------
FARBEN = {
    "alle an": "#7f7f7f",
    "passend bemessen": "#2F6B65",
    "gemischt": "#4c78a8",
    "sofort aus": "#c0504d",
    "beste Regel": "#e69f00",
    "Obergrenze": "#9467bd",
}
FARBE_RASTER = "rgba(150,150,150,0.35)"

# --- Voreinstellungen ---------------------------------------------------------------------------------------------------------------------
PRESETS = {
    "Start": {"k": 10, "last": 0.5, "D": 1.0, "p": 0.6, "W": 0.1},
    "Kurzer Anlauf": {"k": 10, "last": 0.5, "D": 0.1, "p": 0.6, "W": 0.1},
    "Langer Anlauf": {"k": 30, "last": 0.5, "D": 100.0, "p": 0.6, "W": 0.1},
    "Wenig Last": {"k": 10, "last": 0.3, "D": 1.0, "p": 0.6, "W": 0.1},
    "Hohe Last": {"k": 10, "last": 0.7, "D": 10.0, "p": 0.6, "W": 0.1},
}
PRESET_HELP = {
    "Start": "Mittlerer Fall: 10 Server, Auslastung 0,5, Anlaufzeit 1 Bearbeitungszeit, Leerlauf 0,6, Wartevorgabe 0,1.",
    "Kurzer Anlauf": "Wie der Start, aber der Anlauf dauert nur 0,1 Bearbeitungszeiten.",
    "Langer Anlauf": "30 Server, Auslastung 0,5, Anlaufzeit 100 Bearbeitungszeiten: Ein Server braucht lange, bis er bereit ist.",
    "Wenig Last": "10 Server, aber nur Auslastung 0,3: Viele Server stehen ohnehin leer.",
    "Hohe Last": "10 Server, Auslastung 0,7, Anlaufzeit 10: Kaum Spielraum zum Abschalten.",
}

# --- Texte, die App und README gleich enthalten (tests/test_texte.py vergleicht) -----------------------------------------------------------
ANNAHMEN_MARKDOWN = """\
* **Dienst:** ein erfundener Online-Dienst mit k gleichen Servern. Anfragen kommen zufällig (Poisson-Ankünfte), die Bearbeitung dauert im Mittel eine Bearbeitungszeit (exponentiell); alle Zeiten sind in Bearbeitungszeiten angegeben.
* **Leistung:** in Einheiten eines arbeitenden Servers. Ein arbeitender Server zählt 1, ein leerer Server den Wert der Leerlaufleistung (Voreinstellung 0,6), ein Server im Anlauf zählt 1, ein ausgeschalteter 0. Ausschalten geht sofort und kostet nichts; ein nicht mehr benötigter Anlauf wird abgebrochen.
* **Anlaufzeit:** exponentiell verteilt mit der gewählten Dauer als Mittel (exakte Rechnung), oder fest (Simulation, vorgerechnet).
* **Wartevorgabe:** die mittlere Wartezeit aller Anfragen im Langzeitmittel darf die Vorgabe nicht überschreiten. In einzelnen Abschnitten darf länger gewartet werden. Keine Vorgabe auf Perzentile.
* **Beste Regel** heißt: die sparsamste Einstellung aus Dauerlösung, Sockel mit Deckel, Wartefrist und Wartefrist mit Sockel, die die Vorgabe hält. Das ist nicht das Optimum über alle denkbaren Regeln.
* **Nicht modelliert:** Ruhezustände mit kürzerem Anlauf, Verschleiß und Schaltkosten über die Anlaufenergie hinaus, Kühlung, ungleiche Server, Abbrüche von Anfragen, reale Ankunftsspuren, Regeln mit Kenntnis der Restanlaufzeit.
* **Anwendungsbeispiel, keine Beratung:** Der Dienst und alle Zahlen sind erfunden; die Demo behauptet keine Erfahrung mit realen Rechenzentren.
"""
