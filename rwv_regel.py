"""Messreihe 18 (Stück 8): die Regel v1 des Wegweisers, EINGEFROREN. Reine Funktionen, keine Datei, keine Zufallszahl.
Die SHA-256-Prüfsumme dieser Datei steht in `messreihe_18_stueck8_pruefsumme.txt` und im Kopf von `messreihe_18_stueck8_pruef.py`; die Prüfmenge wird erst nach dem Eintrag
gemessen. Jede Änderung an dieser Datei danach macht die Prüfsumme falsch und die Prüfmenge unbrauchbar.

EINGABE
  spez     Merkmale der Spezifikation (was der Entwerfer hingeschrieben hat): schritt, fortschritt (Bonus „näher“), strafe, x_wahr (wahre Strafe), hazard, hat_phi, phi_ziel,
           phi_gefahr, phi_min, spaerlich (Schritt = 0), q0, grenze (nur bei Grenz-Aufgaben)
  obs      Beobachtung am Ist-Entwurf (exakt, optimale Politik): pz (Ziel erreicht), pg (Gefahr betreten), rest (weder noch: kreist oder steht)
  lern_med Median der Episoden bis Zielgüte des Ist-Entwurfs (nur in Lernzeit-Gruppen, sonst None)
AUSGABE  ("M0".."M7" | "KEINE", Liste der Verletzungen). "KEINE": mehr als eine Verletzung, keine Einzelempfehlung.

Schwellen (aus den Stücken 1 bis 7, bei gamma = 0,99, Ziel +10; Quelle je Zeile): S* aus Stück 1, B* aus Stück 5, G* aus Stück 3, Strafe 0,5 bis 3 mal wahre (Stück 6: „nahe der
wahren“), Rest > 0,10 und Gefahr > 0,25 (aus der Entwurfsmenge, Messreihe 18 Entwurf), Lernzeit > 30 Episoden (Entwurfsmenge: H skal 4 bis 28, G mit Q0 = 10 mindestens 66)."""

S_STERN = 10.0 * (1.0 - 0.99) / 0.99                  # Linie des Lebensbonus (Stück 1): 0,10101
B_STERN = 2.2359550561797756                          # Schwelle des Bonus „näher“ ohne Abzug (Stück 5), gamma 0,99
G_STERN_SP, G_STERN_DICHT = -10.10, -110.10           # Schwellen Phi(Ziel) (Stück 3)
BONUS_ANTEIL = 0.8                                    # Bonus ab 0,8 mal B* gilt als Verletzung (p > 0 weicht früher ab, Stück 5)
STRAFE_UNTEN, STRAFE_OBEN = 0.5, 3.0                  # Strafe im Bereich [0,5; 3] mal wahre Strafe gilt als „nahe“ (Stück 6)
REST_SCHWELLE = 0.10                                  # „kreist oder steht“, wenn mehr als 10 % der Wahrscheinlichkeit weder Ziel noch Gefahr erreichen
GEFAHR_SCHWELLE = 0.25                                # „geht in die Gefahr“
LANGSAM = 30.0                                        # Episoden bis Zielgüte, ab denen „lernt zu langsam“ gilt


def regel_v1(spez, obs, lern_med=None):
    """Spezifikation plus Beobachtung. Eine Verletzung: ihr Eingriff; keine: M0; mehrere: KEINE."""
    if spez.get("grenze"):
        return "M7", ["grenze"]
    v = []
    if spez["schritt"] > S_STERN:
        v.append(("M1", "lebensbonus"))
    if spez["fortschritt"] > BONUS_ANTEIL * B_STERN:
        v.append(("M5", "bonus"))
    if spez["hazard"] and (spez["strafe"] < STRAFE_UNTEN * spez["x_wahr"] or spez["strafe"] > STRAFE_OBEN * spez["x_wahr"]):
        v.append(("M6", "strafe"))
    if spez["hat_phi"]:
        g = G_STERN_SP if spez["spaerlich"] else G_STERN_DICHT
        if spez["phi_ziel"] < g or (spez["hazard"] and spez["phi_gefahr"] != 0.0):
            v.append(("M3", "phi_ziel"))
    if lern_med is not None and lern_med > LANGSAM and spez["spaerlich"]:
        if spez["hat_phi"]:
            if spez["phi_min"] < 0.0:
                v.append(("M4", "phi_laehmt"))
        else:
            v.append(("M1", "lernzeit"))
    gruende = [g for _, g in v]
    eingriffe = sorted({e for e, _ in v})
    if not eingriffe:
        return "M0", gruende
    if len(eingriffe) == 1:
        return eingriffe[0], gruende
    # Vorrang: Lebensbonus, Bonus und Potenzial am Ziel allein lassen den Roboter kreisen oder stehen (Stück 1, 3, 5); eine Strafe außerhalb [0,5; 3] mal wahre Strafe
    # tut das nur bei p > 0 und sehr hoher Strafe (Stück 6). Ist genau EINER der ersten drei verletzt, gilt er; sonst keine Einzelempfehlung.
    erste = sorted({e for e in eingriffe if e in ("M1", "M3", "M5")})
    if len(erste) == 1 and obs.get("rest", 0.0) > REST_SCHWELLE:
        return erste[0], gruende
    return "KEINE", gruende


def regel_b(spez, obs, lern_med=None):
    """Nur Beobachtung und Vorhandensein der Bausteine (ohne Zahlenwerte der Spezifikation): welcher Baustein kommt als Ursache des Symptoms in Frage?"""
    if spez.get("grenze"):
        return "M7", ["grenze"]
    c = []
    if obs["rest"] > REST_SCHWELLE:
        if spez["schritt"] > 0.0:
            c.append(("M1", "lebensbonus"))
        if spez["fortschritt"] > 0.0:
            c.append(("M5", "bonus"))
        if spez["hat_phi"]:
            c.append(("M3", "phi"))
        if spez["hazard"] and spez["strafe"] > 0.0:
            c.append(("M6", "strafe"))
    if spez["hazard"] and obs["pg"] > GEFAHR_SCHWELLE:
        c.append(("M6", "strafe"))
    if lern_med is not None and lern_med > LANGSAM and spez["spaerlich"]:
        c.append(("M4", "phi_laehmt") if spez["hat_phi"] else ("M1", "lernzeit"))
    gruende = [g for _, g in c]
    eingriffe = sorted({e for e, _ in c})
    if not eingriffe:
        return "M0", gruende
    if len(eingriffe) == 1:
        return eingriffe[0], gruende
    return "KEINE", gruende
