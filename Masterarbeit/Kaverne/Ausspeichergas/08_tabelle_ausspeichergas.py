# -*- coding: utf-8 -*-
"""
Schritt 08 - Tabelle der Zusammensetzung des Ausspeichergases für die Arbeit
============================================================================
Liest zusammensetzung_nach_kaverne.json (Schritt 06) und schreibt die LaTeX-Tabelle
tab:ausspeichergas-zusammensetzung (Kapitel 5, Ende Ausspeichergas, Grundlage des Ausspeicherpfads).
So stehen in der Arbeit genau die Zahlen, die Python rechnet.

Spalten: Übergabe (Worst-Case-Gemisch mit Spurenstoffen), Min-Fall, Max-Fall (Auslegung),
Max-Fall ab dem 2. Zyklus, jeweils Gemisch, erster Zyklus, 50.000 Nm³/h.
Hauptkomponenten in mol-% und Spurenstoffe in ppm-mol bezogen auf das trockene Gas,
Wasser in ppm-mol bezogen auf das feuchte Gas beim Verlassen der Kaverne.

Ausgabe: tab_ausspeichergas_zusammensetzung.tex in diesem Ordner, Konsole.
"""
import json
from pathlib import Path

ORDNER = Path(__file__).resolve().parent
d = json.load(open(ORDNER / "zusammensetzung_nach_kaverne.json", encoding="utf-8"))
F = d["faelle"]
FAELLE = ("gem_min", "gem_max", "gem_max_ab_2_zyklus")
C2PLUS = ("Ethane", "Propane", "n-Butane", "n-Pentane", "n-Hexane")
UEB = {"CO2": 95.0, "Nitrogen": 2.4, "Argon": 1.0, "Methane": 1.0, "C2+": 0.0, "Hydrogen": 0.5,
       "CarbonMonoxide": 0.1}                                     # mol-%, Tabelle tab:zusammensetzung
UEB_PPM = {"HydrogenSulfide": 0.5, "CarbonylSulfide": 14.5, "SulfurDioxide": 5.0, "Oxygen": 10.0,
           "NOx": 10.0, "Diesel (C10-C20)": 0.0, "Verdichteroel": 0.0, "Water": 30.0}   # tab:spurenstoffe

HAUPT = [("\\ce{CO2}", "CO2", "Übergabe"), ("\\ce{N2}", "Nitrogen", "Übergabe, Resterdgas"),
         ("\\ce{Ar}", "Argon", "Übergabe"), ("\\ce{CH4}", "Methane", "Übergabe, Resterdgas, mikrobiell"),
         ("\\ce{C2H6} und höhere", "C2+", "Resterdgas~\\cite{Q-140}"), ("\\ce{H2}", "Hydrogen", "Übergabe"),
         ("\\ce{CO}", "CarbonMonoxide", "Übergabe")]
SPUR = [("\\ce{H2S}", "HydrogenSulfide", "Übergabe, mikrobiell"), ("\\ce{COS}", "CarbonylSulfide", "Übergabe"),
        ("\\ce{SO2}", "SulfurDioxide", "Übergabe"), ("\\ce{O2}", "Oxygen", "Übergabe"),
        ("\\ce{NO_x}", "NOx", "Übergabe"), ("Diesel (C10 bis C20)", "Diesel (C10-C20)", "Blanket~\\cite{Q-089}"),
        ("Verdichteröl", "Verdichteroel", "Verdichter S2~\\cite{Q-089}")]


def wert(fall, key, basis):
    x = F[fall][basis]
    if key == "C2+":
        return sum(x.get(k, 0.0) for k in C2PLUS)
    return x.get(key, 0.0)


def zahl(v, n):
    if v == 0:
        return "--"
    return f"{v:.{n}f}".replace(".", "{,}")


zeilen = []
print("Zusammensetzung des Ausspeichergases (trocken; Wasser feucht):")
for name, key, herkunft in HAUPT:
    vals = [UEB[key]] + [wert(f, key, "trocken") * 100 for f in FAELLE]
    n = 3 if key in ("C2+",) else 2
    zeilen.append(f"    {name} & " + " & ".join(zahl(v, n) for v in vals) + f" & {herkunft} \\\\")
    print(f"  {key:<16}", [round(v, 4) for v in vals])
zeilen.append("    \\midrule")
zeilen.append("    \\multicolumn{6}{l}{\\textit{Spurenstoffe in ppm-mol, trocken}} \\\\")
for name, key, herkunft in SPUR:
    vals = [UEB_PPM[key]] + [wert(f, key, "trocken") * 1e6 for f in FAELLE]
    n = 2 if key in ("Diesel (C10-C20)", "Verdichteroel") else 1
    zeilen.append(f"    {name} & " + " & ".join(zahl(v, n) for v in vals) + f" & {herkunft} \\\\")
    print(f"  {key:<16}", [round(v, 3) for v in vals])
zeilen.append("    \\midrule")
vals = [UEB_PPM["Water"]] + [F[f]["feucht"]["Water"] * 1e6 for f in FAELLE]
zeilen.append("    \\ce{H2O} in ppm-mol, feucht & " + " & ".join(f"{v:,.0f}".replace(",", ".") for v in vals)
              + " & Sättigung in der Kaverne~\\cite{Q-124} \\\\")
print("  Water (feucht)  ", [round(v) for v in vals])

TEX = r"""% erzeugt von Kaverne/Ausspeichergas/08_tabelle_ausspeichergas.py aus zusammensetzung_nach_kaverne.json
\begin{table}[htb]
  \centering
  \caption{Zusammensetzung des Ausspeichergases mit dem \fremd{Worst-Case}-Gemisch als Grundgas im ersten Zyklus bei \SI{50000}{Nm^3/h}, Grundlage des Ausspeicherpfads}
  \label{tab:ausspeichergas-zusammensetzung}
  \small
  \setlength{\tabcolsep}{4pt}
  \begin{tabular}{>{\raggedright\arraybackslash}p{0.18\textwidth}rrrr>{\raggedright\arraybackslash}p{0.22\textwidth}}
    \toprule
    Komponente & Übergabe & Min-Fall & Max-Fall & \shortstack[r]{Max-Fall\\ab 2.~Zyklus} & Herkunft \\
    \midrule
    \multicolumn{6}{l}{\textit{Hauptkomponenten in mol-\%, trocken}} \\
""" + "\n".join(zeilen) + r"""
    \bottomrule
  \end{tabular}
  \par\smallskip
  \parbox{0.97\textwidth}{\footnotesize Trocken: bezogen auf das Gas ohne Wasser. Übergabe nach den Tabellen~\ref{tab:zusammensetzung} und~\ref{tab:spurenstoffe}, Einträge aus der Kaverne nach Tabelle~\ref{tab:eintraege}. Max-Fall ist der Auslegungsfall. --: kein Anteil.}
\end{table}
"""
(ORDNER / "tab_ausspeichergas_zusammensetzung.tex").write_text(TEX, encoding="utf-8")
print("gespeichert: tab_ausspeichergas_zusammensetzung.tex")
