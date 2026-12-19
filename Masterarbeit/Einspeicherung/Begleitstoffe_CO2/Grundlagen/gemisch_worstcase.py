# -*- coding: utf-8 -*-
"""
Worst-Case-Gemisch Anlieferung - Stoffdaten-Definition für CoolProp
============================================================================
Vorschlag Worst-Case-Gemisch an der Netzübergabe (Tabelle "Vorschlag
Worst-Case-Gemisch Anlieferung"):

  Komponente   mol-%   Beleg
  CO2          95,0    DIN EN 18397 / ISO 27913
  N2            2,4    Grenzwert Porthos und Aramis
  Ar            1,0    Restgröße bis 5 mol-% (DIN EN 18397), eigene Annahme
  CH4           1,0    Grenzwert Porthos und Aramis
  H2            0,5    DIN EN 18397 / DVGW C 260
  CO            0,1    DIN EN 18397 (1000 ppm)
  Σ Begleitst.  5,0    = Grenze DIN EN 18397

Diese Datei ist das "Stoffdatenblatt" des Gemischs: alle weiteren Skripte
(Phasendiagramm, später Verdichtung/Pumpe/Kaverne mit Gemisch) importieren
von hier, damit die Zusammensetzung nur an EINER Stelle steht.

CoolProp und Gemische
  Reinstoffe rechnet man mit PropsSI("D", "P", p, "T", T, "CO2").
  Für Gemische nimmt man besser die AbstractState-Schnittstelle:
      AS = AbstractState("HEOS", "CO2&Nitrogen&Argon&...")
      AS.set_mole_fractions([0.95, 0.024, ...])
      AS.update(PT_INPUTS, p, T)      -> danach AS.rhomass(), AS.hmass(), ...
  HEOS = Helmholtz-Gleichungen der Reinstoffe (für CO2 Span-Wagner) plus
  Mischungsregel nach Kunz & Wagner (GERG-2008).

  Wechselwirkungsparameter (Binärpaare mit CO2), in CoolProp hinterlegt:
    CO2-N2, CO2-Ar, CO2-CH4 : GERG-2008 inkl. Departure-Funktion (F = 1)
    CO2-H2, CO2-CO          : nur angepasste Mischungsregel (F = 0),
                              also etwas ungenauer - bei 0,5 % H2 und
                              0,1 % CO für den Worst-Case vertretbar.

  Die Zustandsgleichung kennt keine feste Phase (Trockeneis). Unterhalb
  des Tripelpunkts von reinem CO2 (-56,6 °C) werden deshalb keine
  Gemischwerte ausgewertet.

Direkt ausführen gibt die Zusammensetzung und die Kennwerte des Gemischs aus:
    python gemisch_worstcase.py
"""
from functools import lru_cache

import numpy as np
import CoolProp.CoolProp as CP

# ---- 1) Zusammensetzung -----------------------------------------------------
# (Anzeigename, CoolProp-Name, mol-%, Beleg)
ZUSAMMENSETZUNG = [
    ("CO₂", "CO2",            95.0, "DIN EN 18397 / ISO 27913"),
    ("N₂",  "Nitrogen",        2.4, "Grenzwert Porthos (Q-096) und Aramis (Q-094)"),
    ("Ar",  "Argon",           1.0, "Restgröße bis 5 mol-% (DIN EN 18397), eigene Annahme"),
    ("CH₄", "Methane",         1.0, "Grenzwert Porthos (Q-096) und Aramis (Q-094)"),
    ("H₂",  "Hydrogen",        0.5, "DIN EN 18397 / DVGW C 260"),
    ("CO",  "CarbonMonoxide",  0.1, "DIN EN 18397 (1000 ppm)"),
]

KOMPONENTEN = [k[1] for k in ZUSAMMENSETZUNG]
MOLANTEILE = [k[2] / 100.0 for k in ZUSAMMENSETZUNG]      # mol-% -> Molanteil
FLUID_STRING = "&".join(KOMPONENTEN)                        # "CO2&Nitrogen&..."

assert abs(sum(MOLANTEILE) - 1.0) < 1e-9, "Molanteile ergeben nicht 100 %"

# Tripelpunkt von reinem CO2: Untergrenze für die Gemischauswertung (s.o.)
T_TRIPEL_CO2 = CP.PropsSI("Ttriple", "CO2")


def gemisch():
    """Neuer AbstractState mit der Worst-Case-Zusammensetzung."""
    AS = CP.AbstractState("HEOS", FLUID_STRING)
    AS.set_mole_fractions(MOLANTEILE)
    return AS


def pt_zustand(p_bar, T_C, AS=None):
    """PT-Flash des Gemischs mit Kontrolle der Dichtelösung. Gibt den AbstractState zurück.

    Hintergrund: Der freie PT-Flash von CoolProp 8.0.0 liefert für dieses
    Gemisch vereinzelt eine unphysikalische Lösung im Gasgebiet, z. B. bei
    1,01325 bar / 0 °C eine Dichte von 474 statt 1,93 kg/m3 mit einer
    Enthalpie von -53.000 kJ/kg (gefunden bei -2,5 bis 5 °C und 1 bis 25 bar).
    Die Zustandsgleichung hat dort eine zweite, rein mathematische Lösung.

    Deshalb entscheidet innerhalb des Temperaturbereichs des Zweiphasengebiets
    die berechnete Phasengrenze, welche Lösung gilt:
      p < Taudruck   -> Gasphase vorgeben
      p > Blasendruck -> Flüssigphase vorgeben
      dazwischen     -> freier Flash (zweiphasig, liefert Dampfanteil Q)
    Oberhalb der Cricondentherm (einphasig) gilt der freie Flash, danach
    eine Plausibilitätsprüfung der Enthalpie.
    """
    AS = AS or gemisch()
    p, T = p_bar * 1e5, T_C + 273.15
    T_ct = phasengrenze()["cricondentherm"][0]
    vorgabe = None
    if T_C <= T_ct:
        p_tau, p_bl = taudruck(T_C), blasendruck(T_C)
        if not np.isnan(p_tau) and p_bar < p_tau:
            vorgabe = CP.iphase_gas
        elif not np.isnan(p_bl) and p_bar > p_bl:
            vorgabe = CP.iphase_liquid
    if vorgabe is not None:
        AS.specify_phase(vorgabe)
    try:
        AS.update(CP.PT_INPUTS, p, T)
    finally:
        AS.unspecify_phase()
    if abs(AS.hmass()) > 5e6:     # J/kg - Enthalpien im Arbeitsbereich liegen bei -200..600 kJ/kg
        raise ValueError(f"unphysikalische Lösung bei {p_bar} bar / {T_C} °C")
    return AS


def stoffwerte(p_bar, T_C, AS=None):
    """Zustand des Gemischs bei p [bar], T [°C] (PT-Flash, siehe pt_zustand).

    Gibt ein dict zurück: Phase, Dichte [kg/m3], Enthalpie [kJ/kg],
    Entropie [kJ/kgK] und - falls zweiphasig - den Dampfanteil Q.
    """
    AS = pt_zustand(p_bar, T_C, AS)
    ergebnis = {
        "phase": _phasenname(AS.phase()),
        "rho": AS.rhomass(),
        "h": AS.hmass() / 1000.0,
        "s": AS.smass() / 1000.0,
    }
    if AS.phase() == CP.iphase_twophase:
        ergebnis["Q"] = AS.Q()
    return ergebnis


def _phasenname(i):
    namen = {
        CP.iphase_liquid: "flüssig",
        CP.iphase_gas: "gasförmig",
        CP.iphase_twophase: "ZWEIPHASIG",
        CP.iphase_supercritical: "überkritisch",
        CP.iphase_supercritical_gas: "überkritisch (gasähnlich)",
        CP.iphase_supercritical_liquid: "überkritisch (flüssigkeitsähnlich)",
    }
    return namen.get(i, str(i))


@lru_cache(maxsize=1)
def phasengrenze():
    """Phasengrenze (Zweiphasengebiet) des Gemischs im p-T-Diagramm.

    Bei einem Gemisch gibt es keine einzelne Dampfdrucklinie mehr wie bei
    reinem CO2, sondern ein Zweiphasengebiet zwischen
      Taulinie   (Q = 1): erster Flüssigkeitstropfen fällt aus
      Blasenlinie (Q = 0): erste Gasblase entsteht
    Beide treffen sich im kritischen Punkt des Gemischs.

    CoolProp verfolgt die ganze Hüllkurve mit build_phase_envelope. Die
    Rechnung läuft über die Taulinie hoch zum kritischen Punkt und über die
    Blasenlinie wieder herunter. Unterhalb des CO2-Tripelpunkts (Feststoff,
    s.o.) wird abgeschnitten; dort läuft die Rechnung außerdem in einen
    unphysikalischen Hochdruckast.

    Die Hüllkurve von CoolProp hat nur wenige Stützstellen (sichtbare Knicke).
    Deshalb wird sie abseits des kritischen Punkts mit direkten Sättigungs-
    rechnungen (QT-Flash, Q = 0 bzw. 1) im 0,5-K-Raster verdichtet. In den
    letzten 10 K vor dem kritischen Punkt konvergiert der Flash unzuverlässig;
    dort bleiben die Punkte der Hüllkurve stehen (dort liegen sie dichter).

    Rückgabe: dict mit Arrays T_tau, p_tau, T_blase, p_blase in °C / bar
    sowie kritischem Punkt, Cricondenbar (max. Druck) und
    Cricondentherm (max. Temperatur) des Zweiphasengebiets.
    """
    AS = gemisch()
    AS.build_phase_envelope("")
    PE = AS.get_phase_envelope_data()
    T = np.array(PE.T)
    p = np.array(PE.p)
    Q = np.array(PE.Q)

    # Taulinie: erster Block mit Q = 1, danach Blasenlinie bis Q wieder springt
    i_krit = int(np.argmax(Q < 0.5))
    i_ende = i_krit + int(np.argmax(Q[i_krit:] > 0.5)) if np.any(Q[i_krit:] > 0.5) else len(Q)

    tau = T[:i_krit] >= T_TRIPEL_CO2
    blase = T[i_krit:i_ende] >= T_TRIPEL_CO2
    T_tau, p_tau = T[:i_krit][tau], p[:i_krit][tau]
    T_bl, p_bl = T[i_krit:i_ende][blase], p[i_krit:i_ende][blase]

    # Kritischer Punkt: Übergang Q=1 -> Q=0, zwischen den beiden Nachbarpunkten
    T_krit = 0.5 * (T[i_krit - 1] + T[i_krit])
    p_krit = 0.5 * (p[i_krit - 1] + p[i_krit])

    # Verdichten: unterhalb T_schnitt QT-Flash-Raster, darüber Hüllkurvenpunkte.
    # Geprüft gegen die Hüllkurve: bis ca. 10 K unter T_krit trifft der Flash die
    # Hüllkurvenpunkte exakt, näher am kritischen Punkt konvergiert er teils
    # auf falsche Lösungen (bis zu 2 bar daneben) - dort nur Hüllkurvenpunkte.
    T_schnitt = T_krit - 10.0
    raster = np.arange(T_TRIPEL_CO2, T_schnitt, 0.5)
    T_tau, p_tau = _verdichten(AS, 1.0, raster, T_tau, p_tau, T_schnitt)
    T_bl, p_bl = _verdichten(AS, 0.0, raster, T_bl, p_bl, T_schnitt)

    T_alle = np.concatenate([T_tau, T_bl])
    p_alle = np.concatenate([p_tau, p_bl])
    i_pmax, i_Tmax = int(np.argmax(p_alle)), int(np.argmax(T_alle))

    C = 273.15
    return {
        "T_tau": T_tau - C, "p_tau": p_tau / 1e5,
        "T_blase": T_bl - C, "p_blase": p_bl / 1e5,
        "krit": (T_krit - C, p_krit / 1e5),
        "cricondenbar": (T_alle[i_pmax] - C, p_alle[i_pmax] / 1e5),
        "cricondentherm": (T_alle[i_Tmax] - C, p_alle[i_Tmax] / 1e5),
    }


def _saettigungsdruck(AS, Q, T):
    """Sättigungsdruck [Pa] des Gemischs bei T [K] und Dampfanteil Q, None wenn kein Ergebnis."""
    try:
        AS.update(CP.QT_INPUTS, Q, T)
        return AS.p()
    except ValueError:
        return None


def _verdichten(AS, Q, raster, T_huelle, p_huelle, T_schnitt):
    """Ersetzt die Hüllkurvenpunkte unterhalb T_schnitt durch ein feines Flash-Raster.

    Ergebnis in der Reihenfolge der Hüllkurve: Taulinie mit steigender T,
    Blasenlinie mit fallender T (vom kritischen Punkt weg).
    """
    punkte = [(T, _saettigungsdruck(AS, Q, T)) for T in raster]
    # Rasterpunkte ohne Flash-Lösung werden durch die Hüllkurvenpunkte abgedeckt
    fern = T_huelle < T_schnitt
    T_f = np.array([T for T, p in punkte if p is not None] + list(T_huelle[fern]))
    p_f = np.array([p for T, p in punkte if p is not None] + list(p_huelle[fern]))
    ordnung = np.argsort(T_f)
    T_f, p_f = T_f[ordnung], p_f[ordnung]
    nah = ~fern
    if Q == 1.0:    # Taulinie: erst Raster (aufsteigend), dann Hüllkurve zum krit. Punkt
        return np.concatenate([T_f, T_huelle[nah]]), np.concatenate([p_f, p_huelle[nah]])
    # Blasenlinie: erst Hüllkurve vom krit. Punkt, dann Raster absteigend
    return np.concatenate([T_huelle[nah], T_f[::-1]]), np.concatenate([p_huelle[nah], p_f[::-1]])


def blasendruck(T_C):
    """Blasendruck [bar] bei T [°C]: oberhalb davon ist das Gemisch einphasig flüssig.

    Interpoliert auf der verdichteten Phasengrenze (0,5-K-Raster). Ein
    einzelner QT-Flash wäre nicht besser: nahe dem kritischen Punkt findet er
    oft keine oder eine falsche Lösung.
    """
    pg = phasengrenze()
    # Blasenlinie läuft vom kritischen Punkt zu tiefen T -> für interp umdrehen
    return float(np.interp(T_C, pg["T_blase"][::-1], pg["p_blase"][::-1], left=np.nan, right=np.nan))


def taudruck(T_C):
    """Taudruck [bar] bei T [°C]: unterhalb davon ist das Gemisch einphasig gasförmig.

    Wie blasendruck(), nur auf der Taulinie.
    """
    pg = phasengrenze()
    i = int(np.argmax(pg["T_tau"]))       # nur bis zum Cricondentherm (monoton in T)
    return float(np.interp(T_C, pg["T_tau"][:i + 1], pg["p_tau"][:i + 1], left=np.nan, right=np.nan))


if __name__ == "__main__":
    print("Worst-Case-Gemisch Anlieferung")
    print(f"  {'Komponente':<10} {'mol-%':>6}   Beleg")
    for name, _, x, beleg in ZUSAMMENSETZUNG:
        print(f"  {name:<10} {x:>6.1f}   {beleg}")
    print(f"  {'Σ Begleit.':<10} {100 - ZUSAMMENSETZUNG[0][2]:>6.1f}   = Grenze DIN EN 18397")

    AS = gemisch()
    print(f"\nMolare Masse: {AS.molar_mass()*1000:.2f} g/mol  (reines CO2: 44.01 g/mol)")

    pg = phasengrenze()
    print("\nZweiphasengebiet des Gemischs (CoolProp build_phase_envelope):")
    print(f"  kritischer Punkt: {pg['krit'][0]:.1f} °C / {pg['krit'][1]:.1f} bar")
    print(f"  Cricondenbar:     {pg['cricondenbar'][0]:.1f} °C / {pg['cricondenbar'][1]:.1f} bar")
    print(f"  Cricondentherm:   {pg['cricondentherm'][0]:.1f} °C / {pg['cricondentherm'][1]:.1f} bar")
