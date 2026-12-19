# -*- coding: utf-8 -*-
"""
Kaverne Schritt 10, Abbildung - Kopfzustände beim Ausspeichern: reines CO₂ gegen Worst-Case-Gemisch
=================================================================================================
Liest die Ergebnisse von 10_kopfzustaende_gemisch.py (kopfpfad_gemisch.json,
kopfzustaende_rein_vs_gemisch.json) und den Kopfpfad für reines CO₂
(Reines_CO2/kopfpfad_fein.json) und zeichnet:
  a) den Zustand am Kopf im p-T-Diagramm mit Siedelinie von reinem CO₂, Phasenhüllkurve
     des Gemischs (Blasen- und Taulinie) und genäherter Hydratgrenze, K1 bis K4 je Fluid
  b) die Temperatur am Kopf über die Zeit des Ausspeicherns, K1 bis K4 je Fluid

Ausgabe in diesem Ordner: abb_K10_kopfzustaende.png und .pdf (wie die übrigen Kapitel-5-Abbildungen).
Jeder Punkt auf den Linien ist ein berechneter Zeitschritt. Beim Gemisch ist im zweiphasigen Teil
nur jeder 12. Zeitschritt gerechnet, um den kältesten Kopf herum jeder zweite.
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
sys.path.insert(0, str(ORDNER.parent / "Ausspeichergas"))
import kaverne_bausteine as kb   # noqa: E402
import ausspeichergas as ag      # noqa: E402  (T_hydrat)

RATE = "50.000 Nm³/h"
NAVY, GEM, ROT, SIEDE, HUELLE = "#0B2A4A", "#B35A00", "#CA220E", "#9AA7B4", "#D9A066"
CM = 1 / 2.54
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.5, "axes.linewidth": 0.6,
                     "xtick.major.width": 0.6, "ytick.major.width": 0.6, "xtick.major.size": 2.5,
                     "ytick.major.size": 2.5, "legend.fontsize": 7})
de = lambda x, n=1: f"{x:.{n}f}".replace(".", ",")   # noqa: E731


def lade():
    rein = json.load(open(kb.ORDNER_REIN / "kopfpfad_fein.json", encoding="utf-8"))[RATE]
    cache = json.load(open(ORDNER / "kopfpfad_gemisch.json", encoding="utf-8"))
    gem = sorted((r for r in cache.values() if r is not None), key=lambda r: r["i"])
    V = json.load(open(ORDNER / "kopfzustaende_rein_vs_gemisch.json", encoding="utf-8"))
    return rein, gem, V


def zeichne(rein, gem, V):
    K_r, K_g = V["K"]["rein"], V["K"]["gemisch"]
    pg = kb.gemisch().stoff.pg
    T_k, p_k = PropsSI("Tcrit", "CO2") - 273.15, PropsSI("pcrit", "CO2") / 1e5
    Ts = np.linspace(0, T_k - 0.005, 300)
    ps = np.array([PropsSI("P", "T", t + 273.15, "Q", 0, "CO2") / 1e5 for t in Ts])

    fig, (a, b) = plt.subplots(1, 2, figsize=(15.0 * CM, 7.6 * CM), gridspec_kw=dict(width_ratios=[1.1, 1]))
    fig.subplots_adjust(left=0.075, right=0.985, top=0.80, bottom=0.14, wspace=0.27)

    # a) p-T-Diagramm
    a.plot(Ts, ps, color=SIEDE, lw=2.2, zorder=1)
    a.plot(T_k, p_k, "o", color=SIEDE, ms=3.5, zorder=2)
    for kT, kp, ls in (("T_blase", "p_blase", "-"), ("T_tau", "p_tau", (0, (1.2, 1.2)))):
        T_h, p_h = np.asarray(pg[kT]), np.asarray(pg[kp])
        m = (T_h >= 0) & (p_h >= 30)
        a.plot(T_h[m], p_h[m], color=HUELLE, lw=1.3, ls=ls, zorder=1)
    pH = np.linspace(30, 135, 200)
    a.plot([ag.T_hydrat(p) for p in pH], pH, ls=(0, (3, 2)), color=ROT, lw=0.9, zorder=1)
    a.plot([x["T"] for x in rein], [x["p"] for x in rein], color=NAVY, lw=1.4, marker="o", ms=1.4, mew=0, zorder=3)
    a.plot([x["T"] for x in gem], [x["p"] for x in gem], color=GEM, lw=1.4, marker="s", ms=1.6, mew=0, zorder=4)
    off_r = {"K1": (5, -2), "K2": (-17, -9), "K3": (-14, -9), "K4": (-4, -10)}
    off_g = {"K1": (5, 0), "K2": (5, 3), "K3": (-17, 2), "K4": (5, -3)}
    for n in ("K1", "K2", "K3", "K4"):
        for K, mk, c, off in ((K_r, "o", NAVY, off_r), (K_g, "s", GEM, off_g)):
            a.plot(K[n]["T"], K[n]["p"], mk, ms=5, mec="white", mew=0.7, color=c, zorder=6)
            a.annotate(n, (K[n]["T"], K[n]["p"]), textcoords="offset points", xytext=off[n],
                       fontsize=7, weight="bold", color=c, zorder=7)
    a.set(xlim=(0, 45), ylim=(30, 135), xlabel="Temperatur am Kopf [°C]", ylabel="Druck am Kopf [bar]")
    a.grid(color="#E6E6E6", lw=0.5, zorder=0)
    a.text(-0.13, 1.02, "a", transform=a.transAxes, weight="bold", fontsize=8.5)

    # b) Kopftemperatur über die Zeit
    b.plot([x["t"] for x in rein], [x["T"] for x in rein], color=NAVY, lw=1.4, marker="o", ms=1.4, mew=0, zorder=3)
    b.plot([x["t"] for x in gem], [x["T"] for x in gem], color=GEM, lw=1.4, marker="s", ms=1.6, mew=0, zorder=4)
    off_r = {"K1": (4, 2), "K2": (4, 2), "K3": (6, -4), "K4": (-14, -9)}
    off_g = {"K1": (4, -9), "K2": (4, 2), "K3": (-4, 5), "K4": (-14, 4)}
    for n in ("K1", "K2", "K3", "K4"):
        for K, mk, c, off in ((K_r, "o", NAVY, off_r), (K_g, "s", GEM, off_g)):
            b.plot(K[n]["t"], K[n]["T"], mk, ms=5, mec="white", mew=0.7, color=c, zorder=6)
            b.annotate(n, (K[n]["t"], K[n]["T"]), textcoords="offset points", xytext=off[n],
                       fontsize=7, weight="bold", color=c, zorder=7)
    b.set(xlabel="Zeit seit Beginn des Ausspeicherns [d]", ylabel="Temperatur am Kopf [°C]")
    b.margins(x=0.03, y=0.08)
    b.grid(color="#E6E6E6", lw=0.5, zorder=0)
    b.text(-0.15, 1.02, "b", transform=b.transAxes, weight="bold", fontsize=8.5)
    for ax in (a, b):
        ax.spines[["top", "right"]].set_visible(False)

    h = [Line2D([], [], color=NAVY, lw=1.4, marker="o", ms=3, mew=0, label="Kopf, reines CO₂"),
         Line2D([], [], color=GEM, lw=1.4, marker="s", ms=3, mew=0, label="Kopf, Worst-Case-Gemisch"),
         Line2D([], [], color=SIEDE, lw=2.2, label="Siedelinie CO₂"),
         Line2D([], [], color=HUELLE, lw=1.3, label="Blasenlinie Gemisch"),
         Line2D([], [], color=HUELLE, lw=1.3, ls=(0, (1.2, 1.2)), label="Taulinie Gemisch"),
         Line2D([], [], color=ROT, lw=0.9, ls=(0, (3, 2)), label="Hydratgrenze (genähert)")]
    fig.legend(handles=h, ncol=3, loc="upper center", frameon=False, bbox_to_anchor=(0.5, 1.0),
               handlelength=2.2, columnspacing=1.2, handletextpad=0.5)
    return fig


def main():
    rein, gem, V = lade()
    fig = zeichne(rein, gem, V)
    for ext in ("png", "pdf"):
        fig.savefig(ORDNER / f"abb_K10_kopfzustaende.{ext}", dpi=300)
    plt.close(fig)
    print("gespeichert: abb_K10_kopfzustaende (.png, .pdf)")


if __name__ == "__main__":
    main()
