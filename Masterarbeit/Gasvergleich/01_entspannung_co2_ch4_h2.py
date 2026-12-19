# -*- coding: utf-8 -*-
"""
Gasvergleich 01 - Isenthalpe Entspannung von CO2, Erdgas (CH4) und Wasserstoff im p-T- und p-h-Diagramm
=========================================================================================================
Anhang zu Kap. 4.4.2 (Drosselung und Joule-Thomson-Effekt). Je Gas eine Abbildung:
  links   p-T-Diagramm mit Phasengebieten und dem Weg der Drosselung
  rechts  p-h-Diagramm mit Isothermen, Zweiphasengebiet und demselben Weg

Fall: Drosselung von 210 bar / 50 °C (Höchstdruck an der LCCS, Temperatur zwischen Gebirge und
Kaverne nach dem Einspeichern, wie Tab. 4.2) auf 30 bar (Rückgabedruck in Szenario 2).
In der Drossel bleibt die Enthalpie gleich, im p-h-Diagramm ist der Weg deshalb eine senkrechte Linie.
Soll das Gas nach der Drossel nicht zweiphasig sein, muss der Weg vorher nach rechts verschoben werden:
die Vorwärmung führt die Enthalpiedifferenz Δh zu, die Vorwärmleistung ist m_punkt * Δh.
Für CO2 wird Δh bis zur Taulinie bei 30 bar ausgegeben (kleinste Vorwärmung für ein gasförmiges
Ende, ohne Abstand und ohne Hydratgrenze).

Stoffmodell: CoolProp (Span-Wagner für CO2, Setzmann-Wagner für CH4, Leachman für H2), wie Kap. 4.
Stil wie die Grundlagen-Abbildungen G01 bis G09: Inter, Legende im Diagramm mit Rahmen, 175 dpi.

Ausgabe: Abbildungen/abb_GV01_entspannung_{CO2,CH4,H2}.png, Abbildungen/GV01_entspannung.json
Stand 15.12.2026
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
from CoolProp.CoolProp import PropsSI

ORDNER = Path(__file__).resolve().parent
sys.path.insert(0, str(ORDNER.parent / "Gasgrundlagen"))
import gasgrundlagen_bausteine as gb   # noqa: E402  (Stoffe, isenthalpe_entspannung, Sublimation/Schmelzen)

ABB = ORDNER / "Abbildungen"
ABB.mkdir(exist_ok=True)

P_START, T_START, P_ENDE = 210.0, 50.0, 30.0        # bar, °C, bar
P_LISTE = np.arange(P_START, P_ENDE - 0.1, -5.0)    # Linie im Abstand von 5 bar
P_MARKER = np.arange(P_START, P_ENDE - 0.1, -20.0)  # Rechenpunkte im Bild alle 20 bar
M_PUNKT_50000 = 50000 / 3600                        # Nm³/s, Normvolumenstrom der Auslegung

C_GAS, C_FLUE, C_SUP, C_FEST = "#CFE2F3", "#D9EAD3", "#FCE5CD", "#DCD8E8"
T_GAS, T_FLUE, T_SUP, T_FEST = "#164a73", "#007335", "#a3480b", "#3f3a6b"
NAVY, ROT, OCKER, GRAU = "#00304F", "#CA220E", "#B8862B", "#7F7F7F"
BOX = dict(boxstyle="round,pad=0.25", fc="white", ec="none", alpha=0.8)
de = lambda x, n=1: f"{x:.{n}f}".replace(".", ",").replace("-", "−")
komma = mticker.FuncFormatter(lambda v, _: f"{v:g}".replace(".", ","))

# Achsen und Isothermen je Gas
BEREICH = {
    "CO2": dict(T=(-100.0, 60.0), iso=(-10, 0, 10, 20, 31, 40, 50, 60), p_ph=2.5),
    "CH4": dict(T=(-180.0, 60.0), iso=(-120, -100, -80, -60, -40, -20, 0, 20, 40, 60), p_ph=0.1),
    "H2":  dict(T=(-255.0, 60.0), iso=(-200, -150, -100, -50, 0, 50), p_ph=0.1),
}
P_MIN_AX, P_MAX_AX = 0.1, 300.0


def saettigung(f, n=300):
    T = np.linspace(PropsSI("Ttriple", f) + 0.01, PropsSI("Tcrit", f) - 0.01, n)
    return (T - 273.15, np.array([PropsSI("P", "T", t, "Q", 0, f) for t in T]) / 1e5,
            np.array([PropsSI("H", "T", t, "Q", 0, f) for t in T]) / 1e3,
            np.array([PropsSI("H", "T", t, "Q", 1, f) for t in T]) / 1e3)


erg = {}
for k, (f, name, _) in gb.STOFFE.items():
    kw = gb.kennwerte(k)
    h0, zeilen = gb.isenthalpe_entspannung(k, P_START, T_START, P_LISTE)
    ende = zeilen[-1]
    eintritt = None
    for a, b in zip(zeilen[:-1], zeilen[1:]):
        if a["q"] is None and b["q"] is not None:
            eintritt = gb.eintritt_zweiphasig(k, P_START, T_START)
    rho_n = kw["rho_norm"]
    e = dict(name=name, h0=h0, T_ende=ende["T"], dT=ende["T"] - T_START, phase_ende=ende["phase"],
             q_ende=ende["q"], eintritt_zweiphasig=eintritt, zeilen=zeilen, kennwerte=kw,
             m_punkt_50000=M_PUNKT_50000 * rho_n)
    if ende["q"] is not None:          # nur CO2: Vorwärmung bis zur Taulinie bei 30 bar
        h_tau = PropsSI("H", "P", P_ENDE * 1e5, "Q", 1, f) / 1e3
        e["dh_bis_taulinie"] = h_tau - h0
        e["T_vor_drossel_fuer_taulinie"] = PropsSI("T", "P", P_START * 1e5, "H", h_tau * 1e3, f) - 273.15
        e["P_vorwaermung_50000_MW"] = e["m_punkt_50000"] * e["dh_bis_taulinie"] / 1e3
    erg[k] = e
    print(f"{name:<18} h = {h0:7.1f} kJ/kg, Ende {de(ende['T'])} °C ({ende['phase']}), ΔT = {ende['T'] - T_START:+.1f} K"
          + (f", Dampfanteil {de(ende['q'], 2)}" if ende["q"] is not None else ""))
    if "dh_bis_taulinie" in e:
        print(f"   Vorwärmung bis zur Taulinie bei {P_ENDE:.0f} bar: Δh = {de(e['dh_bis_taulinie'])} kJ/kg "
              f"(vor der Drossel {de(e['T_vor_drossel_fuer_taulinie'])} °C), bei 50.000 Nm³/h "
              f"{de(e['m_punkt_50000'])} kg/s -> {de(e['P_vorwaermung_50000_MW'], 2)} MW")

    # ---- Abbildung -----------------------------------------------------------------------------
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.0, 5.2))
    Tmin, Tmax = BEREICH[k]["T"]
    T_s, p_s, h_fl, h_da = saettigung(f)
    Tk, pk, Ttr, ptr = kw["T_krit"], kw["p_krit"], kw["T_tripel"], kw["p_tripel"]

    # links: Phasengebiete im p-T-Diagramm (logarithmische Druckachse)
    a1.add_patch(plt.Rectangle((Tk, pk), Tmax - Tk, P_MAX_AX - pk, fc=C_SUP, ec="none", zorder=0))
    gas = [(Tmax, P_MIN_AX), (Tmax, pk), (Tk, pk)] + list(zip(T_s[::-1], p_s[::-1]))
    if k == "CO2":                      # unterhalb des Tripelpunkts begrenzt die Sublimationslinie
        T_sub = np.linspace(Tmin + 273.15, Ttr + 273.15, 200)
        p_sub = gb.sublimation_bar(T_sub)
        gas += list(zip((T_sub - 273.15)[::-1], p_sub[::-1]))
        gas += [(Tmin, P_MIN_AX)] if p_sub[0] > P_MIN_AX else []
        T_sm = np.linspace(Ttr + 273.15, Ttr + 273.15 + 12, 200)
        p_sm = np.minimum(gb.schmelz_bar(T_sm), P_MAX_AX)
        flue = list(zip(T_s, p_s)) + [(Tk, P_MAX_AX)] + list(zip((T_sm - 273.15)[::-1], p_sm[::-1]))
        fest = [(Tmin, P_MIN_AX)] + list(zip(T_sub - 273.15, p_sub)) + list(zip(T_sm - 273.15, p_sm)) \
            + [(Tmin, P_MAX_AX)]
        a1.add_patch(plt.Polygon(fest, closed=True, fc=C_FEST, ec="none", zorder=0))
        a1.plot(T_sub - 273.15, p_sub, color="#333333", lw=1.6, zorder=2, label="Sublimations- und Schmelzlinie")
        a1.plot(T_sm - 273.15, p_sm, color="#333333", lw=1.6, zorder=2)
        a1.plot(Ttr, ptr, "o", color="#333333", ms=5, zorder=5)
        a1.annotate(f"Tripelpunkt\n{de(Ttr)} °C / {de(ptr, 2)} bar", (Ttr, ptr), textcoords="offset points",
                    xytext=(22, -28), fontsize=8.5, bbox=BOX, arrowprops=dict(arrowstyle="-", color="#555555", lw=0.7))
        a1.text(Tmin + 8, 3.0, "fest", fontsize=10, color=T_FEST, weight="bold", bbox=BOX)
    else:                               # CH4 und H2: Tripelpunkt liegt links vom Bild, Gebiet fest nicht gezeigt
        gas += [(T_s[0] - 50, p_s[0]), (T_s[0] - 50, P_MIN_AX)]
        flue = list(zip(T_s, p_s)) + [(Tk, P_MAX_AX), (T_s[0] - 50, P_MAX_AX), (T_s[0] - 50, p_s[0])]
    a1.add_patch(plt.Polygon(gas, closed=True, fc=C_GAS, ec="none", zorder=0))
    a1.add_patch(plt.Polygon(flue, closed=True, fc=C_FLUE, ec="none", zorder=0))
    a1.plot(T_s, p_s, color=NAVY, lw=2.0, zorder=2, label="Siedelinie")
    a1.plot(Tk, pk, "o", color=NAVY, ms=7, mec="white", mew=1.4, zorder=5)
    a1.annotate(f"kritischer Punkt\n{de(Tk)} °C / {de(pk)} bar", (Tk, pk), textcoords="offset points",
                xytext=(-112, 30) if k != "H2" else (14, 40), fontsize=8.5, bbox=BOX,
                arrowprops=dict(arrowstyle="-", color="#555555", lw=0.7))
    # Beschriftung der Gebiete
    lage = {"CO2": ((-38, 30), (-35, 1.5), (31.8, 225)), "CH4": ((-170, 25), (-60, 1.5), (-40, 170)),
            "H2": (None, (-150, 1.5), (-150, 170))}[k]
    if lage[0]:
        a1.text(*lage[0], "flüssig", fontsize=10, color=T_FLUE, weight="bold", bbox=BOX)
    a1.text(*lage[1], "gasförmig", fontsize=10, color=T_GAS, weight="bold", bbox=BOX)
    a1.text(*lage[2], "überkritisch", fontsize=9 if k == "CO2" else 10, color=T_SUP, weight="bold", bbox=BOX)
    # Weg der Drosselung (Eintritt in das Zweiphasengebiet als eigener Punkt, damit der Knick stimmt)
    Tz, pz = [z["T"] for z in zeilen], [z["p"] for z in zeilen]
    if eintritt:
        i = next(i for i, z in enumerate(zeilen) if z["q"] is not None)
        Tz.insert(i, eintritt[1]); pz.insert(i, eintritt[0])
    a1.plot(Tz, pz, "-", color=ROT, lw=2.2, zorder=4, label="Drosselung (h = konst.)")
    marker = [z for z in zeilen if any(abs(z["p"] - pm) < 1e-6 for pm in P_MARKER)]
    for ax, xs in ((a1, [z["T"] for z in marker]), (a2, [h0] * len(marker))):
        ein_ = [(x, z["p"]) for x, z in zip(xs, marker) if z["q"] is None]
        zw_ = [(x, z["p"]) for x, z in zip(xs, marker) if z["q"] is not None]
        ax.plot(*zip(*ein_), "s", color=ROT, ms=4.5, zorder=6, label="einphasig (alle 20 bar)")
        if zw_:
            ax.plot(*zip(*zw_), "o", mfc="white", mec=ROT, mew=1.4, ms=6, zorder=6, label="zweiphasig (alle 20 bar)")
    a1.set_yscale("log")
    a1.set(xlim=(Tmin, Tmax), ylim=(P_MIN_AX, P_MAX_AX), xlabel="Temperatur [°C]", ylabel="Druck [bar]",
           title=f"{name}: Drosselung im p-T-Diagramm")
    a1.yaxis.set_major_formatter(komma)
    a1.grid(alpha=0.25, which="major")
    a1.legend(loc="lower right", fontsize=8.5, framealpha=0.95)

    # rechts: p-h-Diagramm
    a2.plot(np.r_[h_fl, h_da[::-1]], np.r_[p_s, p_s[::-1]], color=NAVY, lw=2.0, zorder=3,
            label="Siede- und Taulinie")
    a2.plot(PropsSI("H", "T", Tk + 273.15, "P", pk * 1e5, f) / 1e3, pk, "o", color=NAVY, ms=7, mec="white",
            mew=1.4, zorder=5)
    p_iso = np.geomspace(BEREICH[k]["p_ph"], P_MAX_AX, 260)
    hx = [h_fl.min(), h_da.max(), h0]
    iso_lab = []
    P_LAB = P_MAX_AX / 1.3                          # Beschriftung oben, wo die Isothermen auseinanderliegen
    for i, T_i in enumerate(BEREICH[k]["iso"]):
        hh = []
        for p in p_iso:
            try:
                hh.append(PropsSI("H", "P", p * 1e5, "T", T_i + 273.15, f) / 1e3)
            except ValueError:
                hh.append(np.nan)
        hh = np.array(hh)
        hx.append(np.nanmax(hh))
        a2.plot(hh, p_iso, color=OCKER, lw=1.0, zorder=1, label="Isothermen (Zahlen in °C)" if i == 0 else None)
        iso_lab.append((PropsSI("H", "P", P_LAB * 1e5, "T", T_i + 273.15, f) / 1e3, T_i))
    a2.plot([h0, h0], [P_START, P_ENDE], "-", color=ROT, lw=2.2, zorder=4, label="Drosselung (h = konst.)")
    if "dh_bis_taulinie" in e:
        h_tau = h0 + e["dh_bis_taulinie"]
        a2.annotate("", (h_tau, P_ENDE), (h0, P_ENDE), arrowprops=dict(arrowstyle="->", color="#333333", lw=1.2),
                    zorder=6)
        a2.plot(h_tau, P_ENDE, "o", color="#333333", ms=4, zorder=6)
        a2.text((h0 + h_tau) / 2, P_ENDE * 0.80, f"Δh = {de(e['dh_bis_taulinie'], 0)} kJ/kg\nbis zur Taulinie",
                ha="center", va="top", fontsize=8.5, bbox=BOX, zorder=7)
    a2.set_yscale("log")
    a2.yaxis.set_major_formatter(komma)
    rand = 0.04 * (max(hx) - min(hx))
    letzte = -np.inf
    for h_l, T_i in iso_lab:                        # zu dicht liegende Beschriftungen auslassen
        if h_l - letzte >= 0.045 * (max(hx) - min(hx)):
            a2.text(h_l, P_LAB, f"{T_i:g}".replace("-", "−"), fontsize=7.5, color=OCKER, ha="center",
                    va="center", bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none"), zorder=2)
            letzte = h_l
    a2.set(xlim=(min(hx) - rand, max(hx) + rand), ylim=(BEREICH[k]["p_ph"], P_MAX_AX),
           xlabel="spezifische Enthalpie [kJ/kg]", ylabel="Druck [bar]",
           title=f"{name}: Drosselung im p-h-Diagramm")
    a2.grid(alpha=0.25, which="major")
    a2.legend(loc="best", fontsize=8.5, framealpha=0.95)
    fig.tight_layout()
    fig.savefig(ABB / f"abb_GV01_entspannung_{k}.png", dpi=175)
    plt.close(fig)
    print(f"   gespeichert: abb_GV01_entspannung_{k}.png")

json.dump(dict(stand="15.12.2026", p_start=P_START, T_start=T_START, p_ende=P_ENDE, gase=erg),
          open(ABB / "GV01_entspannung.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("gespeichert: GV01_entspannung.json")
