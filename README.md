# Was stimmt an meiner Belohnung nicht?

**Live:** https://sebastianhanisch-reward-verfahrenswahl-demo.streamlit.app/ · **Code:** https://github.com/sebastianhanisch-net/reward-verfahrenswahl-demo

Ein Wegweiser und das **Stück 8** der Reihe „Reward Design: Die Belohnung ist die Stellschraube“. Ein Lagerroboter soll in einem Labyrinth aus Regalen möglichst schnell zur Packstation fahren,
und seine **Belohnung** besteht aus Bausteinen (ein Abzug je Schritt, ein Bonus fürs Näherkommen, eine Strafe für Gefahrzellen, ein Potenzial). Tut der Roboter etwas anderes, als du wolltest, fragt die Seite:
**Welcher Baustein ist schuld, und welcher Eingriff aus den Stücken 1 bis 7 der Reihe passt dann?** Die Antwort kommt von einer **vorab eingefrorenen Regel**, einem Entscheidungsbaum mit Zahlen; die Messung sagt, wie oft sie in
ihren Voraussetzungen recht hatte. **Erst den schuldigen Baustein finden, dann nur den ändern.**

Die App ist ein Fragebogen, kein Rechner: links das Symptom und die Zahlen der Belohnung, in der Mitte die Regel mit deinen Zahlen, ein Labyrinth vorher und nachher, die Messung und das Beispiel mit zwei Fehlern zugleich.

## Die Symptomkarte

| Was man sieht | Verdacht (Baustein) | Ab welcher Zahl | Eingriff | Stück |
|---|---|---|---|---|
| Der Roboter **steht**, der Schritt ist positiv | Lebensbonus: Warten bringt mehr als Ankommen | Schritt größer als 0,101 | Schritt auf −1 (M1) | 1 |
| Der Roboter steht, ein Potenzial ist im Spiel | Potenzial am Ziel zu tief | Φ(Ziel) unter −110,10 (nur das Ziel zählt: unter −10,10) oder Φ(Gefahr) nicht 0 | Φ(Ziel), Φ(Gefahr) auf 0 (M3) | 3 |
| Der Roboter **kommt nicht an**, fährt hin und her | Bonus fürs Näherkommen ohne Abzug fürs Wegfahren | Bonus ab 2,236 (bei p = 0); die Regel warnt ab 1,789 | Bonus als Potenzial (M5) oder weglassen (M5w) | 5 |
| Er **wartet vor der Gefahr** oder nimmt einen Umweg | Strafe zu hoch | Strafe über dem Dreifachen der wahren Kosten (Voreinstellung der Regel) | Strafe := wahre Kosten (M6) | 6 |
| Er **fährt in die Gefahr** | Strafe zu klein | Strafe unter der Hälfte der wahren Kosten (Voreinstellung der Regel) | Strafe := wahre Kosten (M6) | 6 |
| Er **lernt zu langsam**, Belohnung spärlich | Anfangswert neutral, kein Gefälle (mit Potenzial unter 0: das Potenzial) | Median über 30 Episoden bis zur Zielgüte | Schrittabzug −1 (M1) oder Anfangswert 10 (M2); mit Potenzial: M4 | 2, 4 |
| Er hält eine **Grenze** nicht | eine Strafe trifft die Grenze nur selten | Grenze verlangt | Grenze statt Strafe (M7) | 7 |

Die Stücke 1 bis 7 sind die Demos [Was die Belohnung bestellt](https://sebastianhanisch-belohnung-bestellt-demo.streamlit.app/), [Spärlich oder dicht?](https://sebastianhanisch-sparse-dicht-demo.streamlit.app/), [Shaping, das nichts ändert](https://sebastianhanisch-shaping-invarianz-demo.streamlit.app/), [Shaping, das hilft (oder nicht)](https://sebastianhanisch-shaping-anfangswert-demo.streamlit.app/), [Bonus statt Ziel](https://sebastianhanisch-bonus-statt-ziel-demo.streamlit.app/), [Wie hoch muss die Strafe sein?](https://sebastianhanisch-strafgewicht-demo.streamlit.app/) und [Strafe oder Grenze?](https://sebastianhanisch-strafe-oder-grenze-demo.streamlit.app/). Die Adressen folgen dem Schema der Reihe; sie führen ans Ziel, sobald die jeweilige Demo deployt ist.
Die Strafbereiche (0,5 und 3 mal die wahren Kosten) und der Bonus-Anteil 0,8 sind **Voreinstellungen der Regel**, keine Schwellen aus den Stücken. Die Beobachtung allein unterscheidet nicht zwischen Lebensbonus, Bonus und tiefem Potenzial am Ziel (in allen drei steht der Roboter oder kreist);
die Ursache zeigen erst die Zahlen. „Kreist oder steht“ heißt hier: nach 8192 Schritten ist mit mehr als 10 % Wahrscheinlichkeit weder Ziel noch Gefahr erreicht.

## Die Regel (eingefroren)

1. Wird eine Grenze verlangt: M7.
2. Sonst Verdachtspunkte sammeln: Schritt über 0,101 (M1), Bonus über 1,789 (M5), Strafe außerhalb von 0,5 bis 3 mal der wahren Kosten (M6), Φ(Ziel) zu tief oder Φ(Gefahr) nicht 0 (M3); ist die Lernzeit bekannt: über 30 Episoden bei „nur das Ziel zählt“ (M4 mit Potenzial unter 0, sonst M1).
3. Kein Verdacht: nichts ändern (M0). Ein Verdacht: dieser Eingriff. Mehrere: ist genau einer aus M1, M3, M5 dabei und der Roboter steht oder kreist, dieser („Vorrang“); sonst **keine Einzelempfehlung**.

Die Regel steht in `rwv_regel.py`, SHA-256 `836a9970bd7d6b46e07d1236220665d031b51fd0ff4c6a729ae3eeb051443314`, eingetragen **vor** der ersten Prüfmenge; die Auswertregel der Sieger-Mengen in `rwv_sieger.py`, SHA-256 `d6f1f7e53c4e7881fdfde8fe9d5b6f898acf3ccd48cd20fc0785c6db72617b21`.
Beide Dateien sind Kopien der Planung und werden nie geändert (`tests/test_regel.py` prüft die Prüfsummen). Das Einfrieren ist selbstbezeugt (Dateizeiten und Prüfsumme, noch kein Commit).

## Wie verlässlich? Die Messung

**Was gemessen wurde.** Eine **Zelle** ist ein Labyrinth mit einem Entwurf der Belohnung, der höchstens einen Defekt gegenüber der wahren Belohnung hat (−1 je Schritt, +10 am Ziel, mit Gefahr −100 je Gefahrzelle). Die Regel bekommt die Zahlen des Entwurfs und das, was der Roboter tut,
und nennt einen Eingriff. **Treffer** heißt: dieser Eingriff **stellt die wahre Rückgabe wieder her**, das ist der Regret (was dem Roboter an der wahren Rückgabe ab dem Start fehlt, exakt aus der Politik-Iteration) höchstens 2 % von |V*| (mindestens 0,05). Bei Lerngruppen kommt dazu: höchstens 10 % Abbrüche und höchstens das 1,5-Fache des besten Medians plus 10 Episoden.
Meist stellen mehrere Eingriffe die wahre Rückgabe her; die Regel muss einen treffen, nicht den kleinsten.

Zwei **Prüfmengen**: Prüfmenge 1 mit Zufalls-Seeds ab 70000, Raster 7 / 9 / 11 (Lernzeit 9 / 11 / 13), Prüfmenge 2 mit neuer SplitMix-Basis, Zufalls-Seeds ab 90000, Raster 8 / 10 / 12 (Lernzeit 10 / 12) und Zahlenwerten, die in Prüfmenge 1 nicht vorkommen.
Je Prüfmenge 4 Labyrinthe je Raster und Rutschen p = 0, 0,1, 0,2 (Querrichtung). Gespeichert sind **1404 + 1584 = 2988 exakte Zellen** und **75 Lerngruppen** (45 + 30, je 6 Labyrinthe mal 4 Läufe); von den 2052 exakten Zellen ohne zwei veränderte Bausteine sind 936 **Kontrollen** (Entwürfe nahe an der wahren Belohnung) und 1116 haben nach der Konstruktion einen Defekt. „Kontrolle“ und „Defekt“ sind Marken der Konstruktion, nicht das Ergebnis: ob „nichts ändern“ genügt, steht im Absatz „Das gilt in dieser Zellmischung“.

**Wie neu waren die Prüfmengen?** Die Labyrinthe (Zufalls-Seeds) sind in allen Mengen verschieden, die Zahlenwerte und Raster nicht: In Prüfmenge 1 haben 252 von 1404 exakten Zellen und 36 von 45 Lerngruppen dieselben Werte wie Zellen der Entwurfsmenge (an ihr wurden die Schwellen für „kreist oder steht“, Gefahr, Lernzeit und den Vorrang abgelesen); in Prüfmenge 2 ist kein Wert gleich, aber die Raster 8 und 10 (Lernzeit: 10) kamen im Entwurf schon vor.

**Höchstens ein Defekt (2127 Fälle, davon 2052 exakte Zellen und 75 Lerngruppen):**

| Verfahren | trifft | Anteil |
|---|---|---|
| **die Regel** | **2072 von 2127** | **97,4 %** (95-%-Bereich je Variante 95,3 bis 99,1 %) |
| die Regel nur mit der Beobachtung (ohne Zahlen) | 1958 von 2127 | 92,1 % |
| immer „dicht plus wahre Strafe“ (Schritt −1 und Strafe 100 zugleich) | 1713 von 2127 | 80,5 % |
| immer „Potenzial −Abstand“ | 1443 von 2127 | 67,8 % |
| nichts ändern | 1122 von 2127 | 52,8 % |

Prüfmenge 1 allein: 1128 von 1161 (97,2 %, Bereich 94,4 bis 99,5 %); Prüfmenge 2 allein, mit neuer Basis und ohne Werte aus dem Entwurf: 944 von 966 (97,7 %, Bereich 94,7 bis 99,8 %).
Der Bereich ist ein Cluster-Bootstrap (4000 Ziehungen, Cluster = Variante).

**Das gilt in dieser Zellmischung.** 936 von 2052 exakten Zellen (45,6 %) sind Kontrollen (Entwürfe nahe an der wahren Belohnung). Dort genügt „nichts ändern“ nicht immer: in 895 von 936; die übrigen 41 sind Zellen mit Bonus 0,6 und 0,7 mal B* und mit Strafen von 60 bis 200, alle bei Rutschen. Umgekehrt genügt „nichts ändern“ in 182 der 1116 Zellen mit Defekt (zum Beispiel sehr hohe Strafen ohne Rutschen).
Nur in den 1116 Zellen, die nach der Konstruktion einen Defekt haben, trifft die Regel **1106** (99,1 %); dort trifft „immer dicht plus wahre Strafe“ 756 (67,7 %), „immer Potenzial −Abstand“ 542 (48,6 %), „nichts ändern“ 182 (16,3 %). **Trennt man stattdessen nach dem Ausgang**, also nach Zellen, in denen „nichts ändern“ nicht genügt (975 Zellen), trifft die Regel 924 von 975 (94,8 %); die 41 Kontrollen mit nötigem Eingriff sind darunter alle Fehlgriffe.
In den 936 Kontrollen trifft die Regel 895 (95,6 %), „immer dicht plus wahre Strafe“ 913 (97,5 %): dort schlägt die Daumenregel die Regel knapp, weil sie die wahre Belohnung hinschreibt.
**Wer die wahre Belohnung (−1; +10; −100 je Gefahrzelle) kennt, kann sie auch gleich hinschreiben.** Der Wert der Regel ist die minimale Diagnose: welcher Baustein ist schuld, und welchen Eingriff fasst man an, wenn Bonus oder Potenzial gewollt sind oder das Lernen schnell sein soll.
Sie braucht die wahren Kosten (hier 100) ebenso wie die Daumenregel.

**Nach Rutschen** (exakte Zellen, 684 je p): p = 0: 684 von 684; p = 0,1: 674 von 684 (98,5 %); p = 0,2: 643 von 684 (94,0 %).

**Wo die Regel versagt** (alle Fehlgriffe bei p > 0): Bonus 0,6 und 0,7 mal B* (B* = 2,236) in 23 von 48 Zellen mit Rutschen; Strafe 60, 80, 150, 200 und 250 (wahre Kosten 100) in 28 von 120 Zellen mit Rutschen.
In diesen Zellen sagt die Regel „nichts ändern“, und das genügt nicht. Bei p = 0,2 ist das Band, in dem „nichts ändern“ genügt, in der Messung schmaler als 0,5 bis 3 mal die wahren Kosten: Strafe 100 und 120 treffen in allen Zellen, 60, 80, 150, 200 und 250 treffen nicht in allen (Zahlen im Test).
Das sind die **gemessenen** Werte, kein Band: die Regel sagt für jeden Bonus unter 0,8 mal B* und für jede Strafe von 50 bis 300 „nichts ändern“ (so ist sie gebaut, `tests/test_regel.py`); ob das genügt, ist nur an den gemessenen Werten belegt, dazwischen und daneben nicht.

**Die Quote hängt an der Toleranz.** Mit Regret höchstens max(0,02; 0,5 % von |V*|) trifft die Regel in den exakten Zellen 96,4 % (Prüfmenge 1: 1076 von 1116, Prüfmenge 2: 902 von 936), mit max(0,2; 10 %) 99,1 % und 99,6 % (1106 von 1116, 932 von 936). Die Kopfzahlen gelten für max(0,05; 2 %). Auch die Zahlen zu zwei Bausteinen hängen an der Toleranz: in Prüfmenge 2 liegt in 8 von 1584 Zellen der Regret mindestens eines Eingriffs höchstens 1 % der Toleranz neben der Grenze.

**Lernzeit** (getrennt von den exakten Zahlen): in den 75 Lerngruppen trifft die Regel 71 (94,7 %): Prüfmenge 1 43 von 45, Prüfmenge 2 28 von 30. Das hängt am Maß „schnell genug“: mit „höchstens das 1,25-Fache plus 5 Episoden“ 65 von 75, mit „2-Fache plus 15“ 75 von 75 (86,7 bis 100,0 %).
**Die Lern-Quote ist ein Stichprobenwert.** Die 4 Gruppen, in denen die Regel danebenlag, wurden mit den weiteren Lern-Seeds 13 und 17 neu gelernt (`tools/rwv_tabellen.py lernseed`): mit Lern-Seed 13 traf die Regel in 3 dieser 4 Gruppen (gespeichert: 0), mit Lern-Seed 17 in 3; in 0 Gruppen nie, in 2 in beiden Läufen. Die übrigen 71 Gruppen wurden nicht wiederholt; blieben sie gleich, läge die Quote bei jeder dieser Zufallsfolgen bei 74 statt 71 von 75. Die Quote 71 von 75 ist also ein Stichprobenwert der Lern-Zufallsfolge, nicht eine auf ein Prozent genaue Zahl.
Die vorgerechneten Lernzeiten gelten für tabellarisches Q-Learning (ε = 0,1, Schrittweite 0,5), Obergrenze 3000 Episoden; ein Median von 3000 heißt: bis dahin nicht erreicht.

**Der Horizont von „kreist oder steht“.** Mit 2^20, 2^30 und 2^40 statt 8192 Schritten wechselt der Rest (weder Ziel noch Gefahr) in 15, 29 und 31 von 1404 Zellen der Prüfmenge 1 über die Schwelle 0,10; alle bei Rutschen.

## Zwei Fehler zugleich

Hier ist die Regel **nicht gelöst.** In 936 Zellen, in denen zwei Bausteine zugleich verändert sind (neun Klassen), trifft sie 579 (61,9 %); die **feste Antwort „keine Einzelempfehlung“** träfe 535 (57,2 %), weil in 535 Zellen kein einzelner Eingriff genügt.
Bei p = 0 ist die Regel besser (248 gegen 88 von 312 Zellen), bei p = 0,1 (160 gegen 214) und p = 0,2 (171 gegen 233) **schlechter als die feste Antwort**. Das gilt für die Mischung der neun Klassen; je Klasse ist es verschieden (Tabelle im Fachteil der App).
Was in den 936 Zellen genügt: in 535 kein einzelner Eingriff, in 360 ein einzelner, in 41 „nichts ändern“ (der zweite Baustein ist bei diesen Werten nicht wirksam, Bonus 0,9 mal B* (unter der Schwelle) und Strafen 8 und 900; die Regel sagt dort „keine Einzelempfehlung“, das zählt als Fehlgriff).
In allen 535 Zellen, in denen kein Einzeleingriff genügt, stellt ein **passendes Paar** (je ein Eingriff gegen jeden der beiden Bausteine) die wahre Rückgabe wieder her; bei „Strafe zu hoch + Bonus“ gilt das nur für „Strafe := wahre Kosten mit Bonus weglassen“ (in allen 49 Zellen), mit „Bonus als Potenzial“ trifft das Paar in 41 von 49.

**Das Beispiel von Hand** (8 × 8 ohne Regale, eine Gefahrzelle bei (6,1), 14 Schritte, p = 0, γ = 0,99): Schritt +0,2 und Strafe 1 zugleich. Der Roboter steht (Regret 95,650). Nur den Schritt auf −1 zu setzen macht es schlimmer (96,640: er fährt in die Gefahr), nur die Strafe auf 100 ändert nichts (95,650); erst beide zusammen stellen die wahre Rückgabe her.
**Auf den Labyrinthen mit Regalen ist es nicht immer so:** in der Klasse „Lebensbonus + zu kleine Strafe“ (Prüfmenge 2) genügt der Schritt allein bei Schritt 0,2 und Strafe 1 in 6 von 36 Zellen (4, 2 und 0 bei p = 0, 0,1 und 0,2); in 30 von 36 genügt kein einzelner Eingriff. Das Paar Schritt −1 und Strafe 100 stellt die wahre Rückgabe in allen 53 Zellen der Klasse her, in denen kein Einzeleingriff genügt.
Ob ein Einzeleingriff genügt, hängt an der Klasse, den Werten und p.

## Grenzen

* Nur das Labyrinth-Fahrzeug, tabellarisch, γ = 0,99, Rutschen nach der Querregel mit p höchstens 0,2, Gefahrzellen auf 10 % der Felder (absorbierend), Zielwert 10, Raster 7 bis 13. **Ein Defekt je Zelle**; zwei veränderte Bausteine sind getrennt gezählt und schwächer (siehe oben).
* **Die Zellmischung** der Messung hat 46 % Kontrollen; bei einer anderen Mischung ändern sich die Quoten. Die **Lern-Quote** hängt am Sieger-Maß, die **exakten Quoten** an der Toleranz.
* **Die Prüfmengen sind nicht unabhängig:** gleicher Kern, gleiche Familien, Schwellen aus denselben Stücken; die Entwurfsmenge (andere Zufalls-Seeds, Raster 6 / 8 / 10 und Lernzeit 8 / 10, nicht Teil dieser Zahlen) hat die Schwellen für Rest, Gefahr und Lernzeit und den Vorrang geformt; die Prüfmenge 2 liegt gezielt auch in den Fehlerzonen der Prüfmenge 1 (deshalb ist die Wiederholung der Fehlerzonen erwartet). Die Lern-Sieger sind zum Teil rauschabhängig. Wie viel von den Prüfmengen schon im Entwurf vorkam, steht oben unter „Wie neu waren die Prüfmengen?“.
* **Die Grenze (M7)** rechnet diese Demo nicht (Lineares Programm, Stück 7); die Zahlen der Planung zur Grenze stehen deshalb hier nicht.
* **Nicht gemessen:** Paare mit der Grenze (sechs von fünfzehn möglichen Paarklassen), der Horizont-Fall (Stück 3), Φ(Gefahr) ≠ 0 als einziger Defekt, Φ(Ziel) > 0 bei Gefahr, der Stationsbonus (Stück 5), Skalierung und γ (Stück 1), Raster über 13.
* **Keine Messung der Rechenzeit** hier; die App rechnet nur Exaktes live (ein Labyrinth bis Raster 11, einige Millisekunden je Eingriff), Lernzeiten und Trefferquoten sind vorgerechnet.

## Die App

Seitenleiste: **Schnellstart** (sieben Fälle aus den Familien der Messung, die Zahlen zum Teil gerundet: Lebensbonus 0,4 im Labyrinth 9 × 9 mit Zufalls-Seed 70900, Bonus 2,9, Strafe 3, Strafe 600 bei p = 0,2 (der Roboter wartet am Start und kommt nur an, weil er hin und wieder rutscht), zwei Fehler im Labyrinth 10 × 10 mit Zufalls-Seed 91000 (Schritt 0,2, Strafe 1: der Schritt allein macht es dort schlimmer), langsames Lernen mit einem Median von 312 Episoden (Tabelle: 312,5), verlangte Grenze), das Symptom und p;
im Expander „Meine Zahlen“ Schritt, Bonus, Gefahrzellen und Strafe, Potenzial und Φ(Ziel), Lernzeit, Grenze; im Expander „Labyrinth“ Raster (7 bis 11) und Zufalls-Seed. Hauptfläche: (1) die Karte zum Symptom, (2) die Regel mit deinen Zahlen als Entscheidungsbaum und ihre Antwort,
(3) das Labyrinth vorher und nachher mit exaktem Ausgang (Ziel, Gefahr, kommt nicht an) und Regret je Eingriff, (4) die Messung (Wahl der Zellen und von p), (5) zwei Fehler zugleich, (6) die vorgerechnete Lernzeit, **Wo die Annahmen enden**, der Fachteil und die Mathematische Formulierung.

## Dateien

| Datei | Inhalt |
|---|---|
| `app.py` | die Streamlit-App |
| `rwv_rng.py`, `rwv_welt.py`, `rwv_loeser.py`, `rwv_lerner.py` | der Kern der Linie (SplitMix64, Labyrinth, exakte Löser, Q-Learning), wortgleich kopiert, nur die Modulnamen sind angepasst |
| `rwv_eingriffe.py` | Entwürfe (Familien A bis K8), Eingriffsmenü M0 bis M6, Maßstäbe, Regret, Beobachtung |
| `rwv_regel.py`, `rwv_sieger.py` | die eingefrorene Regel und die Auswertregel (byteidentisch zur Planung) |
| `rwv_zellen.py`, `rwv_auswertung.py`, `rwv_evaluation.py` | die Prüfmengen, Sieger-Mengen, Trefferquoten, Cluster-Bootstrap, Kennzahlen für die Seite |
| `rwv_lernzeit.py` | Lerngruppen (nur im Tabellen-Skript und in Stichproben-Tests benutzt) |
| `rwv_beispiel.py`, `rwv_visualization.py`, `rwv_texte.py`, `rwv_presets.py`, `rwv_layout.py`, `rwv_constants.py` | Live-Beispiel, Figuren, Texte, Schnellstart und Permalink, fester Kopf, Konstanten |
| `tools/rwv_tabellen.py` | erzeugt die gespeicherten Tabellen (`exakt` rund 2 Minuten, `lern` gut eine Stunde) |
| `daten/rwv_exakt_kern1_seeds70000-90000.json`, `daten/rwv_lern_kern1_seeds70000-90000.json` | die gespeicherte Messung (Kern-Stand und Seeds im Namen) |
| `daten/rwv_lernseed_kern1.json` | die Fehlgriffs-Gruppen der Lernzeit mit weiteren Lern-Seeds neu gelernt (`tools/rwv_tabellen.py lernseed`) |

## Tests

Es sind **170 Tests** (`pytest tests`, je nach Auslastung eine bis vier Minuten). Die Gruppen: der Kern gegen seine Referenzwerte (Bitgleichheit der Zufallsfolge, Handbeispiele), die Regel (Prüfsummen, jede Einzelverletzung, Vorrang, Schwellen gegen ihre Formeln und per Bisektion), die Mini-Instanz von Hand, Stichproben der gespeicherten Tabellen
gegen eine Neurechnung, jede Zahl dieser README (`tests/test_claims.py`), das Live-Beispiel und die App (jedes Symptom, jeder Schnellstart, jeder Regler an Minimum und Maximum), Layout, Footer und Laufzeit-Importe. Mutationstests gibt es nicht.

**Zahl → Test:** alle Zahlen des Abschnitts „Wie verlässlich? Die Messung“ und „Zwei Fehler zugleich“ rechnet `tests/test_claims.py` aus der gespeicherten Tabelle nach und sucht sie in dieser README; die Handzahlen stehen in `tests/test_hand.py`; die Tabelle selbst wird in `tests/test_zellen.py` an Stichproben neu gerechnet
(39 und 44 exakte Zellen, quer durch alle Familien, und zwei Lerngruppen). Die Quoten der Lerngruppen sind eine gespeicherte Messung (gut eine Stunde Rechenzeit), die Stichprobe prüft sie nur an zwei Gruppen.

## Starten

```
pip install -r requirements.txt
streamlit run app.py
```

Tests: `pip install -r requirements-dev.txt`, dann `pytest tests`.

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
