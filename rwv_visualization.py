"""Plotly-Figuren des Wegweisers: Labyrinth mit geplantem Weg, Regret-Balken je Eingriff, Trefferquoten der Verfahren. Alle Achsen fest (fixedrange)."""
import numpy as np
import plotly.graph_objects as go

import rwv_constants as C

_PFEILE = ("↑", "→", "↓", "←")
# Zellarten: 0 frei, 1 Regal, 2 Weg, 3 Start, 4 Ziel, 5 Gefahr
_FARBEN = (C.COLOR_FREI, C.COLOR_REGAL, C.COLOR_PFAD, C.COLOR_START, C.COLOR_ZIEL, C.COLOR_GEFAHR)


def _skala():
    n = len(_FARBEN)
    out = []
    for i, f in enumerate(_FARBEN):
        out += [[i / n, f], [(i + 1) / n, f]]
    return out


def build_labyrinth(w, ausgang: dict, titel: str, hoehe: int = 360) -> go.Figure:
    """Das Labyrinth mit dem geplanten Weg des Roboters (ohne Rutschen) und der Richtung der optimalen Politik in jedem Feld.
    Weg gelb, Start blau (S), Ziel grün (Z), Gefahr rot (G), Regale braun."""
    z = np.ones((w.zeilen, w.spalten))
    text = [[""] * w.spalten for _ in range(w.zeilen)]
    pi = ausgang["pi"]
    for s, (r, c) in enumerate(w.zellen):
        z[r, c] = 0
        if not w.endzustand[s]:
            text[r][c] = _PFEILE[int(pi[s])]
    for s in ausgang["weg"]:
        r, c = w.zellen[s]
        z[r, c] = 2
    for s, (r, c) in enumerate(w.zellen):
        if s == w.start:
            z[r, c], text[r][c] = 3, "S " + text[r][c]
        elif s == w.ziel:
            z[r, c], text[r][c] = 4, "Z"
        elif w.gefahr[s]:
            z[r, c], text[r][c] = 5, "G"
    fig = go.Figure(go.Heatmap(z=z, text=text, texttemplate="%{text}", textfont=dict(size=13), colorscale=_skala(), zmin=-0.5, zmax=len(_FARBEN) - 0.5,
                               showscale=False, xgap=2, ygap=2, hoverinfo="skip"))
    fig.update_layout(title=dict(text=titel, font=dict(size=14)), height=hoehe, margin=dict(l=10, r=10, t=40, b=10))
    fig.update_xaxes(visible=False, fixedrange=True, constrain="domain")
    fig.update_yaxes(visible=False, fixedrange=True, autorange="reversed", scaleanchor="x")
    return fig


def build_regret_balken(werte: dict, tol: float, titel: str = "Was fehlt dem Roboter an der wahren Rückgabe? (Regret, kleiner ist besser)",
                        beschriftung: dict | None = None) -> go.Figure:
    """Waagerechte Balken: Regret je Eingriff. Grün: der Eingriff stellt die wahre Rückgabe wieder her (Regret ≤ Toleranz), rot: nicht."""
    namen = list(werte)
    vals = [float(werte[n]) for n in namen]
    labels = [(beschriftung or {}).get(n, n) for n in namen]
    farben = [C.COLOR_REGEL if v <= tol else C.COLOR_FALSCH for v in vals]
    fig = go.Figure(go.Bar(x=vals, y=labels, orientation="h", marker_color=farben, text=[f"{v:.2f}" for v in vals], textposition="outside", cliponaxis=False,
                           hovertemplate="%{y}: %{x:.3f}<extra></extra>"))
    fig.add_vline(x=tol, line_dash="dash", line_color="#555", annotation_text=f"Toleranz {tol:.2f}", annotation_position="top")
    obergrenze = max(vals + [tol]) * 1.25 + 0.5
    fig.update_layout(title=dict(text=titel, font=dict(size=14)), height=60 + 38 * len(namen), margin=dict(l=10, r=40, t=50, b=30), showlegend=False)
    fig.update_xaxes(range=[0, obergrenze], fixedrange=True)
    fig.update_yaxes(autorange="reversed", fixedrange=True)
    return fig


def build_quoten(quoten: dict, titel: str, farbe_regel: str = C.COLOR_REGEL) -> go.Figure:
    """Balken der Trefferquoten (in Prozent) je Verfahren; quoten: {Anzeigename: (k, n)}."""
    namen = list(quoten)
    pro = [100.0 * quoten[n][0] / quoten[n][1] for n in namen]
    farben = [farbe_regel if i == 0 else C.COLOR_MASSSTAB for i in range(len(namen))]
    fig = go.Figure(go.Bar(x=pro, y=namen, orientation="h", marker_color=farben, text=[f"{quoten[n][0]} von {quoten[n][1]}  ({v:.1f} %)" for n, v in zip(namen, pro)],
                           textposition="outside", cliponaxis=False, hovertemplate="%{y}: %{x:.1f} %<extra></extra>"))
    fig.update_layout(title=dict(text=titel, font=dict(size=14)), height=70 + 44 * len(namen), margin=dict(l=10, r=40, t=50, b=30), showlegend=False)
    fig.update_xaxes(range=[0, 130], fixedrange=True, ticksuffix=" %", tickvals=[0, 25, 50, 75, 100])
    fig.update_yaxes(autorange="reversed", fixedrange=True)
    return fig
