"""Permalink (Begrenzen und Einrasten), Presets und Hervorhebung des aktiven Presets (Standardmuster aus dem Demo-Portfolio)."""

from dataclasses import dataclass

import streamlit as st

import sva_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float
    hi: float
    optionen: tuple | None = None       # Auswahlregler: der Wert rastet auf die nächste Option ein


SETTING_SPECS = {
    "k_slider": SettingSpec("k", int, C.DEFAULT_K, C.K_MIN, C.K_MAX),
    "last_slider": SettingSpec("last", float, C.DEFAULT_LAST, min(C.LAST_OPTIONEN), max(C.LAST_OPTIONEN), C.LAST_OPTIONEN),
    "d_slider": SettingSpec("d", float, C.DEFAULT_D, min(C.D_OPTIONEN), max(C.D_OPTIONEN), C.D_OPTIONEN),
    "p_slider": SettingSpec("p", float, C.DEFAULT_P, min(C.P_OPTIONEN), max(C.P_OPTIONEN), C.P_OPTIONEN),
    "w_slider": SettingSpec("w", float, C.DEFAULT_W, min(C.W_OPTIONEN), max(C.W_OPTIONEN), C.W_OPTIONEN),
}
PRESET_KEYS = {"k": "k_slider", "last": "last_slider", "D": "d_slider", "p": "p_slider", "W": "w_slider"}


def einrasten(spec, wert):
    """Wert auf die Reglergrenzen begrenzen bzw. auf die nächste Option einrasten."""
    if spec.optionen:
        return min(spec.optionen, key=lambda o: abs(o - wert))
    return max(spec.lo, min(spec.hi, wert))


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, begrenzt bzw. eingerastet."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                wert = spec.caster(qp[spec.url_param])
            except (ValueError, TypeError):
                continue
            if wert == wert:  # NaN auslassen
                st.session_state[state_key] = spec.caster(einrasten(spec, wert))
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def apply_preset(name):
    for key, state_key in PRESET_KEYS.items():
        if key in C.PRESETS[name]:
            st.session_state[state_key] = C.PRESETS[name][key]


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None.

    Zustandslos: verglichen wird jeder Regler aus SETTING_SPECS (ein Preset ohne Eintrag für einen Regler meint dessen Standardwert)
    mit dem Session State. Ein später ergänzter Regler braucht nur seinen Eintrag in SETTING_SPECS (tests/test_layout.py prüft das)."""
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
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )
