"""Voreinstellungen: Vollständigkeit, Werte aus dem Gitter der Regler, Einrasten, Hervorhebung des aktiven Presets."""

import pytest

import sva_constants as C
import sva_presets as P


def test_jede_voreinstellung_hat_hilfetext_und_alle_schluessel():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_alle_voreinstellungen_liegen_auf_dem_gitter_der_regler():
    for name, p in C.PRESETS.items():
        assert C.K_MIN <= p["k"] <= C.K_MAX, name
        assert p["last"] in C.LAST_OPTIONEN and p["D"] in C.D_OPTIONEN and p["p"] in C.P_OPTIONEN and p["W"] in C.W_OPTIONEN, name


def test_die_erste_voreinstellung_ist_die_standardeinstellung():
    erste = next(iter(C.PRESETS.values()))
    assert erste == {"k": C.DEFAULT_K, "last": C.DEFAULT_LAST, "D": C.DEFAULT_D, "p": C.DEFAULT_P, "W": C.DEFAULT_W}


def test_regler_spezifikation_deckt_jeden_voreinstellungsschluessel_ab():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)
    for spec in P.SETTING_SPECS.values():
        assert spec.default is not None and spec.lo <= spec.default <= spec.hi
        if spec.optionen:
            assert spec.default in spec.optionen


def test_einrasten_nimmt_die_naechste_option_und_begrenzt():
    last = P.SETTING_SPECS["last_slider"]
    assert P.einrasten(last, 0.44) == 0.4 and P.einrasten(last, 5.0) == 0.9 and P.einrasten(last, -1.0) == 0.2
    k = P.SETTING_SPECS["k_slider"]
    assert P.einrasten(k, 99) == C.K_MAX and P.einrasten(k, 1) == C.K_MIN and P.einrasten(k, 12) == 12
    d = P.SETTING_SPECS["d_slider"]
    assert P.einrasten(d, 2.5) == 3.0 and P.einrasten(d, 0.01) == 0.1


def test_aktives_preset_ist_zustandslos_und_genau(monkeypatch):
    zustand = {}
    monkeypatch.setattr(P.st, "session_state", zustand)
    zustand.update({s: C.PRESETS["Hohe Last"][key] for key, s in P.PRESET_KEYS.items()})
    assert P.aktives_preset() == "Hohe Last"
    zustand["w_slider"] = 0.5
    assert P.aktives_preset() is None


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_apply_preset_setzt_alle_regler(monkeypatch, name):
    zustand = {}
    monkeypatch.setattr(P.st, "session_state", zustand)
    P.apply_preset(name)
    assert P.aktives_preset() == name
