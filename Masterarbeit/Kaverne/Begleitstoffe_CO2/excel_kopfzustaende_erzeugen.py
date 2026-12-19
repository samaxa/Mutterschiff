# -*- coding: utf-8 -*-
"""
Rechenübersicht Kopfzustände (Excel): reines CO₂ gegen Worst-Case-Gemisch
=========================================================================
Schreibt CO2_Kopfzustaende_Rechenuebersicht.xlsx in diesen Ordner. Grundlage sind die
Ergebnisse von 10_kopfzustaende_gemisch.py und Reines_CO2/kopfpfad_fein.json; die
Strangprofile für K1 und K3 werden hier mit demselben Strangmodell
(kaverne_bausteine.strang_aufwaerts) neu gerechnet, damit die Rechnung Schritt für Schritt
in Excel nachvollziehbar ist. Die Druckschritte werden in Excel mit Formeln nachgerechnet:
    p(i+1) = p(i) - (ρ·g + f/D·ρ·v²/2)·Δz / 10⁵
Dichte, Temperatur und Dampfanteil kommen je Stützstelle aus CoolProp (Python).

Blätter: Übersicht, 01 Kopfpfad rein, 02 Kopfpfad Gemisch, 03 Strang K1, 04 Strang K3,
05 Phasengrenzen, Diagramme.
"""
import json
import sys
from pathlib import Path

import numpy as np
from CoolProp.CoolProp import PropsSI
from openpyxl import Workbook
from openpyxl.chart import Reference, ScatterChart, Series
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ORDNER = Path(__file__).resolve().parent
sys.path.insert(0, str(ORDNER.parent / "Grundlagen"))
import kaverne_bausteine as kb   # noqa: E402

RATE = "50.000 Nm³/h"
ST = "Stillstand 21,67 d (Q-028)"
ZIEL = ORDNER / "CO2_Kopfzustaende_Rechenuebersicht.xlsx"
STAND = "19.12.2026"

BLAU = "00304F"
F_TITEL = Font(name="Calibri", size=20, bold=True, color=BLAU)
F_UNTER = Font(name="Calibri", size=10, color="595959")
F_KOPF = Font(name="Calibri", size=11, bold=True, color=BLAU)
F_TH = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
F_TXT = Font(name="Calibri", size=10)
F_EIN = Font(name="Calibri", size=10, color="0000FF")      # Eingabewerte (blau)
F_LINK = Font(name="Calibri", size=10, color="0563C1", underline="single")
FILL_TH = PatternFill("solid", fgColor=BLAU)
FILL_HELL = PatternFill("solid", fgColor="FFF7EE")
DUENN = Border(bottom=Side(style="thin", color="BFBFBF"))


def kopfzeilen(ws, titel, code, spalten):
    ws["B1"], ws["B1"].font = titel, F_KOPF
    ws["B2"], ws["B2"].font = f"Code: Kaverne/Begleitstoffe_CO2/{code}", F_UNTER
    ws["B3"] = "← zur Übersicht"
    ws["B3"].hyperlink, ws["B3"].font = "#'Übersicht'!A1", F_LINK
    for j, s in enumerate(spalten):
        c = ws.cell(row=5, column=2 + j, value=s)
        c.font, c.fill = F_TH, FILL_TH
        c.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[get_column_letter(2 + j)].width = 13
    ws.row_dimensions[5].height = 30
    ws.column_dimensions["A"].width = 2


def zeilen(ws, start, daten, formate=None):
    for i, r in enumerate(daten):
        for j, v in enumerate(r):
            c = ws.cell(row=start + i, column=2 + j, value=v)
            c.font = F_TXT
            if formate and formate[j]:
                c.number_format = formate[j]


def strangprofil(med, x, n, h_unten=None):
    """Strangprofil (von der LCCS zum Kopf) für einen Zeitschritt des Kavernenzyklus."""
    prof, k = kb.strang_aufwaerts(med, kb.TIEF, x["p_lccs"], x["T"], abs(x["m_dot"]), n=n, h_unten=h_unten)
    rows = [tuple(r) for r in prof[::-1]]      # LCCS (z = 1200 m) zuerst
    return rows, k


def blatt_strang(wb, name, titel, faelle):
    """Strangprofil je Fall mit Excel-Nachrechnung des Drucks."""
    ws = wb.create_sheet(name)
    kopfzeilen(ws, titel, "excel_kopfzustaende_erzeugen.py", [])
    ws["B4"] = ("Je Fall: Eingaben (blau), dann je Stützstelle z, p, T, ρ, v, Dampfanteil aus Python (CoolProp) und "
                "die Nachrechnung des Drucks mit Formeln: Δp = (ρ·g + f/D·ρ·v²/2)·Δz/10⁵.")
    ws["B4"].font = F_TXT
    spalte = 2
    for fall, (rows, k, x, n) in faelle.items():
        c0 = spalte
        ws.cell(row=6, column=c0, value=fall).font = F_KOPF
        ein = [("g [m/s²]", kb.G), ("D [m]", kb.D_STRANG), ("f (Darcy) [-]", kb.F_DARCY),
               ("A [m²]", kb.A_STRANG), ("Δz [m]", kb.TIEF.z_lccs / n), ("ṁ [kg/s]", abs(x["m_dot"])),
               ("p_LCCS [bar]", x["p_lccs"]), ("T Kaverne [°C]", x["T"]), ("Stützstellen n", n)]
        for i, (lab, val) in enumerate(ein):
            ws.cell(row=7 + i, column=c0, value=lab).font = F_TXT
            c = ws.cell(row=7 + i, column=c0 + 1, value=float(val))
            c.font, c.number_format = F_EIN, "0.0000"
        ref = {lab.split()[0]: f"${get_column_letter(c0 + 1)}${7 + i}" for i, (lab, _) in enumerate(ein)}
        kopf = ["z [m]", "p Python [bar]", "T [°C]", "ρ [kg/m³]", "v [m/s]", "Dampfanteil [-]",
                "Δp Schwere [bar]", "Δp Reibung [bar]", "p nachgerechnet [bar]", "Abweichung [bar]"]
        r0 = 18
        for j, s in enumerate(kopf):
            c = ws.cell(row=r0, column=c0 + j, value=s)
            c.font, c.fill = F_TH, FILL_TH
            c.alignment = Alignment(wrap_text=True)
            ws.column_dimensions[get_column_letter(c0 + j)].width = 11
        for i, (z, p, T, rho, v, q) in enumerate(rows):
            r = r0 + 1 + i
            L = lambda j: f"{get_column_letter(c0 + j)}{r}"   # noqa: E731
            vals = [z, p, T, rho, v, (None if q is None else float(q))]
            for j, val in enumerate(vals):
                c = ws.cell(row=r, column=c0 + j, value=None if val is None else float(val))
                c.font, c.number_format = F_TXT, "0.000"
            ws.cell(row=r, column=c0 + 6, value=f"={L(3)}*{ref['g']}*{ref['Δz']}/1E5").number_format = "0.0000"
            ws.cell(row=r, column=c0 + 7,
                    value=f"={ref['f']}/{ref['D']}*{L(3)}*{L(4)}^2/2*{ref['Δz']}/1E5").number_format = "0.0000"
            if i == 0:
                ws.cell(row=r, column=c0 + 8, value=f"={ref['p_LCCS']}").number_format = "0.000"
            else:
                P = lambda j: f"{get_column_letter(c0 + j)}{r - 1}"   # noqa: E731
                ws.cell(row=r, column=c0 + 8, value=f"={P(8)}-{P(6)}-{P(7)}").number_format = "0.000"
            ws.cell(row=r, column=c0 + 9, value=f"={L(8)}-{L(1)}").number_format = "0.0000"
        r_end = r0 + len(rows)
        ws.cell(row=16, column=c0, value="Kopf aus Python:").font = F_TXT
        ws.cell(row=16, column=c0 + 1, value=f"={get_column_letter(c0 + 1)}{r_end}").number_format = "0.00"
        ws.cell(row=16, column=c0 + 2, value="bar, Excel:").font = F_TXT
        ws.cell(row=16, column=c0 + 3, value=f"={get_column_letter(c0 + 8)}{r_end}").number_format = "0.00"
        ws.cell(row=16, column=c0 + 4, value="bar").font = F_TXT
        spalte += len(kopf) + 1
    ws.freeze_panes = "B19"
    return ws


def main():
    V = json.load(open(ORDNER / "kopfzustaende_rein_vs_gemisch.json", encoding="utf-8"))
    cache = json.load(open(ORDNER / "kopfpfad_gemisch.json", encoding="utf-8"))
    gem = sorted((r for r in cache.values() if r is not None), key=lambda r: r["i"])
    rein = json.load(open(kb.ORDNER_REIN / "kopfpfad_fein.json", encoding="utf-8"))[RATE]
    Z_g = json.load(open(ORDNER / "kavernenzyklus.json", encoding="utf-8"))["zyklen"][f"S2|{RATE}|{ST}"]["verlauf"]
    Z_r = json.load(open(kb.ORDNER_REIN / "kavernenzyklus.json", encoding="utf-8"))["zyklen"][f"S2|{RATE}|{ST}"]["verlauf"]
    vl_g = [x for x in Z_g if x["art"] == "aus" and x["m_dot"] < 0]
    vl_r = [x for x in Z_r if x["art"] == "aus" and x["m_dot"] < 0]
    K_r, K_g = V["K"]["rein"], V["K"]["gemisch"]

    def zyklus_r(k):
        return min(vl_r, key=lambda x: abs(x["t"] - k["t"]))

    wb = Workbook()
    ws = wb.active
    ws.title = "Übersicht"
    ws.column_dimensions["A"].width = 2
    for col, w in zip("BCDEFGHIJ", (34, 15, 15, 15, 15, 15, 15, 15, 15)):
        ws.column_dimensions[col].width = w
    ws["B1"], ws["B1"].font = "CO₂-Zwischenspeicherung in Salzkavernen – Kopfzustände beim Ausspeichern", F_TITEL
    ws["B2"], ws["B2"].font = ("Rechenübersicht Kopfzustände · Masterarbeit Sarah Maxara · TH Köln / Uniper", F_UNTER)
    ws["B3"], ws["B3"].font = f"Stand: {STAND} · Code: Kaverne/Begleitstoffe_CO2/10_kopfzustaende_gemisch.py", F_UNTER
    ws["B5"], ws["B5"].font = "Worum geht es?", F_KOPF
    ws["B6"] = ("Die Mappe stellt die Kopfzustände K1 bis K4 beim Ausspeichern für reines CO₂ und für das trockene "
                "Worst-Case-Gemisch gegenüber. Beide sind mit demselben Strangmodell gerechnet (adiabat, homogen, "
                "Reibung nach Darcy) und mit CoolProp 8.0.0 als Stoffmodell. Die Blätter 03 und 04 zeigen die Rechnung "
                "im Strang Schritt für Schritt.")
    ws["B6"].alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells("B6:I8")
    ws["B6"].font = F_TXT

    ws["B10"], ws["B10"].font = "Annahmen", F_KOPF
    ann = [("Zyklus", f"S2, {RATE}, {ST}, Ausspeichern von 210 auf 70 bar an der LCCS"),
           ("Kaverne", f"{kb.TIEF.name}, Volumen {kb.TIEF.volumen:,.0f} m³".replace(",", ".")),
           ("Förderstrang", f"Innendurchmesser {kb.D_STRANG:.4f} m, Länge {kb.TIEF.z_lccs:.0f} m, f = {kb.F_DARCY}"),
           ("Stoffmodell", "CoolProp 8.0.0, HEOS; Gemisch: Mehrfluid-Modell (GERG-2008/Gernert)"),
           ("Gemisch (mol-%)", ", ".join(f"{k} {v:g}" for k, v in V["gemisch_zusammensetzung"].items())),
           ("Stützstellen Gemisch", f"einphasiger Strang n = {V['n_einphasig']}, zweiphasig n = {V['n_zweiphasig']}, "
                                    f"jeder {V['stride']}. Zeitschritt, um den kältesten Kopf jeder 2."),
           ("K-Definition", "K1 volle Kaverne; K2 letzter einphasiger Zeitschritt mit ≥ 3 bar Abstand zur "
                            "Phasengrenze; K3 kältester zweiphasiger Kopf; K4 Ende des Ausspeicherns"),
           ("Nicht abgebildet", "Wasser und Spurenstoffe, Einträge aus der Kaverne, Schlupf, Wärmeübergang im Strang")]
    for i, (a, b) in enumerate(ann):
        ws.cell(row=11 + i, column=2, value=a).font = Font(name="Calibri", size=10, bold=True)
        c = ws.cell(row=11 + i, column=3, value=b)
        c.font = F_TXT
        ws.merge_cells(start_row=11 + i, start_column=3, end_row=11 + i, end_column=9)

    r0 = 21
    ws.cell(row=r0 - 1, column=2, value="Ergebnis: Kopfzustände K1 bis K4 bei 50.000 Nm³/h").font = F_KOPF
    kopf = ["Größe", "K1 rein", "K1 Gemisch", "K2 rein", "K2 Gemisch", "K3 rein", "K3 Gemisch", "K4 rein", "K4 Gemisch"]
    for j, s in enumerate(kopf):
        c = ws.cell(row=r0, column=2 + j, value=s)
        c.font, c.fill = F_TH, FILL_TH
    groessen = [("Zeitpunkt [d]", "t", "0.0"), ("Druck an der LCCS [bar]", "p_lccs", "0.0"),
                ("Druck am Kopf [bar]", "p", "0.0"), ("Temperatur am Kopf [°C]", "T", "0.0"),
                ("Dampfanteil am Kopf [-]", "q", "0.00"), ("Abstand zur Phasengrenze [bar]", "abstand", "0.0")]
    for i, (lab, key, fmt) in enumerate(groessen):
        r = r0 + 1 + i
        ws.cell(row=r, column=2, value=lab).font = F_TXT
        for j, n in enumerate(("K1", "K2", "K3", "K4")):
            for m, K in enumerate((K_r, K_g)):
                v = K[n].get(key)
                c = ws.cell(row=r, column=3 + 2 * j + m, value=None if v is None else float(v))
                c.number_format, c.font = fmt, F_TXT
                if m == 1:
                    c.fill = FILL_HELL
    r = r0 + 1 + len(groessen)
    ws.cell(row=r, column=2, value="Differenz Kopfdruck Gemisch − rein [bar]").font = Font(name="Calibri", size=10, bold=True)
    ws.cell(row=r + 1, column=2, value="Differenz Kopftemperatur Gemisch − rein [K]").font = Font(name="Calibri", size=10, bold=True)
    for j in range(4):
        cr, cg = get_column_letter(3 + 2 * j), get_column_letter(4 + 2 * j)
        ws.cell(row=r, column=4 + 2 * j, value=f"={cg}{r0 + 3}-{cr}{r0 + 3}").number_format = "+0.0;-0.0"
        ws.cell(row=r + 1, column=4 + 2 * j, value=f"={cg}{r0 + 4}-{cr}{r0 + 4}").number_format = "+0.0;-0.0"

    r += 3
    zw = V["strang_zweiphasig_ab_p_lccs"]
    ws.cell(row=r, column=2, value="Strang zweiphasig ab Druck an der LCCS [bar]").font = F_TXT
    ws.cell(row=r, column=3, value=float(zw["rein"])).number_format = "0.0"
    ws.cell(row=r, column=4, value=float(zw["gemisch"])).number_format = "0.0"
    ws.cell(row=r, column=5, value=f"=D{r}-C{r}").number_format = "+0.0;-0.0"
    ws.cell(row=r, column=6, value="(rein | Gemisch | Differenz)").font = F_UNTER
    pr = V["pruefung_stuetzstellen"]
    if pr.get("fein"):
        r += 1
        ws.cell(row=r, column=2, value=f"Prüfung Stützstellen (Zeitschritt {pr['zeitschritt']}): Kopf [bar / °C]").font = F_TXT
        ws.cell(row=r, column=3, value=f"n = {pr['n_grob']}").font = F_TXT
        ws.cell(row=r, column=4, value=float(pr["grob"]["p"])).number_format = "0.00"
        ws.cell(row=r, column=5, value=float(pr["grob"]["T"])).number_format = "0.00"
        ws.cell(row=r, column=6, value=f"n = {pr['n_fein']}").font = F_TXT
        ws.cell(row=r, column=7, value=float(pr["fein"]["p"])).number_format = "0.00"
        ws.cell(row=r, column=8, value=float(pr["fein"]["T"])).number_format = "0.00"
    hu = V["huelle"]
    r += 2
    ws.cell(row=r, column=2, value="Phasenhüllkurve Gemisch").font = F_KOPF
    for i, (lab, key) in enumerate((("kritischer Punkt", "krit"), ("Cricondenbar", "cricondenbar"),
                                    ("Cricondentherm", "cricondentherm"))):
        ws.cell(row=r + 1 + i, column=2, value=f"{lab} [°C | bar]").font = F_TXT
        ws.cell(row=r + 1 + i, column=3, value=float(hu[key][0])).number_format = "0.00"
        ws.cell(row=r + 1 + i, column=4, value=float(hu[key][1])).number_format = "0.00"
    r += 5
    ws.cell(row=r, column=2, value="Inhalt").font = F_KOPF
    inhalt = [("01 Kopfpfad rein", "Kopf je Zeitschritt (0,2 d), reines CO₂"),
              ("02 Kopfpfad Gemisch", "Kopf je gerechnetem Zeitschritt, Gemisch, mit Abstand zur Hüllkurve"),
              ("03 Strang K1", "Strangprofil K1 rein und Gemisch, Druck in Excel nachgerechnet"),
              ("04 Strang K3", "Strangprofil K3 (zweiphasig) rein und Gemisch, Druck in Excel nachgerechnet"),
              ("05 Phasengrenzen", "Siedelinie CO₂, Blasen- und Taulinie des Gemischs"),
              ("Diagramme", "Kopfzustände im p-T-Diagramm und Kopftemperatur über die Zeit")]
    for i, (blatt, txt) in enumerate(inhalt):
        c = ws.cell(row=r + 1 + i, column=2, value=f"→ {blatt}")
        c.hyperlink, c.font = f"#'{blatt}'!A1", F_LINK
        ws.cell(row=r + 1 + i, column=3, value=txt).font = F_TXT

    # 01 / 02 Kopfpfade
    w1 = wb.create_sheet("01 Kopfpfad rein")
    kopfzeilen(w1, "Kopfpfad beim Ausspeichern, reines CO₂ (50.000 Nm³/h)", "../Reines_CO2/kopfpfad_fein.json",
               ["t [d]", "p LCCS [bar]", "T Kaverne [°C]", "p Kopf [bar]", "T Kopf [°C]", "Dampfanteil [-]",
                "Strang zweiphasig"])
    zeilen(w1, 6, [(x["t"], x["p_lccs"], x["T_kav"], x["p"], x["T"], x["q"], "ja" if x["strang_2ph"] else "nein")
                   for x in rein], ["0.0", "0.00", "0.00", "0.00", "0.00", "0.000", None])
    w1.freeze_panes = "B6"
    w2 = wb.create_sheet("02 Kopfpfad Gemisch")
    kopfzeilen(w2, "Kopfpfad beim Ausspeichern, Worst-Case-Gemisch (50.000 Nm³/h)", "kopfpfad_gemisch.json",
               ["Zeitschritt", "t [d]", "p LCCS [bar]", "T Kaverne [°C]", "ṁ [kg/s]", "p Kopf [bar]", "T Kopf [°C]",
                "Dampfanteil [-]", "Kopf in Hüllkurve", "ρ Kopf [kg/m³]", "Strang zweiphasig", "v max [m/s]",
                "Stützstellen n", "Abstand Hüllkurve [bar]"])
    zeilen(w2, 6, [(x["i"], x["t"], x["p_lccs"], x["T_kav"], x["m_dot"], x["p"], x["T"], x["q"],
                    "ja" if x["in_huelle"] else "nein", x["rho"], "ja" if x["strang_2ph"] else "nein", x["v_max"],
                    x["n"], x["abstand"]) for x in gem],
           [None, "0.0", "0.00", "0.00", "0.00", "0.00", "0.00", "0.000", None, "0.0", None, "0.00", None, "0.00"])
    w2.freeze_panes = "B6"

    # 03 / 04 Strangprofile
    med_g = kb.gemisch()
    faelle1, faelle3 = {}, {}
    for n_k, faelle in (("K1", faelle1), ("K3", faelle3)):
        xr = zyklus_r(K_r[n_k])
        h_u = kb.h_dampf(kb.REIN, xr["p_lccs"]) if xr.get("q") is not None else None
        rows, k = strangprofil(kb.REIN, xr, 300, h_u)
        faelle[f"{n_k} reines CO₂"] = (rows, k, xr, 300)
        xg = vl_g[K_g[n_k]["i"]]
        n_g = int(K_g[n_k]["n"])
        rows, k = strangprofil(med_g, xg, n_g)
        faelle[f"{n_k} Gemisch"] = (rows, k, xg, n_g)
        print(f"{n_k}: rein Kopf {faelle[f'{n_k} reines CO₂'][1]['p']:.2f} bar (JSON {K_r[n_k]['p']:.2f}), "
              f"Gemisch Kopf {k['p']:.2f} bar (JSON {K_g[n_k]['p']:.2f})")
    blatt_strang(wb, "03 Strang K1", "Strangprofil K1 (volle Kaverne): Rechnung Schritt für Schritt", faelle1)
    blatt_strang(wb, "04 Strang K3", "Strangprofil K3 (kältester zweiphasiger Kopf): Rechnung Schritt für Schritt",
                 faelle3)

    # 05 Phasengrenzen
    w5 = wb.create_sheet("05 Phasengrenzen")
    kopfzeilen(w5, "Phasengrenzen: Siedelinie CO₂, Blasen- und Taulinie des Gemischs", "../Grundlagen/kaverne_bausteine.py",
               ["T Siedelinie [°C]", "p Siedelinie [bar]", "", "T Blasenlinie [°C]", "p Blasenlinie [bar]", "",
                "T Taulinie [°C]", "p Taulinie [bar]"])
    T_k = PropsSI("Tcrit", "CO2") - 273.15
    Ts = np.linspace(-5, T_k - 0.005, 120)
    sl = [(float(t), PropsSI("P", "T", t + 273.15, "Q", 0, "CO2") / 1e5) for t in Ts]
    pg = med_g.stoff.pg
    bl = [(float(t), float(p)) for t, p in zip(pg["T_blase"], pg["p_blase"]) if -5 <= t <= 50]
    tl = [(float(t), float(p)) for t, p in zip(pg["T_tau"], pg["p_tau"]) if -5 <= t <= 50]
    zeilen(w5, 6, sl, ["0.00", "0.00"])
    for i, (t, p) in enumerate(bl):
        w5.cell(row=6 + i, column=5, value=t).number_format = "0.00"
        w5.cell(row=6 + i, column=6, value=p).number_format = "0.00"
    for i, (t, p) in enumerate(tl):
        w5.cell(row=6 + i, column=8, value=t).number_format = "0.00"
        w5.cell(row=6 + i, column=9, value=p).number_format = "0.00"

    # Diagramme
    wd = wb.create_sheet("Diagramme")
    kopfzeilen(wd, "Diagramme: Kopfzustände reines CO₂ gegen Gemisch", "abb_K10_kopfzustaende.py", [])
    ch = ScatterChart()
    ch.title, ch.style, ch.height, ch.width = "Zustand am Kopf beim Ausspeichern", 13, 11, 18
    ch.x_axis.title, ch.y_axis.title = "Temperatur am Kopf [°C]", "Druck am Kopf [bar]"
    ch.x_axis.scaling.min, ch.x_axis.scaling.max = 0, 45
    ch.y_axis.scaling.min, ch.y_axis.scaling.max = 30, 135

    def serie(ws_, cx, cy, n0, n1, titel, farbe, breite=1.75, strich=None):
        s = Series(Reference(ws_, min_col=cy, min_row=n0, max_row=n1), Reference(ws_, min_col=cx, min_row=n0, max_row=n1),
                   title=titel)
        s.marker.symbol = "none"
        s.graphicalProperties.line.solidFill = farbe
        s.graphicalProperties.line.width = int(breite * 12700)
        if strich:
            s.graphicalProperties.line.dashStyle = strich
        s.smooth = False
        return s
    ch.series.append(serie(w1, 6, 5, 6, 5 + len(rein), "Kopf, reines CO₂", "0B2A4A"))
    ch.series.append(serie(w2, 8, 7, 6, 5 + len(gem), "Kopf, Gemisch", "B35A00"))
    ch.series.append(serie(w5, 2, 3, 6, 5 + len(sl), "Siedelinie CO₂", "9AA7B4", 2.5))
    ch.series.append(serie(w5, 5, 6, 6, 5 + len(bl), "Blasenlinie Gemisch", "D9A066"))
    ch.series.append(serie(w5, 8, 9, 6, 5 + len(tl), "Taulinie Gemisch", "D9A066", 1.5, "sysDot"))
    ch.x_axis.delete = ch.y_axis.delete = False
    ch.legend.position = "b"
    wd.add_chart(ch, "B5")
    ch2 = ScatterChart()
    ch2.title, ch2.style, ch2.height, ch2.width = "Temperatur am Kopf über die Zeit", 13, 9, 18
    ch2.x_axis.title, ch2.y_axis.title = "Zeit seit Beginn des Ausspeicherns [d]", "Temperatur am Kopf [°C]"
    ch2.series.append(serie(w1, 2, 6, 6, 5 + len(rein), "reines CO₂", "0B2A4A"))
    ch2.series.append(serie(w2, 3, 8, 6, 5 + len(gem), "Gemisch", "B35A00"))
    ch2.x_axis.delete = ch2.y_axis.delete = False
    ch2.legend.position = "b"
    wd.add_chart(ch2, "B29")

    wb.save(ZIEL)
    print("gespeichert:", ZIEL.name)


if __name__ == "__main__":
    main()
