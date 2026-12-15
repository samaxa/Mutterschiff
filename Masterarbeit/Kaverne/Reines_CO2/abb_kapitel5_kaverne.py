# -*- coding: utf-8 -*-
"""
Abbildungen für die Masterarbeit, Kap. 5.3 (Kavernenbetrieb), im Stil der Zwischenstandspräsentation.
Stand 14.12.2026 (dritte Runde: Farbe = Durchsatz, beide durchgezogen, 50.000 breiter, Legenden
oben, in Abb. 5.4 Linienart = Übergabeszenario, Temperatur an der LCCS; zweite Runde: Formelzeichen wie im Formelzeichenverzeichnis, Rechenpunkte im
Kopfpfad, 100.000 Nm³/h gestrichelt über 50.000 Nm³/h). Reines CO₂, Referenzkaverne (LCCS 1200 m, 650.000 m³), Strang adiabat.

  abb_K04_kopf_ausspeichern      Zustand am Kopf beim Ausspeichern, beide Raten, Hydratgrenze,
                                 Kopfzustände K1 bis K4 für den Ausspeicherpfad (50.000 Nm³/h)
  abb_K03_zyklus_kaverne         Druck an der LCCS, Temperatur und Inhalt über einen Zyklus,
                                 beide Raten und beide Übergabeszenarien
  abb_K01_betriebsfenster_stillstand  ruhende Säule bei voller Kaverne, im Grenzfall Stillstand und leer
  abb_K02_arbeitsgas_mindestdruck     Arbeitsgas je Zyklus über dem Mindestdruck an der LCCS, beide Durchsätze,
                                 mit Grenzfall Ausspeichern und Grenzfall Stillstand

Ohne Zahlen im Bild, die Werte stehen im Text. Gezeichnet in Endgröße (Textbreite 14,2 cm).

Datenquellen in diesem Ordner: kavernenzyklus.json (Schritt 03), kaverne_stillstand.json (Schritt 01).
Der Kopfpfad wird wie in folie_kopf_ausspeichern.py für jeden gespeicherten Zeitschritt (0,2 d) mit
kaverne_bausteine.strang_aufwaerts gerechnet und in kopfpfad_fein.json abgelegt (beim nächsten Lauf
wiederverwendet; zum Neurechnen die Datei löschen).

K1 volle Kaverne, K2 Grenzfall Ausspeichern (letzter berechnete Zeitschritt, in dem der Kopf noch den
Mindestabstand U_PG = 3 bar zur Siedelinie einhält, wie Methodik Kap. 3.5 und Einspeicherung),
K3 kältester zweiphasiger Kopf, K4 Ende des Ausspeicherns.
Grenzfall Stillstand: ruhende Säule bis zum Kopf dicht (Kopf über dem kritischen Druck), aus Schritt 01.

Ausgabe: je .png und .pdf, dazu die Kennwerte in der Konsole.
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

ST = "Stillstand 21,67 d (Q-028)"
R50, R100 = "50.000 Nm³/h", "100.000 Nm³/h"
NAVY, BLAU, ORANGE, ROT, GRAU, GRUEN = "#0B2A4A", "#1F6FD1", "#E8A33D", "#CA220E", "#7F7F7F", "#2E7D32"
SIEDE = "#9AA7B4"                          # Siedelinie (hinter den Pfaden)
F_FL, F_UK = "#DCEBDD", "#FBE5D3"          # Flächen flüssig/dicht und überkritisch
T_FL, T_UK = "#4E7A55", "#B3651B"          # Schrift der Flächen
CM = 1 / 2.54
HELLBLAU = "#4C9BE8"                       # 100.000 Nm³/h (50.000 Nm³/h: NAVY)
LW50, LW100 = 2.2, 0.9                     # 50.000 dick durchgezogen, 100.000 dünn gestrichelt darüber
LW_STD = 1.4                                # Abb. 5.4 und 5.7: beide Durchsätze gleich dick, nur Abb. 5.5 dick/dünn
LS100 = (0, (3.5, 2))                      # Strichmuster für 100.000 Nm³/h in allen Abbildungen
LEG = dict(loc="upper center", frameon=False, bbox_to_anchor=(0.5, 1.0), handlelength=2.2,
           columnspacing=1.2, handletextpad=0.5)   # Legende in allen Abbildungen oberhalb
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.5, "axes.linewidth": 0.6,
                     "xtick.major.width": 0.6, "ytick.major.width": 0.6, "xtick.major.size": 2.5,
                     "ytick.major.size": 2.5, "legend.fontsize": 7})

Z = json.load(open(ORDNER / "kavernenzyklus.json", encoding="utf-8"))
S = json.load(open(ORDNER / "kaverne_stillstand.json", encoding="utf-8"))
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


def speichern(fig, name):
    for ext in ("png", "pdf"):
        fig.savefig(kb.abb(ORDNER) / f"{name}.{ext}", dpi=300)
    plt.close(fig)
    print("gespeichert:", name)


# ---- Kopfpfad je Zeitschritt ------------------------------------------------------------------
DATEI_PFAD = ORDNER / "kopfpfad_fein.json"
if DATEI_PFAD.exists():
    PFAD = json.load(open(DATEI_PFAD, encoding="utf-8"))
else:
    PFAD = {}
    for r in (R50, R100):
        vl = [x for x in Z["zyklen"][f"S2|{r}|{ST}"]["verlauf"] if x["art"] == "aus" and x["m_dot"] < 0]
        P = []
        for x in vl:
            h_u = kb.h_dampf(kb.REIN, x["p_lccs"]) if x["q"] is not None else None
            _, k = kb.strang_aufwaerts(kb.REIN, kb.TIEF, x["p_lccs"], x["T"], -x["m_dot"], n=300, h_unten=h_u)
            if k is not None:
                P.append(dict(t=x["t"], p_lccs=x["p_lccs"], T_kav=x["T"], p=k["p"], T=k["T"], q=k["q"],
                              strang_2ph=bool(k["zweiphasig_im_strang"])))
        PFAD[r] = P
    json.dump(PFAD, open(DATEI_PFAD, "w", encoding="utf-8"), ensure_ascii=False, indent=0)

P50 = PFAD[R50]
i_2ph = next(i for i, x in enumerate(P50) if x["strang_2ph"])
i_k2 = max(i for i in range(i_2ph) if kb.abstand_phasengrenze(P50[i]["p"], P50[i]["T"], P50[i]["q"]) >= kb.eb.U_PG)
K = {"K1": P50[0], "K2": P50[i_k2],
     "K3": min((x for x in P50 if x["q"] is not None), key=lambda x: x["T"]), "K4": P50[-1]}

print("Kopfzustände für den Ausspeicherpfad (50.000 Nm³/h, reines CO₂):")
for n, k in K.items():
    phase = "zweiphasig" if k["q"] is not None else ("dicht/flüssig" if k["p"] > PropsSI(
        "P", "T", min(k["T"], T_K - 0.01) + 273.15, "Q", 0, "CO2") / 1e5 or k["T"] > T_K else "gasförmig")
    print(f"  {n}: Tag {de(k['t'])}, LCCS {de(k['p_lccs'])} bar, Kaverne {de(k['T_kav'])} °C, "
          f"Kopf {de(k['p'])} bar / {de(k['T'])} °C, {phase}"
          + (f", Dampfanteil {de(k['q'], 2)}" if k["q"] is not None else ""))
for r, P in PFAD.items():
    zw = [x["p_lccs"] for x in P if x["strang_2ph"]]
    unter = [x for x in P if x["T"] < ag.T_hydrat(x["p"])]
    kalt = min(P, key=lambda x: x["T"])
    print(f"  {r}: Kopf {de(min(x['p'] for x in P))}–{de(max(x['p'] for x in P))} bar, "
          f"{de(min(x['T'] for x in P))}–{de(max(x['T'] for x in P))} °C; Strang zweiphasig {de(min(zw))}–{de(max(zw))} bar "
          f"an der LCCS; kältester Kopf {de(kalt['p'])} bar / {de(kalt['T'])} °C "
          f"(Hydratgrenze {de(ag.T_hydrat(kalt['p']))} °C); unter der Hydratgrenze {len(unter)} von {len(P)} Zeitschritten")

# ---- 1) Kopf beim Ausspeichern mit K1 bis K4 ---------------------------------------------------
fig, ax = plt.subplots(figsize=(11.4 * CM, 8.6 * CM))
fig.subplots_adjust(left=0.11, right=0.97, top=0.87, bottom=0.13)
phasenflaechen(ax, 0, 45, 20, 130, [("flüssig", (14, 108), T_FL), ("überkritisch", (35.2, 79), T_UK),
                                     ("gasförmig", (35.5, 34), GRAU)])
pH = np.linspace(20, 130, 300)
ax.plot([ag.T_hydrat(p) for p in pH], pH, ls=(0, (3, 2)), color=ROT, lw=0.9, zorder=2)
for r, ls, farbe, lw, z in ((R50, "-", NAVY, LW50, 3), (R100, LS100, HELLBLAU, LW100, 4)):
    P = PFAD[r]
    ax.plot([x["T"] for x in P], [x["p"] for x in P], color=farbe, lw=lw, ls=ls, zorder=z,
            marker="o", ms=1.6, mew=0, markevery=1)   # jeder Punkt ein berechneter Zeitschritt (0,2 d)
versatz = {"K1": (6, -2), "K2": (-17, 3), "K3": (-14, 4), "K4": (6, -7)}
for n, k in K.items():
    ax.plot(k["T"], k["p"], "o", ms=5.2, mec="white", mew=0.7, color=NAVY, zorder=7)   # Kopfzustände, im Text erklärt
    ax.annotate(n, (k["T"], k["p"]), textcoords="offset points", xytext=versatz[n], fontsize=7.5,
                weight="bold", color=NAVY, zorder=8)
ax.set_xlabel("Temperatur am Kopf [°C]")
ax.set_ylabel("Druck am Kopf [bar]")
h = [Line2D([], [], color=NAVY, lw=LW50, marker="o", ms=2.4, mew=0, label=R50),
     Line2D([], [], color=HELLBLAU, lw=LW100, ls=LS100, marker="o", ms=2.4, mew=0, label=R100),
     Line2D([], [], color=SIEDE, lw=2.4, label="Siedelinie CO₂"),
     Line2D([], [], color=ROT, lw=0.9, ls=(0, (3, 2)), label="Hydratgrenze (genähert)")]
fig.legend(handles=h, ncol=3, **LEG)
speichern(fig, "abb_K04_kopf_ausspeichern")

# ---- 2) Zyklus in der Kaverne -----------------------------------------------------------------
fig, axs = plt.subplots(3, 1, figsize=(14.2 * CM, 11.5 * CM), sharex=True)
fig.subplots_adjust(left=0.125, right=0.97, top=0.9, bottom=0.08, hspace=0.12)
kav = S["kaverne"]
# Durchsatz wie in den anderen Abbildungen: 50.000 dunkelblau dick durchgezogen, 100.000 hellblau dünn
# gestrichelt (Szenario 2). Szenario 1 gepunktet in der Farbe des Durchsatzes. Beide Szenarien starten mit
# dem Ausspeichern aus der vollen Kaverne und weichen erst beim Einspeichern ab.
for r, farbe, lw, ls2 in ((R50, NAVY, LW_STD, "-"), (R100, HELLBLAU, LW_STD, LS100)):
    for szen, lstil, z in (("S2", ls2, 4), ("S1", (0, (1, 1.3)), 3)):   # S1 unter S2
        v = Z["zyklen"][f"{szen}|{r}|{ST}"]["verlauf"]
        if szen == "S1":   # bis zum Einspeichern identisch mit S2, deshalb erst ab dem Einspeichern zeichnen
            i0 = next(i for i, x in enumerate(v) if x["art"] == "ein")
            v = v[i0 - 1:]
        t = [x["t"] for x in v]
        axs[0].plot(t, [x["p_lccs"] for x in v], color=farbe, ls=lstil, lw=lw, zorder=z)
        axs[1].plot(t, [x["T"] for x in v], color=farbe, ls=lstil, lw=lw, zorder=z)
        axs[2].plot(t, [x["m"] / 1e3 for x in v], color=farbe, ls=lstil, lw=lw, zorder=z)
ref = dict(color=GRAU, lw=0.7, ls=(0, (3, 2)))
axs[0].axhline(kav["p_max"], **ref)
axs[0].axhline(kav["p_min"], **ref)
axs[1].axhline(kav["T_mitte"], **ref)
axs[1].axhline(T_K, color=ROT, lw=0.7, ls=(0, (3, 2)))
axs[0].axhline(P_K, color=ROT, lw=0.7, ls=(0, (3, 2)))
m_voll = Z["zyklen"][f"S2|{R50}|{ST}"]["verlauf"][0]["m"] / 1e3
axs[2].axhline(m_voll, **ref)
tx = dict(fontsize=7.5, ha="left", va="bottom")
axs[0].text(250, kav["p_max"] + 2, r"$p_\mathrm{max}$", color=GRAU, **tx)
axs[0].text(352, kav["p_min"] - 1.5, r"$p_\mathrm{min}$", color=GRAU, **{**tx, "va": "top"})
axs[0].text(352, P_K + 1.5, r"$p_\mathrm{c}$", color=ROT, **tx)
axs[1].text(45, kav["T_mitte"] + 0.6, r"$T_\mathrm{Geb}$", color=GRAU, **tx)
axs[1].text(250, T_K + 0.6, r"$T_\mathrm{c}$", color=ROT, **tx)
axs[2].text(250, m_voll + 8, "volle Kaverne", color=GRAU, **{**tx, "fontsize": 7})
axs[0].set(ylabel="Druck an der\nLCCS [bar]", ylim=(45, 232))
axs[1].set(ylabel="Temperatur an der\nLCCS [°C]", ylim=(28, 68))
axs[2].set(ylabel="Inhalt [kt]", ylim=(100, 580), xlabel="Zeit ab Beginn des Ausspeicherns [d]", xlim=(0, 375))
for a in axs:
    a.grid(color="0.9", lw=0.5)
h = [Line2D([], [], color=NAVY, lw=LW_STD, label=f"{R50}, Szenario 2"),
     Line2D([], [], color=HELLBLAU, lw=LW_STD, ls=LS100, label=f"{R100}, Szenario 2"),
     Line2D([], [], color=NAVY, lw=LW_STD, ls=(0, (1, 1.3)), label=f"{R50}, Szenario 1"),
     Line2D([], [], color=HELLBLAU, lw=LW_STD, ls=(0, (1, 1.3)), label=f"{R100}, Szenario 1")]
fig.legend(handles=h, ncol=2, **LEG)
speichern(fig, "abb_K03_zyklus_kaverne")

# ---- 3) Betriebsfenster im Stillstand ---------------------------------------------------------
fig, ax = plt.subplots(figsize=(11.4 * CM, 9.2 * CM))
fig.subplots_adjust(left=0.11, right=0.97, top=0.885, bottom=0.12)
phasenflaechen(ax, -10, 70, 0, 240, [("flüssig", (0, 170), T_FL), ("überkritisch", (52, 125), T_UK),
                                      ("gasförmig", (52, 25), GRAU)])
sl = S["saeulen"]
for name, ls, txt in (("voll", "-", "voll"), ("Grenzfall", (0, (5, 3)), "Grenzfall\nStillstand"),
                      ("leer", (0, (1, 1.5)), "leer")):
    pr = np.array(sl[name]["profil_50m"], dtype=float)
    ax.plot(pr[:, 2], pr[:, 1], color=NAVY, lw=1.3, ls=ls, zorder=3)
    ax.text(pr[-1, 2] + 1.5, pr[-1, 1], txt, va="center", fontsize=7, color=NAVY, weight="bold")
pr = np.array(sl["leer"]["profil_50m"], dtype=float)
z2 = sl["leer"]["zweiphasig_bereich"][1]
zw = pr[pr[:, 0] <= z2]
zr = np.interp(z2, pr[:, 0], pr[:, 2]), np.interp(z2, pr[:, 0], pr[:, 1])
ax.plot(np.r_[zw[:, 2], zr[0]], np.r_[zw[:, 1], zr[1]], color=ROT, lw=2.4, solid_capstyle="butt", zorder=4)
T_l, T_k = kav["T_lccs"], pr[0, 2]
ax.plot([T_l, T_l], [kav["p_min"], kav["p_max"]], color=NAVY, lw=4.5, solid_capstyle="butt", zorder=5)
ax.plot([T_k, T_k], [sl["leer"]["p_kopf"], sl["voll"]["p_kopf"]], color="#6FAEE0", lw=4.5,
        solid_capstyle="butt", zorder=5)
ax.text(T_l, kav["p_max"] + 9, "Kaverne\n(LCCS)", ha="center", fontsize=7, color=NAVY)
ax.text(T_k - 2, 76, "Bohrloch-\nkopf", ha="right", va="center", fontsize=7, color=NAVY)
ax.set_xlabel("Temperatur [°C]")
ax.set_ylabel("Druck [bar]")
h = [Line2D([], [], color=NAVY, lw=1.3, label="ruhende Säule, Kaverne voll"),
     Line2D([], [], color=NAVY, lw=1.3, ls=(0, (5, 3)), label="Grenzfall Stillstand"),
     Line2D([], [], color=NAVY, lw=1.3, ls=(0, (1, 1.5)), label="Kaverne leer"),
     Line2D([], [], color=ROT, lw=2.4, label="zweiphasiger Abschnitt")]
fig.legend(handles=h, ncol=2, **LEG)
speichern(fig, "abb_K01_betriebsfenster_stillstand")
print(f"Stillstand: Kopf voll {de(sl['voll']['p_kopf'])} bar, Grenzfall LCCS {de(S['p_lccs_grenzfall'])} bar, "
      f"Kopf leer {de(sl['leer']['p_kopf'])} bar, zweiphasig oben {z2:.0f} m")

# ---- 4) Arbeitsgas über dem Mindestdruck -----------------------------------------------------
# Das Ausspeichern ist bis zum jeweiligen Mindestdruck derselbe Pfad, deshalb folgt das Arbeitsgas
# je Mindestdruck direkt aus dem Inhalt entlang des Ausspeicherns (gleiche Werte wie Tabelle 5.4).
fig, ax = plt.subplots(figsize=(11.4 * CM, 7.2 * CM))
fig.subplots_adjust(left=0.11, right=0.88, top=0.88, bottom=0.15)
p_2ph = max(x["p_lccs"] for x in P50 if x["strang_2ph"])   # oberhalb davon bleibt der Strang einphasig
p_gf_aus, p_gf_still = K["K2"]["p_lccs"], S["p_lccs_grenzfall"]
ax.axvspan(70, p_2ph, color=F_UK, lw=0, zorder=0)
ax.text(111, 265, "zweiphasig", ha="center", va="center", fontsize=7,
        color=T_UK, weight="bold")
m0 = None
for r, lw, farbe, ls in ((R50, LW_STD, NAVY, "-"), (R100, LW_STD, HELLBLAU, LS100)):
    v = [x for x in Z["zyklen"][f"S2|{r}|{ST}"]["verlauf"] if x["art"] == "aus"]
    # Ausgespeichert wird bis zum ersten Erreichen des Mindestdrucks. Bei 100.000 Nm³/h steigt der Druck
    # zwischen Tag 38 und 49 um bis zu 0,17 bar wieder an (Wärme aus dem Gebirge nahe der pseudokritischen
    # Linie), deshalb zählt das bisher tiefste p an der LCCS (laufendes Minimum)
    p = np.minimum.accumulate(np.array([x["p_lccs"] for x in v]))
    m = np.array([x["m"] for x in v])
    m0 = m[0]
    ax.plot(p, (m0 - m) / 1e3, color=farbe, lw=lw, ls=ls, zorder=3)
    for pm in (70, 100, 160):
        ax.plot(pm, (m0 - np.interp(-pm, -p, m)) / 1e3, "o", ms=3.6, color=farbe, zorder=4)
for x, ls, txt in ((p_gf_aus, (0, (5, 3)), "Grenzfall Ausspeichern"), (p_gf_still, (0, (1, 1.5)), "Grenzfall Stillstand")):
    ax.axvline(x, color=NAVY, lw=1.0, ls=ls, zorder=2)
    ax.text(x + 1.5, 300, txt, rotation=90, va="center", fontsize=7, color=NAVY)
ax.set(xlim=(70, 210), ylim=(0, 420), xlabel=r"Mindestdruck $p_\mathrm{min}$ an der LCCS [bar]", ylabel="Arbeitsgas je Zyklus [kt]")
ax.grid(color="0.9", lw=0.5, zorder=0)
ax2 = ax.twinx()
ax2.set(ylim=(0, 420e3 / m0 * 100), ylabel="Anteil am Inhalt [%]")
h = [Line2D([], [], color=NAVY, lw=LW_STD, label=R50),
     Line2D([], [], color=HELLBLAU, lw=LW_STD, ls=LS100, label=R100),
     Line2D([], [], ls="none", marker="o", ms=3.6, color=GRAU, label="verglichene Mindestdrücke")]
fig.legend(handles=h, ncol=3, **LEG)
speichern(fig, "abb_K02_arbeitsgas_mindestdruck")
for r in (R50, R100):
    v = [x for x in Z["zyklen"][f"S2|{r}|{ST}"]["verlauf"] if x["art"] == "aus"]
    p = np.minimum.accumulate(np.array([x["p_lccs"] for x in v])); m = np.array([x["m"] for x in v])
    for pm in (p_gf_still, p_gf_aus):
        w = m[0] - np.interp(-pm, -p, m)
        print(f"  {r}: Arbeitsgas bei {de(pm)} bar {de(w / 1e3)} kt ({de(100 * w / m[0])} %)")
