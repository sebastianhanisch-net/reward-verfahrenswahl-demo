"""Was stimmt an meiner Belohnung nicht? Ein Wegweiser: erst den schuldigen Baustein der Belohnung finden, dann nur den ändern.
Sebastian Hanisch - Operations Research und Machine Learning

Stück 8 der Reihe „Reward Design“. Ein Lagerroboter im Labyrinth; die Belohnung hat Bausteine (Schritt, Bonus fürs Näherkommen, Strafe, Potenzial). Eine vorab
eingefrorene Regel (ein Entscheidungsbaum mit Zahlen) nennt aus den Zahlen und dem, was der Roboter tut, den Eingriff; die Messung an 2127 Fällen sagt, wie oft sie recht hat.

Lauffähig mit: streamlit run app.py
"""
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")      # BLAS auf einem Thread, vor dem ersten numpy-Import (sonst ist np.linalg.solve bei überbuchten Kernen sehr langsam)
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import streamlit as st  # noqa: E402

import rwv_beispiel as BSP  # noqa: E402
import rwv_constants as C  # noqa: E402
import rwv_eingriffe as K  # noqa: E402
import rwv_evaluation as EV  # noqa: E402
import rwv_regel as RG  # noqa: E402
import rwv_texte as T  # noqa: E402
import rwv_zellen as Z  # noqa: E402
from rwv_layout import dunkles_design, kopf_css  # noqa: E402
from rwv_presets import (  # noqa: E402
    SETTING_SPECS,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
from rwv_visualization import build_labyrinth, build_quoten, build_regret_balken  # noqa: E402

st.set_page_config(page_title="Was stimmt an meiner Belohnung nicht? – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _kern():
    return EV.kern()


@st.cache_data(show_spinner=False)
def _k4k():
    return EV.k4k()


@st.cache_data(show_spinner=False)
def _quoten(block, p):
    return EV.quoten(block, p)


@st.cache_data(show_spinner=False)
def _lern(p):
    return EV.lern_tabelle(p)


@st.cache_data(show_spinner=False)
def _lernseed():
    return EV.lernseed()


@st.cache_resource(show_spinner=False, max_entries=24)
def _live(schritt, bonus, gefahr, strafe, phi, phi_ziel, grenze, R, seed, p, lern):
    e = BSP.Eingabe(schritt, bonus, bool(gefahr), strafe, bool(phi), phi_ziel, bool(grenze))
    return BSP.pruefe(e, R, seed, p, float(lern) if lern > 0 else None)


@st.cache_resource(show_spinner=False)
def _mini():
    return BSP.mini_instanz(0.2, 1.0, 0.0)


def pct(k, n):
    """Prozent mit Dezimalkomma, eine Stelle: k von n."""
    return f"{100.0 * k / n:.1f}".replace(".", ",")


def pf(x):
    """Prozent mit Dezimalkomma, eine Stelle, aus einem Anteil (0 bis 1)."""
    return f"{100.0 * x:.1f}".replace(".", ",")


# ---------------------------------------------------------------------------------------------------------------------------------- Kopf
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🧭 Was stimmt an meiner Belohnung nicht?")
st.markdown(
    """
Ein Lagerroboter soll in einem Labyrinth aus Regalen möglichst schnell zur Packstation fahren. Du hast ihm eine **Belohnung** aus Bausteinen geschrieben (ein Abzug je Schritt,
vielleicht ein Bonus fürs Näherkommen, eine Strafe für Gefahrzellen, vielleicht ein Potenzial), und der Roboter tut etwas anderes, als du wolltest.
**Welcher Baustein ist schuld, und welchen Eingriff aus den Stücken 1 bis 7 der Reihe brauchst du?** Die Seite fragt, was du siehst und was in deiner Belohnung steht,
und nennt mit einer **vorab festgelegten Regel** (ein Entscheidungsbaum mit Zahlen) den Eingriff. Wie oft die Regel in der Messung recht hatte, steht in Abschnitt 4.

**Erst den schuldigen Baustein finden, dann nur den ändern.** Weiter unten: das Live-Beispiel im Labyrinth (3), **zwei Fehler zugleich** (5), die vorgerechnete **Lernzeit** (6),
**🚧 Wo die Annahmen enden** und die Expander **🔧 Die Regel mit allen Zahlen** und **📐 Mathematische Formulierung**.
"""
)
with st.expander("So benutzt du den Wegweiser", expanded=True):
    st.markdown(
        """
1. **Links wählen:** einen Beispielfall unter „Schnellstart“ oder das Symptom, das du siehst. Unter „Meine Zahlen“ stehen die Zahlen der Belohnung.
2. **Abschnitt 2 geht die Regel mit deinen Zahlen durch** und nennt ihre Antwort: einen Eingriff, „nichts ändern“ oder „keine Einzelempfehlung“ (dann sind zwei Bausteine zugleich verdächtig).
3. **Abschnitt 3 prüft die Antwort im Labyrinth, exakt gerechnet (nichts gewürfelt):** links der Roboter mit deiner Belohnung, rechts nach dem Eingriff. Der **Regret** ist, was dem
   Roboter an der wahren Rückgabe fehlt, in Zielwerten; ein Eingriff „stellt die wahre Rückgabe wieder her“, wenn der Regret höchstens 2 % der wahren Rückgabe beträgt (mindestens 0,05).
4. **Abschnitt 4 sagt, wie verlässlich die Regel war:** an Fällen, die nach dem Einfrieren der Regel gemessen wurden (neue Labyrinthe mit neuen Zufalls-Seeds; wie viel davon schon im Entwurf vorkam, steht in Abschnitt 4).
        """
    )
st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

# ---------------------------------------------------------------------------------------------------------------------------------- Seitenleiste
with st.sidebar:
    sidebar_presets()
    st.header("🔍 Was siehst du?")
    st.selectbox("Der Roboter …", options=list(range(len(C.BILD_OPTIONEN))), format_func=lambda i: C.BILD_OPTIONEN[i], key="bild_select")
    st.selectbox("Rutschen (Wahrscheinlichkeit, in eine Querrichtung zu rutschen)", options=list(C.P_WAHL), format_func=lambda v: f"{v} %", key="p_select")
    with st.expander("✏️ Meine Zahlen", expanded=False):
        st.caption("Was steht in deiner Belohnung? Die wahren Kosten einer Gefahrzelle sind 100, der Zielwert 10.")
        st.slider("Belohnung je Schritt (−1: schnell ankommen; positiv: Lebensbonus; 0: nur das Ziel zählt)", C.SCHRITT_MIN, C.SCHRITT_MAX, step=C.SCHRITT_STEP, key="schritt_slider")
        st.slider("Bonus für jeden Schritt, der näher ans Ziel führt (0: keiner)", C.BONUS_MIN, C.BONUS_MAX, step=C.BONUS_STEP, key="bonus_slider")
        st.radio("Gefahrzellen im Lager (10 % der Felder)", options=[0, 1], format_func=lambda v: "ja" if v else "nein", horizontal=True, key="gefahr_radio")
        st.number_input("Strafe für eine Gefahrzelle (wirkt nur mit Gefahrzellen)", C.STRAFE_MIN, C.STRAFE_MAX, step=1, key="strafe_input")
        st.radio("Ein Potenzial (Zusatz aus dem Abstand zum Ziel) in der Belohnung", options=[0, 1], format_func=lambda v: "ja" if v else "nein", horizontal=True, key="phi_radio")
        st.slider("Wert des Potenzials am Ziel, Φ(Ziel) (wirkt nur mit Potenzial)", C.PHI_ZIEL_MIN, C.PHI_ZIEL_MAX, step=5, key="phizi_slider")
        st.number_input("Episoden, die das Lernen braucht (Median; 0: nicht gemessen)", C.LERN_MIN, C.LERN_MAX, step=1, key="lern_input")
        st.radio("Eine Grenze („im Mittel höchstens b Betretungen“) wird verlangt", options=[0, 1], format_func=lambda v: "ja" if v else "nein", horizontal=True, key="grenze_radio")
    with st.expander("🗺️ Labyrinth", expanded=False):
        st.selectbox("Raster (Felder je Seite)", options=list(C.RASTER_WAHL), key="raster_select")
        st.number_input("Zufalls-Seed des Labyrinths", 0, C.SEED_MAX, step=1, key="seed_input")
        st.button("🎲 Neues Labyrinth", on_click=randomize_seed)

ss = st.session_state
sync_query_params({k: ss[k] for k in SETTING_SPECS})
p = ss["p_select"] / 100.0
R, seed = int(ss["raster_select"]), int(ss["seed_input"])
lern = int(ss["lern_input"])
res = _live(float(ss["schritt_slider"]), float(ss["bonus_slider"]), int(ss["gefahr_radio"]), float(ss["strafe_input"]), int(ss["phi_radio"]),
            float(ss["phizi_slider"]), int(ss["grenze_radio"]), R, seed, p, lern)
kern = _kern()

# ---------------------------------------------------------------------------------------------------------------------------------- 1. Was siehst du?
st.subheader("1. Was siehst du?")
st.markdown(f"**{C.BILD_OPTIONEN[ss['bild_select']]}.** Das sind die Verdachtsfälle dazu:")
for karte in T.karten()[ss["bild_select"]]:
    with st.container(border=True):
        st.markdown(f"**Verdacht: {karte['verdacht']}**")
        st.markdown(f"* **Was man sieht:** {karte['sieht']}\n* **Ab welcher Zahl er schadet:** {karte['zahl']}\n* **Eingriff:** {karte['eingriff']}\n* **Mehr dazu:** {T.stueck(karte['stueck'])}")
st.caption("Die Beobachtung allein reicht nicht: Lebensbonus, Bonus und ein zu tiefes Potenzial am Ziel sehen gleich aus (der Roboter steht oder kreist). Welcher es ist, zeigen erst die Zahlen in Abschnitt 2.")

# ---------------------------------------------------------------------------------------------------------------------------------- 2. Regel mit deinen Zahlen
st.subheader("2. Was steht in deiner Belohnung?")
grund_text = {"lebensbonus": "Lebensbonus", "bonus": "Bonus fürs Näherkommen", "strafe": "Strafe", "phi_ziel": "Potenzial am Ziel", "phi_laehmt": "Potenzial unter dem Ruhewert",
              "lernzeit": "langsames Lernen ohne Gefälle", "grenze": "verlangte Grenze"}
zeilen = T.baum_zeilen(res["spez"], float(lern) if lern > 0 else None)
st.markdown("Die Regel fragt der Reihe nach (dein Fall ist eingetragen):")
st.markdown("\n".join(f"* {'⚠️' if g else '✅'} {f} → {a}" for f, a, g in zeilen))
empf = res["regel"]
if empf == "M0":
    st.success("**Nichts ändern.** Keine der Prüfzahlen ist verletzt. Wenn der Roboter trotzdem etwas Falsches tut, liegt es nicht an diesen Bausteinen.")
elif empf == "M7":
    st.info("**Grenze statt Strafe (M7).** Eine Strafe trifft eine verlangte Grenze nur selten; die Rechnung dazu steht in Stück 7, hier wird sie nicht gerechnet.")
elif empf == "KEINE":
    eing = BSP.eingriffe_der_regel(res["gruende"])
    st.warning(f"**Zwei Bausteine zugleich verdächtig ({', '.join(grund_text[g] for g in res['gruende'])}): keine Einzelempfehlung.** "
               f"Erst {', dann '.join(eing)} ({', '.join(BSP.EINGRIFF_NAMEN[e] for e in eing)}), dann prüfen. Ein einzelner Eingriff genügt oft nicht (Abschnitt 5).")
else:
    st.warning(f"**Verdacht: {grund_text[res['gruende'][0]]}.** Eingriff: **{BSP.EINGRIFF_NAMEN[empf]}** ({empf})."
               + (" Zwei Bausteine sind verdächtig; die Regel gibt dem Baustein den Vorrang, der den Roboter stehen oder kreisen lässt (Beobachtung: er kommt nicht an)."
                  if len(res["gruende"]) > 1 else ""))

# ---------------------------------------------------------------------------------------------------------------------------------- 3. Live-Beispiel
st.subheader("3. Im Labyrinth: stimmt die Antwort?")
st.markdown(f"Ein Labyrinth mit {R} × {R} Feldern{' und Gefahrzellen' if ss['gefahr_radio'] else ''}, Rutschen {ss['p_select']} %, Zufalls-Seed {seed}. Alles ist **exakt gerechnet**, nicht gewürfelt: "
            "die drei Zahlen sind Wahrscheinlichkeiten nach 8192 Schritten. Der gelbe Weg ist der geplante Weg ohne Rutschen, die Pfeile sind die Richtung in jedem Feld.")
spalte_l, spalte_r = st.columns(2)


def _zeige(spalte, w, aus, titel, regret, key):
    with spalte:
        st.plotly_chart(build_labyrinth(w, aus, titel), key=key, config={"displayModeBar": False})
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("kommt an", f"{100 * aus['pz']:.1f} %")
        m2.metric("Gefahr", f"{100 * aus['pg']:.1f} %")
        m3.metric("kommt nicht an", f"{100 * aus['rest']:.1f} %", help="weder Ziel noch Gefahr nach 8192 Schritten: der Roboter steht oder kreist")
        m4.metric("Regret", f"{regret:.2f}", help="Was dem Roboter an der wahren Rückgabe fehlt (in Zielwerten, ab Start)")


_zeige(spalte_l, res["w"], res["vorher"], "Mit deiner Belohnung", res["regret_ohne"], "lab_vorher")
if res["nach"] is not None:
    _zeige(spalte_r, res["w"], res["nach"], "Nach dem Eingriff: " + " und ".join(res["namen"]), res["regret_nach"], "lab_nachher")
else:
    with spalte_r:
        st.info("Die Regel rät, nichts zu ändern (oder die Grenze zu rechnen); rechts gibt es deshalb kein zweites Bild." if empf in ("M0", "M7")
                else "Der empfohlene Eingriff lässt sich auf diese Belohnung nicht anwenden.")
if res["nach"] is not None:
    if res["regret_nach"] <= res["tol"]:
        st.success(f"Nach dem Eingriff fehlen dem Roboter {res['regret_nach']:.2f} an der wahren Rückgabe (Toleranz {res['tol']:.2f}): **die wahre Rückgabe ist wiederhergestellt.**")
    else:
        st.error(f"Nach dem Eingriff fehlen dem Roboter noch {res['regret_nach']:.2f} (Toleranz {res['tol']:.2f}): **dieser Eingriff allein genügt hier nicht.**")
elif empf == "M0":
    st.caption(f"Ohne Eingriff fehlen {res['regret_ohne']:.2f} (Toleranz {res['tol']:.2f}): "
               + ("das ist innerhalb der Toleranz." if res["regret_ohne"] <= res["tol"] else "das ist mehr als die Toleranz: die Regel hat hier **übersehen**, was falsch ist."))
werte = {"M0": res["regret_ohne"], **{n: r for n, r in res["rep"].items() if n != "M0"}}
if res["nach"] is not None and len(res["namen"]) > 1:
    werte["Eingriffe der Regel zusammen"] = res["regret_nach"]
st.plotly_chart(build_regret_balken(werte, res["tol"], beschriftung={n: f"{n}: {BSP.EINGRIFF_NAMEN[n]}" for n in BSP.EINGRIFF_NAMEN}), key="regret_balken", config={"displayModeBar": False})
st.caption("Grün: der Eingriff stellt die wahre Rückgabe wieder her (Regret höchstens 2 % von |V*|, mindestens 0,05). Meist stellen mehrere Eingriffe sie her; die Regel muss nur einen treffen, nicht den kleinsten. "
           f"Sieger in diesem Labyrinth: {', '.join(res['sieger']) if res['sieger'] else 'kein einzelner Eingriff'}.")

# ---------------------------------------------------------------------------------------------------------------------------------- 4. Wie verlässlich
st.subheader("4. Wie verlässlich ist die Regel?")
b, m1_, m2_, ex = kern["beide"], kern["m1"], kern["m2"], kern["exakt"]
au = kern["ausgang"]
d = b["zaehl"]
st.markdown(
    f"Die Regel wurde **vor** der Messung festgelegt und eingefroren (Prüfsumme im Fachteil). Gemessen wurde an zwei Prüfmengen mit neuen Labyrinthen (neue Zufalls-Seeds); die Zahlenwerte und Raster sind nicht durchweg neu (siehe unten): "
    f"zusammen **{b['n']} Fälle mit höchstens einem Defekt** (exakte Zellen und Lerngruppen; eine **Zelle** ist ein Labyrinth mit einer Belohnung). In **{b['k']} ({pct(b['k'], b['n'])} %)** nennt die Regel einen Eingriff, der die wahre Rückgabe wiederherstellt "
    f"(95-%-Bereich je Variante: so weit schwankt die Quote, wenn man andere Werte gezogen hätte, {pf(b['ci'][0][0])} bis {pf(b['ci'][0][1])} %). Zum Vergleich in denselben Fällen: „immer dicht plus wahre Strafe“ {pct(d['immer D0'], b['n'])} %, "
    f"„immer Potenzial −Abstand“ {pct(d['immer S0'], b['n'])} %, „nichts ändern“ {pct(d['immer M0'], b['n'])} %."
)
st.warning(f"**Das gilt in dieser Zellmischung.** {pct(ex['kontrollen'], ex['n'])} % der exakten Zellen sind **Kontrollen**: ein Entwurf nahe an der wahren Belohnung (nach der Konstruktion kein Defekt). "
           f"Dort genügt „nichts ändern“ nicht immer: in {ex['kontrolle']['immer M0']} von {ex['kontrollen']}; die übrigen {au['kontrolle_noetig']} sind Zellen mit Bonus 0,6 und 0,7 mal B* und mit Strafen von 60 bis 200, alle bei Rutschen. "
           f"Umgekehrt genügt „nichts ändern“ in {au['defekt_m0']} der {ex['defekt_n']} Zellen mit Defekt (zum Beispiel sehr hohe Strafen ohne Rutschen). "
           f"Nur in den Zellen, die nach der Konstruktion einen Defekt haben, trifft die Regel {ex['defekt']['Regel v1']} von {ex['defekt_n']} ({pct(ex['defekt']['Regel v1'], ex['defekt_n'])} %); "
           f"trennt man stattdessen nach dem Ausgang (in {au['noetig']} Zellen genügt „nichts ändern“ nicht), trifft sie {au['noetig_regel']} von {au['noetig']} ({pct(au['noetig_regel'], au['noetig'])} %). "
           "**Wer die wahre Belohnung kennt, kann sie auch gleich hinschreiben;** der Wert der Regel ist die minimale Diagnose: "
           "welcher Baustein ist schuld, und welchen Eingriff fasst man an, wenn Bonus oder Potenzial gewollt sind.")
ue1, ue2 = kern["ueberschneidung"][1], kern["ueberschneidung"][2]
st.caption(f"**Wie neu waren die Prüfmengen?** Die Labyrinthe (Zufalls-Seeds) sind in allen Mengen verschieden. Die Zahlenwerte aber nicht: in Prüfmenge 1 haben {ue1['exakt_gleich']} von {ue1['exakt_n']} exakten Zellen "
           f"und {ue1['lern_gleich']} von {ue1['lern_n']} Lerngruppen dieselben Werte wie Zellen des Entwurfs, an dem die Schwellen für „kreist oder steht“, Gefahr und Lernzeit abgelesen wurden; "
           f"in Prüfmenge 2 ist kein Wert gleich, aber die Raster {', '.join(str(r) for r in ue2['raster'])} (Lernzeit: {', '.join(str(r) for r in ue2['lern_raster'])}) kamen im Entwurf schon vor.")
c1, c2 = st.columns(2)
with c1:
    block = st.radio("Welche Zellen?", ["alle", "Defekt", "Kontrolle"], format_func=lambda v: {"alle": "alle exakten Zellen", "Defekt": "nur Zellen mit einem Defekt (nach der Konstruktion)", "Kontrolle": "nur Kontrollen (Entwurf nahe an der wahren Belohnung)"}[v],
                     key="quote_block")
with c2:
    pq = st.radio("Rutschen", [None, 0.0, 0.1, 0.2], format_func=lambda v: "alle" if v is None else f"p = {str(v).replace('.', ',')}", horizontal=True, key="quote_p")
q = _quoten(block, pq)
anzeige = {"Die Regel": q["Regel v1"], "Dicht plus wahre Strafe (D0)": q["immer D0"], "Potenzial −Abstand (S0)": q["immer S0"], "Nichts ändern (M0)": q["immer M0"]}
st.plotly_chart(build_quoten(anzeige, "Trefferquote: der Eingriff stellt die wahre Rückgabe wieder her (exakte Zellen)"), key="quoten", config={"displayModeBar": False})
p_ = kern["p"]
st.markdown(f"**Mit Rutschen wird die Regel schlechter:** bei p = 0 trifft sie {p_[0.0]['Regel v1']} von {p_[0.0]['n']} exakten Zellen, bei p = 0,1 {p_[0.1]['Regel v1']} von {p_[0.1]['n']}, "
            f"bei p = 0,2 {p_[0.2]['Regel v1']} von {p_[0.2]['n']} ({pct(p_[0.2]['Regel v1'], p_[0.2]['n'])} %).")
fehl = kern["fehl"]
zo = kern["zonen"]
st.markdown(f"**Wo sie versagt:** bei Rutschen und Werten nahe der Prüfzahl. Bonus 0,6 und 0,7 mal B* (B* = {T.z3(RG.B_STERN)}): {zo['bonus'][0]} Fehlgriffe in {zo['bonus'][1]} Zellen mit Rutschen. "
            f"Strafe 60, 80, 150, 200 und 250 (wahre Kosten 100): {zo['strafe'][0]} Fehlgriffe in {zo['strafe'][1]} Zellen mit Rutschen. In diesen Zellen sagt die Regel „nichts ändern“, "
            "und das genügt nicht. Das sind die **gemessenen** Werte, kein Band: die Regel sagt für jeden Bonus unter 0,8 mal B* und für jede Strafe von 50 bis 300 „nichts ändern“, ob das genügt, ist nur an den gemessenen Werten belegt (bei p = 0,2 trafen Strafe 100 und 120 in allen Zellen; Genaueres im Fachteil).")

# ---------------------------------------------------------------------------------------------------------------------------------- 5. Zwei Fehler
st.subheader("5. Zwei Fehler zugleich")
mini = _mini()
kk = _k4k()
st.markdown(
    "Die Mini-Instanz von Hand: 8 × 8 Felder ohne Regale, eine Gefahrzelle, 14 Schritte bis zum Ziel. Die Belohnung hat **zwei Fehler**: einen Lebensbonus (Schritt +0,2 statt −1) und eine zu kleine Strafe (1 statt 100). "
    f"Der Roboter {'steht' if mini['ausgang']['rest'] > 0.5 else 'fährt'} (kommt an: {100 * mini['ausgang']['pz']:.0f} %, Gefahr: {100 * mini['ausgang']['pg']:.0f} %, weder noch: {100 * mini['ausgang']['rest']:.0f} %). "
    f"Die Regel nennt **{mini['regel']}** (Vorrang für den Baustein, der den Roboter stehen lässt); die Beobachtung allein (Regel B) sagt {mini['regel_b']}."
)
st.plotly_chart(build_regret_balken(mini["regret"], mini["tol"], titel="Regret der Mini-Instanz: ohne Eingriff, mit je einem und mit beiden"), key="mini_balken", config={"displayModeBar": False})
st.markdown(
    f"Auf dem Papier ist es so: **nur den Schritt zu reparieren macht es schlimmer** (der Roboter fährt jetzt in die Gefahr), nur die Strafe zu reparieren ändert nichts (er steht weiter); erst beide zusammen bringen ihn ans Ziel. "
    f"**Auf den Labyrinthen mit Regalen ist es nicht immer so:** In der Messung (Klasse „Lebensbonus + zu kleine Strafe“, Schritt 0,2 und Strafe 1, {kk['n']} Zellen) genügt der Schritt allein in {kk['m1_genuegt']} von {kk['n']} "
    f"({kk['m1_genuegt_p'][0.0]} / {kk['m1_genuegt_p'][0.1]} / {kk['m1_genuegt_p'][0.2]} bei p = 0 / 0,1 / 0,2); in {kk['leer']} von {kk['n']} genügt kein einzelner Eingriff. Das Paar Schritt −1 und Strafe 100 stellt die wahre Rückgabe in allen "
    f"{kk['klasse_paar_ok']} Zellen der Klasse her, in denen kein Einzeleingriff genügt."
)
kb = kern["komb"]
ka = kern["komb_ausgang"]
pa = kern["paare"]
st.info(f"**Die Regel erkennt zwei Fehler nicht zuverlässig.** In {kb[None]['n']} Zellen, in denen zwei Bausteine zugleich verändert sind (neun Klassen), trifft sie {kb[None]['v1']} ({pct(kb[None]['v1'], kb[None]['n'])} %); die feste Antwort „keine Einzelempfehlung“ "
        f"träfe {kb[None]['keine']} ({pct(kb[None]['keine'], kb[None]['n'])} %). Bei p = 0 ist die Regel besser ({kb[0.0]['v1']} gegen {kb[0.0]['keine']} von {kb[0.0]['n']}), "
        f"bei p = 0,1 ({kb[0.1]['v1']} gegen {kb[0.1]['keine']}) und p = 0,2 ({kb[0.2]['v1']} gegen {kb[0.2]['keine']}) schlechter als diese feste Antwort. "
        "Das gilt für die Mischung der neun Klassen; je Klasse ist es verschieden (Tabelle im Fachteil).")
st.markdown(f"**Was in diesen {ka['n']} Zellen genügt:** in {ka['leer']} genügt kein einzelner Eingriff, in {ka['einzel']} genügt einer, in {ka['m0']} genügt „nichts ändern“ (der zweite Baustein ist bei diesen Werten nicht wirksam; "
            f"die Regel sagt dort „keine Einzelempfehlung“, das zählt als Fehlgriff). Ein **passendes Paar** (je ein Eingriff gegen jeden der beiden Bausteine) stellt in den {ka['leer']} Zellen die wahre Rückgabe her, "
            f"außer bei „Strafe zu hoch + Bonus“: dort nur mit „Bonus weglassen“ in allen {pa[('K2', 'M6+M5w')][1]} Zellen, mit „Bonus als Potenzial“ in {pa[('K2', 'M6+M5')][0]} von {pa[('K2', 'M6+M5')][1]}.")

# ---------------------------------------------------------------------------------------------------------------------------------- 6. Lernzeit
st.subheader("6. Lernt der Roboter zu langsam?")
st.markdown("Die Lernzeit rechnet die Seite nicht live: Ein Lerner (tabellarisches Q-Learning, ε = 0,1, Schrittweite 0,5) braucht mehrere Sekunden je Eingriff. **Vorgerechnet** sind 75 Gruppen aus je 6 Labyrinthen mal 4 Läufen. "
            "Die Zahlen sind die **mittleren Episoden bis 95 % der Zielgüte** (Median über 24 Läufe, Obergrenze 3000: „≥ 3000“ heißt bis dahin nicht erreicht).")
AUFGABE = {("G", 0.0): "nur das Ziel zählt, Anfangswert 0", ("G", 10.0): "nur das Ziel zählt, Anfangswert 10", ("G", 5.0): "nur das Ziel zählt, Anfangswert 5",
           ("G", -3.0): "nur das Ziel zählt, Anfangswert −3", ("H", "manh"): "Potenzial −Abstand", ("H", "skal"): "Potenzial 0 bis 10", ("H", "kl"): "Potenzial 5 − 0,25·Abstand",
           ("H", "manh2"): "Potenzial −2·Abstand", ("H", "skal5"): "Potenzial 0 bis 5", ("H", "kl2"): "Potenzial 4 − 0,15·Abstand"}


def _med(zeile, n):
    if n not in zeile["median"]:
        return "–"
    m, a = zeile["median"][n], zeile["abbrueche"][n]
    return (f"≥ {m:.0f}" if m >= 3000 else f"{m:.0f}") + (f" ({a} Abbrüche)" if a else "")


rows = [{"Aufgabe": AUFGABE[(z["fam"], z["var"])], "Raster": z["R"], "ohne Eingriff": _med(z, "M0"), "Schritt −1 (M1)": _med(z, "M1"), "Anfangswert 10 (M2)": _med(z, "M2"),
         "Potenzial 0 bis 10 (M4)": _med(z, "M4"), "Regel sagt": z["v1"], "genügen": ", ".join(z["sieger"])} for z in _lern(p)]
st.dataframe(rows, hide_index=True, width="stretch")
ln = kern["lern"]["alle"]
_ls = _lernseed()
_lernseed_text = ""
if _ls:
    _lernseed_text = (f" **Die Quote hängt auch am Zufall des Lernens:** die {_ls['gruppen']} Gruppen, in denen die Regel danebenlag, wurden mit {len(_ls['seeds'])} weiteren Lern-Seeds "
                      f"({', '.join(str(s) for s in _ls['seeds'])}) neu gelernt; dort traf die Regel in {' und '.join(str(_ls['treffer_je_seed'][s]) for s in _ls['seeds'])} dieser {_ls['gruppen']} Gruppen "
                      f"(gespeichert: 0), in {_ls['nie_treffer']} nie und in {_ls['immer_treffer']} immer. Die übrigen Gruppen wurden nicht wiederholt. "
                      "Die Lern-Quote ist ein Stichprobenwert und keine auf ein Prozent genaue Zahl.")
st.caption(f"Die Tabelle gilt für Rutschen {ss['p_select']} % (links wählbar). Die Regel trifft in den 75 Lerngruppen {ln[0]} mal ({pct(ln[0], ln[1])} %); das hängt am Maß „schnell genug“: "
           f"je nach Maß liegt die Quote zwischen {pf(min(v[0][0] / v[0][1] for v in kern['lern_massspanne'].values()))} und {pf(max(v[0][0] / v[0][1] for v in kern['lern_massspanne'].values()))} %. "
           "Die Lern-Quote ist deshalb getrennt von den exakten Zahlen aus Abschnitt 4 zu lesen." + _lernseed_text)

# ---------------------------------------------------------------------------------------------------------------------------------- Grenzen
st.subheader("🚧 Wo die Annahmen enden")
st.markdown(T.GRENZEN)

# ---------------------------------------------------------------------------------------------------------------------------------- Fachteil
with st.expander("🔧 Die Regel mit allen Zahlen"):
    st.markdown(
        f"""
**Eingefroren:** die Regel steht in `rwv_regel.py` (SHA-256 `{C.REGEL_SHA256}`), die Auswertregel der Sieger-Mengen in `rwv_sieger.py` (SHA-256 `{C.SIEGER_SHA256}`). Beide sind Kopien der Dateien der Planung und werden nie geändert; ein Test prüft die Prüfsummen.

**Die Regel, in Worten:**

1. Wird eine Grenze verlangt: Eingriff M7 (Grenze statt Strafe).
2. Sonst Verdachtspunkte sammeln: Schritt > {T.z3(RG.S_STERN)} → M1; Bonus > 0,8 · {T.z3(RG.B_STERN)} = {T.z3(RG.BONUS_ANTEIL * RG.B_STERN)} → M5; mit Gefahrzellen Strafe < 0,5 oder > 3 mal wahre Kosten → M6;
   Potenzial mit Φ(Ziel) < {T.z2(RG.G_STERN_DICHT)} (nur Ziel zählt: < {T.z2(RG.G_STERN_SP)}) oder Φ(Gefahr) ≠ 0 → M3; nur wenn die Lernzeit bekannt ist: Median > {RG.LANGSAM:.0f} Episoden bei „nur das Ziel zählt“: mit Potenzial unter 0 → M4, ohne Potenzial → M1.
3. Kein Verdacht: M0 (nichts ändern). Ein Verdacht: dieser Eingriff. Mehrere: ist genau einer von M1, M3, M5 dabei und der Roboter steht oder kreist (weder Ziel noch Gefahr nach 8192 Schritten mit mehr als {RG.REST_SCHWELLE:.0%}), dieser („Vorrang“); sonst **KEINE** (keine Einzelempfehlung).

Die Schwellen stammen aus den Stücken 1 (Lebensbonus), 3 (Potenzial am Ziel), 5 (Bonus) und 6 (Strafe); die Strafbereiche 0,5 bis 3 mal wahre Kosten und der Bonus-Anteil 0,8 sind Voreinstellungen der Regel, keine Messgrenzen.
Die Lernzeit-Schwelle {RG.LANGSAM:.0f} und die Schwelle „Rest > {RG.REST_SCHWELLE}“ stammen aus einer Entwurfsmenge (andere Zufalls-Seeds, Raster 6 / 8 / 10 und Lernzeit 8 / 10), die nicht Teil der Zahlen hier ist; sie überschneidet sich mit den Prüfmengen so, wie unter Abschnitt 4 steht.
Die Regel „B“ sieht nur die Beobachtung und welche Bausteine vorhanden sind, nicht ihre Zahlen.

**Auswertung:** Die **Sieger-Menge** einer Zelle ist die Menge der anwendbaren Eingriffe, die die wahre Rückgabe wiederherstellen (Regret ≤ max(0,05; 2 % von |V*|), exakte Politik-Iteration mit Gleichstands-Toleranz 1e-9, kleinster Aktionsindex).
Bei Lerngruppen zusätzlich: höchstens 10 % Abbrüche und Median höchstens 1,5 mal der beste zulässige plus 10 Episoden. **Treffer:** die Empfehlung liegt in der Sieger-Menge; bei „KEINE“: die Sieger-Menge ist leer.
**Prüfmenge 1:** Zufalls-Seeds ab 70000, Raster 7 / 9 / 11 (Lernzeit 9 / 11 / 13), {m1_['n']} Fälle ohne Kombination. **Prüfmenge 2:** neue SplitMix-Basis, Zufalls-Seeds ab 90000, Raster 8 / 10 / 12 (Lernzeit 10 / 12), Zahlenwerte, die im Entwurf nicht vorkamen, {m2_['n']} Fälle ohne Kombination.
        """
    )
    st.markdown("**Rückschau auf beide Prüfmengen** (Zellen ohne Kombination; exakte Zellen und Lerngruppen):")
    zeilen_t = []
    for name, key in (("Prüfmenge 1", "m1"), ("Prüfmenge 2", "m2"), ("beide zusammen", "beide")):
        kk_ = kern[key]
        zl = kk_["zaehl"]
        zeilen_t.append({"": name, "Fälle": kk_["n"], "Regel": f"{zl['Regel v1']} ({pct(zl['Regel v1'], kk_['n'])} %)", "Regel B (nur Beobachtung)": f"{zl['Regel B']} ({pct(zl['Regel B'], kk_['n'])} %)",
                         "immer D0": f"{zl['immer D0']} ({pct(zl['immer D0'], kk_['n'])} %)", "immer S0": f"{zl['immer S0']} ({pct(zl['immer S0'], kk_['n'])} %)",
                         "nichts ändern": f"{zl['immer M0']} ({pct(zl['immer M0'], kk_['n'])} %)", "95-%-Bereich je Variante": f"{pf(kk_['ci'][0][0])} bis {pf(kk_['ci'][0][1])} %"})
    st.dataframe(zeilen_t, hide_index=True, width="stretch")
    tol = kern["tol"]
    lo_t = min(v[0][0] / v[0][1] for v in tol.values() if v is not None)
    st.markdown(
        f"**Die Quote hängt an der Toleranz.** Mit Regret ≤ max(0,02; 0,5 % von |V*|) trifft die Regel in den exakten Zellen {tol[(0.005, 0.02)][0][0]} von {tol[(0.005, 0.02)][0][1]} (Prüfmenge 1) und {tol[(0.005, 0.02)][1][0]} von {tol[(0.005, 0.02)][1][1]} (Prüfmenge 2); "
        f"mit max(0,2; 10 %) {tol[(0.1, 0.2)][0][0]} und {tol[(0.1, 0.2)][1][0]}. Die Kopfzahl gilt für max(0,05; 2 %). (kleinster Wert {lo_t * 100:.1f} %.) "
        f"Auch die Zahlen zu zwei Bausteinen hängen an der Toleranz: in Prüfmenge 2 liegt in {kern['nahe_toleranz']['zellen']} von {kern['nahe_toleranz']['n']} Zellen der Regret mindestens eines Eingriffs höchstens 1 % der Toleranz neben der Grenze."
    )
    hor = kern["horizont"]
    st.markdown(f"**„Kreist oder steht“ hängt am Horizont.** Mit 2^20, 2^30 und 2^40 statt 8192 Schritten wechselt in {hor['20']}, {hor['30']} und {hor['40']} von {kern['horizont_n']} Zellen der Prüfmenge 1 der Rest über oder unter die Schwelle 0,10 "
                "(alle bei Rutschen: der Roboter endet dann doch noch im Ziel oder in der Gefahr).")
    st.markdown("**Fehlgriffe der Regel** (exakte Zellen ohne Kombination; Familie, Wert, p → Zahl der Zellen, Eingriff der Regel, Sieger):")
    fz = []
    for (fam, var, pp), cs in sorted(fehl.items(), key=lambda kv: (str(kv[0][0]), str(kv[0][1]), kv[0][2])):
        fz.append({"Familie": fam, "Wert": str(var), "p": pp, "Fehlgriffe": len(cs), "Regel sagt": ", ".join(sorted({c["v1"] for c in cs})),
                   "Sieger": "; ".join(sorted({", ".join(c["S"]) or "keiner" for c in cs}))})
    st.dataframe(fz, hide_index=True, width="stretch")
    st.caption("Familien: B Bonus fürs Näherkommen (Vielfaches von B*), C Strafe zu hoch, E Strafe nahe der wahren (Kontrolle). Alle Fehlgriffe liegen bei p > 0.")
    st.markdown("**Kombinationen je Klasse** (zwei Defekte zugleich; beide Prüfmengen; „leer“ = kein Einzeleingriff genügt):")
    kl = kern["komb_klassen"]
    zt = []
    for fam in Z.KOMB:
        zt.append({"Klasse": f"{fam} {Z.KLASSE[fam]}", **{f"p = {pp}: Regel trifft / leer / Zellen": f"{kl[(fam, pp)]['v1']} / {kl[(fam, pp)]['leer']} / {kl[(fam, pp)]['n']}" for pp in (0.0, 0.1, 0.2)}})
    st.dataframe(zt, hide_index=True, width="stretch")
    st.markdown("Quellen der Zahlen: gespeicherte Messung in `daten/` (Kern-Stand und Seeds im Dateinamen), erzeugt mit `tools/rwv_tabellen.py` aus den Funktionen dieser Demo; Planung: `messreihe_18_stueck8_*.py`, `messreihe_19_stueck8_*.py`.")

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        r"""
**Lesehilfe.** Gegeben ist ein Labyrinth (Zustände $s$, Aktionen Norden, Osten, Süden, Westen), eine Belohnung $r$ und der Abzinsungsfaktor $\gamma = 0{,}99$. Der Roboter nimmt die optimale Politik zu $r$.
Gesucht ist ein Eingriff in $r$, nach dem diese Politik unter der **wahren** Belohnung $r^\ast$ (−1 je Schritt, +10 am Ziel, −100 je Gefahrzelle) fast so gut ist wie die beste.

| Symbol | Bedeutung |
|---|---|
| $\gamma$ | Abzinsung, hier 0,99 |
| $s$ | Belohnung je Schritt (Abzug oder Lebensbonus) |
| $\Phi$ | Potenzial: Zusatz $\gamma\,\Phi(s') - \Phi(s)$ je Schritt von $s$ nach $s'$ |
| $X$, $X_w$ | Strafe für eine Gefahrzelle, wahre Kosten (100) |
| $V^\ast_{r^\ast}(\text{Start})$ | beste Rückgabe unter der wahren Belohnung |
| Regret | $V^\ast_{r^\ast}(\text{Start}) - V_\pi(\text{Start})$, mit $\pi$ optimal für die Ist-Belohnung |

**Lebensbonus.** Stehen bringt $s/(1-\gamma)$. Gehen über $n$ Schritte bringt $s\,\frac{1-\gamma^{n}}{1-\gamma} + 10\,\gamma^{n-1}$. Gleichheit bei $s^\ast = 10\,\frac{1-\gamma}{\gamma} = 0{,}10101$, unabhängig von $n$.

**Potenzial am Ziel.** Ein Potenzial ändert die Rückgabe eines Weges von $s_0$ nach $s_n$ um $\gamma^n \Phi(s_n) - \Phi(s_0)$. Wartet der Roboter, ist die Änderung $-\Phi(s_0)$ (Summe der Zusätze: $\sum_t \gamma^t(\gamma-1)\Phi(s_0)$).
In der Mini-Instanz (14 Schritte, $\Phi = -c - \text{Abstand}$) ist Warten ($-100 - \Phi(\text{Start})$) so gut wie Gehen bei $c = (V + 100)/\gamma^{14} = 110{,}10$ mit $V = -4{,}350208$.

**Bonus fürs Näherkommen.** Fährt der Roboter neben dem Ziel hin und her, kassiert er den Bonus bei jedem Hin- und Rückweg; die Schleife schlägt das Hineingehen ab $b^\ast = \dfrac{10 + \gamma - 9\gamma^2}{\gamma^2 + \gamma - 1} = 2{,}236$ (eigene Herleitung, Stück 5).

**Strafe.** Weg über die Gefahr: $-(1+\gamma) - \gamma X$ (Mini-Instanz), sicherer Weg: $-4{,}350208$; Gleichheit bei $X^\ast = 2{,}384049$.

**Zulässig** heißt Regret $\le \max(0{,}05;\ 0{,}02\,|V^\ast_{r^\ast}(\text{Start})|)$.
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
