# -*- coding: utf-8 -*-
"""
Kaverne Schritt 10 (Worst-Case-Gemisch) - Kopfzustände K1 bis K4 beim Ausspeichern, Vergleich mit reinem CO₂
============================================================================
Frage: Wie ändern sich die Kopfzustände des Ausspeicherpfads, wenn statt reinem CO₂ das
trockene Übergabegemisch (Tabelle Zusammensetzung, sechs Komponenten) in der Kaverne liegt?

Gleiches Vorgehen wie für reines CO₂ (Reines_CO2/abb_kapitel5_kaverne.py, kopfpfad_fein.json):
  - Zyklus S2 | 50.000 Nm³/h | Stillstand 21,67 d aus Schritt 03 (kavernenzyklus.json in diesem Ordner)
  - je Zeitschritt des Ausspeicherns der Förderstrang von der LCCS zum Kopf mit
    kaverne_bausteine.strang_aufwaerts (adiabat, homogen, Reibung nach Darcy)
  - K1 volle Kaverne (erster Zeitschritt)
    K2 Grenzfall Ausspeichern: letzter Zeitschritt vor dem ersten zweiphasigen Strang, in dem der
       Kopf noch mindestens 3 bar (eb.U_PG) von der Phasengrenze entfernt ist. Beim Gemisch ist das
       der Abstand zur Phasenhüllkurve (oberhalb der Blasen- bzw. Taulinie), bei reinem CO₂ zur Siedelinie
    K3 kältester zweiphasiger Kopf
    K4 Ende des Ausspeicherns (letzter Zeitschritt)

Rechenaufwand und Vereinfachungen (Gemisch):
  - Einphasiger Strang: 300 Stützstellen wie bei reinem CO₂ (schnell, Phase vorgegeben).
  - Zweiphasiger Strang: freie Flashes (~1 s je Zustand). Deshalb 60 Stützstellen (dz = 20 m)
    und nur jeder STRIDE-te Zeitschritt, um den kältesten Kopf herum jeder zweite Zeitschritt
    (Verfeinerung). Den Einfluss der Stützstellenzahl prüft PRUEF_N (Ausgabe in der JSON).
  - Der Kavernenzustand (Druck, Temperatur) kommt aus der Zyklusrechnung mit dem Gemisch
    (Schritt 03, Stand 15.10.2026; die Änderungen vom 14.12.2026 betreffen nur das Einspeichern).
  - Nicht im Stoffmodell: Wasser und Spurenstoffe (siehe Methodik, Grenzen des Stoffmodells).

Ausgabe in diesem Ordner: kopfpfad_gemisch.json (Zwischenstände werden wiederverwendet),
kopfzustaende_rein_vs_gemisch.json, Konsole. Abbildung und Excel: abb_K10_kopfzustaende.py und
excel_kopfzustaende_erzeugen.py (beide in diesem Ordner, lesen nur die JSON-Dateien).
Ergebnis (Lauf 19.12.2026): K3 rein 14,2 °C / 49,9 bar, Gemisch 19,2 °C / 65,5 bar; Stützstellen
n = 60 gegen n = 150 am Zeitschritt 87: 0,08 bar / 0,04 K.
Laufzeit (Cloud, 2 Prozesse): etwa 20 bis 40 min, beim zweiten Lauf Sekunden.
"""
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ORDNER = Path(__file__).resolve().parent
sys.path.insert(0, str(ORDNER.parent / "Grundlagen"))
import kaverne_bausteine as kb   # noqa: E402

RATE = "50.000 Nm³/h"
ST = "Stillstand 21,67 d (Q-028)"
ZYKLUS = f"S2|{RATE}|{ST}"
N_EINPHASIG = 300          # Stützstellen im einphasigen Strang (wie reines CO₂)
N_ZWEIPHASIG = 60          # Stützstellen, sobald der Strang zweiphasig wird (freie Flashes)
STRIDE = 12                # jeder 12. Zeitschritt (2,4 d) im zweiphasigen Teil, danach Verfeinerung
PRUEF_N = 150              # Gegenrechnung eines zweiphasigen Zeitschritts mit mehr Stützstellen
PROZESSE = 2
DATEI_PFAD = ORDNER / "kopfpfad_gemisch.json"
DATEI_VERGLEICH = ORDNER / "kopfzustaende_rein_vs_gemisch.json"


# ---- Phasengrenze des Gemischs: Abstand eines Kopfzustands zur Hüllkurve -----------------------
def abstand_huelle(med, p, T, q=None):
    """Abstand des Gemischs zur Phasenhüllkurve in bar (0 = zweiphasig), Gegenstück zu
    kaverne_bausteine.abstand_phasengrenze für reines CO₂.

    Unterhalb der Cricondentherm: über der Hüllkurve p - max(p_Blase, p_Tau), darunter
    min(p_Blase, p_Tau) - p. Oberhalb der Cricondentherm gibt es keinen Phasenwechsel; gezählt
    wird wie bei reinem CO₂ der größere Wert aus |p - p_ct| in bar und T - T_ct in K.
    """
    if q is not None or med.in_huelle(p, T):
        return 0.0
    T_ct, p_ct = med.stoff.pg["cricondentherm"]
    if T >= T_ct:
        return max(abs(p - p_ct), T - T_ct)
    p_bl, p_tau = kb.gw.blasendruck(T), kb.gw.taudruck(T)
    werte = [x for x in (p_bl, p_tau) if not np.isnan(x)]
    if not werte:
        return max(abs(p - p_ct), T - T_ct)
    oben, unten = max(werte), min(werte)
    return p - oben if p >= oben else max(unten - p, 0.0)


def kopf(args):
    """Kopfzustand eines Zeitschritts: erst grob (N_ZWEIPHASIG); ist der Strang einphasig, fein (N_EINPHASIG)."""
    i, x, n_fest = args
    med = kb.gemisch()
    m = -x["m_dot"]
    if n_fest:
        _, k = kb.strang_aufwaerts(med, kb.TIEF, x["p_lccs"], x["T"], m, n=n_fest)
        n = n_fest
    else:
        _, k = kb.strang_aufwaerts(med, kb.TIEF, x["p_lccs"], x["T"], m, n=N_ZWEIPHASIG)
        n = N_ZWEIPHASIG
        if k is not None and not k["zweiphasig_im_strang"]:
            _, k = kb.strang_aufwaerts(med, kb.TIEF, x["p_lccs"], x["T"], m, n=N_EINPHASIG)
            n = N_EINPHASIG
    if k is None:
        return i, None
    q = None if k["q"] is None or (isinstance(k["q"], float) and np.isnan(k["q"])) else float(k["q"])
    return i, dict(i=i, t=x["t"], p_lccs=x["p_lccs"], T_kav=x["T"], m_dot=m, p=float(k["p"]), T=float(k["T"]),
                   q=q, in_huelle=bool(med.in_huelle(k["p"], k["T"])), rho=float(k["rho"]),
                   strang_2ph=bool(k["zweiphasig_im_strang"]), v_max=float(k["v_max"]), n=n,
                   abstand=float(abstand_huelle(med, k["p"], k["T"], q)))


def rechne(pool, vl, idx, cache, n_fest=None):
    offen = [i for i in idx if str(i) not in cache]
    for i, r in pool.imap_unordered(kopf, [(i, vl[i], n_fest) for i in offen]):
        cache[str(i)] = r
        json.dump(cache, open(DATEI_PFAD, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        print(f"  Zeitschritt {i:4d} (t = {vl[i]['t']:6.1f} d): " + (
            "Säule trägt nicht" if r is None else
            f"Kopf {r['p']:7.2f} bar / {r['T']:6.2f} °C, Strang {'zweiphasig' if r['strang_2ph'] else 'einphasig'}"
            f", Abstand {r['abstand']:.2f} bar, n = {r['n']}"), flush=True)


def kennwerte_rein():
    """K1 bis K4 für reines CO₂ aus kopfpfad_fein.json (wie abb_kapitel5_kaverne.py)."""
    P = json.load(open(kb.ORDNER_REIN / "kopfpfad_fein.json", encoding="utf-8"))[RATE]
    i_2ph = next(i for i, x in enumerate(P) if x["strang_2ph"])
    i_k2 = max(i for i in range(i_2ph) if kb.abstand_phasengrenze(P[i]["p"], P[i]["T"], P[i]["q"]) >= kb.eb.U_PG)
    K = {"K1": P[0], "K2": P[i_k2], "K3": min((x for x in P if x["q"] is not None), key=lambda x: x["T"]),
         "K4": P[-1]}
    return P, {n: dict(k, abstand=kb.abstand_phasengrenze(k["p"], k["T"], k["q"])) for n, k in K.items()}


def main():
    Z = kb.lade_json(ORDNER, "kavernenzyklus.json", "03")
    vl = [x for x in Z["zyklen"][ZYKLUS]["verlauf"] if x["art"] == "aus" and x["m_dot"] < 0]
    cache = json.load(open(DATEI_PFAD, encoding="utf-8")) if DATEI_PFAD.exists() else {}
    print(f"Gemisch, {ZYKLUS}: {len(vl)} Zeitschritte beim Ausspeichern")
    with Pool(PROZESSE) as pool:
        # 1) Übergang zum zweiphasigen Strang: Bisektion über die Zeitschritte
        lo, hi = 0, len(vl) - 1
        rechne(pool, vl, [lo, hi], cache)
        while hi - lo > 1:
            mid = (lo + hi) // 2
            rechne(pool, vl, [mid], cache)
            if cache[str(mid)] is not None and cache[str(mid)]["strang_2ph"]:
                hi = mid
            else:
                lo = mid
        i_2ph = hi
        # 2) einphasiger Teil: jeder 4. Zeitschritt, die letzten 15 vor dem Übergang jeder (schnell)
        rechne(pool, vl, sorted(set(range(0, i_2ph, 4)) | set(range(max(0, i_2ph - 15), i_2ph))), cache)
        # 3) zweiphasiger Teil: grob, dann um den kältesten Kopf herum jeder Zeitschritt
        grob = sorted(set(range(i_2ph, len(vl), STRIDE)) | {len(vl) - 1})
        rechne(pool, vl, grob, cache)
        zwei = [cache[str(i)] for i in grob if cache[str(i)] and cache[str(i)]["q"] is not None]
        if zwei:
            i_min = min(zwei, key=lambda r: r["T"])["i"]
            rechne(pool, vl, range(max(i_2ph, i_min - STRIDE), min(len(vl), i_min + STRIDE + 1), 2), cache)
        # 4) Gegenrechnung Stützstellenzahl an einem zweiphasigen Zeitschritt
        i_p = grob[min(2, len(grob) - 1)]
        pruef = kopf((i_p, vl[i_p], PRUEF_N))[1]

    P = sorted((r for r in cache.values() if r is not None), key=lambda r: r["i"])
    i_k2 = max(r["i"] for r in P if r["i"] < i_2ph and r["abstand"] >= kb.eb.U_PG)
    K_gem = {"K1": next(r for r in P if r["i"] == 0),
             "K2": next(r for r in P if r["i"] == i_k2),
             "K3": min((r for r in P if r["q"] is not None), key=lambda r: r["T"]),
             "K4": next(r for r in P if r["i"] == len(vl) - 1)}
    P_rein, K_rein = kennwerte_rein()
    zw_rein = [x["p_lccs"] for x in P_rein if x["strang_2ph"]]
    zw_gem = [r["p_lccs"] for r in P if r["strang_2ph"]]
    vergleich = dict(
        rate=RATE, zyklus=ZYKLUS, n_einphasig=N_EINPHASIG, n_zweiphasig=N_ZWEIPHASIG, stride=STRIDE,
        gemisch_zusammensetzung={k[1]: k[2] for k in kb.gw.ZUSAMMENSETZUNG},
        huelle=dict(krit=list(map(float, kb.gemisch().stoff.pg["krit"])),
                    cricondenbar=list(map(float, kb.gemisch().stoff.pg["cricondenbar"])),
                    cricondentherm=list(map(float, kb.gemisch().stoff.pg["cricondentherm"]))),
        K=dict(rein=K_rein, gemisch=K_gem),
        strang_zweiphasig_ab_p_lccs=dict(rein=max(zw_rein), gemisch=max(zw_gem)),
        pruefung_stuetzstellen=dict(zeitschritt=i_p, n_grob=N_ZWEIPHASIG, n_fein=PRUEF_N,
                                    grob=cache[str(i_p)], fein=pruef),
        hinweis="Gemisch trocken, sechs Komponenten (Übergabe); Wasser und Spurenstoffe nicht im Stoffmodell.")
    kb.speichere_json(ORDNER, DATEI_VERGLEICH.name, vergleich)

    print("\nKopfzustände beim Ausspeichern, 50.000 Nm³/h (rein | Gemisch):")
    for n in ("K1", "K2", "K3", "K4"):
        a, b = K_rein[n], K_gem[n]
        f = lambda k: (f"Tag {k['t']:5.1f}, LCCS {k['p_lccs']:6.1f} bar, Kopf {k['p']:6.2f} bar / {k['T']:6.2f} °C"
                       + (f", Dampfanteil {k['q']:.2f}" if k["q"] is not None else ""))   # noqa: E731
        print(f"  {n}: rein    {f(a)}\n      Gemisch {f(b)}")
    print(f"  Strang zweiphasig ab p_LCCS: rein {max(zw_rein):.1f} bar, Gemisch {max(zw_gem):.1f} bar")
    if pruef:
        g = cache[str(i_p)]
        print(f"  Stützstellen (Zeitschritt {i_p}): n = {N_ZWEIPHASIG}: {g['p']:.2f} bar / {g['T']:.2f} °C; "
              f"n = {PRUEF_N}: {pruef['p']:.2f} bar / {pruef['T']:.2f} °C")


if __name__ == "__main__":
    main()
