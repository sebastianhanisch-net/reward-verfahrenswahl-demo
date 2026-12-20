"""Permalink (Begrenzen), Schnellstart und Zufalls-Seed-Button (Standardmuster aus dem Demo-Portfolio)."""

import random
from dataclasses import dataclass

import streamlit as st

import rwv_constants as C

_STANDARD = next(iter(C.PRESETS.values()))      # der erste Schnellstart ist der Standardfall


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float | None = None
    hi: float | None = None


SETTING_SPECS = {
    "bild_select": SettingSpec("bild", int, _STANDARD["bild"], 0, len(C.BILD_OPTIONEN) - 1),
    "p_select": SettingSpec("p", int, _STANDARD["p"], C.P_WAHL[0], C.P_WAHL[-1]),
    "schritt_slider": SettingSpec("schritt", float, _STANDARD["schritt"], C.SCHRITT_MIN, C.SCHRITT_MAX),
    "bonus_slider": SettingSpec("bonus", float, _STANDARD["bonus"], C.BONUS_MIN, C.BONUS_MAX),
    "gefahr_radio": SettingSpec("gefahr", int, _STANDARD["gefahr"], 0, 1),
    "strafe_input": SettingSpec("strafe", int, _STANDARD["strafe"], C.STRAFE_MIN, C.STRAFE_MAX),
    "phi_radio": SettingSpec("phi", int, _STANDARD["phi"], 0, 1),
    "phizi_slider": SettingSpec("phizi", int, _STANDARD["phizi"], C.PHI_ZIEL_MIN, C.PHI_ZIEL_MAX),
    "grenze_radio": SettingSpec("grenze", int, _STANDARD["grenze"], 0, 1),
    "lern_input": SettingSpec("lern", int, _STANDARD["lern"], C.LERN_MIN, C.LERN_MAX),
    "raster_select": SettingSpec("raster", int, _STANDARD["raster"], C.RASTER_WAHL[0], C.RASTER_WAHL[-1]),
    "seed_input": SettingSpec("seed", int, _STANDARD["seed"], 0, C.SEED_MAX),
}
PRESET_KEYS = {"bild": "bild_select", "p": "p_select", "schritt": "schritt_slider", "bonus": "bonus_slider", "gefahr": "gefahr_radio",
               "strafe": "strafe_input", "phi": "phi_radio", "phizi": "phizi_slider", "grenze": "grenze_radio", "lern": "lern_input",
               "raster": "raster_select", "seed": "seed_input"}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Reglergrenzen begrenzt (Auswahlfelder: nur gültige Werte)."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                value = spec.caster(qp[spec.url_param])
            except (ValueError, TypeError):
                continue
            if spec.lo is not None:
                value = max(spec.lo, value)
            if spec.hi is not None:
                value = min(spec.hi, value)
            if state_key == "p_select" and value not in C.P_WAHL:
                continue
            if state_key == "raster_select" and value not in C.RASTER_WAHL:
                continue
            st.session_state[state_key] = value
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def apply_preset(name):
    """Setzt JEDEN Regler: ein Preset ohne Eintrag für einen Regler meint dessen Standardwert (wie `aktives_preset`).
    Sonst bliebe der alte Reglerwert stehen, und Markierung und angezeigter Fall stimmten nicht überein."""
    for key, state_key in PRESET_KEYS.items():
        st.session_state[state_key] = C.PRESETS[name].get(key, SETTING_SPECS[state_key].default)


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None.

    Zustandslos: verglichen wird jeder Regler aus SETTING_SPECS (ein Preset ohne Eintrag für einen Regler meint dessen
    Standardwert) mit dem Session State. Ein später ergänzter Regler braucht nur seinen Eintrag in SETTING_SPECS,
    dann hebt auch seine Änderung die Markierung auf (tests/test_layout.py prüft das für jeden Regler)."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(
            st.session_state.get(state_key, spec.default) == preset.get(preset_key_of.get(state_key), spec.default)
            for state_key, spec in SETTING_SPECS.items()
        ):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    if not C.PRESETS:
        return
    st.header("🎯 Schnellstart")
    st.caption("Einen Beispielfall laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def randomize_seed():
    st.session_state["seed_input"] = random.randint(0, C.SEED_MAX)
