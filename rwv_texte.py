"""Texte des Wegweisers: Symptomkarten, die Regel als Entscheidungsbaum mit Zahlen, Grenzen. Die Zahlen kommen aus `rwv_regel.py` und `rwv_eingriffe.py`, nicht von Hand."""
import rwv_eingriffe as K
import rwv_regel as RG


def z2(x: float) -> str:
    """Zahl mit Dezimalkomma und Minuszeichen (zwei Stellen)."""
    return f"{x:.2f}".replace(".", ",").replace("-", "−")


def z3(x: float) -> str:
    """Zahl mit Dezimalkomma und Minuszeichen (drei Stellen)."""
    return f"{x:.3f}".replace(".", ",").replace("-", "−")


# Die Demos der Reihe (Stück 1 bis 7), auf die die Karten verweisen: Ordnername und Titel der App. Die Ordner liegen lokal vor (Stand 2026-12-18, noch ohne Git-Remote);
# die Live-Adresse folgt dem Schema `sebastianhanisch-<ordner>.streamlit.app` und ist erst gültig, wenn die Demo deployt ist.
STUECKE = {
    1: ("belohnung-bestellt-demo", "Stück 1: Was die Belohnung bestellt"),
    2: ("sparse-dicht-demo", "Stück 2: Spärlich oder dicht?"),
    3: ("shaping-invarianz-demo", "Stück 3: Shaping, das nichts ändert"),
    4: ("shaping-anfangswert-demo", "Stück 4: Shaping, das hilft (oder nicht)"),
    5: ("bonus-statt-ziel-demo", "Stück 5: Bonus statt Ziel"),
    6: ("strafgewicht-demo", "Stück 6: Wie hoch muss die Strafe sein?"),
    7: ("strafe-oder-grenze-demo", "Stück 7: Strafe oder Grenze?"),
}


def stueck_adresse(nr: int) -> str:
    return f"https://sebastianhanisch-{STUECKE[nr][0]}.streamlit.app/"


def stueck(nr: int) -> str:
    titel = STUECKE[nr][1]
    return f"[{titel}]({stueck_adresse(nr)})"


def karten() -> dict:
    """Die Symptomkarten: je Auswahl (Index in BILD_OPTIONEN) eine Liste von Karten mit Verdacht, Prüfzahl, Eingriff und Stück."""
    s, b, g_di, g_sp = RG.S_STERN, RG.B_STERN, RG.G_STERN_DICHT, RG.G_STERN_SP
    return {
        0: [dict(verdacht="Lebensbonus: Warten bringt mehr als Ankommen",
                 sieht="Der Roboter bleibt stehen oder kreist, und der Abzug je Schritt ist positiv.",
                 zahl=f"Der Schritt ist größer als {z3(s)} (bei Zielwert 10 und γ = 0,99).", eingriff="Schritt auf −1 setzen (M1).", stueck=1),
            dict(verdacht="Potenzial am Ziel zu tief (Φ(Ziel))",
                 sieht="Der Roboter bleibt stehen, und in der Belohnung steckt ein Potenzial (ein Zusatz aus dem Abstand zum Ziel).",
                 zahl=f"Φ(Ziel) liegt unter {z2(g_di)} (nur Ziel zählt: unter {z2(g_sp)}), oder Φ(Gefahr) ist nicht 0.",
                 eingriff="Φ(Ziel) und Φ(Gefahr) auf 0 setzen (M3).", stueck=3)],
        1: [dict(verdacht="Bonus fürs Näherkommen ohne Abzug fürs Wegfahren",
                 sieht="Der Roboter fährt hin und her und kommt nicht an: Näherkommen und Wegfahren zahlt sich mehr aus als Ankommen.",
                 zahl=f"Der Bonus je Schritt, der näher ans Ziel führt, ist ab {z3(b)} größer als der Gewinn am Ziel (bei p = 0); die Regel warnt schon ab "
                      f"{z3(RG.BONUS_ANTEIL * b)} (0,8 mal {z3(b)}), weil bei Rutschen die Grenze früher liegt.",
                 eingriff="Den Bonus als Potenzial schreiben (M5) oder weglassen (M5w).", stueck=5)],
        2: [dict(verdacht="Strafe zu klein",
                 sieht="Der Roboter nimmt den kurzen Weg über die Gefahrzelle.",
                 zahl=f"Die Strafe liegt unter {RG.STRAFE_UNTEN} mal den wahren Kosten (bei wahren Kosten {K.X_W:.0f}: unter {RG.STRAFE_UNTEN * K.X_W:.0f}). "
                      "Das ist die Voreinstellung der Regel, keine Messgrenze: in der Mini-Instanz aus Abschnitt 5 (p = 0) genügt schon eine Strafe über 2,38.",
                 eingriff="Strafe := wahre Kosten (M6).", stueck=6)],
        3: [dict(verdacht="Strafe zu hoch",
                 sieht="Der Roboter kommt an, wartet aber vor der Gefahr oder nimmt einen Umweg. Das fällt nicht auf: nur die Zahl der Strafe im Verhältnis zu den wahren Kosten verrät es.",
                 zahl=f"Die Strafe liegt über {RG.STRAFE_OBEN:.0f} mal den wahren Kosten (bei wahren Kosten {K.X_W:.0f}: über {RG.STRAFE_OBEN * K.X_W:.0f}). "
                      "Das ist die Voreinstellung der Regel; bei Rutschen (p = 0,2) schadet schon weniger (Messung unten).",
                 eingriff="Strafe := wahre Kosten (M6).", stueck=6)],
        4: [dict(verdacht="Anfangswert neutral (0) und Belohnung spärlich: kein Gefälle zum Ziel",
                 sieht="Das Lernen braucht viele Episoden, weil nur das Ziel belohnt wird.",
                 zahl=f"Der Median der Episoden bis zur Zielgüte liegt über {RG.LANGSAM:.0f}.",
                 eingriff="Schrittabzug −1 (M1) oder Anfangswert 10 (M2); steckt ein Potenzial unter 0 in der Belohnung (zum Beispiel −Abstand), dann dieses auf den Wertebereich 0 bis 10 (M4).",
                 stueck=2)],
        5: [dict(verdacht="Eine Strafe trifft die Grenze nur selten",
                 sieht="Verlangt ist eine Grenze („im Mittel höchstens b Betretungen“).", zahl="Die Grenze ist verlangt.", eingriff="Grenze statt Strafe (M7).", stueck=7)],
    }


def baum_zeilen(spez: dict, lern_med=None) -> list:
    """Die Regel als Entscheidungsbaum mit den Zahlen des Nutzers: Liste (Frage, Antwort, verletzt-Grund oder None). Spiegelt `RG.regel_v1`; ein Test vergleicht beides."""
    z = []
    if spez.get("grenze"):
        return [("Verlangst du eine Grenze?", "Ja.", "grenze")]
    z.append(("Verlangst du eine Grenze („im Mittel höchstens b Betretungen“)?", "Nein.", None))
    ja = spez["schritt"] > RG.S_STERN
    z.append((f"Ist der Schritt größer als {z3(RG.S_STERN)}?", f"Schritt {z2(spez['schritt'])}: {'ja, Lebensbonus' if ja else 'nein'}.", "lebensbonus" if ja else None))
    ja = spez["fortschritt"] > RG.BONUS_ANTEIL * RG.B_STERN
    z.append((f"Ist der Bonus fürs Näherkommen größer als {z3(RG.BONUS_ANTEIL * RG.B_STERN)}?", f"Bonus {z2(spez['fortschritt'])}: {'ja' if ja else 'nein'}.", "bonus" if ja else None))
    if spez["hazard"]:
        unten, oben = RG.STRAFE_UNTEN * spez["x_wahr"], RG.STRAFE_OBEN * spez["x_wahr"]
        ja = spez["strafe"] < unten or spez["strafe"] > oben
        z.append((f"Liegt die Strafe außerhalb von {unten:.0f} bis {oben:.0f} (0,5 bis 3 mal die wahren Kosten {spez['x_wahr']:.0f})?",
                  f"Strafe {spez['strafe']:.0f}: {'ja' if ja else 'nein'}.", "strafe" if ja else None))
    else:
        z.append(("Liegt die Strafe außerhalb von 0,5 bis 3 mal die wahren Kosten?", "Keine Gefahrzellen im Lager: nicht nötig.", None))
    if spez["hat_phi"]:
        g = RG.G_STERN_SP if spez["spaerlich"] else RG.G_STERN_DICHT
        ja = spez["phi_ziel"] < g or (spez["hazard"] and spez["phi_gefahr"] != 0.0)
        z.append((f"Liegt Φ(Ziel) unter {z2(g)}, oder ist Φ(Gefahr) nicht 0?",
                  f"Φ(Ziel) = {z2(spez['phi_ziel'])}" + (f", Φ(Gefahr) = {z2(spez['phi_gefahr'])}" if spez["hazard"] else "") + f": {'ja' if ja else 'nein'}.",
                  "phi_ziel" if ja else None))
    else:
        z.append((f"Liegt Φ(Ziel) unter {z2(RG.G_STERN_DICHT)}?", "Kein Potenzial in der Belohnung: nicht nötig.", None))
    if lern_med is not None:
        ja = lern_med > RG.LANGSAM and spez["spaerlich"]
        grund = None
        if ja:
            grund = "phi_laehmt" if spez["hat_phi"] and spez["phi_min"] < 0.0 else ("lernzeit" if not spez["hat_phi"] else None)
        z.append((f"Braucht das Lernen mehr als {RG.LANGSAM:.0f} Episoden, und zählt nur das Ziel?", f"{lern_med:.0f} Episoden: {'ja' if ja else 'nein'}.", grund))
    return z


GRENZEN = """
* **Nur das Labyrinth-Fahrzeug**, tabellarisch, γ = 0,99, Rutschen nach der Querregel mit p höchstens 0,2, Gefahrzellen auf 10 % der Felder, absorbierend. Die Schwellen der Regel gelten für Zielwert 10.
* **Die Regel braucht die wahren Kosten und die eigenen Zahlen.** Wer die wahre Belohnung kennt, kann sie auch gleich hinschreiben; der Wert der Regel ist die minimale Diagnose (welcher Baustein ist schuld, welchen Eingriff fasst man an, wenn Bonus oder Potenzial gewollt sind).
* **Ein Defekt je Zelle.** Bei zwei veränderten Bausteinen zugleich ist die Regel nicht gelöst (Abschnitt 5 und Tabelle unten).
* **Treffer heißt: der Eingriff stellt die wahre Rückgabe wieder her** (Regret höchstens 2 %, mindestens 0,05), nicht „der kleinste Eingriff“. Meist stellen mehrere Eingriffe sie her.
* **Die Quoten gelten für die Zellmischung der Messung** (46 % Kontrollen: Entwürfe nahe an der wahren Belohnung, in denen „nichts ändern“ meist, aber nicht immer genügt). Eine andere Mischung gibt andere Quoten.
* **Die Prüfmengen sind nicht unabhängig von der Regel:** gleicher Kern, gleiche Familien, Schwellen aus denselben Stücken; die Entwurfsmenge hat Rest-, Gefahr- und Lernzeit-Schwelle und den Vorrang geformt und teilt Zahlenwerte (Prüfmenge 1) und Raster (beide Mengen) mit den Prüfmengen (Zahlen in Abschnitt 4), die Prüfmenge 2 liegt gezielt auch in den Fehlerzonen der Prüfmenge 1. Das Einfrieren der Regel ist selbstbezeugt (Dateizeiten und Prüfsumme).
* **Lernzeit** ist vorgerechnet (24 Läufe je Gruppe, Obergrenze 3000 Episoden, Maß „95 % der Zielgüte“); ein Median von 3000 heißt: bis zur Obergrenze nicht erreicht. Die Lern-Quote hängt am Sieger-Maß.
* **„Kreist oder steht“** heißt hier: nach 8192 Schritten ist mit mehr als 10 % Wahrscheinlichkeit weder Ziel noch Gefahr erreicht. Mit längerem Horizont endet bei Rutschen ein Teil dieser Roboter doch noch.
* **Nicht gemessen:** Paare mit der Grenze, Horizont-Fall (Stück 3), Φ(Gefahr) ≠ 0 als einziger Defekt, Φ(Ziel) > 0 bei Gefahr, Stationsbonus, Skalierung und γ, Raster über 13.
* **Die Grenze (M7)** rechnet diese Demo nicht: das Lineare Programm steckt in Stück 7; die Regel nennt dort nur den Eingriff.
"""
