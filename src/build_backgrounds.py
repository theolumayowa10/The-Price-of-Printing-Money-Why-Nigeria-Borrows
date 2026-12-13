"""Phase 5: page backgrounds for the Power BI report (1920 x 1080, for a 1280 x 720 page scaled to fit).

Palette (lead analyst's choice): Skeleton Cream #FDFDFD background, Deep Black #060606 text and nav rail,
Pine Green #016030 as the only accent. Greys are tints of the black; muted red is reserved for legal breaches
and is not used in the backgrounds. Panels are empty frames: visuals, their titles and numbers sit on top.
Outputs: powerbi/backgrounds/p1..p5.svg and .png
"""
from pathlib import Path
import subprocess
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "powerbi/backgrounds"
OUT.mkdir(parents=True, exist_ok=True)
W, H = 1920, 1080
CREAM, BLACK, GREEN = "#FDFDFD", "#060606", "#016030"
INK2, INK3, LINE, CARD = "#4A4A4A", "#6B6B6B", "#E4E4E0", "#FFFFFF"
NAV = [("01", "Did both"), ("02", "Revenue gap"), ("03", "Debt drivers"), ("04", "Printing"), ("05", "Rules & record")]
X0, X1 = 216, 1884          # content area (page 144 .. 1256 at 1.5x)

PAGES = [
    dict(kicker="NIGERIA DID BOTH", title="If the central bank can print money, why borrow?",
         sub="Nigeria did both: the CBN lent far beyond the legal limit, then most of the loans became a 40-year bond.",
         panels=[(X0, 306, 1284, 1035), (1308, 306, X1, 1035)],
         foot="Sources: CBN Statistical Bulletin 2025 (Ways and Means); CBN Act 2007, s.38; DMO; Budget Office of the Federation."),
    dict(kicker="THE REVENUE GAP", title="Why does Nigeria borrow so much?",
         sub="Not because its debt is large, but because its revenue is small: light against the economy, heavy against what the government collects.",
         panels=[(X0, 306, 1116, 662), (1140, 306, X1, 662), (X0, 686, 1116, 1035), (1140, 686, X1, 1035)], control=True,
         foot="Sources: Budget Office of the Federation; OAGF via CBN Quarterly Statistical Bulletin; DMO; IMF WEO October 2026; World Bank IDS."),
    dict(kicker="WHAT MOVED THE DEBT", title="What pushed Nigeria's debt up?",
         sub="Devaluation added almost as much as deficits did, while inflation quietly eroded the naira debt.",
         panels=[(X0, 306, 1284, 1035), (1308, 306, X1, 662), (1308, 686, X1, 1035)],
         foot="Sources: DMO; CBN; IMF WEO October 2026. Debt includes Ways and Means not yet securitised."),
    dict(kicker="THE PRICE OF PRINTING", title="What did printing cost Nigerians?",
         sub="Prices, the naira and the minimum wage, and what the statistical tests can and cannot show.",
         panels=[(X0, 306, X1, 677), (X0, 701, 1284, 1035)], dark=(1308, 701, X1, 1035),
         foot="Sources: NBS via CBN and IMF; CBN; IMF WPCPER (bitcoin-implied rate); National Minimum Wage Acts 2000-2024."),
    dict(kicker="THE RULES AND THE RECORD", title="What does the law allow, and can you trust these numbers?",
         sub="The CBN Act caps lending to the government; every number in this report is listed with its source.",
         panels=[(X0, 306, 1116, 662), (X0, 686, 906, 1035), (930, 686, X1, 1035)], law=(1140, 306, X1, 662),
         foot="Sources: CBN Act 2007; press reports of the 2023-2025 amendment bills; IMF WEO October 2026; World Bank IDS; claims register."),
]
KPI_Y0, KPI_Y1 = 160, 282


def t(x, y, s, size, fill=BLACK, weight=400, anchor="start", spacing=0, family="Inter"):
    ls = f' letter-spacing="{spacing}"' if spacing else ""
    return (f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}"{ls}>{escape(s)}</text>')


def card(x0, y0, x1, y1, fill=CARD, stroke=LINE, r=16):
    return (f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" rx="{r}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="1.5"/>')


def nav(active):
    g = [f'<rect x="0" y="0" width="180" height="{H}" fill="{BLACK}"/>',
         f'<rect x="63" y="34" width="54" height="54" rx="14" fill="{GREEN}"/>',
         t(90, 74, "₦", 32, CREAM, 700, "middle"),
         t(90, 118, "WHY WE", 12, "#9C9C9C", 600, "middle", 2), t(90, 136, "BORROW", 12, "#9C9C9C", 600, "middle", 2)]
    for i, (num, label) in enumerate(NAV):
        y = 190 + i * 108
        on = i == active
        if on:
            g.append(f'<rect x="16" y="{y}" width="148" height="86" rx="14" fill="{GREEN}"/>')
        g.append(t(90, y + 34, num, 13, CREAM if on else "#8A8A8A", 600, "middle", 1.5))
        g.append(t(90, y + 60, label, 15, CREAM if on else "#C9C9C5", 600 if on else 500, "middle"))
    g += [f'<line x1="32" y1="930" x2="148" y2="930" stroke="#2A2A2A" stroke-width="1"/>',
          f'<circle cx="90" cy="966" r="14" fill="none" stroke="#8A8A8A" stroke-width="1.5"/>',
          t(90, 971, "i", 15, "#C9C9C5", 600, "middle", family="DejaVu Serif"),
          t(90, 1002, "Data & methods", 12, "#9C9C9C", 500, "middle"),
          t(90, 1040, "Mayowa Oluyole", 11, "#6B6B6B", 500, "middle")]
    return g


def page(i, p):
    g = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
         f'<rect width="{W}" height="{H}" fill="{CREAM}"/>']
    g += nav(i)
    g.append(t(X0, 48, f"THE PRICE OF PRINTING MONEY   ·   {i + 1:02d} / 05   ·   {p['kicker']}", 13, GREEN, 600, spacing=1.6))
    g.append(t(X0, 96, p["title"], 38, BLACK, 600))
    g.append(t(X0, 126, p["sub"], 18, INK2, 400))
    g.append(f'<circle cx="1858" cy="62" r="16" fill="none" stroke="#BDBDBD" stroke-width="1.5"/>')
    g.append(t(1858, 68, "i", 17, INK3, 600, "middle", family="DejaVu Serif"))
    if p.get("control"):
        g.append(f'<rect x="1440" y="38" width="384" height="48" rx="24" fill="{CARD}" stroke="{LINE}" stroke-width="1.5"/>')
    cw = (X1 - X0 - 3 * 24) / 4
    for k in range(4):
        x0 = X0 + k * (cw + 24)
        g.append(card(x0, KPI_Y0, x0 + cw, KPI_Y1))
        g.append(f'<rect x="{x0 + 24}" y="{KPI_Y0}" width="44" height="4" rx="2" fill="{GREEN}"/>')
    for (x0, y0, x1, y1) in p["panels"]:
        g.append(card(x0, y0, x1, y1))
    if p.get("dark"):
        x0, y0, x1, y1 = p["dark"]
        g.append(card(x0, y0, x1, y1, fill=BLACK, stroke=BLACK))
        g.append(t(x0 + 32, y0 + 46, "WHAT THIS SHOWS", 14, "#7FBF9A", 700, spacing=1.6))
        mid = y0 + (y1 - y0) / 2 + 4
        g.append(f'<line x1="{x0 + 32}" y1="{mid - 30}" x2="{x1 - 32}" y2="{mid - 30}" stroke="#2A2A2A" stroke-width="1"/>')
        g.append(t(x0 + 32, mid + 6, "WHAT IT CAN'T SHOW", 14, "#C9C9C5", 700, spacing=1.6))
    if p.get("law"):
        x0, y0, x1, y1 = p["law"]
        g.append(card(x0, y0, x1, y1))
        g.append(f'<rect x="{x0}" y="{y0}" width="8" height="{y1 - y0}" rx="4" fill="{GREEN}"/>')
        g.append(t(x0 + 36, y0 + 46, "CBN ACT 2007, SECTION 38", 14, GREEN, 700, spacing=1.6))
        rules = [("1", "A cap", ["Advances outstanding may never exceed 5% of the", "previous year's actual federal revenue."]),
                 ("2", "Repay within the year", ["While any advance is unpaid, the CBN may not", "grant new ones in later years."]),
                 ("3", "No rollover into bonds", ["Repayment may not be a promissory note or securities", "the CBN is required to underwrite."])]
        for j, (n, head, body) in enumerate(rules):
            yy = y0 + 92 + j * 84
            g.append(f'<circle cx="{x0 + 52}" cy="{yy - 6}" r="15" fill="{GREEN}"/>')
            g.append(t(x0 + 52, yy - 1, n, 15, CREAM, 700, "middle"))
            g.append(t(x0 + 84, yy, head, 17, BLACK, 600))
            for m, line in enumerate(body):
                g.append(t(x0 + 84, yy + 24 + m * 21, line, 15, INK2, 400))
    g.append(t(X0, 1062, p["foot"], 13, INK3, 400))
    g.append(t(X1, 1062, "Evidence:  D descriptive  ·  S statistical  ·  T theory", 13, INK3, 400, "end"))
    g.append("</svg>")
    return "\n".join(g)


if __name__ == "__main__":
    for i, p in enumerate(PAGES):
        svg = OUT / f"p{i + 1}.svg"
        svg.write_text(page(i, p), encoding="utf-8")
        subprocess.run(["rsvg-convert", "-w", str(W), "-h", str(H), "-o", str(OUT / f"p{i + 1}.png"), str(svg)], check=True)
        print("wrote", svg.name)
