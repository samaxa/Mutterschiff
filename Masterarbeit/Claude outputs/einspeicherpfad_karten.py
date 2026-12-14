# -*- coding: utf-8 -*-
"""
Einspeicherpfad S1 und S2 als Kartenbild (Vorstufe zum Grundfließschema nach DIN EN ISO 10628-1)
==============================================================================================
Erste Version zum Besprechen (10.12.2026). Beide Szenarien auf demselben Raster, damit sichtbar
wird, welche Blöcke die gasförmige Anlieferung zusätzlich braucht.

Farben wie Abb. 5.5 (Kaverne/Reines_CO2/abb_K08_einspeicherpfad): grau gemeinsamer Weg,
dunkelblau volle Kaverne (Pumpe), grün leere Kaverne (gasförmig einspeisen).
Kreise = Stromnummern, gleiche Nummern wie in der Stromtabelle.

Werte: reines CO2, 50.000 Nm³/h (27,46 kg/s), aus
  Einspeicherung/Begleitstoffe_CO2/Abbildungen/s1_ergebnisse.json, s2_ergebnisse.json,
  massenstrom_ergebnisse.json (Stand 15.10.2026)
  Kap. 5.5.3 bzw. Kaverne/Reines_CO2/08_einspeicherpfad_empfehlung.py (leere Kaverne, 72,7 bar an
  der LCCS: Kopf 57,4 bar / 40 °C, Vorwärmer auf 66,7 °C, 6,2 MW)
Leistungen: Pumpe S1 1,86 kJ/kg, Pumpe S2 3,48 kJ/kg, Verdichter 33,76 + 27,56 kJ/kg,
Kühler 225,3 kJ/kg, jeweils mal 27,46 kg/s.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch

ORDNER = Path(__file__).resolve().parent

# ---- Farben ---------------------------------------------------------------------------------------
GEM, VOLL, LEER = "#555555", "#0B2A4A", "#1B7A3A"       # wie Abb. 5.5
TXT, SUB, BLASS = "#1E1E1E", "#5A5A5A", "#B4B4B4"
GAS_FC, GAS_TX = "#FBF1DE", "#93640F"                    # Phasenband gasförmig
DICHT_FC, DICHT_TX = "#E9E7F6", "#4E3F98"                # Phasenband dicht
KAV_FC, KAV_EC = "#E9E4DA", "#7A7266"                    # Kaverne wie Abb. 2.4

plt.rcParams.update({"font.family": "DejaVu Sans"})

W, H = 7.8, 5.1
fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W)
ax.set_ylim(0, H)
ax.axis("off")

# ---- Raster ---------------------------------------------------------------------------------------
CW, HC = 1.00, 0.92                         # Kartenbreite, Kartenhöhe
X0, DX = 1.52, 1.30                         # Mitte erste Karte, Abstand der Karten
X = {k: X0 + i * DX for i, k in enumerate(("ueb", "verd", "kuehl", "pumpe", "ventil"))}
L = {k: v - CW / 2 for k, v in X.items()}   # linke Kanten
R = {k: v + CW / 2 for k, v in X.items()}   # rechte Kanten
X_KOPF = R["ventil"] + 0.13
KAV_L, KAV_R = X_KOPF + 0.10, W - 0.06
F_TITEL, F_UNTER, F_BADGE = 7.4, 5.9, 5.8


def karte(x, y, titel, unter, badges, rand=GEM, h=HC):
    """Karte: Titel, Trennlinie, bis zu zwei Unterzeilen, Austritts-Badges unten."""
    ax.add_patch(FancyBboxPatch((x - CW / 2, y - h / 2), CW, h, boxstyle="round,pad=0,rounding_size=0.07",
                                fc="white", ec=rand, lw=1.3, zorder=3))
    yt = y + h / 2 - 0.13
    ax.text(x - CW / 2 + 0.08, yt, titel, fontsize=F_TITEL, fontweight="bold", color=TXT,
            ha="left", va="center", zorder=4)
    ax.plot([x - CW / 2 + 0.08, x + CW / 2 - 0.08], [yt - 0.11, yt - 0.11], color="#D6D6D6", lw=0.7, zorder=4)
    for i, z in enumerate(unter):
        ax.text(x - CW / 2 + 0.08, yt - 0.22 - i * 0.13, z, fontsize=F_UNTER, color=SUB,
                ha="left", va="center", zorder=4)
    yb = y - h / 2 + 0.105
    for farbe, txt in reversed(badges):
        ax.add_patch(FancyBboxPatch((x - CW / 2 + 0.05, yb - 0.072), CW - 0.10, 0.144,
                                    boxstyle="round,pad=0,rounding_size=0.05",
                                    fc="white", ec=farbe, lw=0.9, zorder=4))
        ax.text(x, yb, txt, fontsize=F_BADGE, color=farbe, ha="center", va="center", zorder=5)
        yb += 0.18


def geist(x, y, titel, h=HC):
    """Block, der in diesem Szenario entfällt: gestrichelt, durchsichtig."""
    ax.add_patch(FancyBboxPatch((x - CW / 2, y - h / 2), CW, h, boxstyle="round,pad=0,rounding_size=0.07",
                                fc="none", ec=BLASS, lw=0.9, ls=(0, (3, 2)), zorder=3))
    ax.text(x - CW / 2 + 0.08, y + h / 2 - 0.13, titel, fontsize=F_TITEL, fontweight="bold", color=BLASS,
            ha="left", va="center", zorder=4)
    ax.text(x, y - h / 2 + 0.13, "entfällt", fontsize=F_UNTER, color=BLASS, style="italic",
            ha="center", va="center", zorder=4)


def linie(xs, ys, farbe, pfeil=True, lw=1.5, z=2):
    if pfeil:
        ax.plot(xs[:-1], ys[:-1], color=farbe, lw=lw, zorder=z, solid_capstyle="butt", solid_joinstyle="miter")
        ax.annotate("", xy=(xs[-1], ys[-1]), xytext=(xs[-2], ys[-2]), zorder=z,
                    arrowprops=dict(arrowstyle="-|>", color=farbe, lw=lw, mutation_scale=8,
                                    shrinkA=0, shrinkB=0))
    else:
        ax.plot(xs, ys, color=farbe, lw=lw, zorder=z, solid_capstyle="butt", solid_joinstyle="miter")


def strom(x, y, nr, farbe):
    ax.text(x, y, str(nr), fontsize=5.4, color="white", fontweight="bold", ha="center", va="center",
            zorder=6, bbox=dict(boxstyle="circle,pad=0.17", fc=farbe, ec="white", lw=0.6))


def phasenband(y, abschnitte):
    for x0, x1, t, fc, tc in abschnitte:
        ax.add_patch(FancyBboxPatch((x0, y - 0.07), x1 - x0, 0.14, boxstyle="round,pad=0,rounding_size=0.06",
                                    fc=fc, ec="none", zorder=1))
        ax.text((x0 + x1) / 2, y, t, fontsize=5.9, color=tc, ha="center", va="center", zorder=2)


def szenario(y, kurz, z1, z2, z3):
    ax.text(0.12, y + 0.20, kurz, fontsize=11, fontweight="bold", color=TXT, ha="left", va="center")
    for i, z in enumerate((z1, z2, z3)):
        ax.text(0.12, y - 0.14 - i * 0.13, z, fontsize=6.0, color=SUB, ha="left", va="center")


# ===================================================================================================
# Szenario 1: dichte Anlieferung
# ===================================================================================================
Y1, Y1U = 3.88, 2.82
szenario(Y1, "S1", "Anlieferung", "dicht", "91 bar · 15 °C")
phasenband(Y1 + HC / 2 + 0.15, [(L["ueb"], R["ventil"], "dicht (volle Kaverne)", DICHT_FC, DICHT_TX)])

karte(X["ueb"], Y1, "Übergabe", ["Filter, Messung"], [(GEM, "91,0 bar · 15,0 °C")])
geist(X["verd"], Y1, "Verdichtung")
geist(X["kuehl"], Y1, "Kühler")
karte(X["pumpe"], Y1, "Pumpe", ["η = 0,80", "P = 51 kW"], [(VOLL, "104,2 bar · 16,4 °C")], rand=VOLL)
karte(X["pumpe"], Y1U, "Vorwärmer", ["Q̇ bis 6,2 MW", "bis 155 bar LCCS"], [(LEER, "91,0 bar · 66,7 °C")],
      rand=LEER, h=0.78)
karte(X["ventil"], Y1, "Regelventil", ["am Bohrlochkopf", "regelt ṁ"],
      [(VOLL, "104,2 bar · 16,4 °C"), (LEER, "57,4 bar · 40,0 °C")])

linie([0.70, L["ueb"]], [Y1, Y1], GEM)
xs1 = L["pumpe"] - 0.15                               # Verzweigung vor der Pumpe
linie([R["ueb"], xs1], [Y1, Y1], GEM, pfeil=False, z=1.5)
linie([xs1, L["pumpe"]], [Y1, Y1], VOLL)
linie([xs1, xs1, L["pumpe"]], [Y1, Y1U, Y1U], LEER)
linie([R["pumpe"], L["ventil"]], [Y1, Y1], VOLL)
linie([R["pumpe"], X["ventil"], X["ventil"]], [Y1U, Y1U, Y1 - HC / 2], LEER)
linie([R["ventil"], KAV_L], [Y1, Y1], GEM)

strom(0.92, Y1, 1, GEM)
strom(R["pumpe"] + 0.12, Y1, 2, VOLL)
strom(R["pumpe"] + 0.12, Y1U, 3, LEER)
strom(R["ventil"] + 0.07, Y1, 4, GEM)

ax.plot([0.12, X_KOPF - 0.06], [2.28, 2.28], color="#D0D0D0", lw=0.7, ls=(0, (3, 2)))

# ===================================================================================================
# Szenario 2: gasförmige Anlieferung
# ===================================================================================================
Y2, Y2B = 1.52, 0.78
szenario(Y2, "S2", "Anlieferung", "gasförmig", "30 bar · 15 °C")
phasenband(Y2 + HC / 2 + 0.15, [(L["ueb"], X["kuehl"] - 0.02, "gasförmig", GAS_FC, GAS_TX),
                                 (X["kuehl"] + 0.02, R["ventil"], "dicht (volle Kaverne)", DICHT_FC, DICHT_TX)])

karte(X["ueb"], Y2, "Übergabe", ["Filter, Messung"], [(GEM, "30,0 bar · 15,0 °C")])
karte(X["verd"], Y2, "Verdichtung", ["2 Stufen, ZK 40 °C", "P = 1,68 MW"],
      [(VOLL, "91,0 bar · 84,1 °C"), (LEER, "bis 57,4 bar")])
karte(X["kuehl"], Y2, "Kühler", ["Kühlwasser 20 °C", "Q̇ = 6,2 MW"],
      [(VOLL, "91,0 bar · 26,0 °C"), (LEER, "57,4 bar · 40,0 °C")])
karte(X["pumpe"], Y2, "Pumpe", ["η = 0,80", "P = 96 kW"], [(VOLL, "113,3 bar · 29,4 °C")], rand=VOLL)
karte(X["ventil"], Y2, "Regelventil", ["am Bohrlochkopf", "regelt ṁ"],
      [(VOLL, "113,3 bar · 29,4 °C"), (LEER, "57,4 bar · 40,0 °C")])

linie([0.70, L["ueb"]], [Y2, Y2], GEM)
linie([R["ueb"], L["verd"]], [Y2, Y2], GEM)
linie([R["verd"], L["kuehl"]], [Y2, Y2], GEM)
xs2 = R["kuehl"] + 0.19                                # Verzweigung nach dem Kühler
linie([R["kuehl"], xs2], [Y2, Y2], GEM, pfeil=False, z=1.5)
linie([xs2, L["pumpe"]], [Y2, Y2], VOLL)
linie([xs2, xs2, X["ventil"], X["ventil"]], [Y2, Y2B, Y2B, Y2 - HC / 2], LEER)
ax.text((xs2 + X["ventil"]) / 2, Y2B - 0.09, "Bypass", fontsize=5.9, color=LEER, ha="center", va="center")
linie([R["pumpe"], L["ventil"]], [Y2, Y2], VOLL)
linie([R["ventil"], KAV_L], [Y2, Y2], GEM)

strom(0.92, Y2, 1, GEM)
strom(R["verd"] + 0.12, Y2, 2, GEM)
strom(R["kuehl"] + 0.08, Y2, 3, GEM)
strom(R["pumpe"] + 0.12, Y2, 4, VOLL)
strom(R["ventil"] + 0.07, Y2, 5, GEM)

# ---- Bohrlochkopf und Kaverne --------------------------------------------------------------------
ax.plot([X_KOPF, X_KOPF], [0.50, 4.78], color="0.45", lw=0.9, ls=(0, (4, 3)), zorder=1)
ax.text(X_KOPF + 0.02, 4.84, "Bohrlochkopf", fontsize=6.0, color=SUB, ha="right", va="bottom")
ax.add_patch(FancyBboxPatch((KAV_L, 0.50), KAV_R - KAV_L, 4.28, boxstyle="round,pad=0,rounding_size=0.08",
                            fc=KAV_FC, ec=KAV_EC, lw=1.0, zorder=3))
ax.text((KAV_L + KAV_R) / 2, 2.64, "Salzkaverne   ·   LCCS 1200 m   ·   70 bis 210 bar",
        fontsize=7.0, color=TXT, rotation=90, ha="center", va="center", zorder=4)

# ---- Legende und Basis ---------------------------------------------------------------------------
handles = [Line2D([], [], color=GEM, lw=1.5, label="gemeinsamer Weg"),
           Line2D([], [], color=VOLL, lw=1.5, label="volle Kaverne: dicht mit Pumpe"),
           Line2D([], [], color=LEER, lw=1.5, label="leere Kaverne: gasförmig einspeisen")]
ax.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.008, -0.005), ncol=3, fontsize=6.3,
          frameon=False, handlelength=2.0, columnspacing=1.4)
ax.text(KAV_R, 0.13, "reines CO₂ · 50 000 Nm³/h", fontsize=5.9, color=SUB, ha="right", va="center")

for ext in ("png", "pdf"):
    fig.savefig(ORDNER / f"abb_einspeicherpfad_S1_S2_karten.{ext}", dpi=250)
print("gespeichert")
