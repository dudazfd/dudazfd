"""Gera assets de atividade do GitHub nas cores do portfólio (roda no GitHub Actions).

Uso: python3 scripts/stats.py <usuario> <saida.svg>
Lê o calendário público de contribuições (github.com/users/<usuario>/contributions),
soma por mês e desenha um card SVG animado. Não depende de nenhum serviço externo.
"""
import datetime as dt
import os
import re
import sys
import urllib.request

USER = sys.argv[1] if len(sys.argv) > 1 else "dudazfd"
OUT = sys.argv[2] if len(sys.argv) > 2 else "dist/stats.svg"
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


def fetch(user):
    req = urllib.request.Request(
        f"https://github.com/users/{user}/contributions",
        headers={"User-Agent": "Mozilla/5.0 (stats.py; github profile readme)"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def attrs(s):
    return dict(re.findall(r'([\w:-]+)="([^"]*)"', s))


def parse(html):
    tips = {}
    for a, text in re.findall(r"<tool-tip\b([^>]*)>(.*?)</tool-tip>", html, re.S):
        at = attrs(a)
        m = re.match(r"\s*(\d+)", text)
        tips[at.get("for")] = int(m.group(1)) if m else 0
    days = {}
    for a in re.findall(r"<td\b([^>]*)>", html):
        at = attrs(a)
        if "ContributionCalendar-day" not in at.get("class", "") or "data-date" not in at:
            continue
        days[at["data-date"]] = tips.get(at.get("id"), 0)
    if not days:
        raise SystemExit("Não encontrei o calendário de contribuições.")
    return dict(sorted(days.items()))


def stats(days):
    dates = [dt.date.fromisoformat(d) for d in days]
    end = max(dates)
    # 12 meses terminando no mês atual
    months = []
    y, m = end.year, end.month
    for _ in range(12):
        months.append((y, m))
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    months.reverse()
    per = {k: 0 for k in months}
    for d, c in days.items():
        k = (int(d[:4]), int(d[5:7]))
        if k in per:
            per[k] += c
    total = sum(days.values())
    active = sum(1 for c in days.values() if c)
    best_d, best_c = max(days.items(), key=lambda kv: (kv[1], kv[0]))
    streak = cur = 0
    for c in days.values():
        cur = cur + 1 if c else 0
        streak = max(streak, cur)
    best_m = max(per.items(), key=lambda kv: (kv[1], kv[0]))
    return dict(months=months, per=per, total=total, active=active, best_day=(best_d, best_c),
                streak=streak, best_month=best_m, end=end)


def font_css():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts.css")
    return open(path).read() if os.path.exists(path) else ""


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def render(s):
    W, H = 1200, 380
    U = "Unb,'Arial Black',sans-serif"
    G = "Gst,system-ui,sans-serif"
    M = "GstM,ui-monospace,monospace"
    out = []
    # cabeçalho
    out.append(f'<text x="48" y="64" font-family="{M}" font-size="15" fill="#A78BFA">atividade no github · últimos 12 meses</text>')
    out.append(f'<text x="46" y="138" font-family="{U}" font-size="64" fill="#F5F3FA" letter-spacing="-2">{s["total"]}</text>')
    out.append(f'<text x="48" y="170" font-family="{G}" font-size="18" fill="#BAB5C8">contribuições no último ano</text>')
    # blocos de números
    bd, bc = s["best_day"]
    bdate = dt.date.fromisoformat(bd)
    (by, bm), bmc = s["best_month"]
    tiles = [
        (str(bc), f"melhor dia · {bdate.day} {MESES[bdate.month-1]}"),
        (str(s["active"]), "dias com contribuição"),
        (MESES[bm - 1], f"mês mais ativo · {bmc}"),
        (str(s["streak"]), "maior sequência de dias"),
    ]
    for i, (v, label) in enumerate(tiles):
        tx = 48 + (i % 2) * 180
        ty = 200 + (i // 2) * 76
        out.append(f'<g class="tile" style="animation-delay:{0.15*i:.2f}s"><rect x="{tx}" y="{ty}" width="168" height="64" rx="14" fill="#1C1A25" stroke="#34313F"/>'
                   f'<text x="{tx+16}" y="{ty+32}" font-family="{U}" font-size="24" fill="#C4B5FD" letter-spacing="-.5">{esc(v)}</text>'
                   f'<text x="{tx+16}" y="{ty+52}" font-family="{G}" font-size="12" fill="#BAB5C8">{esc(label)}</text></g>')
    # barras
    bx0, by0, bw, gap, bh = 440, 296, 46, 14, 210
    mx = max(s["per"].values()) or 1
    for i, k in enumerate(s["months"]):
        v = s["per"][k]
        x = bx0 + i * (bw + gap)
        h = max(6, round(bh * v / mx)) if v else 6
        col = "#C4B5FD" if v == mx and v else ("#8B5CF6" if v else "#2A2734")
        out.append(f'<rect x="{x}" y="{by0-bh}" width="{bw}" height="{bh}" rx="12" fill="#15141C"/>')
        out.append(f'<rect class="bar" style="animation-delay:{0.08*i:.2f}s" x="{x}" y="{by0-h}" width="{bw}" height="{h}" rx="12" fill="{col}"/>')
        if v:
            out.append(f'<text class="num" style="animation-delay:{0.6+0.08*i:.2f}s" x="{x+bw/2}" y="{by0-h-10}" text-anchor="middle" font-family="{M}" font-size="14" fill="#F5F3FA">{v}</text>')
        out.append(f'<text x="{x+bw/2}" y="{by0+28}" text-anchor="middle" font-family="{M}" font-size="13" fill="{"#F5F3FA" if k == s["months"][-1] else "#807A90"}">{MESES[k[1]-1]}</text>')
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%d/%m/%Y")
    out.append(f'<text x="{W-48}" y="{H-24}" text-anchor="end" font-family="{M}" font-size="11" fill="#5E5970">atualizado em {stamp} · gerado pelo workflow da cobrinha</text>')

    css = """
.bar{transform-box:fill-box;transform-origin:bottom;animation:grow 1.2s cubic-bezier(.2,.8,.2,1) both}
@keyframes grow{from{transform:scaleY(0)}to{transform:scaleY(1)}}
.num,.tile{animation:fade .8s ease-out both}
@keyframes fade{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{s["total"]} contribuições no último ano. Melhor dia: {bc}. Mês mais ativo: {MESES[bm-1]}.">
<defs><style>{font_css()}{css}</style>
<pattern id="leds" width="22" height="22" patternUnits="userSpaceOnUse"><rect x="5" y="5" width="12" height="12" rx="3" fill="#fff" opacity=".035"/></pattern>
<radialGradient id="g" cx=".8" cy="1" r=".7"><stop offset="0" stop-color="#8B5CF6" stop-opacity=".28"/><stop offset="1" stop-color="#8B5CF6" stop-opacity="0"/></radialGradient>
<clipPath id="c"><rect width="{W}" height="{H}" rx="28"/></clipPath></defs>
<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="#0D0D12"/><rect width="{W}" height="{H}" fill="url(#leds)"/><rect width="{W}" height="{H}" fill="url(#g)"/>{"".join(out)}</g>
<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="28" fill="none" stroke="#25232F"/></svg>'''


if __name__ == "__main__":
    html = fetch(USER) if not os.environ.get("STATS_HTML") else open(os.environ["STATS_HTML"]).read()
    s = stats(parse(html))
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    open(OUT, "w").write(render(s))
    print(f"{OUT}: {s['total']} contribuições, melhor dia {s['best_day']}, mês mais ativo {s['best_month']}")
