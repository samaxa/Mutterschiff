# -*- coding: utf-8 -*-
"""
Schritt 07 - Plausibilität des Resterdgases mit der öffentlichen DGMK-Studie 894 (Q-139)
=========================================================================================
Frage: Passt die angesetzte Menge Resterdgas (Q-089, Min-/Max-Fall aus Schritt 06) zu dem,
was die DGMK-Studie 894 für eine umgestellte Erdgaskaverne angibt?

Angaben aus Q-139 (DBI, DGMK-Forschungsbericht 894, 2026):
  S. 81      Beispielkaverne als Zylinder d = 40 m, h = 287 m; Restgas bei 140 bar rund
             260.000 m³ Erdgas (worst case), ca. 0,52 % des Gasvolumens von 50 Mio. m³;
             die H₂-Qualität sinkt um ca. 0,5 mol-%.
  S. 87      Tab. 15 Modellkaverne: 40 °C, MOP 140 bar, Mindestdruck 30 bar.
  S. 101     Tab. 22, umgestellte Erdgaskaverne: CH₄ ca. 0,5 bis 1 mol-% im Wasserstoff.

Zwei Wege, beide unabhängig vom Stoffmodell der Kaverne in dieser Arbeit:
  A  Molanteil übertragen. Dieselbe Stoffmenge Methan steht in derselben Kaverne einmal in
     Wasserstoff, einmal in CO₂. Bei gleichem Druck und gleicher Temperatur fasst die Kaverne
     n = ρ_n · V Mol Füllgas, also gilt
         x_CH4,CO2 = x_CH4,H2 · ρ_n,H2(p, T) / ρ_n,CO2(p, T)
     mit den molaren Dichten aus CoolProp (Leachman für H₂, Span-Wagner für CO₂) bei den
     Bedingungen der Modellkaverne (140 bar, 40 °C). Annahme: Das Methan ändert die Dichte der
     Füllung nicht merklich (Anteil < 1 mol-%), und die Restgasmenge hängt nicht vom Füllgas ab.
  B  Restgas je m³ Kavernenvolumen. Das Restgas sitzt in Hintersolungen, in der Kavernenkontur
     und gelöst in der Sumpfsole, seine Menge skaliert mit der Kaverne, nicht mit dem Füllgas.
     Q-139: 260.000 m³ (Normzustand) in einem Zylinder von 40 m × 287 m, verglichen mit der
     Stoffmenge Resterdgas aus Schritt 06 je m³ Volumen der Referenzkaverne dieser Arbeit.

Ausgabe: Konsole und plausibilitaet_resterdgas.json in diesem Ordner.
"""
import json
import math
from pathlib import Path

import CoolProp
from CoolProp.CoolProp import PropsSI

ORDNER = Path(__file__).resolve().parent
V_M_NORM = 22.414e-3          # m³/mol, ideales Gas im Normzustand (0 °C, 1,01325 bar)
V_KAVERNE = 650000.0          # m³, Referenzkaverne (kaverne_bausteine.TIEF.volumen)

# ---- Angaben Q-139 -------------------------------------------------------------------------
P_Q139, T_Q139 = 140e5, 40.0 + 273.15                 # Tab. 15, S. 87
X_CH4_H2 = (0.5, 1.0)                                 # mol-%, Tab. 22, S. 101
RESTGAS_Q139_NM3 = 260000.0                           # m³, S. 81 (worst case, 140 bar)
D_Q139, H_Q139 = 40.0, 287.0                          # m, S. 81

print(f"CoolProp {CoolProp.__version__}")
# ---- A) Molanteil über die molaren Dichten --------------------------------------------------
rho_h2 = PropsSI("Dmolar", "P", P_Q139, "T", T_Q139, "Hydrogen")    # mol/m³
rho_co2 = PropsSI("Dmolar", "P", P_Q139, "T", T_Q139, "CO2")        # mol/m³
faktor = rho_h2 / rho_co2
x_co2 = tuple(x * faktor for x in X_CH4_H2)
print(f"A) molare Dichte bei 140 bar, 40 °C: H₂ {rho_h2:,.0f} mol/m³, CO₂ {rho_co2:,.0f} mol/m³ "
      f"(Verhältnis CO₂/H₂ = {1 / faktor:.2f})")
print(f"   {X_CH4_H2[0]}–{X_CH4_H2[1]} mol-% CH₄ in H₂ entsprechen {x_co2[0]:.3f}–{x_co2[1]:.3f} mol-% in CO₂")

# ---- B) Restgas je m³ Kavernenvolumen -------------------------------------------------------
V_q139 = math.pi / 4 * D_Q139 ** 2 * H_Q139
n_q139 = RESTGAS_Q139_NM3 / V_M_NORM
print(f"B) Q-139: {RESTGAS_Q139_NM3:,.0f} m³ (Normzustand) = {n_q139 / 1e6:.1f} Mio. mol in "
      f"{V_q139:,.0f} m³ Kavernenvolumen = {n_q139 / V_q139:.1f} mol/m³")
details = json.load(open(ORDNER / "zusammensetzung_nach_kaverne.json", encoding="utf-8"))["details"]
diese = {}
for fall in ("gem_min", "gem_max"):
    d = details[fall]
    ppm_rest = sum(v for k, v in d["ppm"].items() if k.startswith("Resterdgas"))
    n_rest = ppm_rest * 1e-6 * d["n_tot"]
    diese[fall] = dict(ppm_resterdgas=ppm_rest, ppm_ch4=d["ppm"]["Resterdgas_CH4"],
                       mol_prozent_ch4=d["ppm"]["Resterdgas_CH4"] / 1e4, n_mol=n_rest,
                       mol_je_m3=n_rest / V_KAVERNE, nm3=n_rest * V_M_NORM)
    print(f"   diese Arbeit, {fall}: Resterdgas {ppm_rest:.0f} ppm-mol des Inhalts = {n_rest / 1e6:.1f} Mio. mol "
          f"= {n_rest * V_M_NORM:,.0f} m³ (Normzustand) in {V_KAVERNE:,.0f} m³ = {n_rest / V_KAVERNE:.1f} mol/m³; "
          f"davon CH₄ {d['ppm']['Resterdgas_CH4'] / 1e4:.3f} mol-%")

json.dump(dict(
    quelle="07_plausibilitaet_resterdgas.py", coolprop=CoolProp.__version__,
    q139=dict(p_bar=P_Q139 / 1e5, T_C=T_Q139 - 273.15, x_ch4_h2_mol_prozent=X_CH4_H2,
              restgas_nm3=RESTGAS_Q139_NM3, kaverne_d_m=D_Q139, kaverne_h_m=H_Q139, V_m3=V_q139,
              n_mol=n_q139, mol_je_m3=n_q139 / V_q139, seiten="S. 81, S. 87 Tab. 15, S. 101 Tab. 22"),
    weg_A=dict(rho_n_h2=rho_h2, rho_n_co2=rho_co2, verhaeltnis_co2_h2=1 / faktor,
               x_ch4_co2_mol_prozent=x_co2),
    weg_B=dict(V_kaverne_m3=V_KAVERNE, diese_arbeit=diese),
    hinweis="Normvolumen ideal (22,414 l/mol). Plausibilitätsprüfung der Größenordnung, kein Ersatz für Q-089."),
    open(ORDNER / "plausibilitaet_resterdgas.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("gespeichert: plausibilitaet_resterdgas.json")
