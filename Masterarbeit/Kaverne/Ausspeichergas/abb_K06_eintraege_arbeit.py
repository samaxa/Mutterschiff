# -*- coding: utf-8 -*-
"""
Abbildung für die Arbeit (Anhang, fig:anhang-eintraege): Einträge in das Ausspeichergas je Quelle
================================================================================================
Liest zusammensetzung_nach_kaverne.json aus 06_zusammensetzung_nach_kaverne.py und zeichnet die
Einträge aller sechs Fälle auf logarithmischer Skala (erster Zyklus, 50.000 Nm³/h), im Stil der
übrigen Kapitel-5-Abbildungen, ohne Titel (der steht in der Bildunterschrift).
Fehlt ein Balken, tritt der Eintrag in diesem Fall nicht auf.
Ausgabe: abb_K06_eintraege.pdf in diesem Ordner (die PNG-Übersicht schreibt weiterhin Schritt 06).
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ORDNER = Path(__file__).resolve().parent
CM = 1 / 2.54
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.5, "axes.linewidth": 0.6,
                     "xtick.major.width": 0.6, "ytick.major.width": 0.6, "xtick.major.size": 2.5,
                     "ytick.major.size": 2.5, "legend.fontsize": 7})
FAELLE = (("rein_min", "#9DC3E6", "reines CO₂, Min-Fall"), ("rein_max", "#00304F", "reines CO₂, Max-Fall"),
          ("gem_min", "#F4B183", "Gemisch, Min-Fall"), ("gem_max", "#CA220E", "Gemisch, Max-Fall (Auslegung)"),
          ("gem_max_ohne_stillstand", "#7F0F05", "Gemisch, Max-Fall ohne Stillstand"),
          ("gem_max_ab_2_zyklus", "#A5A5A5", "Gemisch, Max-Fall ab dem 2. Zyklus"))
NAMEN = {"Wasser": "Wasser", "Resterdgas_CH4": "Resterdgas\nCH₄", "Resterdgas_C2plus": "Resterdgas\nC₂+",
         "Resterdgas_N2_CO2": "Resterdgas\nN₂, CO₂", "CH4_mikrobiell": "CH₄\nmikrobiell",
         "H2S_mikrobiell": "H₂S\nmikrobiell", "H2S_Uebergabe": "H₂S\nÜbergabe", "COS_Uebergabe": "COS\nÜbergabe",
         "SO2_Uebergabe": "SO₂\nÜbergabe", "O2_Uebergabe": "O₂\nÜbergabe", "NOx_Uebergabe": "NOₓ\nÜbergabe",
         "Diesel": "Diesel", "Verdichteroel": "Verdichter-\nöl"}


def zeichne(details):
    quellen = list(details["gem_max"]["ppm"].keys())
    x = np.arange(len(quellen))
    fig, ax = plt.subplots(figsize=(16.0 * CM, 8.2 * CM))
    fig.subplots_adjust(left=0.095, right=0.995, top=0.85, bottom=0.24)
    bw = 0.8 / len(FAELLE)
    for j, (fall, c, lab) in enumerate(FAELLE):
        y = [details[fall]["ppm"].get(q, 0.0) for q in quellen]
        y = [v if v > 0 else np.nan for v in y]           # kein Eintrag: kein Balken
        ax.bar(x + (j - (len(FAELLE) - 1) / 2) * bw, y, bw, color=c, label=lab, zorder=2)
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels([NAMEN.get(q, q).replace("\n", " ").replace("- ", "") for q in quellen],
                       rotation=35, ha="right", rotation_mode="anchor")
    ax.set(ylabel="Eintrag [ppm-mol]", ylim=(0.01, 2e4), xlim=(-0.6, len(quellen) - 0.4))
    ax.grid(axis="y", color="#E6E6E6", lw=0.5, zorder=0)
    ax.spines[["top", "right"]].set_visible(False)
    fig.legend(ncol=3, loc="upper center", frameon=False, bbox_to_anchor=(0.5, 1.0),
               handlelength=1.6, columnspacing=1.2, handletextpad=0.5)
    return fig


def main():
    details = json.load(open(ORDNER / "zusammensetzung_nach_kaverne.json", encoding="utf-8"))["details"]
    fig = zeichne(details)
    fig.savefig(ORDNER / "abb_K06_eintraege.pdf", dpi=300)
    plt.close(fig)
    print("gespeichert: abb_K06_eintraege.pdf")


if __name__ == "__main__":
    main()
