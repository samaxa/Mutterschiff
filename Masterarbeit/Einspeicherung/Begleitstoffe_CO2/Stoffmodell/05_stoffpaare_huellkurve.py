# -*- coding: utf-8 -*-
"""
Schritt 0e - Stoffpaare mit CO2 in CoolProp und Grenze der Hüllkurvenverfolgung
================================================================================
Ergänzt 03_abgrenzung_spurenstoffe.py um zwei Fragen, die in der Arbeit
beantwortet werden (Anhang Tabelle tab:stoffpaare, Kapitel sec:grenzen-stoffmodell):

  A  Mit welchen Parametern rechnet CoolProp jedes Paar aus CO2 und einem
     Begleit- oder Spurenstoff? Für jeden Stoff wird geprüft, ob er als Reinstoff
     vorliegt, ob das Paar mit CO2 rechenbar ist, aus welcher Arbeit die
     binären Parameter stammen und ob eine Departure-Funktion (F = 1) hinterlegt
     ist. CoolProp speichert jedes Paar nur in einer Reihenfolge der CAS-Nummern,
     deshalb werden beide Reihenfolgen abgefragt.
       F = 1  angepasste reduzierende Parameter UND Departure-Funktion
       F = 0  nur angepasste reduzierende Parameter (betaT, gammaT, betaV, gammaV)

  B  Warum bricht die Verfolgung der Phasenhüllkurve mit neun Komponenten ab?
     Die Hüllkurve des Worst-Case-Gemischs wird mit build_phase_envelope erst
     ohne, dann mit jedem Spurenstoff einzeln und mit allen zusammen berechnet.
     Geprüft werden die Werte bei der Übergabe (Abstimmung mit dem
     Fernleitungsnetzbetreiber: H2O 30, O2 10, H2S 0,5 ppm-mol) und die Werte
     nach DVGW C 260 Tabelle 5 (H2O 30, O2 40, H2S 5 ppm-mol), die in 03 als
     konservative Obergrenze verwendet werden, sowie 1 ppm-mol Wasser.

Ergebnis: Konsolenausgabe und stoffpaare_huellkurve.json (-> Abbildungen)
"""
import json
import sys
import time
from pathlib import Path

import CoolProp
import CoolProp.CoolProp as CP
import numpy as np

ORDNER = Path(__file__).resolve().parents[1]           # Begleitstoffe_CO2
sys.path.insert(0, str(ORDNER / "Grundlagen"))
ABB = ORDNER / "Abbildungen"
import gemisch_worstcase as gw

print(f"CoolProp-Version: {CoolProp.__version__}")
export = {"quelle": "05_stoffpaare_huellkurve.py", "coolprop": CoolProp.__version__}

# ---- A) Stoffpaare mit CO2 ---------------------------------------------------
# (Anzeigename, CoolProp-Name, Gruppe); Grundgase des Stoffmodells zuerst,
# dann die zwanzig Spurenstoffe aus 03_abgrenzung_spurenstoffe.py
STOFFE = [
    ("N2", "Nitrogen", "Grundgas"), ("Ar", "Argon", "Grundgas"),
    ("CH4", "Methane", "Grundgas"), ("H2", "Hydrogen", "Grundgas"),
    ("CO", "CarbonMonoxide", "Grundgas"),
    ("H2O", "Water", "reaktiv"), ("O2", "Oxygen", "reaktiv"),
    ("H2S", "HydrogenSulfide", "reaktiv"), ("SO2", "SulfurDioxide", "reaktiv"),
    ("COS", "CarbonylSulfide", "reaktiv"), ("NOx (Probe N2O)", "NitrousOxide", "reaktiv"),
    ("NH3", "Ammonia", "reaktiv"), ("Methanol", "Methanol", "organisch"),
    ("Ethanol", "Ethanol", "organisch"), ("n-Butan", "n-Butane", "organisch"),
    ("n-Octan", "n-Octane", "organisch"), ("n-Decan", "n-Decane", "organisch"),
    ("Benzol", "Benzene", "organisch"), ("Toluol", "Toluene", "organisch"),
    ("MEA", "MEA", "organisch"), ("MDEA", "MDEA", "organisch"),
    ("MEG", "EthyleneGlycol", "organisch"), ("TEG", "TEG", "organisch"),
    ("HCN", "HydrogenCyanide", "weitere"), ("Hg", "Mercury", "weitere"),
]
CAS_CO2 = CP.get_fluid_param_string("CO2", "CAS")


def paar(cas):
    """Quelle und F des Paars CO2-Stoff, beide CAS-Reihenfolgen; None wenn keins."""
    for a, b in ((CAS_CO2, cas), (cas, CAS_CO2)):
        try:
            return (CP.get_mixture_binary_pair_data(a, b, "BibTeX"),
                    CP.get_mixture_binary_pair_data(a, b, "F") == "1")
        except Exception:
            continue
    return None, None


print("\nA) Stoffpaare mit CO2 in CoolProp (HEOS)")
print(f"   {'Stoff':<16} {'Reinstoff':<10} {'rechenbar':<10} {'Quelle':<22} Departure")
tab_a = []
for anz, name, gruppe in STOFFE:
    try:
        cas = CP.get_fluid_param_string(name, "CAS")
        rein = True
    except Exception:
        cas, rein = None, False
    quelle, dep = paar(cas) if rein else (None, None)
    rechenbar = False
    if rein:
        try:
            AS = CP.AbstractState("HEOS", f"CO2&{name}")
            AS.set_mole_fractions([0.9999, 0.0001])
            AS.update(CP.QT_INPUTS, 0.0, 273.15)
            rechenbar = True
        except Exception:
            rechenbar = False
    print(f"   {anz:<16} {'ja' if rein else 'nein':<10} {'ja' if rechenbar else 'nein':<10} "
          f"{quelle or '-':<22} {'ja' if dep else ('nein' if dep is False else '-')}")
    tab_a.append({"stoff": anz, "coolprop": name, "gruppe": gruppe, "reinstoff": rein,
                  "rechenbar": rechenbar, "quelle": quelle, "departure": dep})
n_spur = [r for r in tab_a if r["gruppe"] != "Grundgas"]
print(f"   -> {sum(r['rechenbar'] for r in n_spur)} von {len(n_spur)} Spurenstoffen "
      f"rechenbar, davon {sum(bool(r['departure']) for r in n_spur)} mit Departure-Funktion")
export["A_stoffpaare"] = tab_a

# ---- B) Hüllkurvenverfolgung ----------------------------------------------------
BASIS = [(n, x / 100.0) for n, x in zip(gw.KOMPONENTEN, [k[2] for k in gw.ZUSAMMENSETZUNG])]


def huelle(zusatz):
    """build_phase_envelope für Basisgemisch + Spurenstoffe [ppm-mol]."""
    namen = [n for n, _ in BASIS] + [s for s, _ in zusatz]
    x = np.array([v for _, v in BASIS] + [ppm * 1e-6 for _, ppm in zusatz])
    x = x / x.sum()
    AS = CP.AbstractState("HEOS", "&".join(namen))
    AS.set_mole_fractions(list(x))
    t0 = time.time()
    try:
        AS.build_phase_envelope("")
        pe = AS.get_phase_envelope_data()
        T = np.array(pe.T) - 273.15
        p = np.array(pe.p) / 1e5
        # Nur Erfolg und Punktzahl: Das Maximum der verfolgten Kurve ist nicht die
        # Cricondenbar, da die Verfolgung bei H2/N2-haltigen Gemischen auf einen
        # Ast bei sehr hohem Druck weiterläuft (Cricondenbar siehe gemisch_worstcase.py).
        return {"ok": True, "punkte": len(T), "T_min_C": float(T.min()),
                "t_s": round(time.time() - t0, 2)}
    except Exception as e:
        return {"ok": False, "fehler": str(e)[:240], "t_s": round(time.time() - t0, 2)}


FAELLE = {
    "6 Komponenten": [],
    "+ H2O 30 (Uebergabe)": [("Water", 30.0)],
    "+ H2O 1": [("Water", 1.0)],
    "+ O2 10 (Uebergabe)": [("Oxygen", 10.0)],
    "+ O2 40 (DVGW)": [("Oxygen", 40.0)],
    "+ H2S 0,5 (Uebergabe)": [("HydrogenSulfide", 0.5)],
    "+ H2S 5 (DVGW)": [("HydrogenSulfide", 5.0)],
    "+ O2 + H2S (DVGW, ohne Wasser)": [("Oxygen", 40.0), ("HydrogenSulfide", 5.0)],
    "9 Komponenten (Uebergabe)": [("Water", 30.0), ("Oxygen", 10.0), ("HydrogenSulfide", 0.5)],
    "9 Komponenten (DVGW)": [("Water", 30.0), ("Oxygen", 40.0), ("HydrogenSulfide", 5.0)],
}
print("\nB) Verfolgung der Phasenhüllkurve (build_phase_envelope)")
tab_b = {}
for fall, zusatz in FAELLE.items():
    r = huelle(zusatz)
    tab_b[fall] = r
    if r["ok"]:
        print(f"   {fall:<32} vollständig verfolgt, {r['punkte']} Punkte")
    else:
        print(f"   {fall:<32} Abbruch: {r['fehler'][:110]}")
print("   -> Die Verfolgung bricht ab, sobald Wasser im Gemisch ist, auch bei 1 ppm-mol.\n"
      "      Schon der Startpunkt bei 100 Pa auf der Taulinie scheitert: Der Dichtelöser\n"
      "      findet für die beginnende flüssige Phase keine Lösung. Sauerstoff und H2S\n"
      "      stören die Verfolgung nicht.")
export["B_huellkurve"] = tab_b

ABB.mkdir(exist_ok=True)
(ABB / "stoffpaare_huellkurve.json").write_text(
    json.dumps(export, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"\nGespeichert: {ABB / 'stoffpaare_huellkurve.json'}")
