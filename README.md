# Server abschalten? Es hängt davon ab, womit man vergleicht – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-server-abschalten-demo.streamlit.app/)**

Fall-Demo für die Website „Sebastian Hanisch – Operations Research und Machine Learning“ (`demos.html`). Ein erfundener Online-Dienst betreibt k gleiche Server. Leere Server verbrauchen Strom; ein ausgeschalteter Server braucht beim Wiederanlaufen Zeit (die **Anlaufzeit**, englisch Setup Time), und währenddessen warten Anfragen. Die Demo fragt, wie viel Abschalten spart **und gegen wen**: gegen „alle Server an“, gegen eine **passend bemessene, dauerhaft laufende Serverzahl** (englisch Static Provisioning) oder gegen den seltenen Wechsel zwischen zwei Serverzahlen („gemischt“). Anwendungsbeispiel, keine Beratung: Dienst und Zahlen sind erfunden.

## Warum dieses Problem

„Spart Abschalten Strom?“ klingt nach einer Ja-Nein-Frage. Die Antwort hängt aber vom Vergleich ab: Gegen „alle an“ spart die beste geprüfte Regel im Median 16,6 bis 33,1 % je Anlaufzeit (Befund 2), weil alle Server zu haben mehr kostet als nötig; naive Regeln wie „sofort aus“ brauchen bei langem Anlauf sogar mehr Strom (Befund 1). Eine einfache Vergleichslösung ist: genau so viele Server dauerhaft laufen lassen, wie die Wartevorgabe verlangt. Gegen diese Lösung bleibt bei langem Anlauf oft wenig übrig, und gegen den seltenen Wechsel zwischen zwei Serverzahlen sparen die geprüften Schaltregeln bei zufälliger Anlaufzeit ab 10 Bearbeitungszeiten in keinem der 72 untersuchten Fälle je Anlaufzeit mehr als 1 % (Mediane gegen gemischt: −1,1 % bei 10, −1,9 % bei 100). Der Vergleich mit einer passend gewählten festen Serverzahl ist nicht neu: Gandhi, Gupta, Harchol-Balter und Kozuch (2010) stellen dem Abschalten eine feste, optimal gewählte Serverzahl gegenüber (NEVEROFF), gemessen am Produkt aus Leistung und Antwortzeit; Gandhi, Harchol-Balter und Adan (2010) vergleichen das Abschalten dagegen mit dem Betrieb aller Server (ON/IDLE). Die Demo stellt die Gegner anschaulich nebeneinander und rechnet die Zahlen der zufälligen Anlaufzeit in der App live nach; die Simulationen (feste Anlaufzeit, unbekannte Last, Tag und Nacht) sind vorgerechnet und im Repo nachprüfbar. Das ist eine Gegenüberstellung, kein neues Ergebnis.

Die Kernfragen der App: 1. Spart sofortiges Abschalten Strom? 2. Wie viel spart die beste Schaltregel, und gegen wen? 3. Was ändert sich, wenn die Last unbekannt ist oder einem Tagesgang folgt? Die Wartevorgabe gilt im Langzeitmittel; in einzelnen Abschnitten darf länger gewartet werden.

## Modell

* M/M/k-Schlange mit Anlaufzeit: Poisson-Ankünfte mit Rate λ, exponentielle Bearbeitungszeit mit Mittel 1 (alle Zeiten sind in Bearbeitungszeiten angegeben), k gleiche Server, die Auslastung bei „alle an“ ist λ/k.
* Leistung in Einheiten eines arbeitenden Servers: arbeitend 1, im Anlauf 1, leer p (Voreinstellung 0,6), aus 0. Ausschalten geht sofort und kostet nichts; ein nicht mehr benötigter Anlauf wird abgebrochen.
* Wartevorgabe W\*: die mittlere Wartezeit im Langzeitmittel (Voreinstellung 0,1 Bearbeitungszeiten).
* Anlaufzeit **zufällig** (exponentiell mit Mittel D, exakte Rechnung, in der App live) oder **fest** (Simulation, vorgerechnet).

| Name in der App | Regel | Rolle |
|---|---|---|
| alle an | Alle k Server laufen immer. | schwacher Gegner |
| passend bemessen | Die kleinste Zahl n von Servern, deren Wartezeit nach Erlang C die Vorgabe hält, läuft dauerhaft, der Rest ist aus. | Hauptgegner |
| gemischt | Selten zwischen n−1 und n Servern wechseln, ohne auf die Schlange zu schauen, bis die mittlere Wartezeit im Langzeitmittel genau die Vorgabe ist. Grenzwert beliebig seltenen Wechsels, kein Betriebsplan: In den Abschnitten mit n−1 Servern liegt die Wartezeit über der Vorgabe. | zweiter Gegner |
| sofort aus | Jeder leere Server geht sofort aus, bei Bedarf läuft einer an. | naive Regel |
| Sockel mit Deckel | Soll = kleinerer Wert aus Deckel und dem größeren von Sockel und Zahl der Anfragen im System. Sockel = Deckel ist die Dauerlösung. | Schaltregel |
| Wartefrist | Ein leerer Server geht erst nach einer Frist aus, solange mehr als der Sockel an sind (jeder leere Server hat seine eigene Frist; exponentiell verteilt in der Rechnung, fest in der Simulation); Anlauf nur für wartende Anfragen, bis zum Deckel. | Schaltregel |
| Messregel | Schätzt alle Fenster/20 Bearbeitungszeiten die Last aus den Ankünften des letzten Fensters und stellt die passende Serverzahl (plus Zuschlag) ein. Keine reine Zustandsregel. | Regel bei unbekannter Last |
| Fahrplan (mit Vorlauf) | Feste Zeiten für Tag und Nacht; „mit Vorlauf“ heißt: die zusätzlichen Server starten eine Anlaufzeit vor Tagesbeginn. Setzt voraus, dass Zeitpunkt und Last je Lage bekannt sind. | Regel bei bekanntem Tagesgang |
| Obergrenze | Jede Regel braucht mindestens die arbeitenden Server, also die Last selbst; daraus folgt: Ersparnis gegen passend bemessen höchstens 1 − λ/P(n). | Schranke |

„Beste Regel“ heißt: die sparsamste Einstellung aus Dauerlösung, Sockel mit Deckel, Wartefrist und Wartefrist mit Sockel, die die Vorgabe hält. Das ist nicht das Optimum über alle Regeln. Alle Ersparnisse stehen in Prozent des **jeweiligen Gegners**; Unterschiede unter 0,5 % nennt die App „praktisch gleich“ (Setzung der App).

Die Annahmen stehen auch in der App (Expander „Wie wir das erreichen“, Reiter „Annahmen und Grenzen“):

* **Dienst:** ein erfundener Online-Dienst mit k gleichen Servern. Anfragen kommen zufällig (Poisson-Ankünfte), die Bearbeitung dauert im Mittel eine Bearbeitungszeit (exponentiell); alle Zeiten sind in Bearbeitungszeiten angegeben.
* **Leistung:** in Einheiten eines arbeitenden Servers. Ein arbeitender Server zählt 1, ein leerer Server den Wert der Leerlaufleistung (Voreinstellung 0,6), ein Server im Anlauf zählt 1, ein ausgeschalteter 0. Ausschalten geht sofort und kostet nichts; ein nicht mehr benötigter Anlauf wird abgebrochen.
* **Anlaufzeit:** exponentiell verteilt mit der gewählten Dauer als Mittel (exakte Rechnung), oder fest (Simulation, vorgerechnet).
* **Wartevorgabe:** die mittlere Wartezeit aller Anfragen im Langzeitmittel darf die Vorgabe nicht überschreiten. In einzelnen Abschnitten darf länger gewartet werden. Keine Vorgabe auf Perzentile.
* **Beste Regel** heißt: die sparsamste Einstellung aus Dauerlösung, Sockel mit Deckel, Wartefrist und Wartefrist mit Sockel, die die Vorgabe hält. Das ist nicht das Optimum über alle denkbaren Regeln.
* **Nicht modelliert:** Ruhezustände mit kürzerem Anlauf, Verschleiß und Schaltkosten über die Anlaufenergie hinaus, Kühlung, ungleiche Server, Abbrüche von Anfragen, reale Ankunftsspuren, Regeln mit Kenntnis der Restanlaufzeit.
* **Anwendungsbeispiel, keine Beratung:** Der Dienst und alle Zahlen sind erfunden; die Demo behauptet keine Erfahrung mit realen Rechenzentren.

## Methodik

**Zufällige Anlaufzeit: exakte Rechnung.** Die Schlange mit Anlaufzeit ist ein Markov-Prozess mit den Zuständen (Zahl der Anfragen n, Zahl der betriebsbereiten Server s). Ab n > Deckel sind alle Übergänge gleich; die Lösung ist dort matrix-geometrisch (Quasi-Geburts-Sterbe-Prozess), darunter wird ebenenweise eliminiert, ohne die Schlange abzuschneiden (`sva_kette.py`). Die mittlere Wartezeit folgt aus dem Gesetz von Little (W = E[N]/λ − 1). Die Leistung ergibt sich aus den Zeitanteilen von arbeitenden, leeren und anlaufenden Servern; deshalb braucht ein anderes p keine neue Rechnung. Die Dauerlösungen (passend bemessen, alle an) folgen aus Erlang C.

**Regelsuche.** Für jede Zelle (k, Auslastung, D) wird eine Regelmenge aufgezählt: Dauerlösung und Sockel mit Deckel für jeden Deckel und Sockel, Wartefrist ohne Sockel für jeden Deckel und 36 Fristraten (logarithmisch von 10⁻⁴ bis 10³), Wartefrist mit Sockel (Deckel k, Sockel in Schritten von max(1, k/10)). Die Suche bricht je Familie ab, sobald die mittlere Wartezeit die Vorgabe überschreitet (die Wartezeit fällt mit dem Sockel und steigt mit der Fristrate; `tests/test_oracle_suche.py` zählt für k = 4, 5 und 7 alles ohne Abbruch auf und bestätigt das gleiche Ergebnis; für k = 30 wird die Monotonie angenommen, nicht geprüft). Ein feineres Raster ändert wenig: in der Zelle k = 10, Auslastung 0,7, Anlaufzeit 0,1 (Raster 120 statt 36 Fristraten) 12,9 statt 12,8 %. Die Ersparnisse sind damit Untergrenzen für diese Regelmenge; ein feineres Raster, das die bisherigen Fristraten einschließt, kann sie nur erhöhen (das Raster mit 120 Fristraten enthält die 36 nicht).

**„Gemischt“.** Der Anteil der Zeit mit n−1 Servern wird so gewählt, dass die mittlere Wartezeit genau die Vorgabe ist. Wie selten gewechselt werden muss, rechnet `tools/sva_make_mischen.py` mit einer gemeinsamen Markov-Kette (Abschnitt, Zahl der Anfragen bis 700, Zustand des n-ten Servers).

**Feste Anlaufzeit, unbekannte Last, Tagesgang: Ereignissimulation** (`sva_sim.py`, numpy `default_rng`, nicht der ganzzahlige Zufallsgenerator des Portfolios: die Läufe haben bis zu rund 4 Millionen Anfragen (Tag und Nacht, lange Läufe der Zustandsregel) und der exakte Generator wäre dafür zu langsam; die Tests prüfen deshalb Bänder, keine Ziffern). Die Wartezeit wird je Anfrage als Beginn minus Ankunft gemessen. Eine Einstellung wird bei fester Anlaufzeit auf den Zufalls-Seeds 301 bis 304 gewählt (unbekannte Last: 301 bis 303, Tagesgang: 301 und 302; Wartezeit höchstens 0,97 · Vorgabe) und auf anderen Zufalls-Seeds bewertet (feste Anlaufzeit 401 bis 404, unbekannte Last 401 bis 403, Tagesgang 401 bis 406). **Bei Anlaufzeit ≥ 10 wird die Prüfung mit der zehnfachen Lauflänge und von zwei Anfangszuständen aus wiederholt** (alle Server an, und die Zahl der Regel); eine Einstellung gilt nur, wenn das Mittel der Wartezeit die Vorgabe hält, kein Lauf sie um mehr als 5 % überschreitet (feste Anlaufzeit, unbekannte Last) und die Ersparnis zwischen den Läufen und Anfangszuständen um höchstens 2 Punkte streut (bei unbekannter Last: die Leistung um höchstens 2 %). Im Tagesgang gilt die Vorgabe je Lage im Mittel der Läufe. Von jeder Familie werden nur die drei sparsamsten abgestimmten Einstellungen geprüft (im Tagesgang beim Fahrplan nur die sparsamste); findet sich keine gültige, steht „keine“ da. Das ist eine Grenze der Suche, kein Beweis, dass keine Regel gültig wäre.

**Verwandte Demos:** [mmc-queue-demo](https://github.com/sebastian-hanisch/mmc-queue-demo) (feste Serverzahl, Erlang C: „passend bemessen“ ist dieses Modell mit Leistung dazu), [square-root-staffing-demo](https://github.com/sebastian-hanisch/square-root-staffing-demo) (Bemessungsregel ohne Umschalten), [time-varying-arrivals-demo](https://github.com/sebastian-hanisch/time-varying-arrivals-demo) (Besetzung bei wechselnder Last ohne Anlaufzeit; hier macht der Anlauf den Vorlauf nötig) und [ski-rental-demo](https://github.com/sebastian-hanisch/ski-rental-demo) (mieten oder kaufen mit unbekannter Dauer: die Wartefrist ist eine verwandte Frage, hier mit Schlange und vielen Servern).

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen stammen aus der Neu-Messung mit dem Code dieses Repos (`tests/test_claims.py` bildet jede Zahl dieser Tabellen aus den Daten in `daten/` bzw. aus der exakten Rechnung nach). Voraussetzungen: erfundener Dienst, gleiche Server, Poisson-Ankünfte, exponentielle Bearbeitungszeit mit Mittel 1, Anlaufzeit zufällig (wo nicht „fest“ dasteht), Wartevorgabe als Langzeitmittel (0,1), Leerlaufleistung 0,6, Anlauf kostet volle Leistung.

**1. „Sofort aus“ ist keine Sparregel an sich.** In den 32 Zellen des Gitters (k ∈ {5, 10, 30}, Auslastung 0,3 bis 0,9, Anlaufzeit 0,1 / 1 / 10 / 100, Vorgabe 0,1, p = 0,6), in denen die Vorgabe mit k Servern erreichbar ist, braucht sofortiges Abschalten mehr Strom als „alle an“ in 13 Zellen (0 von 16 bei Anlaufzeit ≤ 1, 5 von 8 bei 10, 8 von 8 bei 100) und verletzt die Wartevorgabe in 26. Beispiel Langer Anlauf (30 Server, Auslastung 0,5, Anlaufzeit 100): 28,72 gegen 24,00 bei „alle an“, mittlere Wartezeit 5,19. Das Gitter hat 48 Zellen; in 16 ist die Vorgabe selbst mit allen Servern nicht erreichbar, sie zählen nicht mit. (`test_claims.py::test_sofort_aus_verbraucht_ab_langem_anlauf_mehr_als_alle_an`, `test_beispiel_langer_anlauf_sofort_aus`)

**2. Der Gegner entscheidet.** Median der Ersparnis der besten Regel über die 72 Fälle je Anlaufzeit (k ∈ {5, 10, 30}, Auslastung 0,3 bis 0,9, Vorgabe 0,02 / 0,1 / 0,5, p ∈ {0,3; 0,6; 0,9}, nur erreichbare Fälle), zufällige Anlaufzeit:

| Anlaufzeit | gegen alle an | gegen passend bemessen | gegen gemischt | Fälle über 1 % gegen gemischt |
|---|---|---|---|---|
| 0,1 | 33,1 % | 15,8 % | 12,0 % | 69 |
| 1 | 21,5 % | 5,0 % | 2,1 % | 45 |
| 10 | 16,7 % | 1,3 % | −1,1 % | 0 |
| 100 | 16,6 % | 0,5 % | −1,9 % | 0 |

Von den Fällen, in denen die Regel gegen „alle an“ mehr als 10 % spart, bleiben gegen passend bemessen höchstens 1 % übrig in 0 von 64 (Anlaufzeit 0,1), 4 von 55 (1), 20 von 46 (10) und 26 von 46 (100). (`test_mediane_je_anlaufzeit`, `test_von_den_faellen_mit_viel_gegen_alle_an_bleibt_gegen_passend_wenig_uebrig`)

**3. „Gemischt“ ist selbst ein Gewinn gegenüber der ganzzahligen Lösung.** Median 3,0 %, Maximum 18,3 %, über 1 % in 220 von 288 Fällen (55 je Anlaufzeit; gemischt hängt nicht von der Anlaufzeit ab). In den Abschnitten mit n−1 Servern liegt die Wartezeit über der Vorgabe (Median das 1,56-fache, Maximum das 2,95-fache). Der Wechsel muss selten sein: bei Anlaufzeit 100 erreicht eine mittlere Zykluslänge von 10 000 Bearbeitungszeiten 92,6 bis 98,0 % des Grenzwerts (7 Zellen); bei Zykluslänge 100 braucht „gemischt“ in 6 der 7 Zellen mehr Leistung als gar nicht zu wechseln, und in 4 davon wird die Vorgabe auch beim kleinsten gerechneten Anteil mit n−1 Servern verfehlt. (`test_gemischt_ist_selbst_ein_gewinn_und_wartet_in_den_abschnitten_laenger`, `test_wechsel_muss_selten_sein`)

**4. Ergebnistabelle des Grundfalls** (k = 10, Vorgabe 0,1, p = 0,6; Ersparnis der besten Regel in Prozent des Gegners). Zufällige Anlaufzeit: exakte Rechnung. Fest: Simulation, beste gültige Regel (± Standardfehler über die Prüf-Zufalls-Seeds); „0“ heißt: keine der geprüften Einstellungen hält die Vorgabe.

| Auslastung | Anlaufzeit | gegen alle an | gegen passend bemessen | gegen gemischt | fest: gegen passend bemessen | fest: gegen gemischt |
|---|---|---|---|---|---|---|
| 0,3 | 0,1 | 55,2 | 32,7 | 25,4 | 32,4 ± 0,06 | 25,0 |
| 0,3 | 1 | 43,9 | 15,8 | 6,6 | 10,2 ± 0,01 | 0,4 |
| 0,3 | 10 | 38,3 | 7,4 | −2,7 | 6,9 ± 0,21 | −3,2 |
| 0,3 | 100 | 36,5 | 4,8 | −5,6 | 0 | – |
| 0,5 | 0,1 | 33,4 | 21,7 | 18,7 | 20,9 ± 0,07 | 17,9 |
| 0,5 | 1 | 22,2 | 8,5 | 5,0 | 4,6 ± 0,02 | 1,0 |
| 0,5 | 10 | 16,5 | 1,7 | −2,0 | 0,2 ± 0,04 | −3,6 |
| 0,5 | 100 | 16,2 | 1,4 | −2,3 | 0 | – |
| 0,7 | 0,1 | 12,8 | 12,8 | 11,4 | 10,8 ± 0,05 | 9,4 |
| 0,7 | 1 | 3,6 | 3,6 | 2,1 | 0,6 ± 0,02 | −0,9 |
| 0,7 | 10 | 1,0 | 1,0 | −0,5 | 0 | – |
| 0,7 | 100 | 0,7 | 0,7 | −0,8 | 0 | – |

(`test_ergebnistabelle_des_grundfalls`, `test_fest_spart_in_jeder_zelle_weniger_als_zufaellig_und_selten_mehr_als_ein_prozent`)

**5. Feste statt zufälliger Anlaufzeit findet die Suche weniger.** In allen 16 geprüften Zellen (k = 10: Auslastung 0,3 / 0,5 / 0,7 mit Anlaufzeit 0,1 / 1 / 10 / 100; k = 30: Auslastung 0,3 und 0,5 mit Anlaufzeit 1 und 10) ist die Ersparnis mit fester Anlaufzeit kleiner als mit zufälliger. Der Vergleich ist nicht ganz gleichartig: bei fester Anlaufzeit durchsucht die Suche eine kleinere Regelmenge (drei Kandidaten je Familie, Abstimmen mit 0,97 · Vorgabe) und prüft strenger als bei zufälliger. Ein Beispiel spricht dafür, dass auch das Modell mitspielt (Nachprüfung, nicht in `daten/`): die beste Regel der exakten Rechnung (k = 10, Auslastung 0,5, Anlaufzeit 1) hat bei fester Anlaufzeit eine längere Wartezeit (0,14 statt 0,099, simuliert mit 4 Zufalls-Seeds zu je 200 000 Anfragen); vermutlich, weil mehrere gleichzeitig anlaufende Server bei fester Dauer nicht schneller fertig werden (nicht geprüft). Über 1 % gegen passend bemessen sind es 7 Zellen, über 1 % gegen gemischt 3 (die drei mit Anlaufzeit 0,1 bei k = 10: 25,0 / 17,9 / 9,4 %); bei Auslastung 0,5 und Anlaufzeit 1 liegt die Zelle mit 0,98 % auf der Schwelle (1,03 % mit der simulierten Leistung der Dauerlösung als Bezug). **Bei Auslastung 0,3 und fester Anlaufzeit 100 hält keine geprüfte Einstellung die Vorgabe** (in den langen Prüfläufen mit 1,5 Millionen Anfragen hält die Wartefrist 55 mit Deckel 6 beim ersten Zufalls-Seed die Vorgabe, Wartezeit 0,095 bei 7,1 % Ersparnis, beim zweiten (Start mit allen Servern an) nicht, Wartezeit 0,116 bei 9,6 %: möglicherweise bleibt das System je nach Zufall länger im Zustand mit mehr oder weniger Servern, nicht geprüft; die kurzen Abstimmläufe mitteln darüber hinweg und zeigten dort 3,5 %). Bei Anlaufzeit 10 und Auslastung 0,3 hält die Wartefrist 30: 6,9 ± 0,2 % gegen passend bemessen. (`test_bei_last_03_und_anlaufzeit_100_haelt_keine_regel_die_vorgabe`, `test_bei_last_03_und_anlaufzeit_10_hat_die_wartefrist_6_9_prozent`)

**6. Unbekannte Last ist ein Gegenfall zu Befund 2.** 30 Server, geplante Last 15, die wahre Last ist über lange Zeit konstant und liegt bei 0,8 bis 1,2 (Spanne ±20 %) bzw. 0,6 bis 1,4 (±40 %) mal der geplanten, je fünf Werte. Eine Einstellung muss die Vorgabe 0,1 bei **jeder** dieser Lasten halten; die Leistung ist das Mittel über die fünf Lagen. Gegner: die auf die größte Last bemessene Dauerlösung („passend zur größten Last“) und deren gemischte Variante. „Last bekannt“ (die je Last passend bemessene Serverzahl) ist nur ein Maßstab, keine Regel. Die Messregel schätzt die Last aus den Ankünften des letzten Fensters (Fenster 100, 300 oder 1000 Bearbeitungszeiten, je Zelle auf den Abstimm-Zufalls-Seeds gewählt) und stellt die passende Serverzahl ein; sie ist keine reine Zustandsregel. Klammern: Ersparnis gegen passend zur größten Last / gegen gemischt zur größten Last.

*Feste Anlaufzeit (Simulation, bei Anlaufzeit ≥ 10 zehnfache Lauflänge und zwei Anfangszustände):*

| Anlaufzeit | Spanne | passend zur größten Last | gemischt zur größten Last | Wartefrist mit Sockel (Ersparnis gegen passend / gemischt) | Messregel (Ersparnis gegen passend / gemischt) | Maßstab „Last bekannt“ |
|---|---|---|---|---|---|---|
| 1 | ±20 % | 19,20 (22 Server) | 18,91 | 17,89 (6,8 % / 5,4 %) | 17,23 (10,2 % / 8,9 %) | 17,28 |
| 1 | ±40 % | 21,00 (25 Server) | 20,79 | 17,82 (15,1 % / 14,3 %) | 17,22 (18,0 % / 17,2 %) | 17,28 |
| 10 | ±20 % | 19,20 (22 Server) | 18,91 | 18,37 (4,3 % / 2,8 %) | 17,25 (10,2 % / 8,8 %) | 17,28 |
| 10 | ±40 % | 21,00 (25 Server) | 20,79 | 18,29 (12,9 % / 12,0 %) | 17,24 (17,9 % / 17,1 %) | 17,28 |
| 100 | ±20 % | 19,20 (22 Server) | 18,91 | keine gültige Einstellung | 17,26 (10,1 % / 8,7 %) | 17,28 |
| 100 | ±40 % | 21,00 (25 Server) | 20,79 | keine gültige Einstellung | 17,25 (17,9 % / 17,0 %) | 17,28 |

*Zufällige Anlaufzeit (Wartefrist mit Sockel exakt gerechnet, Messregel simuliert):*

| Anlaufzeit | Spanne | passend zur größten Last | gemischt zur größten Last | Wartefrist mit Sockel (Ersparnis gegen passend / gemischt) | Messregel (Ersparnis gegen passend / gemischt) | Maßstab „Last bekannt“ |
|---|---|---|---|---|---|---|
| 1 | ±20 % | 19,20 (22 Server) | 18,91 | 17,09 (11,0 % / 9,6 %) | 17,23 (10,2 % / 8,9 %) | 17,28 |
| 1 | ±40 % | 21,00 (25 Server) | 20,79 | 17,07 (18,7 % / 17,9 %) | 17,22 (18,0 % / 17,2 %) | 17,28 |
| 10 | ±20 % | 19,20 (22 Server) | 18,91 | 18,19 (5,3 % / 3,8 %) | 17,25 (10,2 % / 8,8 %) | 17,28 |
| 10 | ±40 % | 21,00 (25 Server) | 20,79 | 18,10 (13,8 % / 12,9 %) | 17,24 (17,9 % / 17,1 %) | 17,28 |
| 100 | ±20 % | 19,20 (22 Server) | 18,91 | 18,39 (4,2 % / 2,7 %) | 17,25 (10,1 % / 8,7 %) | 17,28 |
| 100 | ±40 % | 21,00 (25 Server) | 20,79 | 18,32 (12,8 % / 11,9 %) | 17,25 (17,9 % / 17,0 %) | 17,28 |

Die Messregel hält die Vorgabe bei jeder Lage in allen 12 Zellen und spart gegen die auf die größte Last bemessene Lösung 10,1 bis 10,2 % (±20 %) bzw. 17,9 bis 18,0 % (±40 %), praktisch gleich für Anlaufzeit 1, 10 und 100 (konstante wahre Last; „hält“ heißt hier: im Mittel über die Läufe). Die Wartefrist mit Sockel spart bei fester Anlaufzeit weniger als die Messregel und fällt mit der Anlaufzeit: 6,8 / 4,3 % (±20 %, Anlaufzeit 1 / 10) und 15,1 / 12,9 % (±40 %); **bei fester Anlaufzeit 100 hält keine der drei geprüften Einstellungen die Vorgabe bei jeder Last** (bei einer der beiden kleinsten Lasten liegt die Wartezeit in den langen Läufen im Mittel über der Vorgabe). Bei zufälliger Anlaufzeit liegt die Wartefrist zwischen 4,2 und 18,7 % unter der passend bemessenen und zwischen 2,7 und 17,9 % unter der gemischten Lösung; dort spart sie bei Anlaufzeit 1 mehr als die Messregel (11,0 / 18,7 % gegen 10,2 / 18,0 %, ±20 % / ±40 %), bei 10 und 100 weniger. Dass die Messregel mit 17,22 bis 17,26 knapp unter dem Maßstab „Last bekannt“ (17,28) liegt, kommt vermutlich vom Schwanken zwischen zwei Serverzahlen (nicht geprüft; ihre Wartezeit liegt je Lage zwischen 0,06 und 0,09, also unter der Vorgabe). Die exakt gerechnete Wartefrist hält die Vorgabe an den fünf Lasten; zwischen ihnen (Raster von 0,05 der geplanten Last) liegt die Wartezeit in einer Zelle (±40 %, Anlaufzeit 1) bei höchstens 0,1002, also knapp über der Vorgabe. (`test_claims.py::test_unbekannte_last_*`)

**7. Tag und Nacht.** 20 Server, Tageslast 15, Nachtlast 15 durch 2 bzw. 4, Tag und Nacht je 500 Bearbeitungszeiten (feste Dauern), **feste** Anlaufzeit, Vorgabe 0,1 für die Anfragen **jeder** Lage (nicht gemittelt über beide). Bezug: die für den Tag bemessene Dauerlösung (19 Server). Ersparnis gegen diese Lösung in Prozent, ± Standardfehler über 6 Prüf-Zufalls-Seeds (3 bei den langen Läufen der Zustandsregel); „mit Vorlauf“ heißt: die zusätzlichen Server starten eine Anlaufzeit (die Zeile mit D = 10 also zehn Bearbeitungszeiten) vor Tagesbeginn. Der Fahrplan setzt voraus, dass Zeitpunkt und Last je Lage bekannt sind; die Zustandsregel (Sockel mit Deckel oder Wartefrist) kennt nur den aktuellen Zustand. Geprüft werden beim Fahrplan nur sechs Kandidaten je Zelle: 19 oder 20 Server am Tag und nachts die für die Nacht passend bemessene Zahl (7 bei 4 : 1, 11 bei 2 : 1) bis diese Zahl plus 2; „Vorgabe bei keinem geprüften Fahrplan erreicht“ gilt nur für diese sechs Kandidaten (abgestimmt wird auf den Zufalls-Seeds 301 und 302, geprüft wird der sparsamste abgestimmte).

| Tag : Nacht | Anlaufzeit | Fahrplan ohne Vorlauf | Fahrplan mit Vorlauf | beste Zustandsregel |
|---|---|---|---|---|
| 2 : 1 | 1 | 15,3 ± 0,01 % | 15,2 ± 0,01 % | 15,2 ± 0,03 % |
| 2 : 1 | 10 | 13,2 ± 0,01 % | 14,8 ± 0,01 % | 8,9 ± 0,02 % |
| 2 : 1 | 50 | Vorgabe bei keinem geprüften Fahrplan erreicht | 12,7 ± 0,01 % | 0 (keine geprüfte Zustandsregel besser als die Tageslösung) |
| 4 : 1 | 1 | 23,7 ± 0,00 % | 23,7 ± 0,00 % | 23,2 ± 0,04 % |
| 4 : 1 | 10 | Vorgabe bei keinem geprüften Fahrplan erreicht | 23,0 ± 0,00 % | 2,7 ± 0,04 % |
| 4 : 1 | 50 | Vorgabe bei keinem geprüften Fahrplan erreicht | 19,8 ± 0,00 % | 0 (keine geprüfte Zustandsregel besser als die Tageslösung) |

Bei langem Anlauf ist der Fahrplan mit Vorlauf weit besser als jede geprüfte Zustandsregel (D = 50: 12,7 bzw. 19,8 % gegen 0). Ohne Vorlauf hält keiner der sechs geprüften Fahrpläne die Vorgabe bei 2 : 1 mit D = 50 sowie bei 4 : 1 mit D = 10 und 50 (die zusätzlichen Server sind bei Tagesbeginn noch nicht bereit); das gilt nur für diese Kandidaten. Mit mehr Nachtservern geht es auch ohne Vorlauf, aber mit weniger Ersparnis als mit Vorlauf. Nachprüfung mit denselben Funktionen auf den Zufalls-Seeds 401 und 402 (rund 400 000 Anfragen, nicht in `daten/`), Ersparnis gegen die 19 Dauerserver: 4 : 1, D = 10: 13,7 bis 13,9 % mit 12 Nachtservern (Wartezeit am Tag 0,09); 4 : 1, D = 50: 3,7 bis 3,8 % mit 17 Nachtservern (0,08); 2 : 1, D = 50: 5,4 % mit 16 Nachtservern, die Wartezeit am Tag liegt dort je nach Zufalls-Seeds zwischen 0,097 und 0,104, also an der Vorgabe (mit Vorlauf in derselben Reihenfolge 23,0 / 19,8 / 12,7 %). Bei Anlaufzeit 1 liegen die drei Verfahren nahe beieinander (15,2 bis 15,3 % bzw. 23,2 bis 23,7 %). Die Zustandsregel bei Anlaufzeit 10 und 4 : 1 (2,7 %) hält die Vorgabe am Tag nur knapp (mittlere Wartezeit 0,0995). (`test_claims.py::test_tag_*`)

**8. Leerlaufleistung.** Median der Ersparnis gegen passend bemessen (Vorgabe 0,1, je 8 Fälle): bei Anlaufzeit 1: 2,1 % (p = 0,3), 6,1 % (0,6), 10,2 % (0,9); bei Anlaufzeit 100: 0,1 / 1,1 / 1,8 %. (`test_median_nach_leerlaufleistung`)

**9. Im Grundfall hilft eine große Serverzahl dem Gegner.** Im Grundfall (p = 0,6, Vorgabe 0,1, Auslastung 0,5, Anlaufzeit 1) spart die beste Regel gegen passend bemessen bei k = 5 / 10 / 30 noch 10,2 / 8,5 / 3,4 %. Das gilt nicht in jeder Zelle: die ganzzahlige Rundung der passenden Serverzahl spielt mit (Auslastung 0,2, Anlaufzeit 3, Vorgabe 0,1, p = 0,6: 6,0 / 0,7 / 2,1 %). (`test_grosse_serverzahl_hilft_dem_gegner`)

**Voreinstellungen** (Ersparnis gegen alle an / passend bemessen / gemischt): Start 22,2 / 8,5 / 5,0 %; Kurzer Anlauf 33,4 / 21,7 / 18,7 %; Langer Anlauf 28,0 / 0,7 / −1,6 %; Wenig Last 43,9 / 15,8 / 6,6 %; Hohe Last 1,0 / 1,0 / −0,5 %. (`test_voreinstellungen_zeigen_die_genannten_ersparnisse`)

**Handrechnung** (Reiter „Von Hand“ in der App, exakt mit Brüchen in `tests/test_handbeispiel.py`): Ein Server, λ = 1/2, p = 3/5: immer an 4/5 Leistung und Wartezeit 1; sofort aus mit zufälligem Anlauf D = 1: 2/3 und 2 (fest: 11/6), mit D = 4: 5/6 > 4/5. Bei einem Server und sofortigem Abschalten spart Abschalten Strom genau dann, wenn λD < p/(1−p); die Wartezeit steigt dabei um D (hier von 1 auf 1 + D). λ = 1, fünf Server, Vorgabe 1/10: drei Server genügen (Wartezeit 1/22; mit zwei wären es 1/3), Leistung 11/5 = 2,2, das sind 35,3 % gegen „alle an“, ohne zu schalten; gemischt: Anteil 18/95 mit zwei Servern, Leistung 991/475 ≈ 2,086, weitere 5,2 %. Mehr als 6/11 = 54,5 % gegen die drei Server ist unmöglich.

## Befunde und Korrekturen gegenüber der ersten Rechnung

* **Feste Anlaufzeit bei Auslastung 0,3 und Anlaufzeit 100:** Die erste Rechnung ergab auf kurzen Läufen rund 4,2 % Ersparnis. Mit zehnmal längeren Läufen und zwei Anfangszuständen liegt die Wartezeit der geprüften Regeln je nach Zufalls-Seed über oder unter der Vorgabe (siehe Befund 5); die Zahl gilt nicht und steht nirgends. Seitdem wird jede simulierte Zelle mit Anlaufzeit ≥ 10 so geprüft.
* **Auslastung 0,7, Anlaufzeit 0,1 (zufällig):** 12,8 % statt der früher gemessenen 13,3 %; die Regelmenge dieser Demo hat 36 Fristraten (ein Raster mit 120 Fristraten gibt 12,9 %). Auslastung 0,3, Anlaufzeit 1 gegen gemischt: 6,6 % statt 6,7 %; Median bei Anlaufzeit 1 gegen passend bemessen 5,0 % statt 5,3 % (Regelmenge und Zählung der erreichbaren Fälle weichen ab).
* **Sofort aus:** Gezählt werden nur Zellen, in denen die Vorgabe erreichbar ist (32 statt 48), deshalb 13 statt der früher genannten 21 Zellen mit mehr Strom als „alle an“.
* **Vorsicht bei Zykluslänge 100 („gemischt“):** In 4 von 7 Zellen mit Anlaufzeit 100 wird die Vorgabe auch beim kleinsten gerechneten Anteil verfehlt; die Linie zeigt dann Leistung ohne gehaltene Vorgabe. Die App weist darauf hin.
* **Unbekannte Last, feste Anlaufzeit 100:** die erste Rechnung hatte eine Wartefrist mit Sockel (12,7 % gegen passend bemessen, 11,8 % gegen gemischt bei ±40 %). Mit zehnfacher Lauflänge und zwei Anfangszuständen hält keine der drei geprüften Einstellungen die Vorgabe bei jeder Last; dort steht jetzt „keine gültige Einstellung“, nur die Messregel bleibt (17,9 % bzw. 10,1 %).
* **Unbekannte Last, zufällige Anlaufzeit:** die Wartefrist liegt 4,2 bis 18,7 % (gegen gemischt: 2,7 bis 17,9 %) unter den Gegnern; die erste Rechnung nannte als Obergrenze 25,1 % (24,3 %). Die Suche hier nimmt Sockel in Zweierschritten und 25 Fristraten; woher der Unterschied kommt, wurde nicht geprüft.
* **Tag und Nacht:** Zustandsregel bei 2 : 1 und Anlaufzeit 10: 8,9 % statt 9,2 %; bei 4 : 1 und Anlaufzeit 10 hält die gefundene Regel die Vorgabe knapp (Wartezeit 0,0995 am Tag, 2,7 %), die erste Rechnung hatte dort 2,8 % mit verletzter Vorgabe (andere Regelmenge und andere Zufalls-Seeds; Ursache nicht geprüft).

## Ehrliche Grenzen

* **Beste Regel ist die beste geprüfte Einstellung** einer begrenzten Regelmenge, nicht das Optimum. Ein lineares Programm über alle Regeln, die Zahl der Anfragen und der eingeschalteten Server kennen, liefert eine untere Schranke; `tests/test_oracle_schranke.py` prüft nur kleine k (4 und 5), dass keine Regel der App darunter liegt. Wie weit die Schranke bei k = 10 bis 30 unter der besten Regel liegt, wurde in dieser Demo nicht gemessen; die Aussage „keine Regel schlägt gemischt“ gilt deshalb nur für die geprüften Regeln.
* **Feste Anlaufzeit:** Pro Familie werden nur die drei sparsamsten abgestimmten Einstellungen geprüft; „keine gültige Regel“ heißt „keine dieser drei“. Nur 16 Zellen (k = 10 und 30, p = 0,6, Vorgabe 0,1); k = 5 und 20, andere Vorgaben und p sind nicht gemessen. Simuliert wird mit endlichen Läufen: Anteile und Ersparnisse sind Mittel über 4 Zufalls-Seeds mit Standardfehler, kein exakter Wert.
* **Unbekannte Last:** nur k = 30, geplante Last 15, p = 0,6, Vorgabe 0,1; die wahre Last ist über lange Zeit konstant (keine Änderung während des Betriebs). Die Messregel ist keine reine Zustandsregel; „Last bekannt“ ist nur Maßstab.
* **Tag und Nacht:** nur 20 Server, Tageslast 15, eine Phasenlänge (500 Bearbeitungszeiten), Anlaufzeit höchstens 50; Zeitpunkte und Lasten sind exakt bekannt. Eine reale Tageslast ändert sich allmählich. Der Fahrplan wird nur mit sechs Kandidaten geprüft (Nachtserver höchstens die passende Zahl plus 2); „Vorgabe bei keinem geprüften Fahrplan erreicht“ heißt deshalb nicht, dass ohne Vorlauf kein Fahrplan die Vorgabe hielte: Gegenfälle mit mehr Nachtservern stehen in Befund 7 (4 : 1, D = 10: 13,7 bis 13,9 %; 4 : 1, D = 50: 3,7 bis 3,8 %; 2 : 1, D = 50: 5,4 %).
* **Suchraster:** Die Fristraten stammen aus einem Raster mit 36 Punkten und lassen dadurch teils Wartezeit ungenutzt; die beste Leistung ist deshalb über die Anlaufzeit nicht durchgehend monoton. In 6 benachbarten Anlaufzeit-Paaren (alle von 30 auf 100) sinkt die Leistung der besten Regel, um höchstens 1,3 %: z. B. k = 5, Auslastung 0,3, Vorgabe 0,1, p = 0,6: 2,823 bei Anlaufzeit 30 (Wartezeit 0,087) gegen 2,788 bei Anlaufzeit 100 (Wartezeit 0,0998). Die Ursache liegt im Suchraster; ein Rechenfehler wurde nicht gefunden.
* **Zahlen sind erfunden:** gleiche Server, Poisson-Ankünfte, exponentielle Bearbeitung. Es gibt keine Aussage über reale Rechenzentren. Ob Anlaufzeiten in der Praxis weniger schwanken als eine Exponentialverteilung, wurde nicht belegt; deshalb zeigt die App beide Fälle.
* **Rechenzeit:** Die App rechnet bis k = 30 live. Gemessen (lokal, ein Kern): Die Regelsuche mit Zwischenspeicher je (k, Auslastung, Anlaufzeit, Vorgabe) braucht für k = 10 im Median 0,26 s, höchstens 0,54 s (119 Zellen des Reglergitters mit erreichbarer Vorgabe); für k = 30 im Median 1,65 s, höchstens 4,5 s (147 Zellen; am längsten bei Vorgabe 0,5 und Auslastung 0,3). Bei k = 30 liegt ein Teil der Zellen damit über der angestrebten Grenze von etwa 2 Sekunden; die App zeigt dabei einen Hinweis „Rechne die Regelsuche“. Die Zeit auf der Streamlit-Cloud ist nicht gemessen.
* **Zufall:** numpy `default_rng` mit festem Zufalls-Seed; die Tests prüfen Bänder, keine Ziffern.

## Verifikation

234 Tests (`pytest tests/`, seriell). Die Orakel-Tests rechnen die Größen aus den Annahmen auf einem anderen Weg neu:

- **Orakel:** `tests/test_oracle_kette.py` (die exakte Rechnung gegen eine dichte Gleichgewichtsrechnung auf der abgeschnittenen Zustandsmenge mit `numpy.linalg.lstsq`, Dauerlösungen gegen die Formel mit Fakultäten, Ereignissimulation gegen die Kette im Band), `tests/test_oracle_suche.py` (die Suche mit Abbruch gegen die vollständige Aufzählung; Wartezeit fällt mit dem Sockel und steigt mit der Fristrate), `tests/test_oracle_schranke.py` (lineares Programm als untere Schranke für alle Regeln, die Zahl der Anfragen und der eingeschalteten Server kennen, k = 4 und 5: keine Regel der App liegt darunter).
- **Handrechnung:** `tests/test_handbeispiel.py` (die drei Handbeispiele mit exakten Brüchen gegen die Rechnung der App und im Band gegen die Simulation) und `tests/test_einheiten.py` (Übergangsblöcke, Erlang C, Gegner, Regelsuche und Ereignisse der Simulation an Mini-Instanzen, deren Bearbeitungszeiten vorgegeben sind und von Hand gerechnet wurden).
- **Definitionen und Eigenschaften:** `tests/test_definitionen.py` (Wartezeit je Anfrage direkt gemessen gegen Little; arbeitende Server im Mittel = Last; Leistung = arbeitend + p · leer + Anlauf; Anteil wartender Anfragen = Erlang C), `tests/test_eigenschaften_anlauf.py` (Leistung ≥ Last, beste Regel nie schlechter als passend bemessen, Ersparnis ≤ Obergrenze, Leistung linear in p, längerer Anlauf spart in der getesteten Zelle nie mehr (in der Rasteraufzählung gibt es vereinzelt Ausnahmen, siehe Ehrliche Grenzen), mehr vorhandene Server verschlechtern die geschachtelten Familien nie, gleicher Zufalls-Seed gleiches Ergebnis).
- **Zahlen:** `tests/test_claims.py` bildet jede Zahl der Befunde aus `daten/` und der exakten Rechnung nach; `tests/test_verdicts.py` prüft jede Schwelle und jede Zahl der Verdikte an von Hand gesetzten Werten; `tests/test_texte.py` (die Annahmen der App stehen wörtlich in der README, keine Planungswörter).
- **Vorrechnung:** `tests/test_vorrechnung.py` (Form und Stichprobe der Neu-Rechnung für `karte.json` und `mischen.json`); die Simulationsdateien prüft `python tools/sva_make_<name>.py --check` (frische Zufalls-Seeds 901 bis 904, Band von vier Standardfehlern): `karte` (16 Fälle), `mischen` (2 Zellen), `fest` (2 Zellen), `last` (2 Zeilen) und `tag` (1 Zelle) stimmen mit den Dateien überein.
- **Oberfläche:** AppTest-Rauchtest (jeder Button, jeder Regler am Minimum und Maximum), Layout (Schnellstart oben in der Seitenleiste, fester Kopf, aktives Preset hervorgehoben, jede Änderung eines Reglers hebt die Markierung auf), Footer, Laufzeit-Importe, Hilfsmodul-Neuladen (`modul_frisch.py`).
- **Plattform:** Die Tests laufen unter Windows und unter Linux in der CI (GitHub Actions, Python 3.12). Die Zufallszahlen von numpy sind nicht bitgleich zwischen Plattformen, die Tests prüfen deshalb Bänder statt Ziffern; die Simulation nutzt `numpy.random.default_rng`, nicht SplitMix64.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App: Ergebnis, Kernfragen mit vier Reitern, Expander „Wie wir das erreichen“ |
| `modul_frisch.py` | lädt Hilfsmodule nach einem Update neu (Streamlit Cloud) |
| `requirements.txt`, `requirements-dev.txt` | Laufzeit-Bibliotheken (ungepinnt); Entwicklung zusätzlich pytest und scipy (nur Orakel-Tests und Vorrechnung) |
| `sva_kette.py` | exakte Rechnung der Schlange mit Anlaufzeit (matrix-geometrisch), Erlang C, passend bemessen, gemischt |
| `sva_regeln.py` | Regelsuche, Gegner, Vergleich, Ersparnis |
| `sva_sim.py` | Ereignissimulation (feste Anlaufzeit, Messregel, Fahrplan) |
| `sva_constants.py` | Regler-Grenzen, feste Annahmen, Farben, Voreinstellungen, Annahmentext |
| `sva_evaluation.py` | Zahlenformate, Verdikte, Regeltexte |
| `sva_daten.py` | lädt die vorgerechneten Dateien |
| `sva_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `sva_pdf_export.py` | PDF der Ergebnistabelle (erst nach Klick) |
| `sva_layout.py` | fester Kopf (Stylesheet) |
| `sva_presets.py` | Permalink (Begrenzen und Einrasten), Voreinstellungen, Hervorhebung des aktiven Presets |
| `daten/karte.json`, `mischen.json`, `fest.json`, `last.json`, `tag.json` | vorgerechnete Ergebnisse (exakte Rechnung bzw. Simulation) |
| `tools/sva_make_karte.py`, `_mischen.py`, `_fest.py`, `_last.py`, `_tag.py` | Vorrechnung mit `--check` |
| `tools/sva_readme_tabellen.py` | erzeugt die Tabellen dieser README aus den Daten |
| `tests/` | Mini-Instanzen von Hand, Orakel, Eigenschaften, Zahlen der README, Verdikte, Presets, Layout, AppTest-Rauchtest, Footer, Laufzeit-Importe |

## Bewusst nicht umgesetzt

* Ruhezustände mit kürzerem Anlauf, Verschleiß, Schaltkosten über die Anlaufenergie hinaus, Kühlung, ungleiche Server, Perzentile der Wartezeit, reale Ankunftsspuren, Regeln mit Kenntnis der Restanlaufzeit: nicht Teil des Modells.
* Serverzahl über 30 (die Live-Rechnung wird zu langsam) und freie Wahl von Vorgabe und Leerlaufleistung in den vorgerechneten Reitern: dort gilt Vorgabe 0,1 und p = 0,6.
* Ein zweites Wartemaß (Anteil wartender Anfragen) und lognormale Bearbeitungszeiten: nicht gerechnet.
* Eine Regelfamilie mit Reserve (Soll = Zahl der Anfragen + r): nicht aufgenommen.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Die Vorrechnung lässt sich mit `python tools/sva_make_karte.py --check` (und `sva_make_mischen`, `sva_make_fest`, `sva_make_last`, `sva_make_tag`) prüfen; die Skripte schreiben bei Aufruf ohne `--check` die Dateien in `daten/` neu (Minuten bis eine Stunde, zwei Prozesse).

Gebaut mit Streamlit, Plotly, NumPy, pandas und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zum Thema: [IT-Systeme und Rechenzentren](https://sebastianhanisch.net/it-systeme-rechenzentren-optimierung.html).
