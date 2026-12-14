# -*- coding: utf-8 -*-
"""
G09 - Hydratgrenze von CO2 bei freiem Wasser im p-T-Diagramm
============================================================================
Ausschnitt aus dem Phasendiagramm von CO2 (wie G01) mit der Grenze, unterhalb
der sich bei freiem Wasser CO2-Hydrat bilden kann, und den beiden
Quadrupelpunkten. Für das Grundlagenkapitel (Wasser, Hydratbildung und
Korrosion).

Was die Abbildung zeigt
  Siedelinie und kritischer Punkt von reinem CO2 (CoolProp, Span und Wagner).
  Hydratgrenze nach ausspeichergas.T_hydrat, also genau die Linie, mit der
  das Kavernenmodell rechnet: zwischen Q1 und Q2 ln(p) linear in T, oberhalb
  von Q2 fast senkrecht (0,01 K/bar).
  Q1 und Q2 als Punkte mit den Literaturwerten.

Phasen an den Quadrupelpunkten (vier Phasen gleichzeitig im Gleichgewicht)
  Q1: Eis, flüssiges Wasser, Hydrat, CO2-Gas       -> hier gefriert das Wasser
  Q2: flüssiges Wasser, Hydrat, CO2-Gas, CO2 flüssig -> hier verflüssigt sich CO2
  Zwischen Q1 und Q2: flüssiges Wasser, Hydrat, CO2-Gas
  Oberhalb Q2:        flüssiges Wasser, Hydrat, CO2 flüssig

Quellen
  Q-014  Egenolf-Jonkmanns (2015), Dissertation RUB, S. 11:
         Q1 = 273,1 K / 12,56 bar, Q2 = 283,0 K / 44,99 bar (nach Sloan und Koh 2008).
         Bild 7 (S. 12): Messdaten aus 26 Arbeiten zwischen 273 und 281 K. Die
         Näherung liegt dort rund 0,4 bis 0,5 K unter den Messwerten.
  Q-015  Aghajanloo et al. (2024), Fig. 1: schematisches Phasendiagramm CO2-Wasser.
  Q-099  Span (2025), ECRA-Seminar, Folie 20: p-T-Diagramm mit Messdaten, nach
         Jäger et al. (2013).
  Q-044  IPCC (2005), Annex I: Hydrate nur unterhalb von etwa 11 °C.
  Q-100  Span und Wagner (1996): Siedelinie über CoolProp.

Braucht Kaverne/Ausspeichergas/ausspeichergas.py (T_hydrat).
Ausgabe: Abbildungen/abb_G09_hydratgrenze.png, Abbildungen/G09_hydratgrenze.json
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from CoolProp.CoolProp import PropsSI

import gasgrundlagen_bausteine as gb

ORDNER = Path(__file__).resolve().parent
sys.path.insert(0, str(ORDNER.parent / "Kaverne" / "Ausspeichergas"))
import ausspeichergas as ag   # noqa: E402  (T_hydrat, Q1, Q2)

# ---- 1) Kennwerte und Linien -----------------------------------------------------------
kw = gb.kennwerte("CO2")
T_krit, p_krit = kw["T_krit"], kw["p_krit"]

# Literaturwerte der Quadrupelpunkte (Q-014 nach Sloan und Koh 2008)
Q1_LIT = (273.1 - 273.15, 12.56)     # °C, bar
Q2_LIT = (283.0 - 273.15, 44.99)

Tmin, Tmax, Pmin, Pmax = -2.0, 40.0, 0.0, 150.0
T_s, p_s = gb.saettigungslinie_co2(400)
maske = T_s >= Tmin
T_s, p_s = T_s[maske], p_s[maske]

p_h = np.linspace(ag.Q1[1] + 1e-6, Pmax, 400)
T_h = np.array([ag.T_hydrat(p) for p in p_h])

print(f"Kritischer Punkt: {T_krit:.2f} °C / {p_krit:.2f} bar")
print(f"Q1 Literatur: {Q1_LIT[0]:.2f} °C / {Q1_LIT[1]:.2f} bar, im Modell {ag.Q1[0]} °C / {ag.Q1[1]} bar")
print(f"Q2 Literatur: {Q2_LIT[0]:.2f} °C / {Q2_LIT[1]:.2f} bar, im Modell {ag.Q2[0]} °C / {ag.Q2[1]} bar")
p_sied_Q2 = PropsSI("P", "T", gb.K(Q2_LIT[0]), "Q", 0, "CO2") / 1e5
print(f"Siededruck CO2 bei {Q2_LIT[0]:.2f} °C: {p_sied_Q2:.2f} bar (Q2 liegt auf der Siedelinie)")
p_sied_0 = PropsSI("P", "T", gb.K(0.0), "Q", 0, "CO2") / 1e5
print(f"Siededruck CO2 bei 0 °C: {p_sied_0:.1f} bar (Q1 mit 12,6 bar liegt weit darunter, CO2 gasförmig)")
kontrolle = {f"{p:.0f} bar": round(float(ag.T_hydrat(p)), 2) for p in (15, 20, 25, 30, 35, 40, 50, 100, 150)}
print("Hydratgrenze nach T_hydrat:", kontrolle)

# ---- 2) Abbildung ----------------------------------------------------------------------
C_GAS, C_FLUE, C_SUP = "#CFE2F3", "#D9EAD3", "#FCE5CD"
COL_GAS, COL_FLUE, COL_SUP = "#164a73", "#007335", "#a3480b"
COL_REIN, COL_HYD = "#00304F", "#CA220E"

fig, ax = plt.subplots(figsize=(7.4, 5.6))

# Phasengebiete von reinem CO2 (wie G01)
gas = [(Tmin, Pmin), (Tmax, Pmin), (Tmax, p_krit), (T_krit, p_krit)]
gas += list(zip(T_s[::-1], p_s[::-1])) + [(Tmin, p_s[0])]
ax.add_patch(plt.Polygon(gas, closed=True, fc=C_GAS, ec="none", zorder=0))
flue = [(Tmin, p_s[0])] + list(zip(T_s, p_s)) + [(T_krit, Pmax), (Tmin, Pmax)]
ax.add_patch(plt.Polygon(flue, closed=True, fc=C_FLUE, ec="none", zorder=0))
ax.add_patch(plt.Rectangle((T_krit, p_krit), Tmax - T_krit, Pmax - p_krit,
                           fc=C_SUP, ec="none", zorder=0))

# Gebiet, in dem bei freiem Wasser Hydrat stabil ist
hyd = [(Tmin, ag.Q1[1])] + list(zip(T_h, p_h)) + [(Tmin, Pmax)]
ax.add_patch(plt.Polygon(hyd, closed=True, fc="none", ec=COL_HYD, hatch="///",
                         lw=0, alpha=0.45, zorder=1))

ax.plot(T_s, p_s, color=COL_REIN, lw=2.0, zorder=3, label="Siedelinie CO$_2$")
ax.plot(T_h, p_h, color=COL_HYD, lw=2.0, zorder=3,
        label="Hydratgrenze bei freiem Wasser (genähert)")
ax.plot(T_krit, p_krit, "o", color=COL_REIN, ms=8, zorder=5, mec="white", mew=1.5)
for T, p in (Q1_LIT, Q2_LIT):
    ax.plot(T, p, "o", color=COL_HYD, ms=8, zorder=5, mec="white", mew=1.5)

box = dict(boxstyle="round,pad=0.25", fc="white", ec="none", alpha=0.85)
ax.annotate("unterer Quadrupelpunkt Q$_1$\n≈ 0 °C / 12,6 bar\nEis, Wasser, Hydrat, CO$_2$-Gas",
            Q1_LIT, textcoords="data", xytext=(5.5, 2.5), fontsize=9, color="#333333",
            bbox=box, arrowprops=dict(arrowstyle="-", color="#333333", lw=0.7))
ax.annotate("oberer Quadrupelpunkt Q$_2$\n9,9 °C / 45,0 bar\nWasser, Hydrat, CO$_2$-Gas, CO$_2$ flüssig",
            Q2_LIT, textcoords="data", xytext=(15.0, 27.0), fontsize=9, color="#333333",
            bbox=box, arrowprops=dict(arrowstyle="-", color="#333333", lw=0.7))
ax.annotate("kritischer Punkt\n" + f"{T_krit:.1f} °C / {p_krit:.1f} bar".replace(".", ","),
            (T_krit, p_krit), textcoords="data", xytext=(30.5, 52), fontsize=9, color=COL_REIN,
            bbox=box, arrowprops=dict(arrowstyle="-", color=COL_REIN, lw=0.7))

ax.text(4.5, 95, "Hydratbildung\nmöglich", fontsize=12, color=COL_HYD, weight="bold",
        ha="center", va="center", bbox=box, zorder=7)
ax.text(22, 125, "flüssig", fontsize=13, color=COL_FLUE, weight="bold", ha="center", va="center", bbox=box)
ax.text(35.5, 125, "überkritisch", fontsize=12, color=COL_SUP, weight="bold", ha="center", va="center", bbox=box)
ax.text(31, 12, "gasförmig", fontsize=13, color=COL_GAS, weight="bold", ha="center", va="center", bbox=box)

ax.set_xlim(Tmin, Tmax)
ax.set_ylim(Pmin, Pmax)
ax.set_xlabel("Temperatur [°C]", fontsize=11)
ax.set_ylabel("Druck [bar]", fontsize=11)
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2, fontsize=8.5,
          frameon=False, handlelength=2.2)
ax.grid(alpha=0.25, zorder=1)
ax.tick_params(labelsize=10)
fig.tight_layout()
fig.savefig(gb.ABB / "abb_G09_hydratgrenze.png", dpi=175)
plt.close(fig)
print("gespeichert: abb_G09_hydratgrenze.png")

# ---- 3) Ergebnisse ---------------------------------------------------------------------
erg = {
    "kritischer_punkt": {"T_C": round(T_krit, 2), "p_bar": round(p_krit, 2)},
    "Q1_literatur": {"T_C": round(Q1_LIT[0], 2), "p_bar": Q1_LIT[1], "quelle": "Q-014 S. 11 nach Sloan und Koh 2008"},
    "Q2_literatur": {"T_C": round(Q2_LIT[0], 2), "p_bar": Q2_LIT[1], "quelle": "Q-014 S. 11 nach Sloan und Koh 2008"},
    "Q1_modell": {"T_C": ag.Q1[0], "p_bar": ag.Q1[1]},
    "Q2_modell": {"T_C": ag.Q2[0], "p_bar": ag.Q2[1]},
    "siededruck_bei_T_Q2_bar": round(p_sied_Q2, 2),
    "T_hydrat_C": kontrolle,
    "hinweis": "Zwischen Q1 und Q2 liegt die Näherung rund 0,4 bis 0,5 K unter den Messdaten in Q-014 Bild 7.",
}
with open(gb.ABB / "G09_hydratgrenze.json", "w", encoding="utf-8") as f:
    json.dump(erg, f, ensure_ascii=False, indent=2)
print("gespeichert: G09_hydratgrenze.json")
