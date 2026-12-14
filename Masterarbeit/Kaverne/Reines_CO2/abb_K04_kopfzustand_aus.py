# -*- coding: utf-8 -*-
"""
Abbildung für die Masterarbeit (Kap. 5.3.1): Zustände am Bohrlochkopf beim Ausspeichern mit der
genäherten Hydratgrenze, reines CO₂, Strang adiabat. Stand 14.12.2026.

Nur die rechte Hälfte von abb_K04_kopfzustand_ein_aus.png. Die linke Hälfte (Einspeichern ohne
Vorwärmung) entfällt in der Arbeit, die Einspeicherwege zeigt
Einspeicherung/Begleitstoffe_CO2/Prozesskette/07 (abb_fliessbild_einspeicherpfad_pT), den
Drosselvorgang Kap. 4 (Abb. 4.5). Ohne Beschriftungen im Bild, die Werte stehen im Text.
Gezeichnet in Endgröße für width=0.65\\textwidth (Textbreite 14,2 cm).

Liest bohrlochkopf.json aus diesem Ordner (Schritt 04, je Rate 14 Stützstellen).
Hydratgrenze nach ausspeichergas.T_hydrat (Näherung zwischen den Quadrupelpunkten, Q-099 Folie 20).

Ausgabe: abb_K04_kopfzustand_aus.png und .pdf
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from CoolProp.CoolProp import PropsSI
from matplotlib.lines import Line2D

ORDNER = Path(__file__).resolve().parent
sys.path.insert(0, str(ORDNER.parent / "Ausspeichergas"))
import ausspeichergas as ag   # noqa: E402  (T_hydrat)

R50, R100 = "50.000 Nm³/h", "100.000 Nm³/h"
B = json.load(open(ORDNER / "bohrlochkopf.json", encoding="utf-8"))
C50, C100, ROT, GRAU = "#1F5A96", "#8DB0D6", "#C0504D", "0.25"

T_K, P_K = PropsSI("Tcrit", "CO2") - 273.15, PropsSI("pcrit", "CO2") / 1e5
Ts = np.linspace(-10, T_K - 0.01, 200)
ps = np.array([PropsSI("P", "T", t + 273.15, "Q", 0, "CO2") / 1e5 for t in Ts])

plt.rcParams.update({"font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(3.65, 2.75))
fig.subplots_adjust(left=0.14, right=0.97, top=0.97, bottom=0.16)
ax.plot(Ts, ps, color=GRAU, lw=1.0, zorder=2)
ax.plot([T_K], [P_K], "o", ms=3.2, color=GRAU, zorder=4)
pH = np.linspace(20, 135, 300)
ax.plot([ag.T_hydrat(p) for p in pH], pH, ls=(0, (3, 2)), color=ROT, lw=1.0, zorder=2)

for r, farbe in ((R100, C100), (R50, C50)):
    P = B["ausspeisen"][r]["punkte"]
    T_, p_ = [x["kopf"]["T"] for x in P], [x["kopf"]["p"] for x in P]
    ax.plot(T_, p_, "-o", color=farbe, lw=1.2, ms=2.8, zorder=3)
    unter = [(t, p) for t, p in zip(T_, p_) if t < ag.T_hydrat(p)]
    if unter:
        ax.plot(*zip(*unter), "o", ms=3.4, mfc="white", mec=ROT, mew=1.0, zorder=5)
    print(f"{r}: Kopf {min(p_):.1f} bis {max(p_):.1f} bar, {min(T_):.1f} bis {max(T_):.1f} °C, "
          f"{len(unter)} von {len(P)} unter der Hydratgrenze")

ax.set_xlim(-10, 45)
ax.set_ylim(20, 130)
ax.grid(color="0.9", lw=0.5, zorder=0)
ax.tick_params(labelsize=6.5, length=2.5, width=0.6)
for s in ax.spines.values():
    s.set_linewidth(0.6)
ax.set_xlabel("Temperatur am Kopf in °C", fontsize=7.5)
ax.set_ylabel("Druck am Kopf in bar", fontsize=7.5)
handles = [Line2D([], [], color=C50, lw=1.2, marker="o", ms=2.8, label="50.000 Nm³/h"),
           Line2D([], [], color=C100, lw=1.2, marker="o", ms=2.8, label="100.000 Nm³/h"),
           Line2D([], [], ls="none", marker="o", ms=3.4, mfc="white", mec=ROT, label="unter der Hydratgrenze"),
           Line2D([], [], color=ROT, lw=1.0, ls=(0, (3, 2)), label="Hydratgrenze (genähert)"),
           Line2D([], [], color=GRAU, lw=1.0, label="Siedelinie CO₂"),
           Line2D([], [], ls="none", marker="o", ms=3.2, color=GRAU, label="kritischer Punkt")]
ax.legend(handles=handles, loc="upper left", fontsize=6, frameon=True, framealpha=0.95, edgecolor="0.8",
          handlelength=1.8, borderpad=0.4, labelspacing=0.3)
for ext in ("png", "pdf"):
    fig.savefig(ORDNER / f"abb_K04_kopfzustand_aus.{ext}", dpi=300)
print("gespeichert: abb_K04_kopfzustand_aus.png/.pdf")
