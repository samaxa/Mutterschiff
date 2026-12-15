# -*- coding: utf-8 -*-
"""
Abbildungen für den Anhang zu Kap. 5.3 (Kavernenbetrieb), im Stil von abb_kapitel5_kaverne.py.
Stand 15.12.2026. Reines CO₂, Referenzkaverne (LCCS 1200 m, 650.000 m³), Szenario 2.

  abb_A_kaverne_zyklus_pT        Zustand des Kaverneninhalts über einen Speicherzyklus im p-T-Diagramm
                                 (Druck in Kavernenmitte, Temperatur des Inhalts), mit Phasengebieten und
                                 pseudokritischer Linie, beide Durchsätze
  abb_A_kaverne_betriebsweise    Druck an der LCCS und Temperatur über einen Zyklus, mit Stillständen von
                                 je 21,67 d (Q-028) und ohne Stillstand (kontinuierlich), 50.000 Nm³/h

Datenquelle in diesem Ordner: kavernenzyklus.json (Schritt 03 in kaverne_schritte.py).
Ausgabe: je .png und .pdf im Unterordner Abbildungen, Kennwerte in der Konsole.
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
sys.path.insert(0, str(ORDNER.parent / "Grundlagen"))
import kaverne_bausteine as kb   # noqa: E402

ST, KONT = "Stillstand 21,67 d (Q-028)", "kontinuierlich (0 d)"
R50, R100 = "50.000 Nm³/h", "100.000 Nm³/h"
# Stil wie abb_kapitel5_kaverne.py
NAVY, ORANGE, ROT, GRAU = "#0B2A4A", "#E8A33D", "#CA220E", "#7F7F7F"
HELLBLAU = "#4C9BE8"
SIEDE = "#9AA7B4"
F_FL, F_UK = "#DCEBDD", "#FBE5D3"
T_FL, T_UK = "#4E7A55", "#B3651B"
CM = 1 / 2.54
LW_STD = 1.4
LS100 = (0, (3.5, 2))
LEG = dict(loc="upper center", frameon=False, bbox_to_anchor=(0.5, 1.0), handlelength=2.2,
           columnspacing=1.2, handletextpad=0.5)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.5, "axes.linewidth": 0.6,
                     "xtick.major.width": 0.6, "ytick.major.width": 0.6, "xtick.major.size": 2.5,
                     "ytick.major.size": 2.5, "legend.fontsize": 7})

Z = json.load(open(ORDNER / "kavernenzyklus.json", encoding="utf-8"))
T_K, P_K = PropsSI("Tcrit", "CO2") - 273.15, PropsSI("pcrit", "CO2") / 1e5
de = lambda x, n=1: f"{x:.{n}f}".replace(".", ",")


def siedelinie(t0):
    Ts = np.linspace(t0, T_K - 0.005, 300)
    return Ts, np.array([PropsSI("P", "T", t + 273.15, "Q", 0, "CO2") / 1e5 for t in Ts])


def phasenflaechen(ax, xmin, xmax, ymin, ymax, beschriftung):
    Ts, ps = siedelinie(xmin)
    ax.fill_between(np.r_[Ts, T_K], np.r_[ps, P_K], ymax, color=F_FL, lw=0, zorder=0)
    ax.fill_between([T_K, xmax], P_K, ymax, color=F_UK, lw=0, zorder=0)
    ax.plot(Ts, ps, color=SIEDE, lw=2.4, zorder=2)
    ax.plot(T_K, P_K, "o", color=ROT, ms=4, zorder=6)
    for txt, (x, y), farbe in beschriftung:
        ax.text(x, y, txt, color=farbe, weight="bold", fontsize=7, zorder=1)
    ax.set(xlim=(xmin, xmax), ylim=(ymin, ymax))
    ax.grid(color="white", lw=0.5, alpha=0.6, zorder=0)


def pseudokritische_linie(p_liste):
    """Temperatur des c_p-Maximums je Druck (wie gasgrundlagen_bausteine.pseudokritische_linie_co2)."""
    T_pc = []
    for p in p_liste:
        T = np.linspace(31.2, 110.0, 800)
        cp = [PropsSI("C", "P", p * 1e5, "T", t + 273.15, "CO2") for t in T]
        T_pc.append(float(T[int(np.argmax(cp))]))
    return np.array(T_pc)


def speichern(fig, name):
    for ext in ("png", "pdf"):
        fig.savefig(kb.abb(ORDNER) / f"{name}.{ext}", dpi=300)
    plt.close(fig)
    print("gespeichert:", name)


# ---- 1) Kaverneninhalt im p-T-Diagramm -------------------------------------------------------
P_PC = np.arange(76.0, 241.0, 4.0)
T_PC = pseudokritische_linie(P_PC)
fig, ax = plt.subplots(figsize=(11.4 * CM, 9.0 * CM))
fig.subplots_adjust(left=0.11, right=0.97, top=0.865, bottom=0.12)
phasenflaechen(ax, 20, 70, 40, 240, [("flüssig", (22, 150), T_FL), ("überkritisch", (58, 105), T_UK),
                                     ("gasförmig", (58, 47), GRAU)])
ax.plot(T_PC, P_PC, color=T_UK, lw=0.9, ls=(0, (1, 1.5)), zorder=2)
kenn = {}
for r, farbe, ls, z in ((R50, NAVY, "-", 4), (R100, HELLBLAU, LS100, 3)):
    zk = Z["zyklen"][f"S2|{r}|{ST}"]
    v = zk["verlauf"]
    ax.plot([x["T"] for x in v], [x["p_mitte"] for x in v], color=farbe, ls=ls, lw=LW_STD, zorder=z)
    # Abschnitte des Zyklus, erkannt am Wechsel der Betriebsart
    grenzen = [0] + [i for i in range(1, len(v)) if v[i]["art"] != v[i - 1]["art"]] + [len(v) - 1]
    for i in grenzen:
        ax.plot(v[i]["T"], v[i]["p_mitte"], "o", ms=3.4, color=farbe, mec="white", mew=0.5, zorder=z + 2)
    # Schnitt mit der pseudokritischen Linie beim Ausspeichern
    aus = [x for x in v if x["art"] == "aus"]
    d = [x["p_mitte"] - np.interp(x["T"], T_PC, P_PC) for x in aus]
    j = next(i for i in range(1, len(d)) if d[i - 1] > 0 >= d[i])
    kenn[r] = dict(T_pc=aus[j]["T"], p_mitte_pc=aus[j]["p_mitte"], p_lccs_pc=aus[j]["p_lccs"], t_pc=aus[j]["t"],
                   T_min=min(x["T"] for x in aus), ende_aus=(aus[-1]["p_mitte"], aus[-1]["T"]),
                   start=(v[0]["p_mitte"], v[0]["T"]), ende=(v[-1]["p_mitte"], v[-1]["T"]),
                   T_max=max(x["T"] for x in v))
# Beschriftung der Abschnitte am Pfad für 50.000 Nm³/h
v = Z["zyklen"][f"S2|{R50}|{ST}"]["verlauf"]
tx = dict(fontsize=7, color=NAVY)
ax.annotate("volle Kaverne", (v[0]["T"], v[0]["p_mitte"]), xytext=(-56, 3), textcoords="offset points", **tx)
ax.text(38.6, 163, "Ausspeichern", rotation=-60, ha="center", va="center", **tx)
ax.text(66.6, 192, "Einspeichern", rotation=-78, ha="center", va="center", **tx)
ax.text(49.8, 66, "Stillstand", ha="center", va="center", **tx)
ax.text(55.2, 217, "Stillstand", rotation=37, ha="center", va="center", **tx)
ax.set_xlabel("Temperatur des Kaverneninhalts [°C]")
ax.set_ylabel("Druck in Kavernenmitte [bar]")
h = [Line2D([], [], color=NAVY, lw=LW_STD, marker="o", ms=3, label=R50),
     Line2D([], [], color=HELLBLAU, lw=LW_STD, ls=LS100, marker="o", ms=3, label=R100),
     Line2D([], [], color=SIEDE, lw=2.4, label="Siedelinie CO₂"),
     Line2D([], [], color=T_UK, lw=0.9, ls=(0, (1, 1.5)), label="pseudokritische Linie")]
fig.legend(handles=h, ncol=2, **LEG)
speichern(fig, "abb_A_kaverne_zyklus_pT")
for r, k in kenn.items():
    print(f"  {r}: pseudokritische Linie beim Ausspeichern an Tag {de(k['t_pc'])}, Kavernenmitte "
          f"{de(k['p_mitte_pc'])} bar / {de(k['T_pc'])} °C, LCCS {de(k['p_lccs_pc'])} bar; "
          f"Start {de(k['start'][0])} bar / {de(k['start'][1])} °C, Ende Ausspeichern {de(k['ende_aus'][0])} bar / "
          f"{de(k['ende_aus'][1])} °C, kältester Inhalt {de(k['T_min'])} °C, wärmster {de(k['T_max'])} °C, "
          f"Ende Zyklus {de(k['ende'][0])} bar / {de(k['ende'][1])} °C")

# ---- 2) Betriebsweise: mit und ohne Stillstand ------------------------------------------------
fig, axs = plt.subplots(2, 1, figsize=(14.2 * CM, 8.6 * CM), sharex=True)
fig.subplots_adjust(left=0.125, right=0.97, top=0.88, bottom=0.11, hspace=0.12)
for bw, farbe, ls, lw, z in ((ST, NAVY, "-", LW_STD, 4), (KONT, ORANGE, (0, (3.5, 2)), LW_STD, 5)):
    v = Z["zyklen"][f"S2|{R50}|{bw}"]["verlauf"]
    if bw == KONT:      # bis zum Ende des Ausspeicherns identisch, deshalb erst ab dort zeichnen
        i0 = next(i for i, x in enumerate(v) if x["art"] != "aus")
        v = v[i0 - 1:]
    t = [x["t"] for x in v]
    axs[0].plot(t, [x["p_lccs"] for x in v], color=farbe, ls=ls, lw=lw, zorder=z)
    axs[1].plot(t, [x["T"] for x in v], color=farbe, ls=ls, lw=lw, zorder=z)
ref = dict(color=GRAU, lw=0.7, ls=(0, (3, 2)))
kav_T = Z["zyklen"][f"S2|{R50}|{ST}"]["verlauf"][0]["T"]
axs[1].axhline(kav_T, **ref)
axs[1].text(5, kav_T + 0.6, r"$T_\mathrm{Geb}$", color=GRAU, fontsize=7.5, va="bottom")
axs[0].set(ylabel="Druck an der\nLCCS [bar]", ylim=(45, 232))
axs[1].set(ylabel="Temperatur an der\nLCCS [°C]", ylim=(40, 62), xlabel="Zeit ab Beginn des Ausspeicherns [d]",
           xlim=(0, 375))
for a in axs:
    a.grid(color="0.9", lw=0.5)
h = [Line2D([], [], color=NAVY, lw=LW_STD, label="mit Stillständen von je 21,67 d"),
     Line2D([], [], color=ORANGE, lw=LW_STD, ls=(0, (3.5, 2)), label="ohne Stillstand (kontinuierlich)")]
fig.legend(handles=h, ncol=2, **LEG)
speichern(fig, "abb_A_kaverne_betriebsweise")
for r in (R50, R100):
    for bw in (ST, KONT):
        zk = Z["zyklen"][f"S2|{r}|{bw}"]
        v = zk["verlauf"]
        ein = [x for x in v if x["art"] == "ein"]
        print(f"  {r}, {bw}: Zyklus {de(zk['zyklusdauer_d'])} d, Arbeitsgas {de(zk['arbeitsgas_t'] / 1e3)} kt, "
              f"Beginn Einspeichern {de(ein[0]['p_lccs'])} bar / {de(ein[0]['T'])} °C, Ende Einspeichern "
              f"{de(ein[-1]['p_lccs'])} bar / {de(ein[-1]['T'])} °C / {de(ein[-1]['m'] / 1e3)} kt, "
              f"Ende Zyklus {de(v[-1]['p_lccs'])} bar / {de(v[-1]['T'])} °C")
