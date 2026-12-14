# Gasgrundlagen – CO₂ im Vergleich zu Erdgas und Wasserstoff

Grundlagenrechnungen für Kap. 3 der Masterarbeit (Stoffliche Grundlagen): Was heißt überkritisch, gibt es dort einen Phasenübergang, wie verhält sich CO₂ beim Drosseln und beim Verdichten, und braucht es mehr oder weniger Energie als Erdgas und Wasserstoff? Dazu das Phasendiagramm mit dem Betriebsbereich der Referenzanlage. Außerdem das Kavernenschema für Kap. 2.3 (`07`), das Blockfließbild der Obertageanlage für Kap. 2.6 (`08`) und der Säulenvergleich der drei Gase für Kap. 6.1 (`06`).

**Herkunft:** erste Untersuchung in der alten Quellenmatrix (`1_Quellen-_und_Wissensmatrix_alt.xlsx`, Blätter „Isenthalpe_Entspannung_Gase“ und „JT-Koeffi_Gase“). Dort wurden die Zustände einzeln mit CoolProp Online und dem NIST WebBook abgefragt. Hier rechnet Python dieselben Fälle mit CoolProp direkt.

**Regel:** Die Excel-Mappe `CO2_Gasgrundlagen_Rechenuebersicht.xlsx` wird von Hand gepflegt, kein Skript erzeugt sie (wie bei der Einspeicherung). Sie zeigt jeden Rechenschritt mit Formeln, die Stoffwerte kommen aus CoolProp. Eine Änderung an den Annahmen kommt deshalb an zwei Stellen: in `gasgrundlagen_bausteine.py` und in der Mappe (Blatt „Übersicht“).

## Ordner

```
Gasgrundlagen/
├── README.md
├── gasgrundlagen_bausteine.py   Annahmen mit Begründung (Kopf der Datei), Stoffe, Rechenbausteine
├── 01 … 09                      Skripte
├── CO2_Gasgrundlagen_Rechenuebersicht.xlsx
├── Daten/                       nist_webbook_jt.csv (NIST-Werte aus der alten Mappe)
└── Abbildungen/                 alle Abbildungen und Ergebnisdateien (G01 … G07 .json)
```

## Skripte

| Skript | Was es macht | Abbildungen |
|---|---|---|
| `01_phasendiagramm_co2.py` | Sauberes p-T-Diagramm von reinem CO₂ mit pseudokritischer Linie und Betriebsbereich der Referenzanlage (30–210 bar, 5–65 °C); Dichte über Druck auf sechs Isothermen; Enthalpie und c_p über der Temperatur auf Isobaren (pseudokritischer Übergang) | `abb_G01_phasendiagramm_co2.png` (mit Betriebsbereich, Kap. 4), `abb_G01_phasendiagramm_co2_grundlagen.png` (ohne, Kap. 2), `abb_G01_dichte_isothermen.png`, `abb_G01_pseudokritisch.png` |
| `02_phasendiagramm_rein_vs_gemisch.py` | Worst-Case-Gemisch mit Blasen- und Taulinie und kritischem Punkt, reines CO₂ nur als gestrichelte Siedelinie, ohne Betriebspunkte; Cricondenbar und Cricondentherm in der JSON | `abb_G02_phasendiagramm_rein_vs_gemisch.png` |
| `03_isenthalpe_entspannung.py` | Drosselung 210 bar / 50 °C → 10 bar für CO₂, CH₄, H₂; Weg von CO₂ im p-T-Diagramm | `abb_G03_drosselung_vergleich.png` |
| `04_isentrope_verdichtung.py` | Ideale Verdichtung 10 bar / 15 °C → 210 bar: Temperatur, Arbeit je kg und je Nm³; CO₂-Pumpe ab 91 bar; µ_S gegen µ_JT | `abb_G04_verdichtung_vergleich.png` |
| `05_jt_koeffizient.py` | µ_JT von CO₂ auf vier Isothermen, Vergleich der drei Gase bei 50 °C, Validierung gegen NIST (200 Punkte) | `abb_G05_jt_koeffizient.png` |
| `06_gassaeule_medienvergleich.py` | Ruhende Säule im Förderstrang für CO₂, CH₄, H₂ (Gebirge 10 °C + 0,03 K/m, 600 Schritte wie `kaverne_bausteine.gassaeule`): Druckverlauf in der Referenzkaverne (210 bar an der LCCS) und Kopfdruck über der LCCS-Teufe 600–1600 m; Kopfdruck auch bei leerer Kaverne (70 bar) in der JSON. Gleiche Werte wie Blatt „Medienvergleich“ in `Einspeicherung/Clean_CO2/CO2_Einspeicherpfad_Rechenuebersicht.xlsx` | `abb_G06_gassaeule_medienvergleich.png` |
| `07_kavernenschema.py` | Schema von Kaverne und Bohrung (Rohrtouren, Förderstrang, Packer, Sicherheitsventil, LCCS, Sumpf, Gebirgstemperatur) und Druckgrenzen über der Teufe (Gebirgsdruck mit 2.200 kg/m³ nach Q-003, 85-%-Grenze nach Q-038, Referenzkaverne). Fundstellen im Kopf des Skripts | `abb_G07_kavernenschema.png` |
| `08_obertageanlage_blockfliessbild.py` | Vereinfachtes Blockfließbild (Grundfließschema nach DIN EN ISO 10628-1, Q-076) der Obertageanlage eines Erdgas-Kavernenspeichers: Ein- und Ausspeicherpfad, Ausspeichern mit Verdichtung, Nieder- und Hochdruckbereich. Eigene Darstellung nach Q-036 (Blockfließbilder Epe) und Q-035 Folie 6/7, ohne Anlagenkennzeichen. Keine Rechnung, braucht nur matplotlib | `abb_G08_obertageanlage_blockfliessbild.png` |
| `09_hydratgrenze_co2.py` | Ausschnitt des p-T-Diagramms (−2 bis 40 °C, 0 bis 150 bar) mit Siedelinie, kritischem Punkt und der Hydratgrenze bei freiem Wasser nach `ausspeichergas.T_hydrat` (dieselbe Linie wie im Kavernenmodell). Quadrupelpunkte mit Literaturwerten Q1 = 273,1 K / 12,56 bar und Q2 = 283,0 K / 44,99 bar (Q-014 S. 11 nach Sloan und Koh 2008), Phasen an Q1 und Q2 in der Abbildung. Für Kap. 2 (Wasser, Hydratbildung und Korrosion). Weitere Quellen im Kopf des Skripts | `abb_G09_hydratgrenze.png` |

`02` braucht `Einspeicherung/Begleitstoffe_CO2/Grundlagen/gemisch_worstcase.py`, `06` und `07` brauchen `Kaverne/Grundlagen/kaverne_bausteine.py` (Referenzkaverne, Gebirgstemperatur, Gassäule), `09` braucht `Kaverne/Ausspeichergas/ausspeichergas.py` (Hydratgrenze `T_hydrat`). Die Ordner `Gasgrundlagen/`, `Einspeicherung/` und `Kaverne/` müssen deshalb nebeneinander liegen. Alle anderen Skripte brauchen nur `gasgrundlagen_bausteine.py`.

Reihenfolge ist egal, jedes Skript läuft für sich (wenige Sekunden, Python310 mit CoolProp 8.0.0).

## Abbildungsstil (Stand 14.12.2026)

- Einheiten an den Achsen in eckigen Klammern, z. B. `Druck [bar]`, `Teufe [m]`.
- Legenden in Kap. 2, 4 und 6 wie bisher (im Diagramm bzw. darunter), nur in Kap. 5 oberhalb.
- Abb. 2.4 (Blockfließbild) kommt aus `08_obertageanlage_blockfliessbild_svg.py` (SVG, braucht `rsvg-convert`); `08_obertageanlage_blockfliessbild.py` ist die ältere matplotlib-Fassung.
- Gerechnet mit CoolProp 8.0.0. Mit 8.1 verschiebt sich die Phasengrenze des Gemischs in `02` leicht (kritischer Punkt 27,9 °C / 82,0 bar statt 28,0 °C / 81,5 bar).

## Wichtigste Ergebnisse

- Kritischer Punkt 31,0 °C / 73,8 bar. Der Betriebsbereich der Referenzanlage (30–210 bar, 5–65 °C) schließt ihn ein, die Siedelinie läuft von 39,7 bar / 5 °C bis zum kritischen Punkt mitten durch.
- Überkritisch gibt es keinen Phasenwechsel, aber an der pseudokritischen Linie (91 bar: 40,5 °C) ändert sich die Dichte sehr stark: bei 91 bar von 669 kg/m³ (35 °C) auf 351 kg/m³ (45 °C).
- Drosselung 210 → 10 bar: CO₂ −90 K und ab 71 bar zweiphasig (58 % Dampf bei −40 °C), CH₄ −65 K einphasig, H₂ +8 K.
- µ_JT bei 50 °C: CO₂ im Gas ~0,9 K/bar, in dichter Phase (210 bar) nur 0,07 K/bar und damit kleiner als Erdgas (0,15 K/bar). H₂ −0,04 K/bar.
- Verdichtung bis 210 bar: CO₂ 220 kJ/kg, CH₄ 646 kJ/kg, H₂ 5.927 kJ/kg. Je Nm³ liegen alle drei nah beieinander (435 / 463 / 533 kJ/Nm³). Verdichten bis 91 bar, kühlen und pumpen: 158 kJ/kg, die Pumpe selbst nur 13 kJ/kg.
- CoolProp und NIST WebBook stimmen für µ_JT auf allen 200 Punkten im Rahmen der Rundung überein (gleiche Zustandsgleichung).
- Säule im Förderstrang, Referenzkaverne mit 210 bar an der LCCS: Kopfdruck CO₂ 107,6 bar, CH₄ 191,7 bar, H₂ 208,2 bar (Säulengewinn 102,4 / 18,3 / 1,8 bar). Bei 70 bar an der LCCS: 45,0 / 64,3 / 69,4 bar. Zwischen 600 und 1600 m LCCS-Teufe sinkt der Kopfdruck für CO₂ um 74,2 bar, für CH₄ um 13,5 bar, für H₂ um 1,4 bar.
- Gebirgsdruck an der LCCS (1200 m, 2.200 kg/m³): 259 bar, 85 % davon 220 bar. Die 210 bar der Referenzkaverne sind 81 % des Gebirgsdrucks. Gebirgstemperatur 46 °C an der LCCS, 52 °C in der Bezugsteufe 1405 m.
- Hydratgrenze bei freiem Wasser (`09`): Q1 ≈ 0 °C / 12,6 bar (Eis, Wasser, Hydrat, CO₂-Gas), Q2 ≈ 9,9 °C / 45,0 bar (Wasser, Hydrat, CO₂-Gas, CO₂ flüssig), Q2 liegt auf der Siedelinie (44,85 bar bei 9,85 °C). Darüber fast senkrecht, 10,9 °C bei 150 bar. Zwischen Q1 und Q2 liegt die Näherung rund 0,4 bis 0,5 K unter den Messdaten in Q-014 Bild 7.

Hinweis zur alten Mappe: im Diagramm „JT-Koeffi_Gase“ wurden die 20- und 30-°C-Werte über der Druckspalte der 50-°C-Daten aufgetragen. Wegen der zusätzlichen Siedepunkte (57,3 bzw. 72,1 bar) sind die Kurven dort um eine bis zwei Druckstufen verschoben. In `05` und in der neuen Mappe hat jede Isotherme ihren eigenen Druck.
