"""Blockfließbild der Obertageanlage eines Erdgas-Kavernenspeichers (Abb. 2.4), als SVG gezeichnet.

Ersetzt die matplotlib-Fassung 08_obertageanlage_blockfliessbild.py (Stand 14.12.2026).

Nachbau der bisherigen Abbildung im gleichen Stil. Änderung nach Martinas
Anmerkung: ein gemeinsamer, bidirektionaler Netzanschluss; das Ausspeichergas
läuft über einen Bypass am Eingangsfilter vorbei.
"""
import subprocess
from pathlib import Path

DX = 36                      # Verschiebung aller Blöcke nach rechts (Platz für den Bypass)
W, H = 1295 + DX, 525

BLUE = "#1F5A96"
ORANGE = "#C25A0C"
STROKE = "#555555"
TEXT = "#222222"
GREEN_BG, PINK_BG = "#EAF4E1", "#F7E6F0"
FONT = "Inter"

out = []
a = out.append


def box(x, y, w, h, lines, num=None, fill="#FFFFFF", fs=18):
    a(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{fill}" stroke="{STROKE}" stroke-width="2"/>')
    if lines:
        lh = fs * 1.42
        y0 = y + h / 2 - (len(lines) - 1) * lh / 2
        for i, t in enumerate(lines):
            a(f'<text x="{x + w / 2}" y="{y0 + i * lh}" font-family="{FONT}" font-size="{fs}" fill="{TEXT}" '
              f'text-anchor="middle" dominant-baseline="central">{t}</text>')
    if num is not None:
        cx, cy = x + 3, y + 4
        a(f'<circle cx="{cx}" cy="{cy}" r="12.5" fill="#595959"/>')
        a(f'<text x="{cx}" y="{cy + 0.5}" font-family="{FONT}" font-size="15" font-weight="700" fill="#FFFFFF" '
          f'text-anchor="middle" dominant-baseline="central">{num}</text>')


def arrow_head(xt, y, direction, color, size=12, half=6):
    """Gefüllte Pfeilspitze mit Spitze bei (xt, y)."""
    if direction == "right":
        pts = f"{xt},{y} {xt - size},{y - half} {xt - size},{y + half}"
    elif direction == "left":
        pts = f"{xt},{y} {xt + size},{y - half} {xt + size},{y + half}"
    a(f'<polygon points="{pts}" fill="{color}"/>')


def hline(x1, x2, y, color, dashed=False, head=None, w=3):
    """Waagerechte Linie von x1 nach x2; head='end' setzt die Spitze bei x2."""
    d = ' stroke-dasharray="6 4"' if dashed else ""
    direction = "right" if x2 > x1 else "left"
    xe = x2 - (11 if direction == "right" else -11) if head == "end" else x2
    a(f'<line x1="{x1}" y1="{y}" x2="{xe}" y2="{y}" stroke="{color}" stroke-width="{w}"{d}/>')
    if head == "end":
        arrow_head(x2, y, direction, color)


# Hintergrund
xdiv = 630 + DX
a(f'<rect x="0" y="0" width="{W}" height="{H}" fill="#FFFFFF"/>')
a(f'<rect x="103" y="8" width="{xdiv - 103}" height="460" fill="{GREEN_BG}"/>')
a(f'<rect x="{xdiv}" y="8" width="{1270 + DX - xdiv}" height="460" fill="{PINK_BG}"/>')
a(f'<line x1="{xdiv}" y1="8" x2="{xdiv}" y2="468" stroke="#8E8E8E" stroke-width="2" stroke-dasharray="7 6"/>')
a(f'<text x="{(103 + xdiv) / 2}" y="38" font-family="{FONT}" font-size="20" font-weight="700" fill="#4F7A28" '
  f'text-anchor="middle" dominant-baseline="central">Niederdruckbereich</text>')
a(f'<text x="{(xdiv + 1270 + DX) / 2}" y="38" font-family="{FONT}" font-size="20" font-weight="700" fill="#8E3A6E" '
  f'text-anchor="middle" dominant-baseline="central">Hochdruckbereich</text>')

# Blöcke (Koordinaten der bisherigen Abbildung, um DX verschoben)
X = lambda x: x + DX
box(X(124), 100, 124, 92, ["Eingangs-", "filter"], 1)
box(X(265), 100, 124, 317, ["Bidirek-", "tionale", "Gas-", "messung"], 2)
box(X(557), 100, 145, 92, ["Verdichtung", "und Kühlung"], 3)
box(X(1026), 100, 124, 317, ["Feld-", "leitungen"], 4)
box(X(875), 323, 124, 94, ["Wasser-", "abscheider"], 5)
box(X(723), 323, 125, 94, ["Vor-", "wärmung"], 6)
box(X(557), 323, 145, 94, ["Druck-", "reduzierung"], 7)
box(X(411), 323, 125, 94, ["Trocknung"], 8)

# Kavernen
box(X(1176), 100, 86, 317, [], fill="#E9E4DA")
for cy in (135.5, 258.5, 381.5):
    a(f'<ellipse cx="{X(1219)}" cy="{cy}" rx="17" ry="27.5" fill="#D5CDBE" stroke="#787878" stroke-width="2"/>')
a(f'<text x="{X(1219)}" y="439" font-family="{FONT}" font-size="16" font-weight="700" fill="{TEXT}" '
  f'text-anchor="middle" dominant-baseline="central">Kavernen</text>')

# Fernleitungsnetz (senkrecht)
a(f'<g transform="translate(64,258) rotate(-90)">'
  f'<text x="0" y="-11" font-family="{FONT}" font-size="18" font-weight="700" fill="{TEXT}" text-anchor="middle" dominant-baseline="central">Fernleitungs-</text>'
  f'<text x="0" y="12" font-family="{FONT}" font-size="18" font-weight="700" fill="{TEXT}" text-anchor="middle" dominant-baseline="central">netz</text></g>')

# Gemeinsamer Netzanschluss mittig: eine Leitung für beide Richtungen (obere Hälfte blau, untere orange)
YM = 258.5                    # Mitte der Gasmessung (2) und der Beschriftung Fernleitungsnetz
YB, YO = YM - 1.75, YM + 1.75
JX = 128                      # Abzweig zum Eingangsfilter
a(f'<line x1="{X(265)}" y1="{YO}" x2="104" y2="{YO}" stroke="{ORANGE}" stroke-width="3"/>')
arrow_head(92, YM + 0.5, "left", ORANGE)                   # Gasmessung (2) -> Netz
hline(104, X(265), YB, BLUE, head="end")                  # Netz -> Gasmessung (2), Pfeil über Orange

# Eingangsfilter (1) im Abzweig: Einspeichern durch den Filter und zurück in die Leitung
a(f'<polyline points="{JX},{YB} {JX},146" fill="none" stroke="{BLUE}" stroke-width="3"/>')
hline(JX - 1.5, X(124), 146, BLUE, head="end")
a(f'<polyline points="{X(248)},146 {X(265) - 12},146 {X(265) - 12},{YB}" fill="none" stroke="{BLUE}" '
  f'stroke-width="3" stroke-linejoin="miter"/>')

# Einspeichern
hline(X(389), X(557), 147, BLUE, head="end")
hline(X(702), X(1026), 147, BLUE, head="end")
hline(X(1150), X(1176), 147, BLUE, head="end")

# Ausspeichern
for x1, x2 in [(1176, 1150), (1026, 999), (875, 848), (723, 702), (557, 536), (411, 389)]:
    hline(X(x1), X(x2), 370, ORANGE, head="end")

# Ausspeichern mit Verdichtung (gestrichelt)
a(f'<polyline points="{X(499)},323 {X(499)},180 {X(557) - 11},180" fill="none" stroke="{ORANGE}" '
  f'stroke-width="3" stroke-dasharray="6 4"/>')
arrow_head(X(557), 180, "right", ORANGE)
hline(X(557), X(389), 163.5, ORANGE, dashed=True, head="end")

# Legende
LX = DX // 2
a(f'<line x1="{297 + LX}" y1="504.5" x2="{340 + LX}" y2="504.5" stroke="{BLUE}" stroke-width="3.5"/>')
a(f'<text x="{355 + LX}" y="504.5" font-family="{FONT}" font-size="17" fill="{TEXT}" dominant-baseline="central">Einspeichern</text>')
a(f'<line x1="{485 + LX}" y1="504.5" x2="{528 + LX}" y2="504.5" stroke="{ORANGE}" stroke-width="3.5"/>')
a(f'<text x="{543 + LX}" y="504.5" font-family="{FONT}" font-size="17" fill="{TEXT}" dominant-baseline="central">Ausspeichern</text>')
a(f'<line x1="{683 + LX}" y1="505.5" x2="{739 + LX}" y2="505.5" stroke="{ORANGE}" stroke-width="3.5" stroke-dasharray="6 4"/>')
a(f'<text x="{754 + LX}" y="504.5" font-family="{FONT}" font-size="17" fill="{TEXT}" dominant-baseline="central">Ausspeichern mit Verdichtung</text>')

svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">' + "".join(out) + "</svg>"
ABB = Path(__file__).resolve().parent / "Abbildungen"
ziel = ABB / "abb_G08_obertageanlage_blockfliessbild"
with open(ziel.with_suffix(".svg"), "w", encoding="utf-8") as f:
    f.write(svg)
# PNG und PDF aus der SVG (braucht rsvg-convert, unter Windows z. B. über MSYS2 oder Inkscape ersetzen)
subprocess.run(["rsvg-convert", "-z", "3", "-o", str(ziel.with_suffix(".png")), str(ziel.with_suffix(".svg"))], check=True)
subprocess.run(["rsvg-convert", "-f", "pdf", "-o", str(ziel.with_suffix(".pdf")), str(ziel.with_suffix(".svg"))], check=True)
print("ok", W, H)
