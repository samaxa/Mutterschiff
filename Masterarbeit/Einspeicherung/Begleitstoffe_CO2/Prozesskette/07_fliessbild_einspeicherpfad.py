# -*- coding: utf-8 -*-
"""
Schritt 7 (reines CO2) - Fließbild des Einspeicherpfads für S1 und S2
============================================================================
Stand 10.12.2026. Zeigt beide Szenarien auf demselben Raster, je mit dem Weg bei voller Kaverne
(dicht, mit Pumpe) und bei leerer Kaverne (gasförmig einspeisen, S1 über den Vorwärmer, S2 über
den Bypass an der Pumpe vorbei). Der mittlere Füllstand (160 bis 195 bar an der LCCS, Ventil ohne
Vorwärmung, flüssig) steht nur im Text (Tabelle 5.2).

Zwei Fassungen aus denselben Werten:
  abb_fliessbild_einspeicherpfad_din.png     Grundfließschema nach DIN EN ISO 10628-1 (Q-076)
                                             für die Masterarbeit: Rechtecke mit Benennung,
                                             Ein- und Ausgangsstoffe benannt, Hauptfließlinien
                                             breiter, Energieflüsse dünn (Q-076 Abschn. 4.2, 5.3),
                                             Stromnummern.
  abb_fliessbild_einspeicherpfad_pT_S1.png   Prozessketten im p-T-Diagramm mit denselben Stromnummern
  abb_fliessbild_einspeicherpfad_pT_S2.png   und Linienarten, dahinter das Zweiphasengebiet des
                                             Worst-Case-Gemischs. S1 in einem Diagramm, S2 getrennt
                                             nach voller und leerer Kaverne (ersetzt die Stromtabelle
                                             und die früheren Abb. 5.1 bis 5.3).
                                             Gleiche Gestaltung wie Abb. 2.4 (Gasgrundlagen/08).
  abb_fliessbild_einspeicherpfad_karten.png  Kartenbild für Präsentationen, Farben wie Abb. 5.5
                                             (Kaverne/Reines_CO2/08): grau gemeinsam,
                                             dunkelblau volle Kaverne, grün leere Kaverne.

Werte: reines CO2, 50.000 Nm³/h
  volle Kaverne (210 bar an der LCCS): Abbildungen/s1_ergebnisse.json, s2_ergebnisse.json
      (03_S1, 03_S2 vorher ausführen)
  leere Kaverne (Beginn des Einspeicherns): wie Kaverne/Reines_CO2/08_einspeicherpfad_empfehlung.py,
      also kaverne_bausteine.einspeisen_strategie mit p_LCCS aus kavernenzyklus.json und
      h_auslegung aus einspeicherstrategie.json (Kaverne/Reines_CO2/03 und 07 vorher ausführen)
  Dichte und Volumenstrom an jedem Strom mit CoolProp (Span-Wagner) aus p und T.
  Worst-Case-Gemisch nur für die volle Kaverne (p, T), das Kavernenmodell rechnet nur reines CO2.

Ausgabe: Konsole (Stromtabelle), Abbildungen/abb_fliessbild_einspeicherpfad_din.png und .pdf,
         Abbildungen/abb_fliessbild_einspeicherpfad_pT_S1 und _pT_S2 (.png und .pdf),
         Abbildungen/abb_fliessbild_einspeicherpfad_karten.png, Abbildungen/fliessbild_ergebnisse.json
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
from matplotlib.patches import Ellipse, FancyBboxPatch, Patch, Rectangle

ORDNER = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ORDNER / "Grundlagen"))
sys.path.insert(0, str(ORDNER.parents[1] / "Kaverne" / "Grundlagen"))
ABB = ORDNER / "Abbildungen"
KAV_ORDNER = ORDNER.parents[1] / "Kaverne" / "Reines_CO2"

import kaverne_bausteine as kb   # noqa: E402
import gemisch_worstcase as gw   # noqa: E402

eb = kb.eb
R50 = "50.000 Nm³/h"
ST = "Stillstand 21,67 d (Q-028)"
MED, KAV = kb.REIN, kb.TIEF


def lade(datei, von):
    if not datei.exists():
        raise FileNotFoundError(f"{datei.name} fehlt - zuerst {von} ausführen.")
    with open(datei, encoding="utf-8") as d:
        return json.load(d)


# ==================================================================================================
# Werte
# ==================================================================================================
S1J = lade(ABB / "s1_ergebnisse.json", "Prozesskette/03_S1")
S2J = lade(ABB / "s2_ergebnisse.json", "Prozesskette/03_S2")
ZYK = lade(KAV_ORDNER / "kavernenzyklus.json", "Kaverne/Reines_CO2/03")
STR = lade(KAV_ORDNER / "einspeicherstrategie.json", "Kaverne/Reines_CO2/07")

md = kb.raten(MED)[R50]                                   # kg/s
b1, b2 = S1J["rein"]["betrieb"][R50], S2J["rein"]["betrieb"][R50]
K2 = S2J["rein"]["S2"]
g1, g2 = S1J["gem"]["betrieb"][R50], S2J["gem"]["betrieb"][R50]
KG = S2J["gem"]["S2"]

# leere Kaverne wie in Kaverne/Reines_CO2/08
P_LEER = ZYK["zyklen"][f"S1|{R50}|{ST}"]["kennwerte"][2]["p_lccs_start"]
h_ausl = STR["tabelle"][R50]["S2"]["h_auslegung"]
leer = kb.einspeisen_strategie(MED, KAV, P_LEER, "S2", md, h_ausl)
kl = leer["kopf"]
h_kl = PropsSI("H", "P", kl["p"] * 1e5, "T", kl["T"] + 273.15, "CO2") / 1000
T_vorw = PropsSI("T", "P", eb.p_S1 * 1e5, "H", h_kl * 1000, "CO2") - 273.15
Q_vorw = md * (h_kl - MED.h(eb.p_S1, eb.T_S1)) / 1000     # MW
V_leer = eb.stufe(MED.stoff, eb.p_S2, eb.T_S2, kl["p"], eb.eta_V1)   # S2 leer: eine Stufe auf den Kopfdruck


def zustand(p, T):
    rho = PropsSI("D", "P", p * 1e5, "T", T + 273.15, "CO2")
    if p >= kb.P_KRIT:
        phase = "überkritisch" if T >= kb.T_KRIT else "dicht"
    else:
        phase = "gasförmig" if T > PropsSI("T", "P", p * 1e5, "Q", 0, "CO2") - 273.15 else "flüssig"
    return dict(p=p, T=T, rho=rho, V=md / rho * 3600, phase=phase)


def gem(p, T):
    return dict(p_gem=p, T_gem=T)


N = dict(p_gem=None, T_gem=None)
STROEME = {
    "S1": [
        ("1", "Übergabe", "beide", zustand(eb.p_S1, eb.T_S1), gem(eb.p_S1, eb.T_S1)),
        ("2", "nach Pumpe", "voll", zustand(b1["p_kopf"], b1["T_kopf"]), gem(g1["p_kopf"], g1["T_kopf"])),
        ("3", "nach Vorwärmung", "leer", zustand(eb.p_S1, T_vorw), N),
        ("4", "Bohrlochkopf", "voll", zustand(b1["p_kopf"], b1["T_kopf"]), gem(g1["p_kopf"], g1["T_kopf"])),
        ("4", "Bohrlochkopf", "leer", zustand(kl["p"], kl["T"]), N),
    ],
    "S2": [
        ("1", "Übergabe", "beide", zustand(eb.p_S2, eb.T_S2), gem(eb.p_S2, eb.T_S2)),
        ("", "nach Verdichterstufe 1", "voll", zustand(K2["p_zw"], K2["V1"]["T2"]), gem(KG["p_zw"], KG["V1"]["T2"])),
        ("", "nach Zwischenkühler", "voll", zustand(K2["ZK"]["p"], K2["ZK"]["T"]), gem(KG["ZK"]["p"], KG["ZK"]["T"])),
        ("2", "nach Verdichtung", "voll", zustand(K2["V2"]["p2"], K2["V2"]["T2"]), gem(KG["V2"]["p2"], KG["V2"]["T2"])),
        ("2", "nach Verdichtung", "leer", zustand(kl["p"], V_leer["T2"]), N),
        ("3", "nach Kühlung", "voll", zustand(K2["K"]["p"], K2["K"]["T"]), gem(KG["K"]["p"], KG["K"]["T"])),
        ("3", "nach Kühlung", "leer", zustand(kl["p"], kl["T"]), N),
        ("4", "nach Pumpe", "voll", zustand(b2["p_kopf"], b2["T_kopf"]), gem(g2["p_kopf"], g2["T_kopf"])),
        ("5", "Bohrlochkopf", "voll", zustand(b2["p_kopf"], b2["T_kopf"]), gem(g2["p_kopf"], g2["T_kopf"])),
        ("5", "Bohrlochkopf", "leer", zustand(kl["p"], kl["T"]), N),
    ],
}
ENERGIE = {                                                # kW, reines CO2, volle Kaverne
    "S1 Pumpe": b1["w_pumpe"] * md,
    "S1 Vorwärmung (leer)": Q_vorw * 1000,
    "S2 Verdichtung": (K2["V1"]["w"] + K2["V2"]["w"]) * md,
    "S2 Zwischenkühler": K2["ZK"]["q"] * md,
    "S2 Kühlung": K2["K"]["q"] * md,
    "S2 Pumpe": b2["w_pumpe"] * md,
}


def de(x, nd=1):
    return f"{x:,.{nd}f}".replace(",", " ").replace(".", ",").replace(" ", ".")


def pT(s):
    return f"{de(s['p'])} bar · {de(s['T'])} °C"


def kw(x):
    return f"{de(x / 1000)} MW" if x >= 900 else f"{x:.0f} kW"


print(f"Massenstrom {de(md, 2)} kg/s bei {R50}, leere Kaverne: {de(P_LEER)} bar an der LCCS\n")
for sz, liste in STROEME.items():
    print(f"--- {sz} ---")
    for nr, ort, fall, z, g in liste:
        gtxt = f"{de(g['p_gem'])} bar / {de(g['T_gem'])} °C" if g["p_gem"] is not None else "n. b."
        print(f"{nr:>2} {ort:24s} {fall:6s} {de(z['p']):>7} bar {de(z['T']):>6} °C {z['phase']:13s}"
              f" {de(z['rho']):>7} kg/m³ {de(z['V'], 0):>6} m³/h | Gemisch {gtxt}")
print("\nEnergieströme:", {k: kw(v) for k, v in ENERGIE.items()})

with open(ABB / "fliessbild_ergebnisse.json", "w", encoding="utf-8") as f:
    json.dump(dict(rate=R50, m_dot=md, p_lccs_leer=P_LEER,
                   stroeme={sz: [dict(nr=n, ort=o, fall=fa, **z, **g) for n, o, fa, z, g in l]
                            for sz, l in STROEME.items()},
                   energie_kW=ENERGIE), f, ensure_ascii=False, indent=1)

E = {k: kw(v) for k, v in ENERGIE.items()}
z1 = {(n, fa): z for n, _, fa, z, _ in STROEME["S1"]}
z2 = {(n, fa): z for n, _, fa, z, _ in STROEME["S2"]}
plt.rcParams.update({"font.family": "DejaVu Sans"})
import os
TITEL_ZEIGEN = False   # Abb. 5.2 ohne Teilbildtitel, volle/leere Kaverne zeigt die Linienart (Legende)


# ==================================================================================================
# Fassung 1: Grundfließschema nach DIN EN ISO 10628-1 (für die Arbeit)
# ==================================================================================================
def din():
    # Gezeichnet in Endgröße: Breite = Textbreite der Arbeit (14,2 cm), Schriften 6 bis 8 pt, damit
    # die Abbildung mit width=\textwidth ohne Verkleinerung lesbar bleibt. Koordinaten in Zoll.
    C_EIN = "#1F5A96"                      # Einspeichern wie Abb. 2.4
    C_LEER = "#2A9D8F"                     # leere Kaverne (türkis, auch in Abb. 5.1 und 5.2)
    C_RAND, C_TXT, C_E, C_LBL = "#555555", "#222222", "#8A8A8A", "#4A4A4A"
    STRICH = (0, (3.0, 1.8))
    LW_HAUPT, LW_BLOCK, LW_E = 2.0, 1.0, 0.9  # Hauptfließlinie : Rechteck : Energiefluss (Q-076 5.3.1)
    FS_BLOCK, FS_E, FS_NR, FS_TITEL, FS_LEG = 7.0, 6.0, 7.0, 8.0, 6.5
    W, H = 5.6, 4.15
    fig = plt.figure(figsize=(W, H))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")

    B, HB, P = 0.72, 0.46, 0.96
    X = {k: 0.42 + B / 2 + i * P for i, k in enumerate(("fm", "verd", "kuehl", "pumpe", "regel"))}
    X_KOPF = X["regel"] + B / 2 + 0.20
    KAV_L, KAV_R = X_KOPF + 0.06, W - 0.03
    Y_UNTEN, Y_OBEN = 0.36, 3.88

    def block(x, y, text):
        ax.add_patch(Rectangle((x - B / 2, y - HB / 2), B, HB, fc="white", ec=C_RAND, lw=LW_BLOCK, zorder=3))
        ax.text(x, y, text, fontsize=FS_BLOCK, ha="center", va="center", color=C_TXT, zorder=4, linespacing=1.1)

    def fluss(xs, ys, ls="-", pfeil=True, farbe=None):
        """Fließlinie über die Punkte xs, ys; die Linienart gilt bis zur Pfeilspitze am Ende."""
        xs, ys = list(xs), list(ys)
        if pfeil:
            dx, dy = xs[-1] - xs[-2], ys[-1] - ys[-2]
            lg = (dx ** 2 + dy ** 2) ** 0.5
            ex, ey = dx / lg, dy / lg
            spitze = (xs[-1], ys[-1])
            xs[-1], ys[-1] = xs[-1] - 0.07 * ex, ys[-1] - 0.07 * ey
        f = farbe or C_EIN
        ax.plot(xs, ys, color=f, lw=LW_HAUPT, ls=ls, zorder=2,
                solid_capstyle="butt", dash_capstyle="butt", solid_joinstyle="miter")
        if pfeil:
            ax.annotate("", xy=spitze, xytext=(spitze[0] - 0.09 * ex, spitze[1] - 0.09 * ey), zorder=2,
                        arrowprops=dict(arrowstyle="-|>", color=f, lw=LW_HAUPT, mutation_scale=8,
                                        shrinkA=0, shrinkB=0))

    def energie(x, y_block, txt, rein=True, oben=True):
        """Energiefluss als dünne Linie über oder unter dem Block (Q-076 Abschn. 5.3.1 b)."""
        s = 1 if oben else -1
        y_aussen, y_rand = y_block + s * (HB / 2 + 0.22), y_block + s * HB / 2
        von, nach = ((x, y_aussen), (x, y_rand)) if rein else ((x, y_rand), (x, y_aussen))
        ax.annotate("", xy=nach, xytext=von, zorder=2,
                    arrowprops=dict(arrowstyle="-|>", color=C_E, lw=LW_E, mutation_scale=6, shrinkA=0, shrinkB=0))
        ax.text(x, y_aussen + s * 0.03, txt, fontsize=FS_E, color=C_LBL, ha="center",
                va="bottom" if oben else "top", linespacing=1.1)

    def nr(x, y, n, farbe=None):
        f = farbe or C_EIN
        ax.text(x, y, n, fontsize=FS_NR, color=f, fontweight="bold", ha="center", va="center", zorder=6,
                bbox=dict(boxstyle="circle,pad=0.18", fc="white", ec=f, lw=0.8))

    def eingang(y, titel, phase):
        ax.text(0.04, y + 0.66, titel, fontsize=FS_TITEL, fontweight="bold", color=C_TXT, ha="left",
                va="center")
        ax.text(0.04, y + 0.30, f"CO₂ aus dem Netz, {phase}", fontsize=FS_E, color=C_LBL, ha="left",
                va="bottom")
        fluss([0.04, X["fm"] - B / 2], [y, y])
        nr(0.20, y, "1")

    # ---- Szenario 1 -------------------------------------------------------------------------------
    Y1, Y1U = 3.24, 2.58
    eingang(Y1, "Szenario 1", "dichte Phase")
    block(X["fm"], Y1, "Filtration\nund Messung")
    block(X["pumpe"], Y1, "Pumpe")
    block(X["pumpe"], Y1U, "Vorwärmung")
    block(X["regel"], Y1, "Druck- und\nMengen-\nregelung")
    xs = X["kuehl"]
    fluss([X["fm"] + B / 2, X["pumpe"] - B / 2], [Y1, Y1])
    fluss([xs, xs, X["pumpe"] - B / 2], [Y1, Y1U, Y1U], ls=STRICH, farbe=C_LEER)
    fluss([X["pumpe"] + B / 2, X["regel"] - B / 2], [Y1, Y1])
    fluss([X["pumpe"] + B / 2, X["regel"], X["regel"]], [Y1U, Y1U, Y1 - HB / 2], ls=STRICH, farbe=C_LEER)
    fluss([X["regel"] + B / 2, KAV_L], [Y1, Y1])
    nr(X["pumpe"] + B / 2 + 0.12, Y1, "2")
    nr(X["pumpe"] + B / 2 + 0.12, Y1U, "3", farbe=C_LEER)
    nr(X["regel"] + B / 2 + 0.10, Y1, "4")
    energie(X["pumpe"], Y1, f"el. {E['S1 Pumpe']}")
    energie(X["pumpe"], Y1U, f"Wärme {E['S1 Vorwärmung (leer)']}", oben=False)

    ax.plot([0.04, X_KOPF - 0.06], [1.98, 1.98], color="#D0D0D0", lw=0.6, ls=(0, (3, 2)))

    # ---- Szenario 2 -------------------------------------------------------------------------------
    Y2, Y2B = 1.06, 0.55
    eingang(Y2, "Szenario 2", "gasförmig")
    block(X["fm"], Y2, "Filtration\nund Messung")
    block(X["verd"], Y2, "Verdichtung\n(2 Stufen)")
    block(X["kuehl"], Y2, "Kühlung")
    block(X["pumpe"], Y2, "Pumpe")
    block(X["regel"], Y2, "Druck- und\nMengen-\nregelung")
    xs2 = X["kuehl"] + B / 2 + 0.19
    fluss([X["fm"] + B / 2, X["verd"] - B / 2], [Y2, Y2])
    fluss([X["verd"] + B / 2, X["kuehl"] - B / 2], [Y2, Y2])
    fluss([X["kuehl"] + B / 2, X["pumpe"] - B / 2], [Y2, Y2])
    fluss([xs2, xs2, X["regel"], X["regel"]], [Y2, Y2B, Y2B, Y2 - HB / 2], ls=STRICH, farbe=C_LEER)
    fluss([X["pumpe"] + B / 2, X["regel"] - B / 2], [Y2, Y2])
    fluss([X["regel"] + B / 2, KAV_L], [Y2, Y2])
    nr(X["verd"] + B / 2 + 0.12, Y2, "2")
    nr(X["kuehl"] + B / 2 + 0.085, Y2, "3")
    nr(X["pumpe"] + B / 2 + 0.12, Y2, "4")
    nr(X["regel"] + B / 2 + 0.10, Y2, "5")
    energie(X["verd"], Y2, f"el. {E['S2 Verdichtung']}")
    energie(X["verd"], Y2, f"Wärme {E['S2 Zwischenkühler']}\n(Zwischenkühler)", rein=False, oben=False)
    energie(X["kuehl"], Y2, f"Wärme {E['S2 Kühlung']}", rein=False)
    energie(X["pumpe"], Y2, f"el. {E['S2 Pumpe']}")

    # ---- Bohrlochkopf, Kaverne (als Block, Benennung senkrecht) ---------------------------------
    ax.plot([X_KOPF, X_KOPF], [Y_UNTEN, Y_OBEN], color="0.5", lw=0.8, ls=(0, (4, 3)), zorder=1)
    ax.text(X_KOPF, Y_OBEN + 0.04, "Bohrlochkopf", fontsize=FS_E, color=C_LBL, ha="center", va="bottom")
    ax.add_patch(Rectangle((KAV_L, Y_UNTEN), KAV_R - KAV_L, Y_OBEN - 0.08 - Y_UNTEN, fc="#E9E4DA", ec=C_RAND,
                           lw=LW_BLOCK, zorder=3))
    ax.text((KAV_L + KAV_R) / 2, (Y_UNTEN + Y_OBEN - 0.08) / 2, "Salzkaverne", fontsize=7.5, fontweight="bold",
            color=C_TXT, ha="center", va="center", rotation=90, zorder=5)

    handles = [Line2D([], [], color=C_EIN, lw=LW_HAUPT, label="volle Kaverne"),
               Line2D([], [], color=C_LEER, lw=LW_HAUPT, ls=STRICH, label="leere Kaverne"),
               Line2D([], [], color=C_E, lw=LW_E, label="Energiefluss")]
    # Legende rahmenlos oben (wie in allen Abbildungen der Arbeit). Dafür wird die Zeichenfläche an
    # den Inhalt angepasst: unten bleibt ein schmaler Rand, oben kommt die Legende dazu.
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    ys = [y for a in ax.texts + ax.patches + ax.lines for y in (a.get_window_extent(r).y0, a.get_window_extent(r).y1)]
    y0, y1 = (ax.transData.inverted().transform((0, y))[1] for y in (min(ys), max(ys)))
    leg = ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 1.0), ncol=3, fontsize=FS_LEG,
                    frameon=False, handlelength=2.2, columnspacing=1.2, borderaxespad=0.15)
    fig.canvas.draw()
    h_leg = leg.get_window_extent(r).height / fig.dpi + 0.12          # Legende und Abstand in Zoll
    unten = y0 - 0.06
    H_neu = (y1 - unten) + h_leg
    fig.set_size_inches(W, H_neu)
    ax.set_ylim(unten, unten + H_neu)
    for ext in ("png", "pdf"):
        fig.savefig(ABB / f"abb_fliessbild_einspeicherpfad_din.{ext}", dpi=300)
    plt.close(fig)


# ==================================================================================================
# Fassung 2: Kartenbild (für Präsentationen)
# ==================================================================================================
def karten():
    GEM, VOLL, LEER = "#555555", "#0B2A4A", "#1B7A3A"     # wie Abb. 5.5
    TXT, SUB, BLASS = "#1E1E1E", "#5A5A5A", "#B4B4B4"
    GAS_FC, GAS_TX, DICHT_FC, DICHT_TX = "#FBF1DE", "#93640F", "#E9E7F6", "#4E3F98"
    W, H = 7.8, 5.1
    fig = plt.figure(figsize=(W, H))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")
    CW, HC = 1.00, 0.92
    X = {k: 1.52 + i * 1.30 for i, k in enumerate(("ueb", "verd", "kuehl", "pumpe", "ventil"))}
    L = {k: v - CW / 2 for k, v in X.items()}
    R = {k: v + CW / 2 for k, v in X.items()}
    X_KOPF = R["ventil"] + 0.13
    KAV_L, KAV_R = X_KOPF + 0.10, W - 0.06

    def karte(x, y, titel, unter, badges, rand=GEM, h=HC):
        ax.add_patch(FancyBboxPatch((x - CW / 2, y - h / 2), CW, h, boxstyle="round,pad=0,rounding_size=0.07",
                                    fc="white", ec=rand, lw=1.3, zorder=3))
        yt = y + h / 2 - 0.13
        ax.text(x - CW / 2 + 0.08, yt, titel, fontsize=7.4, fontweight="bold", color=TXT, ha="left",
                va="center", zorder=4)
        ax.plot([x - CW / 2 + 0.08, x + CW / 2 - 0.08], [yt - 0.11, yt - 0.11], color="#D6D6D6", lw=0.7, zorder=4)
        for i, zl in enumerate(unter):
            ax.text(x - CW / 2 + 0.08, yt - 0.22 - i * 0.13, zl, fontsize=5.9, color=SUB, ha="left",
                    va="center", zorder=4)
        yb = y - h / 2 + 0.105
        for farbe, txt in reversed(badges):
            ax.add_patch(FancyBboxPatch((x - CW / 2 + 0.05, yb - 0.072), CW - 0.10, 0.144,
                                        boxstyle="round,pad=0,rounding_size=0.05", fc="white", ec=farbe,
                                        lw=0.9, zorder=4))
            ax.text(x, yb, txt, fontsize=5.8, color=farbe, ha="center", va="center", zorder=5)
            yb += 0.18

    def geist(x, y, titel):
        ax.add_patch(FancyBboxPatch((x - CW / 2, y - HC / 2), CW, HC, boxstyle="round,pad=0,rounding_size=0.07",
                                    fc="none", ec=BLASS, lw=0.9, ls=(0, (3, 2)), zorder=3))
        ax.text(x - CW / 2 + 0.08, y + HC / 2 - 0.13, titel, fontsize=7.4, fontweight="bold", color=BLASS,
                ha="left", va="center", zorder=4)
        ax.text(x, y - HC / 2 + 0.13, "entfällt", fontsize=5.9, color=BLASS, style="italic", ha="center",
                va="center", zorder=4)

    def linie(xs, ys, farbe, pfeil=True, z=2):
        ax.plot(xs[:-1] if pfeil else xs, ys[:-1] if pfeil else ys, color=farbe, lw=1.5, zorder=z,
                solid_capstyle="butt", solid_joinstyle="miter")
        if pfeil:
            ax.annotate("", xy=(xs[-1], ys[-1]), xytext=(xs[-2], ys[-2]), zorder=z,
                        arrowprops=dict(arrowstyle="-|>", color=farbe, lw=1.5, mutation_scale=8, shrinkA=0, shrinkB=0))

    def strom(x, y, n, farbe):
        ax.text(x, y, n, fontsize=5.4, color="white", fontweight="bold", ha="center", va="center", zorder=6,
                bbox=dict(boxstyle="circle,pad=0.17", fc=farbe, ec="white", lw=0.6))

    def band(y, abschnitte):
        for x0, x1, t, fc, tc in abschnitte:
            ax.add_patch(FancyBboxPatch((x0, y - 0.07), x1 - x0, 0.14, boxstyle="round,pad=0,rounding_size=0.06",
                                        fc=fc, ec="none", zorder=1))
            ax.text((x0 + x1) / 2, y, t, fontsize=5.9, color=tc, ha="center", va="center", zorder=2)

    def szenario(y, kurz, zeilen):
        ax.text(0.12, y + 0.20, kurz, fontsize=11, fontweight="bold", color=TXT, ha="left", va="center")
        for i, zl in enumerate(zeilen):
            ax.text(0.12, y - 0.14 - i * 0.13, zl, fontsize=6.0, color=SUB, ha="left", va="center")

    # Szenario 1
    Y1, Y1U = 3.88, 2.82
    szenario(Y1, "S1", ["Anlieferung", "dicht", f"{de(eb.p_S1, 0)} bar · {de(eb.T_S1, 0)} °C"])
    band(Y1 + HC / 2 + 0.15, [(L["ueb"], R["ventil"], "dicht (volle Kaverne)", DICHT_FC, DICHT_TX)])
    karte(X["ueb"], Y1, "Übergabe", ["Filter, Messung"], [(GEM, pT(z1[("1", "beide")]))])
    geist(X["verd"], Y1, "Verdichtung")
    geist(X["kuehl"], Y1, "Kühler")
    karte(X["pumpe"], Y1, "Pumpe", ["η = 0,80", f"P = {E['S1 Pumpe']}"], [(VOLL, pT(z1[("2", "voll")]))], rand=VOLL)
    karte(X["pumpe"], Y1U, "Vorwärmer", [f"Q̇ bis {E['S1 Vorwärmung (leer)']}", "bis 155 bar LCCS"],
          [(LEER, pT(z1[("3", "leer")]))], rand=LEER, h=0.78)
    karte(X["ventil"], Y1, "Regelventil", ["am Bohrlochkopf", "regelt ṁ"],
          [(VOLL, pT(z1[("4", "voll")])), (LEER, pT(z1[("4", "leer")]))])
    linie([0.70, L["ueb"]], [Y1, Y1], GEM)
    xs1 = L["pumpe"] - 0.15
    linie([R["ueb"], xs1], [Y1, Y1], GEM, pfeil=False, z=1.5)
    linie([xs1, L["pumpe"]], [Y1, Y1], VOLL)
    linie([xs1, xs1, L["pumpe"]], [Y1, Y1U, Y1U], LEER)
    linie([R["pumpe"], L["ventil"]], [Y1, Y1], VOLL)
    linie([R["pumpe"], X["ventil"], X["ventil"]], [Y1U, Y1U, Y1 - HC / 2], LEER)
    linie([R["ventil"], KAV_L], [Y1, Y1], GEM)
    strom(0.92, Y1, "1", GEM)
    strom(R["pumpe"] + 0.12, Y1, "2", VOLL)
    strom(R["pumpe"] + 0.12, Y1U, "3", LEER)
    strom(R["ventil"] + 0.07, Y1, "4", GEM)
    ax.plot([0.12, X_KOPF - 0.06], [2.28, 2.28], color="#D0D0D0", lw=0.7, ls=(0, (3, 2)))

    # Szenario 2
    Y2, Y2B = 1.52, 0.78
    szenario(Y2, "S2", ["Anlieferung", "gasförmig", f"{de(eb.p_S2, 0)} bar · {de(eb.T_S2, 0)} °C"])
    band(Y2 + HC / 2 + 0.15, [(L["ueb"], X["kuehl"] - 0.02, "gasförmig", GAS_FC, GAS_TX),
                              (X["kuehl"] + 0.02, R["ventil"], "dicht (volle Kaverne)", DICHT_FC, DICHT_TX)])
    karte(X["ueb"], Y2, "Übergabe", ["Filter, Messung"], [(GEM, pT(z2[("1", "beide")]))])
    karte(X["verd"], Y2, "Verdichtung", ["voll: 2 Stufen mit ZK", "leer: 1 Stufe"],      # Stand 14.12.2026
          [(VOLL, pT(z2[("2", "voll")])), (LEER, pT(z2[("2", "leer")]))])
    karte(X["kuehl"], Y2, "Kühler", ["Kühlwasser 20 °C", f"Q̇ = {E['S2 Kühlung']}"],
          [(VOLL, pT(z2[("3", "voll")])), (LEER, pT(z2[("3", "leer")]))])
    karte(X["pumpe"], Y2, "Pumpe", ["η = 0,80", f"P = {E['S2 Pumpe']}"], [(VOLL, pT(z2[("4", "voll")]))], rand=VOLL)
    karte(X["ventil"], Y2, "Regelventil", ["am Bohrlochkopf", "regelt ṁ"],
          [(VOLL, pT(z2[("5", "voll")])), (LEER, pT(z2[("5", "leer")]))])
    linie([0.70, L["ueb"]], [Y2, Y2], GEM)
    linie([R["ueb"], L["verd"]], [Y2, Y2], GEM)
    linie([R["verd"], L["kuehl"]], [Y2, Y2], GEM)
    xs2 = R["kuehl"] + 0.19
    linie([R["kuehl"], xs2], [Y2, Y2], GEM, pfeil=False, z=1.5)
    linie([xs2, L["pumpe"]], [Y2, Y2], VOLL)
    linie([xs2, xs2, X["ventil"], X["ventil"]], [Y2, Y2B, Y2B, Y2 - HC / 2], LEER)
    ax.text((xs2 + X["ventil"]) / 2, Y2B - 0.09, "Bypass", fontsize=5.9, color=LEER, ha="center", va="center")
    linie([R["pumpe"], L["ventil"]], [Y2, Y2], VOLL)
    linie([R["ventil"], KAV_L], [Y2, Y2], GEM)
    strom(0.92, Y2, "1", GEM)
    strom(R["verd"] + 0.12, Y2, "2", GEM)
    strom(R["kuehl"] + 0.08, Y2, "3", GEM)
    strom(R["pumpe"] + 0.12, Y2, "4", VOLL)
    strom(R["ventil"] + 0.07, Y2, "5", GEM)

    ax.plot([X_KOPF, X_KOPF], [0.50, 4.78], color="0.45", lw=0.9, ls=(0, (4, 3)), zorder=1)
    ax.text(X_KOPF + 0.02, 4.84, "Bohrlochkopf", fontsize=6.0, color=SUB, ha="right", va="bottom")
    ax.add_patch(FancyBboxPatch((KAV_L, 0.50), KAV_R - KAV_L, 4.28, boxstyle="round,pad=0,rounding_size=0.08",
                                fc="#E9E4DA", ec="#7A7266", lw=1.0, zorder=3))
    ax.text((KAV_L + KAV_R) / 2, 2.64, f"Salzkaverne   ·   LCCS {KAV.z_lccs:.0f} m   ·   "
            f"{de(KAV.p_min, 0)} bis {de(KAV.p_max, 0)} bar", fontsize=7.0, color=TXT, rotation=90,
            ha="center", va="center", zorder=4)
    handles = [Line2D([], [], color=GEM, lw=1.5, label="gemeinsamer Weg"),
               Line2D([], [], color=VOLL, lw=1.5, label="volle Kaverne: dicht mit Pumpe"),
               Line2D([], [], color=LEER, lw=1.5, label="leere Kaverne: gasförmig einspeisen")]
    ax.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.008, -0.005), ncol=3, fontsize=6.3,
              frameon=False, handlelength=2.0, columnspacing=1.4)
    ax.text(KAV_R, 0.13, "reines CO₂ · 50 000 Nm³/h", fontsize=5.9, color=SUB, ha="right", va="center")
    fig.savefig(ABB / "abb_fliessbild_einspeicherpfad_karten.png", dpi=250)
    plt.close(fig)


# ==================================================================================================
# Fassung 3: Prozessketten im p-T-Diagramm (gleiche Stromnummern wie im Grundfließschema)
# ==================================================================================================
def phasendiagramm():
    """Zustände der nummerierten Ströme und die Zustandsänderungen dazwischen im p-T-Diagramm von
    reinem CO2, als zwei Abbildungen: Szenario 1 (volle und leere Kaverne in einem Diagramm) und
    Szenario 2 (links volle, rechts leere Kaverne, weil sich die Wege sonst überlagern und die
    Stromnummern 3 und 5 doppelt vorkämen). Dahinter das Zweiphasengebiet und die Cricondenbar des
    Worst-Case-Gemischs (gemisch_worstcase.phasengrenze), die den Weg in S2 bestimmen (erst über die
    Cricondenbar verdichten, dann kühlen). Linienart wie im Grundfließschema: volle Kaverne
    durchgezogen, leere Kaverne gestrichelt. Verdichter und Pumpe als Folge von Austrittszuständen
    mit Wirkungsgrad (eb.stufe), Drossel isenthalp, Wärmeübertrager isobar. Gezeichnet in Endgröße
    (Textbreite 14,2 cm). Ausgabe abb_fliessbild_einspeicherpfad_pT_S1 und _pT_S2 (png, pdf)."""
    st = MED.stoff
    C_EIN, C_GR, C_LBL, C_GEM = "#1F5A96", "#9A9A9A", "#6A6A6A", "#C0504D"
    C_LEER = "#2A9D8F"                          # leere Kaverne (türkis, wie Abb. 5.3)
    STRICH = (0, (3.0, 1.8))
    LW = 1.1                                    # Linien dünner, Pfeilspitzen größer (Richtung deutlicher)
    n = 40
    Tc, pc = kb.T_KRIT, kb.P_KRIT
    Ts_sat = np.linspace(-10, Tc - 0.02, 120)
    ps_sat = [PropsSI("P", "T", T + 273.15, "Q", 0, "CO2") / 1e5 for T in Ts_sat]
    PG = gw.phasengrenze()                      # Zweiphasengebiet Worst-Case-Gemisch (Kap. 4.2)
    T_h = np.concatenate([PG["T_tau"], PG["T_blase"]])
    p_h = np.concatenate([PG["p_tau"], PG["p_blase"]])
    p_cb = PG["cricondenbar"][1]

    def verdichten(p1, T1, p2, eta):
        ps = np.linspace(p1, p2, n)[1:]
        return [p1] + list(ps), [T1] + [eb.stufe(st, p1, T1, p, eta)["T2"] for p in ps]

    def isobar(p, T1, T2):
        return [p, p], [T1, T2]

    def drossel(p1, T1, p2):
        h = st.h(p1, T1)
        ps = np.linspace(p1, p2, n)
        return list(ps), [st.T_ph(p, h) for p in ps]

    def weg(ax, pT_, ls="-", pfeil=True, farbe=None):
        ps, Ts = pT_
        f = farbe or C_EIN
        ax.plot(Ts, ps, color=f, lw=LW, ls=ls, zorder=3, solid_capstyle="round", dash_capstyle="butt")
        if pfeil:                                   # Richtung: Pfeilspitze in der Mitte des Abschnitts
            if len(ps) == 2:
                m = (0.5 * (Ts[0] + Ts[1]), 0.5 * (ps[0] + ps[1]))
                v = (Ts[0] + 0.45 * (Ts[1] - Ts[0]), ps[0] + 0.45 * (ps[1] - ps[0]))
            else:
                k = len(ps) // 2
                m, v = (Ts[k], ps[k]), (Ts[k - 2], ps[k - 2])
            ax.annotate("", xy=m, xytext=v, zorder=4,
                        arrowprops=dict(arrowstyle="-|>", color=f, lw=0, mutation_scale=13,
                                        shrinkA=0, shrinkB=0))
        return ps[-1], Ts[-1]

    def nr(ax, T, p, n_, dx=0.0, dy=0.0, farbe=None):
        f = farbe or C_EIN
        ax.annotate(n_, (T, p), xytext=(dx, dy), textcoords="offset points", fontsize=7.0, color=f,
                    fontweight="bold", ha="center", va="center", zorder=6,
                    bbox=dict(boxstyle="circle,pad=0.18", fc="white", ec=f, lw=0.8))

    def punkt(ax, T, p, farbe=None):
        ax.plot([T], [p], "o", ms=2.6, color=farbe or C_EIN, zorder=5)

    def grund(ax, titel=None, ylabel=True):
        ax.fill(T_h, p_h, fc=C_GEM, alpha=0.13, ec="none", zorder=1)
        ax.plot(T_h, p_h, color=C_GEM, lw=0.8, zorder=1)
        ax.plot([-10, 95], [p_cb, p_cb], color=C_GEM, lw=0.7, ls=(0, (3, 2)), zorder=1)
        ax.plot(Ts_sat, ps_sat, color="0.25", lw=1.0, zorder=2)
        ax.plot([Tc], [pc], "o", ms=3.2, color="0.25", zorder=4)
        ax.plot([Tc, Tc], [pc, 125], color=C_GR, lw=0.6, ls=(0, (1, 1.5)), zorder=1)
        ax.plot([Tc, 95], [pc, pc], color=C_GR, lw=0.6, ls=(0, (1, 1.5)), zorder=1)
        ax.text(0, 100, "flüssig", fontsize=6.5, color=C_LBL, ha="center")
        ax.text(70, 26, "gasförmig", fontsize=6.5, color=C_LBL, ha="center")
        ax.text(62, 106, "überkritisch", fontsize=6.5, color=C_LBL, ha="center")
        ax.set_xlim(-10, 92)
        ax.set_ylim(20, 122)
        ax.set_xticks(range(0, 100, 20))
        ax.grid(color="0.9", lw=0.5, zorder=0)
        ax.tick_params(labelsize=6.5, length=2.5, width=0.6)
        for s in ax.spines.values():
            s.set_linewidth(0.6)
        ax.set_xlabel("Temperatur [°C]", fontsize=7.5)
        if ylabel:
            ax.set_ylabel("Druck [bar]", fontsize=7.5)
        if titel:
            if TITEL_ZEIGEN:
                ax.set_title(titel, fontsize=7.5, loc="left", pad=4)

    def legende(fig, **kw):
        h = [Line2D([], [], color=C_EIN, lw=LW, label="volle Kaverne"),
             Line2D([], [], color=C_LEER, lw=LW, ls=STRICH, label="leere Kaverne"),
             Line2D([], [], color="0.25", lw=1.0, label="Siedelinie CO₂"),
             Patch(fc=C_GEM, alpha=0.25, ec=C_GEM, lw=0.8, label="Zweiphasengebiet Gemisch"),
             Line2D([], [], color=C_GEM, lw=0.7, ls=(0, (3, 2)), label="Cricondenbar Gemisch")]
        # rahmenlos oben über der Abbildung (wie in allen Abbildungen der Arbeit), gibt die Unterkante zurück
        kw = {**dict(loc="upper center", bbox_to_anchor=(0.5, 0.995), ncol=3, columnspacing=1.1), **kw}
        leg = fig.legend(handles=h, fontsize=6.3, frameon=False, handlelength=1.9, **kw)
        fig.canvas.draw()
        return 0.995 - leg.get_window_extent().height / fig.bbox.height

    # ---- Szenario 1: volle und leere Kaverne in einem Diagramm, Legende oben ------------------------
    # Diagramm so groß wie bisher (2,91 x 2,23 Zoll), Legende oben in zwei Spalten. Die Abbildung ist nur
    # so breit wie das Diagramm, in LaTeX mit width=0.63\textwidth einbinden (gleiche Schriftgröße wie Abb. 5.2)
    B_AX, H_AX = 0.52 * 5.6, 0.81 * 2.75
    RL, RR, RU = 0.53, 0.08, 0.42                  # Ränder links, rechts, unten in Zoll
    W1 = RL + B_AX + RR
    fig = plt.figure(figsize=(W1, 3.2))
    oben = legende(fig, ncol=2)
    h_leg = (0.995 - oben) * 3.2                    # Legendenhöhe in Zoll
    H1 = RU + H_AX + 0.12 + h_leg + 0.02
    fig.set_size_inches(W1, H1)
    ax = fig.add_axes([RL / W1, RU / H1, B_AX / W1, H_AX / H1])
    grund(ax)
    p1, T1 = eb.p_S1, eb.T_S1
    weg(ax, verdichten(p1, T1, b1["p_kopf"], eb.eta_P))                        # Pumpe (voll)
    pv, Tv = weg(ax, isobar(p1, T1, T_vorw), STRICH, farbe=C_LEER)             # Vorwärmung (leer)
    weg(ax, drossel(pv, Tv, kl["p"]), STRICH, farbe=C_LEER)                    # Ventil (leer)
    nr(ax, T1, p1, "1", dx=-7.5)
    nr(ax, b1["T_kopf"], b1["p_kopf"], "2", dx=-6.5)
    nr(ax, b1["T_kopf"], b1["p_kopf"], "4", dx=6.5)
    nr(ax, T_vorw, p1, "3", farbe=C_LEER)
    nr(ax, kl["T"], kl["p"], "4", farbe=C_LEER)
    for ext in ("png", "pdf"):
        fig.savefig(ABB / f"abb_fliessbild_einspeicherpfad_pT_S1.{ext}", dpi=300)
    plt.close(fig)

    # ---- Szenario 2: links volle, rechts leere Kaverne ---------------------------------------------
    fig, (av, al) = plt.subplots(1, 2, figsize=(5.6, 3.1), sharey=True)
    oben = legende(fig) - 0.035
    fig.subplots_adjust(left=0.085, right=0.985, top=oben, bottom=0.14, wspace=0.07)
    grund(av, "volle Kaverne")
    grund(al, "leere Kaverne", ylabel=False)
    # volle Kaverne: zwei Stufen mit Zwischenkühlung
    p, T = weg(av, verdichten(eb.p_S2, eb.T_S2, K2["p_zw"], eb.eta_V1))            # Stufe 1
    punkt(av, T, p)
    p, T = weg(av, isobar(K2["ZK"]["p"], T, K2["ZK"]["T"]))                      # Zwischenkühler
    punkt(av, T, p)
    nr(av, eb.T_S2, eb.p_S2, "1", dx=-7.5)
    pz, Tz = p, T
    p, T = weg(av, verdichten(pz, Tz, K2["V2"]["p2"], eb.eta_V2))                 # Stufe 2 (voll)
    p, T = weg(av, isobar(p, T, K2["K"]["T"]))                                     # Kühler (voll)
    weg(av, verdichten(p, T, b2["p_kopf"], eb.eta_P))                             # Pumpe (voll)
    nr(av, K2["V2"]["T2"], K2["V2"]["p2"], "2", dx=7.5)
    nr(av, K2["K"]["T"], K2["K"]["p"], "3", dx=-8.5)
    nr(av, b2["T_kopf"], b2["p_kopf"], "4", dx=-6.5)
    nr(av, b2["T_kopf"], b2["p_kopf"], "5", dx=6.5)
    # leere Kaverne: eine Stufe direkt auf den Kopfdruck (bleibt unter 95 °C), dann Kühlung auf 40 °C
    L = dict(farbe=C_LEER)
    p, T = weg(al, verdichten(eb.p_S2, eb.T_S2, kl["p"], eb.eta_V1), STRICH, **L)   # eine Stufe
    punkt(al, T, p, **L)
    nr(al, eb.T_S2, eb.p_S2, "1", dx=-7.5, **L)
    nr(al, T, p, "2", dx=7.5, **L)              # Strom 2: nach Verdichtung
    weg(al, isobar(p, T, kl["T"]), STRICH, **L)                                 # Kühlung auf 40 °C
    punkt(al, kl["T"], kl["p"], **L)            # Strom 3 = 5 (Pumpe umfahren, Strom 4 entfällt)
    nr(al, kl["T"], kl["p"], "3", dx=-20, **L)
    nr(al, kl["T"], kl["p"], "5", dx=-7.5, **L)
    fig.canvas.draw()                           # Teilbildtitel unter die Legende schieben
    t1 = max(a.title.get_window_extent().y1 for a in (av, al)) / fig.bbox.height
    fig.subplots_adjust(top=oben - (t1 - oben) - 0.02)
    for ext in ("png", "pdf"):
        fig.savefig(ABB / f"abb_fliessbild_einspeicherpfad_pT_S2.{ext}", dpi=300)
    plt.close(fig)


din()
karten()
phasendiagramm()
print("\nAbbildungen gespeichert in", ABB)
