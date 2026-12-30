"""Cenas animadas do video longo do Futebol Raiz em HyperFrames (HTML -> MP4), sem imagem de IA.
Estilo: revista esportiva anos 80 (creme, tinta, amarelo, azul, vermelho, verde; retícula).
Aprovado pelo Marcelo em 13/12/2026 (Sarria 82). Cada cena do roteiro traz {"narration", "cena": {"tipo", ...}}.
O tempo de cada elemento vem do "gatilho": trecho da fala; o elemento entra quando a voz chega nele
(estimado pela posicao do trecho no texto). Se o tipo ou os dados vierem errados, cai numa cena de texto simples.

Tipos: titulo, lista, placares, cartoes, selos, citacao, linha_do_tempo, numero, lance, escalacao, placar.
"""
import html
import json
import re
import unicodedata

AM, AZ, VM, CR, TI, VE, CINZA = "#e8b931", "#3d5a8a", "#b5452f", "#efe6d2", "#1e1a16", "#2f5d3a", "#8c8577"
PALETA = {"amarelo": AM, "azul": AZ, "vermelho": VM, "verde": VE, "branco": "#f7f3ea", "preto": TI, "celeste": "#7fb3d5",
          "laranja": "#e07b2e", "grena": "#7a2333", "cinza": CINZA, "roxo": "#5b3f7a"}
CLARAS = {AM, "#f7f3ea", "#7fb3d5", "#e07b2e"}
DESTAQUE = {"vermelho": VM, "verde": VE, "azul": AZ, "amarelo": AM, "preto": TI}
CARD = 3.5  # placa de capitulo (s)

CSS = f"""
    #root {{ position: absolute; inset: 0; background: {CR}; overflow: hidden; }}
    .tex {{ position: absolute; inset: 0; background-image: radial-gradient(rgba(30,26,22,0.10) 1.2px, transparent 1.6px); background-size: 7px 7px; }}
    .campo {{ position: absolute; left: 160px; top: 210px; width: 1600px; height: 800px; }}
    .lin {{ position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; }}
    .cap {{ position: absolute; left: 160px; top: 62px; width: 1600px; font-family: "League Gothic"; line-height: 1; color: {TI}; white-space: nowrap; }}
    .tok {{ position: absolute; width: 220px; display: flex; flex-direction: column; align-items: center; }}
    .dot {{ width: 58px; height: 58px; border-radius: 50%; border: 6px solid {TI}; }}
    .nm {{ margin-top: 6px; padding: 1px 12px; background: {CR}; border: 4px solid {TI}; font-family: "Oswald"; font-weight: 700; font-size: 28px; color: {TI}; white-space: nowrap; }}
    .tag {{ position: absolute; padding: 4px 16px; border: 5px solid {TI}; font-family: "League Gothic"; font-size: 54px; line-height: 1; color: {CR}; white-space: nowrap; }}
    .bola {{ position: absolute; left: 0; top: 0; width: 34px; height: 34px; border-radius: 50%; background: #fff; border: 5px solid {TI}; }}
    .gol {{ position: absolute; left: 360px; top: 470px; width: 1200px; padding: 16px 0; text-align: center; font-family: "League Gothic"; font-size: 150px; line-height: 1; border: 8px solid {TI}; white-space: nowrap; }}
    .big {{ position: absolute; left: 160px; width: 1600px; text-align: center; font-family: "League Gothic"; line-height: 1.02; color: {TI}; }}
    .selo {{ position: absolute; padding: 12px 30px; border: 6px solid {TI}; font-family: "League Gothic"; line-height: 1; color: {CR}; text-align: center; white-space: nowrap; }}
    .card {{ position: absolute; height: 380px; border: 8px solid {TI}; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; padding: 0 20px; }}
    .card b {{ font-family: "League Gothic"; font-weight: 400; line-height: 1; white-space: nowrap; }}
    .card i {{ font-style: normal; font-family: "Oswald"; font-weight: 700; line-height: 1.15; margin-top: 14px; }}
    .row {{ position: absolute; left: 260px; width: 1400px; height: 120px; display: flex; align-items: stretch; border: 7px solid {TI}; }}
    .row span {{ display: flex; align-items: center; justify-content: center; font-family: "League Gothic"; line-height: 1; white-space: nowrap; overflow: hidden; }}
    .row .ra, .row .rb {{ flex: 1; }}
    .row .rs {{ width: 260px; background: {TI}; color: {CR}; font-size: 92px; }}
    .num {{ position: absolute; left: 260px; width: 1400px; height: 120px; display: flex; align-items: center; }}
    .num b {{ flex: none; width: 110px; height: 110px; border-radius: 50%; background: {VM}; border: 6px solid {TI}; color: {CR}; font-family: "League Gothic"; font-weight: 400; font-size: 76px; display: flex; align-items: center; justify-content: center; }}
    .num i {{ font-style: normal; margin-left: 34px; font-family: "League Gothic"; color: {TI}; white-space: nowrap; }}
    .quote {{ position: absolute; left: 260px; width: 1400px; padding: 50px 70px; background: {TI}; border: 8px solid {AM}; }}
    .quote b {{ display: block; font-family: "League Gothic"; font-weight: 400; line-height: 1.05; color: {CR}; }}
    .quote i {{ display: block; margin-top: 26px; font-style: normal; font-family: "Oswald"; font-weight: 700; font-size: 38px; letter-spacing: 0.06em; color: {AM}; }}
    .ano {{ position: absolute; top: 470px; width: 360px; text-align: center; }}
    .ano b {{ display: block; margin: 0 auto; width: 46px; height: 46px; border-radius: 50%; background: {VM}; border: 6px solid {TI}; }}
    .ano i {{ display: block; margin-top: 16px; font-style: normal; font-family: "League Gothic"; font-size: 110px; line-height: 1; color: {TI}; }}
    .ano u {{ display: block; margin-top: 8px; text-decoration: none; font-family: "Oswald"; font-weight: 700; line-height: 1.15; color: {VE}; }}
    .board {{ position: absolute; left: 360px; top: 170px; width: 1200px; height: 400px; background: {TI}; outline: 8px solid {AM}; outline-offset: -26px; }}
    .bteam {{ position: absolute; top: 140px; width: 320px; text-align: center; font-family: "League Gothic"; line-height: 1; color: {CR}; white-space: nowrap; }}
    .bwin {{ position: absolute; top: 70px; width: 170px; height: 260px; overflow: hidden; background: {CR}; border: 6px solid {AM}; }}
    .bcol {{ display: flex; flex-direction: column; }}
    .bcol span {{ height: 248px; font-family: "League Gothic"; font-size: 250px; line-height: 248px; text-align: center; color: {TI}; }}
    .mk {{ position: absolute; width: 200px; display: flex; flex-direction: column; align-items: center; }}
    .pin {{ width: 34px; height: 34px; border-radius: 50%; border: 5px solid {TI}; }}
    .mmin {{ font-family: "Oswald"; font-weight: 700; font-size: 30px; color: {TI}; }}
    .mwho {{ font-family: "League Gothic"; font-size: 44px; line-height: 1; color: {TI}; white-space: nowrap; }}
"""

CAMPO_SVG = f"""<svg id="{{p}}-campo" class="campo" viewBox="0 0 1600 800">
      <rect x="0" y="0" width="1600" height="800" fill="#7c9a6a" stroke="{TI}" stroke-width="8"/>
      <g fill="none" stroke="{CR}" stroke-width="6">
        <path d="M24 24 H1576 V776 H24 Z"/><path d="M800 24 V776"/><circle cx="800" cy="400" r="110"/>
        <path d="M24 170 H250 V630 H24"/><path d="M1576 170 H1350 V630 H1576"/>
        <path d="M24 290 H104 V510 H24"/><path d="M1576 290 H1496 V510 H1576"/>
      </g>
      <rect x="2" y="340" width="22" height="120" fill="{CR}" stroke="{TI}" stroke-width="5"/>
      <rect x="1576" y="340" width="22" height="120" fill="{CR}" stroke="{TI}" stroke-width="5"/>
    </svg>"""


def px(x, y):  # % do campo -> px na tela (campo 1600x800 em x 160, y 210)
    return 160 + 16 * x, 210 + 8 * y


def esc(s):
    return html.escape(str(s or "").strip().upper())


def fit(txt, maxw, size, k=0.42, minimo=40):
    """tamanho de fonte para caber em maxw (League Gothic ~0.42 em por letra maiuscula)."""
    n = max(len(str(txt)), 1)
    return int(max(minimo, min(size, maxw / (k * n))))


def norm(s):
    s = unicodedata.normalize("NFD", str(s or "").lower())
    return re.sub(r"\s+", " ", "".join(c for c in s if unicodedata.category(c) != "Mn" and (c.isalnum() or c.isspace()))).strip()


def cor_fundo(nome):
    return PALETA.get(norm(nome), None)


def texto_sobre(cor):
    return TI if cor in CLARAS else CR


class Cena:
    def __init__(s, pid, d, narr, vd, cores):
        s.p, s.d, s.vd = pid, d, vd
        s.narr = norm(narr)
        s.back, s.lines, s.front, s.js, s.pos, s.n = [], [], [], [], {}, 0
        s.base, s.lastcap, s.gols = {}, None, []
        s.cores = cores  # nome do time (normalizado) -> cor

    # ---------- tempo ----------
    def T(s, gat, default):
        """segundo em que o trecho 'gat' e falado (proporcional a posicao no texto)."""
        t = default
        g = norm(gat)
        if g and s.narr:
            k = s.narr.find(g)
            if k < 0:  # tenta so as 2 primeiras palavras
                k = s.narr.find(" ".join(g.split()[:2])) if len(g.split()) > 1 else -1
            if k >= 0:
                t = s.vd * k / max(len(s.narr), 1)
        return round(max(0.0, min(float(t), s.d - 1.0)), 2)

    def seq(s, n, ini=0.6, fim=None):
        fim = fim if fim is not None else max(ini + 0.5, s.d - 2.0)
        return [round(ini + (fim - ini) * k / max(n, 1), 2) for k in range(n)]

    def time_cor(s, nome, padrao=CINZA):
        return s.cores.get(norm(nome), padrao)

    def uid(s, base):
        s.n += 1
        return f"{s.p}-{base}{s.n}"

    # ---------- elementos ----------
    def campo(s, t=0.0):
        s.back.append(CAMPO_SVG.replace("{p}", s.p))
        s.js.append(f'tl.fromTo("#{s.p}-campo", {{ opacity: 0, scale: 0.97 }}, {{ opacity: 1, scale: 1, duration: 0.45, ease: "power2.out" }}, {t});')

    def cap(s, txt, t, cor=TI):
        e = s.uid("cap")
        if s.lastcap:
            s.js.append(f'tl.to("#{s.lastcap}", {{ opacity: 0, duration: 0.2 }}, {max(t - 0.2, 0)});')
        s.lastcap = e
        s.front.append(f'<div id="{e}" class="cap" style="color:{cor};font-size:{fit(txt, 1600, 104)}px">{esc(txt)}</div>')
        s.js.append(f'tl.fromTo("#{e}", {{ opacity: 0, x: -50 }}, {{ opacity: 1, x: 0, duration: 0.35, ease: "power3.out" }}, {t});')

    def big(s, txt, top, size, t, cor=TI, tout=None):
        e = s.uid("big")
        s.front.append(f'<div id="{e}" class="big" style="top:{top}px;font-size:{size}px;color:{cor}" data-layout-allow-overlap>{txt}</div>')
        s.js.append(f'tl.fromTo("#{e}", {{ opacity: 0, y: 40 }}, {{ opacity: 1, y: 0, duration: 0.4, ease: "back.out(1.6)" }}, {t});')
        if tout:
            s.js.append(f'tl.to("#{e}", {{ opacity: 0, duration: 0.25 }}, {tout});')
        return e

    def selo(s, txt, cx, top, cor, t, rot=-3, maxw=1500, size=84):
        """selo centralizado em cx."""
        e = s.uid("selo")
        fs = fit(txt, maxw - 60, size)
        w = min(maxw, int(0.42 * fs * max(len(str(txt)), 1)) + 72)
        s.front.append(f'<div id="{e}" class="selo" style="left:{int(cx - w / 2)}px;top:{top}px;width:{w}px;font-size:{fs}px;background:{cor};color:{texto_sobre(cor)};padding:12px 0" data-layout-allow-overlap>{esc(txt)}</div>')
        s.js.append(f'tl.fromTo("#{e}", {{ opacity: 0, scale: 1.8, rotation: {rot * 3} }}, {{ opacity: 1, scale: 1, rotation: {rot}, duration: 0.3, ease: "power4.out" }}, {t});')
        return e

    def card(s, b, i, left, top, w, cor, t):
        e = s.uid("card")
        tc = texto_sobre(cor)
        fb = fit(b, w - 60, 120)
        fi = fit(i, w - 60, 44, k=0.62, minimo=26) if i else 44
        sub = f"<i style=\"font-size:{fi}px\">{esc(i)}</i>" if i else ""
        s.front.append(f'<div id="{e}" class="card" style="left:{left}px;top:{top}px;width:{w}px;background:{cor};color:{tc}"><b style="font-size:{fb}px">{esc(b)}</b>{sub}</div>')
        s.js.append(f'tl.fromTo("#{e}", {{ opacity: 0, y: 60 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "back.out(1.5)" }}, {t});')

    def row(s, a, ga, gb, b, top, t):
        e = s.uid("row")
        ca, cb = s.time_cor(a), s.time_cor(b)
        meio = f"{esc(ga)} × {esc(gb)}" if str(gb).strip() != "" else esc(ga)
        fa, fb = fit(a, 520, 78), fit(b, 520, 78)
        fm = fit(meio, 230, 92)
        s.front.append(f'<div id="{e}" class="row" style="top:{top}px"><span class="ra" style="background:{ca};color:{texto_sobre(ca)};font-size:{fa}px">{esc(a)}</span>'
                       f'<span class="rs" style="font-size:{fm}px">{meio}</span><span class="rb" style="background:{cb};color:{texto_sobre(cb)};font-size:{fb}px">{esc(b)}</span></div>')
        s.js.append(f'tl.fromTo("#{e}", {{ opacity: 0, x: -120 }}, {{ opacity: 1, x: 0, duration: 0.4, ease: "power3.out" }}, {t});')

    def jog(s, pid, nome, cor, x, y, t, rotulo=True):
        X, Y = px(x, y)
        e = f"{s.p}-{pid}"
        nm = f'<div class="nm">{esc(nome)}</div>' if rotulo and nome else ""
        s.front.append(f'<div id="{e}" class="tok" style="left:{X - 110:.0f}px;top:{Y - 35:.0f}px"><div class="dot" style="background:{cor}"></div>{nm}</div>')
        s.js.append(f'tl.fromTo("#{e}", {{ opacity: 0, scale: 0.3, x: 0, y: 0 }}, {{ opacity: 1, scale: 1, duration: 0.3, ease: "back.out(2)" }}, {t});')
        s.pos[pid] = (X, Y, X, Y)

    def mov(s, pid, x, y, t, d=0.7):
        bx, by, cx, cy = s.pos[pid]
        X, Y = px(x, y)
        e = f"{s.p}-{pid}"
        s.js.append(f'tl.fromTo("#{e}", {{ x: {cx - bx:.0f}, y: {cy - by:.0f} }}, {{ x: {X - bx:.0f}, y: {Y - by:.0f}, duration: {d}, ease: "power1.inOut" }}, {t});')
        s.pos[pid] = (bx, by, X, Y)

    def bola(s, X, Y, t):
        s.front.append(f'<div id="{s.p}-bola" class="bola"></div>')
        s.js.append(f'tl.fromTo("#{s.p}-bola", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.2 }}, {t});')
        s.pos["bola"] = (X, Y)
        s.base[f"{s.p}-bola"] = (X - 17, Y - 17)

    def bola_para(s, X, Y, t, d=0.6, cor=TI, traco=True):
        cx, cy = s.pos["bola"]
        if traco:
            e = s.uid("ln")
            L = ((X - cx) ** 2 + (Y - cy) ** 2) ** 0.5 or 1
            s.lines.append(f'<line id="{e}" x1="{cx:.0f}" y1="{cy:.0f}" x2="{X:.0f}" y2="{Y:.0f}" stroke="{cor}" stroke-width="7" stroke-linecap="round" stroke-dasharray="{L:.0f}"/>')
            s.js.append(f'tl.fromTo("#{e}", {{ strokeDashoffset: {L:.0f} }}, {{ strokeDashoffset: 0, duration: {d}, ease: "power1.out" }}, {t});')
        s.js.append(f'tl.fromTo("#{s.p}-bola", {{ x: {cx - 17:.0f}, y: {cy - 17:.0f} }}, {{ x: {X - 17:.0f}, y: {Y - 17:.0f}, duration: {d}, ease: "power1.out" }}, {t});')
        s.pos["bola"] = (X, Y)

    def gol(s, nome, cor, t):
        e = s.uid("gol")
        txt = f"GOL! {esc(nome)}"
        s.front.append(f'<div id="{e}" class="gol" style="background:{cor};color:{texto_sobre(cor)};font-size:{fit(txt, 1120, 150)}px" data-layout-allow-overlap>{txt}</div>')
        s.js.append(f'tl.fromTo("#{e}", {{ opacity: 0, scale: 1.7, rotation: -4 }}, {{ opacity: 1, scale: 1, rotation: -2, duration: 0.3, ease: "power4.out" }}, {t});')
        s.js.append(f'tl.to("#{e}", {{ opacity: 0, duration: 0.3 }}, {min(t + 1.9, s.d - 0.3):.2f});')
        s.gols.append(t)

    def html(s):
        lines = f'<svg class="lin" viewBox="0 0 1920 1080" data-layout-ignore>{"".join(s.lines)}</svg>' if s.lines else ""
        body = "\n    ".join(s.back + [lines] + s.front)
        js = ([f'tl.fromTo("#{s.p}-cam", {{ scale: 1 }}, {{ scale: 1.04, duration: {s.d}, ease: "none" }}, 0);']
              + [f'tl.set("#{k}", {{ x: {v[0]:.0f}, y: {v[1]:.0f} }}, 0);' for k, v in s.base.items()] + s.js)
        return f"""<template>
  <style>{CSS}</style>
  <div id="root" data-composition-id="{s.p}" data-width="1920" data-height="1080">
    <div id="{s.p}-cam" style="position:absolute;inset:0">
    {body}
    </div>
    <div class="tex" data-layout-ignore></div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    {chr(10).join('    ' + j for j in js).strip()}
    window.__timelines["{s.p}"] = tl;
  </script>
</template>
"""


ROT = [-3, 2, -2, 3, -1, 2]


def lst(v, n):
    return [x for x in (v or []) if x][:n] if isinstance(v, list) else []


# ---------------- tipos de cena ----------------
def t_titulo(c, d):
    linhas = lst(d.get("linhas"), 3) or ([{"texto": d.get("texto")}] if d.get("texto") else [])
    if not linhas:
        raise ValueError("titulo sem linhas")
    tem_selo = bool(d.get("selo"))
    sizes = [fit(l.get("texto", l) if isinstance(l, dict) else l, 1600, 230 if k == 0 else 150) for k, l in enumerate(linhas)]
    alt = sum(int(z * 1.08) + 40 for z in sizes) + (170 if tem_selo else 0)
    top = max(90, (1080 - alt) // 2)
    for k, (l, z) in enumerate(zip(linhas, sizes)):
        l = l if isinstance(l, dict) else {"texto": l}
        cor = DESTAQUE.get(norm(l.get("cor")), TI if k == 0 else [VM, VE][k % 2])
        t = 0.0 if k == 0 else c.T(l.get("gatilho"), 1.2 + 1.8 * k)
        c.big(esc(l.get("texto")), top, z, t, cor)
        top += int(z * 1.08) + 40
    if tem_selo:
        c.selo(d["selo"], 960, min(top + 20, 900), VM, c.T(d.get("selo_gatilho"), c.d * 0.7))


def t_lista(c, d):
    itens = lst(d.get("itens"), 4)
    if not itens:
        raise ValueError("lista vazia")
    passo = 175 if len(itens) <= 3 else 160
    top0 = max(90, (1080 - (200 + passo * len(itens))) // 2)
    c.big(esc(d.get("titulo") or "NO VÍDEO DE HOJE"), top0, fit(d.get("titulo") or "NO VÍDEO DE HOJE", 1600, 160), 0)
    padrao = c.seq(len(itens), 1.0)
    for k, it in enumerate(itens):
        it = it if isinstance(it, dict) else {"texto": it}
        e = c.uid("num")
        txt = it.get("texto", "")
        c.front.append(f'<div id="{e}" class="num" style="top:{top0 + 210 + passo * k}px"><b>{int(it.get("n") or k + 1)}</b><i style="font-size:{fit(txt, 1240, 112)}px">{esc(txt)}</i></div>')
        c.js.append(f'tl.fromTo("#{e}", {{ opacity: 0, x: -80 }}, {{ opacity: 1, x: 0, duration: 0.4, ease: "back.out(1.5)" }}, {c.T(it.get("gatilho"), padrao[k])});')


def t_placares(c, d):
    jogos = lst(d.get("jogos"), 3)
    if not jogos:
        raise ValueError("placares vazio")
    c.cap(d.get("titulo") or "", 0.0) if d.get("titulo") else None
    padrao = c.seq(len(jogos), 0.8)
    for k, j in enumerate(jogos):
        c.row(j.get("a", ""), j.get("ga", ""), j.get("gb", ""), j.get("b", ""), 260 + 175 * k, c.T(j.get("gatilho"), padrao[k]))
    if d.get("selo"):
        c.selo(d["selo"], 960, 820, VM, c.T(d.get("selo_gatilho"), c.d * 0.75), rot=-1)


def t_cartoes(c, d):
    cs = lst(d.get("cartoes"), 3)
    if len(cs) < 2:
        raise ValueError("cartoes precisa de 2 ou 3")
    if d.get("titulo"):
        c.big(esc(d["titulo"]), 150, fit(d["titulo"], 1600, 140), 0)
    n = len(cs)
    w, lefts = (700, [220, 1000]) if n == 2 else (500, [160, 710, 1260])
    padrao = c.seq(n, 0.8)
    for k, x in enumerate(cs):
        cor = c.time_cor(x.get("time") or x.get("titulo"), [AM, AZ, VE][k]) if not x.get("cor") else PALETA.get(norm(x["cor"]), [AM, AZ, VE][k])
        c.card(x.get("titulo", ""), x.get("texto", ""), lefts[k], 360, w, cor, c.T(x.get("gatilho"), padrao[k]))
    if d.get("selo"):
        c.selo(d["selo"], 960, 830, VM, c.T(d.get("selo_gatilho"), c.d * 0.75), rot=-2)


def t_selos(c, d):
    ss = lst(d.get("selos"), 4)
    if not ss:
        raise ValueError("selos vazio")
    tit = d.get("titulo")
    if tit:
        c.big(esc(tit), 200, fit(tit, 1600, 180), 0, DESTAQUE.get(norm(d.get("cor")), TI))
    padrao = c.seq(len(ss), 1.0)
    pos = {1: [(960, 600)], 2: [(560, 600), (1360, 600)], 3: [(560, 540), (1360, 540), (960, 780)],
           4: [(560, 520), (1360, 520), (560, 760), (1360, 760)]}[len(ss)]
    for k, x in enumerate(ss):
        x = x if isinstance(x, dict) else {"texto": x}
        cor = PALETA.get(norm(x.get("cor")), [VM, AZ, VE, AM][k % 4])
        cx, top = pos[k]
        c.selo(x.get("texto", ""), cx, top, cor, c.T(x.get("gatilho"), padrao[k]), rot=ROT[k], maxw=1500 if len(ss) == 1 else 760,
               size=150 if len(ss) == 1 else 104)


def t_citacao(c, d):
    txt = d.get("texto")
    if not txt:
        raise ValueError("citacao sem texto")
    top = 320
    if d.get("titulo"):
        c.big(esc(d["titulo"]), 110, fit(d["titulo"], 1600, 130), 0)
    else:
        top = 260
    n = len(str(txt))
    size = 96 if n <= 60 else 80 if n <= 100 else 66
    e = c.uid("q")
    c.front.append(f'<div id="{e}" class="quote" style="top:{top}px"><b style="font-size:{size}px">“{esc(txt)}”</b><i>{esc(d.get("autor"))}</i></div>')
    c.js.append(f'tl.fromTo("#{e}", {{ opacity: 0, y: 60, rotation: -1 }}, {{ opacity: 1, y: 0, rotation: -1, duration: 0.5, ease: "back.out(1.4)" }}, {c.T(d.get("gatilho"), 0.6 if d.get("titulo") else 0.1)});')


def t_linha(c, d):
    itens = lst(d.get("itens"), 4)
    if len(itens) < 2:
        raise ValueError("linha do tempo precisa de 2 a 4")
    if d.get("titulo"):
        c.big(esc(d["titulo"]), 110, fit(d["titulo"], 1600, 140), 0)
    n = len(itens)
    gap = 1300 / (n - 1)
    e = c.uid("eixo")
    c.front.append(f'<div id="{e}" style="position:absolute;left:310px;top:510px;width:1300px;height:12px;background:{TI};transform-origin:left center"></div>')
    c.js.append(f'tl.fromTo("#{e}", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.6, ease: "power2.inOut" }}, 0.1);')
    padrao = c.seq(n, 0.5)
    for k, it in enumerate(itens):
        a = c.uid("ano")
        leg = it.get("legenda", "")
        c.front.append(f'<div id="{a}" class="ano" style="left:{310 + gap * k - 180:.0f}px"><b></b><i>{esc(it.get("ano"))}</i><u style="font-size:{fit(leg, 340, 34, k=0.62, minimo=22)}px">{esc(leg)}</u></div>')
        c.js.append(f'tl.fromTo("#{a}", {{ opacity: 0, y: 40 }}, {{ opacity: 1, y: 0, duration: 0.35, ease: "back.out(2)" }}, {c.T(it.get("gatilho"), padrao[k])});')
    if d.get("selo"):
        c.selo(d["selo"], 960, 840, VM, c.T(d.get("selo_gatilho"), c.d * 0.75), rot=-1)


def t_numero(c, d):
    num = str(d.get("numero") or "").strip()
    if not num:
        raise ValueError("numero vazio")
    top = 110
    if d.get("titulo"):
        c.big(esc(d["titulo"]), top, fit(d["titulo"], 1600, 130), 0)
        top = 270
    c.big(esc(num), top, fit(num, 1500, 320), 0.2 if top > 110 else 0, VM)
    if d.get("legenda"):
        c.big(esc(d["legenda"]), top + 360, fit(d["legenda"], 1600, 96), c.T(d.get("gatilho"), 1.2))
    if d.get("selo"):
        c.selo(d["selo"], 960, 880, VE, c.T(d.get("selo_gatilho"), c.d * 0.7), rot=-2)


def _clamp(v, a, b, padrao):
    try:
        return max(a, min(b, float(v)))
    except (TypeError, ValueError):
        return padrao


def t_lance(c, d):
    jog = lst(d.get("jogadores"), 8)
    if not jog:
        raise ValueError("lance sem jogadores")
    ta, tb = d.get("time_a") or "", d.get("time_b") or ""
    ca = c.time_cor(ta, AM)
    cb = c.time_cor(tb, AZ)
    if cb == ca:
        cb = "#f7f3ea" if ca != "#f7f3ea" else AZ
    c.campo(0)
    if d.get("legenda"):
        c.cap(d["legenda"], 0.1)
    ids = {}
    for k, j in enumerate(jog):
        pid = f"j{k}"
        lado = "b" if str(j.get("time", "a")).lower().startswith("b") else "a"
        x, y = _clamp(j.get("x"), 2, 98, 50), _clamp(j.get("y"), 6, 94, 50)
        c.jog(pid, j.get("nome", ""), ca if lado == "a" else cb, x, y, 0.25 + 0.08 * k)
        ids[norm(j.get("nome", ""))] = (pid, lado)
    def achar(nome):
        n = norm(nome)
        if n in ids:
            return ids[n]
        for k2, v in ids.items():
            if n and (n in k2 or k2 in n):
                return v
        return None
    acoes = lst(d.get("acoes"), 7)
    dono = achar(d.get("bola")) or achar((acoes[0] if acoes else {}).get("de")) or next(iter(ids.values()))
    bx, by = c.pos[dono[0]][2], c.pos[dono[0]][3]
    c.bola(bx + 26, by - 10, 0.9)
    padrao = c.seq(len(acoes) or 1, 1.4, max(2.0, c.d - 2.6))
    ultimo = 1.0
    for k, a in enumerate(acoes):
        tipo = norm(a.get("tipo"))
        t = max(c.T(a.get("gatilho"), padrao[k]), ultimo + 0.25)
        t = min(t, c.d - 1.2)
        alvo = achar(a.get("jogador"))
        cor_l = ca if dono[1] == "a" else cb
        cor_l = TI if cor_l in ("#f7f3ea", CR) else cor_l
        if tipo == "passe" and alvo:
            _, _, X, Y = c.pos[alvo[0]]
            c.bola_para(X + 26, Y - 10, t, 0.6, cor_l)
            dono = alvo
            ultimo = t + 0.6
        elif tipo in ("conduz", "corre") and (alvo or tipo == "conduz"):
            quem = alvo or dono
            x, y = _clamp(a.get("x"), 2, 98, 50), _clamp(a.get("y"), 6, 94, 50)
            c.mov(quem[0], x, y, t, 0.9)
            if tipo == "conduz" or quem == dono:
                X, Y = px(x, y)
                c.bola_para(X + 26, Y - 10, t, 0.9, cor_l, False)
                dono = quem
            ultimo = t + 0.9
        elif tipo in ("chute", "gol", "defesa", "fora"):
            ataca_dir = dono[1] == "a"
            gx = 99 if ataca_dir else 1
            gy = _clamp(a.get("y"), 42, 58, 48 + (k % 3) * 2)
            X, Y = px(gx, gy)
            if tipo == "fora":
                X, Y = px(gx, 34)
            c.bola_para(X, Y, t, 0.45, cor_l)
            if tipo == "gol":
                nome = ta if dono[1] == "a" else tb
                c.gol(nome or "GOL", ca if dono[1] == "a" else cb, round(t + 0.45, 2))
            elif tipo == "defesa":
                # goleiro: jogador do outro time mais perto do gol
                outros = [(abs(c.pos[p][2] - X), p) for nn, (p, l) in ids.items() if l != dono[1]]
                if outros:
                    gk = min(outros)[1]
                    c.mov(gk, gx - (1.5 if ataca_dir else -1.5), gy, t + 0.05, 0.4)
                c.selo(a.get("texto") or "DEFENDEU!", 960, 880, VM, round(t + 0.5, 2))
            ultimo = t + 2.0
    if d.get("selo"):
        c.selo(d["selo"], 960, 880, VM, max(c.T(d.get("selo_gatilho"), c.d * 0.8), ultimo), rot=-2)


FORM = {3: [3, 4, 3], 4: [4, 3, 3]}


def t_escalacao(c, d):
    nomes = [n for n in (d.get("jogadores") or []) if n][:11]
    if len(nomes) < 7:
        raise ValueError("escalacao curta")
    try:
        linhas = [int(x) for x in str(d.get("formacao") or "4-3-3").split("-") if x.strip()]
    except ValueError:
        linhas = [4, 3, 3]
    if sum(linhas) != len(nomes) - 1:
        linhas = [4, 3, 3] if len(nomes) == 11 else [len(nomes) - 1]
    cor = c.time_cor(d.get("time"), AM)
    c.campo(0)
    c.cap(d.get("titulo") or d.get("time") or "", 0.1)
    slots = [(7, 50)]
    xs = [22 + (70 - 22) * k / max(len(linhas) - 1, 1) for k in range(len(linhas))]
    for x, n in zip(xs, linhas):
        for j in range(n):
            slots.append((x, 50 if n == 1 else 14 + 72 * j / (n - 1)))
    ids = {}
    for k, (nm, (x, y)) in enumerate(zip(nomes, slots)):
        c.jog(f"e{k}", nm, cor, x, y, 0.3 + 0.07 * k)
        ids[norm(nm)] = f"e{k}"
    dest = lst(d.get("destaques"), 4)
    padrao = c.seq(len(dest) or 1, 2.0)
    for k, ds in enumerate(dest):
        pid = ids.get(norm(ds.get("nome"))) or next((v for kk, v in ids.items() if norm(ds.get("nome")) and norm(ds.get("nome")) in kk), None)
        if not pid:
            continue
        t = c.T(ds.get("gatilho"), padrao[k])
        X, Y = c.pos[pid][2], c.pos[pid][3]
        e = c.uid("tag")
        rot = esc(ds.get("rotulo") or ds.get("nome"))
        fs = fit(rot, 420, 54)
        c.front.append(f'<div id="{e}" class="tag" style="left:{X - 110:.0f}px;top:{Y - 120:.0f}px;background:{VM};font-size:{fs}px" data-layout-allow-overlap>{rot}</div>')
        c.js.append(f'tl.fromTo("#{e}", {{ opacity: 0, y: 20 }}, {{ opacity: 1, y: 0, duration: 0.3, ease: "back.out(2)" }}, {t});')
        c.js.append(f'tl.fromTo("#{c.p}-{pid}", {{ scale: 1 }}, {{ scale: 1.25, duration: 0.25, yoyo: true, repeat: 1 }}, {t});')
        fim = (c.T(dest[k + 1].get("gatilho"), padrao[k + 1]) - 0.2) if k + 1 < len(dest) else None
        if fim and fim > t + 0.5:
            c.js.append(f'tl.to("#{e}", {{ opacity: 0, duration: 0.2 }}, {fim:.2f});')
    if d.get("selo"):
        c.selo(d["selo"], 960, 940, VM, c.T(d.get("selo_gatilho"), c.d * 0.8), rot=-2)


def t_placar(c, d):
    a, b = d.get("a") or "", d.get("b") or ""
    try:
        ga, gb = int(d.get("ga")), int(d.get("gb"))
    except (TypeError, ValueError):
        raise ValueError("placar sem gols")
    gols = lst(d.get("gols"), 7)
    lado_g = lambda g: "b" if str(g.get("time", "a")).lower().startswith("b") or norm(g.get("time")) == norm(d.get("b")) else "a"
    qa = sum(1 for g in gols if lado_g(g) == "a")
    qb = len(gols) - qa
    ia, ib = max(0, ga - qa), max(0, gb - qb)  # placar no inicio da cena
    ga, gb = min(max(ga, ia + qa), 9), min(max(gb, ib + qb), 9)
    p = c.p
    if d.get("info"):
        e = c.uid("info")
        c.front.append(f'<div id="{e}" style="position:absolute;left:0;top:70px;width:1920px;text-align:center;font-family:Oswald;font-size:{fit(d["info"], 1700, 40, k=0.6, minimo=24)}px;letter-spacing:0.1em;color:{VE}">{esc(d["info"])}</div>')
        c.js.append(f'tl.fromTo("#{e}", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.4 }}, 0);')
    ca, cb = c.time_cor(a, AM), c.time_cor(b, AZ)
    col = lambda n: "".join(f"<span>{k}</span>" for k in range(n + 1))
    btop = 170 if gols else 260
    c.front.append(f'''<div id="{p}-board" class="board" style="top:{btop}px">
      <div class="bteam" style="left:30px;font-size:{fit(a, 300, 110)}px">{esc(a)}</div><div style="position:absolute;top:270px;left:90px;width:200px;height:14px;background:{ca}"></div>
      <div class="bteam" style="right:30px;font-size:{fit(b, 300, 110)}px">{esc(b)}</div><div style="position:absolute;top:270px;right:90px;width:200px;height:14px;background:{cb}"></div>
      <div class="bwin" style="left:385px" data-layout-allow-overflow><div id="{p}-ca" class="bcol">{col(ga)}</div></div>
      <div style="position:absolute;left:555px;top:130px;width:90px;text-align:center;font-family:'League Gothic';font-size:110px;color:{AM}">×</div>
      <div class="bwin" style="right:385px" data-layout-allow-overflow><div id="{p}-cb" class="bcol">{col(gb)}</div></div>
    </div>''')
    c.js.append(f'tl.fromTo("#{p}-board", {{ opacity: 0, scale: 0.9 }}, {{ opacity: 1, scale: 1, duration: 0.45, ease: "back.out(1.5)" }}, 0);')
    c.js.append(f'tl.set("#{p}-ca", {{ y: {-248 * ia} }}, 0); tl.set("#{p}-cb", {{ y: {-248 * ib} }}, 0);')
    if gols:
        c.front.append(f'<div id="{p}-bar" style="position:absolute;left:260px;top:860px;width:1400px;height:14px;background:{TI};transform-origin:left center"></div>')
        c.js.append(f'tl.fromTo("#{p}-bar", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.6, ease: "power2.inOut" }}, 0.4);')
    na, nb = ia, ib
    padrao = c.seq(len(gols) or 1, 1.2)
    ult = 0
    for k, g in enumerate(gols):
        lado = lado_g(g)
        if (lado == "a" and na >= ga) or (lado == "b" and nb >= gb):
            continue
        t = max(c.T(g.get("gatilho"), padrao[k]), ult + 0.3)
        ult = t
        m = _clamp(str(g.get("minuto", "")).rstrip("'").split("+")[0], 0, 120, 45 * (k + 1) / (len(gols) + 1))
        X = 260 + 1400 * min(m, 90) / 90
        e = c.uid("mk")
        top = 735 if k % 2 == 0 else 905
        c.front.append(f'<div id="{e}" class="mk" style="left:{X - 100:.0f}px;top:{top}px" data-layout-allow-overlap><div class="pin" style="background:{ca if lado == "a" else cb}"></div><div class="mmin">{int(m)}\'</div><div class="mwho">{esc(g.get("autor"))}</div></div>')
        c.js.append(f'tl.fromTo("#{e}", {{ opacity: 0, y: 30 }}, {{ opacity: 1, y: 0, duration: 0.35, ease: "back.out(2)" }}, {t});')
        if lado == "a":
            na += 1
            c.js.append(f'tl.to("#{p}-ca", {{ y: {-248 * na}, duration: 0.45, ease: "back.out(1.6)" }}, {t});')
        else:
            nb += 1
            c.js.append(f'tl.to("#{p}-cb", {{ y: {-248 * nb}, duration: 0.45, ease: "back.out(1.6)" }}, {t});')
    # placar final garantido
    tf = min(max(ult + 0.6, 1.0), c.d - 1.0)
    if na < ga:
        c.js.append(f'tl.to("#{p}-ca", {{ y: {-248 * ga}, duration: 0.45 }}, {tf:.2f});')
    if nb < gb:
        c.js.append(f'tl.to("#{p}-cb", {{ y: {-248 * gb}, duration: 0.45 }}, {tf:.2f});')
    if d.get("selo"):
        c.selo(d["selo"], 960, 615 if gols else 760, VM, max(c.T(d.get("selo_gatilho"), c.d * 0.8), tf), rot=-2, size=96)


# ---------------- cenas com imagem (30/12/2026, pedido do Marcelo): foto real, documento real, jornal ----------------
# A imagem vem do imagens.py do motor (duxmundi-render): fotos dos artigos da Wikipedia do tema e do Commons, so licenca
# livre, credito pequeno no rodape. Desenho de IA (Cloudflare) so quando falta foto: cartoon, SEM ROSTO.
PASTA = [None]


def tam_img(path):
    import subprocess
    try:
        o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", path],
                           capture_output=True, text=True, timeout=30).stdout.strip().split(",")
        return int(o[0]), int(o[1])
    except Exception:  # noqa: BLE001
        return 1200, 800


def _img(c, d):
    rel = d.get("_img")
    if not rel or not PASTA[0]:
        raise ValueError("sem imagem")
    w, h = tam_img(f"{PASTA[0]}/{rel}")
    return rel, max(0.5, min(2.2, w / max(h, 1)))


def _credito(c, txt):
    if txt:
        c.front.append(f'<div style="position:absolute;left:0;top:1030px;width:1920px;text-align:center;font-family:Oswald;font-size:20px;'
                       f'letter-spacing:0.05em;color:{CINZA}" data-layout-allow-overlap>{esc(txt)}</div>')


def _chave(c, txt, t, left, top, maxw, cor=VM):
    if not txt:
        return
    e = c.uid("ch")
    fs = fit(txt, maxw - 60, 96)
    c.front.append(f'<div id="{e}" style="position:absolute;left:{left:.0f}px;top:{top:.0f}px;max-width:{maxw:.0f}px;padding:6px 26px;background:{cor};'
                   f'border:6px solid {TI};font-family:\'League Gothic\';font-size:{fs}px;line-height:1.05;color:{texto_sobre(cor)};white-space:nowrap" data-layout-allow-overlap>{esc(txt)}</div>')
    c.js.append(f'tl.fromTo("#{e}", {{ opacity: 0, x: -80, rotation: -4 }}, {{ opacity: 1, x: 0, rotation: -2, duration: 0.45, ease: "back.out(1.6)" }}, {t});')


def t_foto(c, d):
    rel, ar = _img(c, d)
    lado = 1 if sum(map(ord, c.p)) % 2 else -1
    if ar < 0.95:  # retrato: foto alta de um lado, frase do outro
        bh = 820
        bw = bh * ar
        x, y = (1010 if lado > 0 else 910 - bw), 90
    else:
        bw = min(1320, 760 * ar)
        bh = bw / ar
        x, y = (1920 - bw) / 2 + lado * 50, max(60, (1080 - bh) / 2 - 40)
    e, im = c.uid("fo"), c.uid("im")
    c.back.append(f'<div id="{e}" style="position:absolute;left:{x - 18:.0f}px;top:{y - 18:.0f}px;width:{bw + 36:.0f}px;height:{bh + 36:.0f}px;background:#fff;'
                  f'padding:18px;border:6px solid {TI};box-shadow:18px 18px 0 {TI}">'
                  f'<div style="width:100%;height:100%;overflow:hidden"><img id="{im}" src="{rel}" style="width:100%;height:100%;object-fit:cover;'
                  f'filter:sepia(0.22) saturate(0.85) contrast(1.06)"></div></div>')
    rot = lado * (2 + sum(map(ord, c.p)) % 3)
    c.js.append(f'tl.fromTo("#{e}", {{ y: 900, rotation: {-rot * 3}, opacity: 1 }}, {{ y: 0, rotation: {rot * 0.4:.1f}, duration: 0.8, ease: "power3.out" }}, 0.05);')
    c.js.append(f'tl.to("#{e}", {{ rotation: {-rot * 0.3:.1f}, duration: {max(1.0, c.d - 0.9):.2f}, ease: "none" }}, 0.9);')
    c.js.append(f'tl.fromTo("#{im}", {{ scale: 1.04 }}, {{ scale: 1.18, xPercent: {-lado * 3}, duration: {c.d:.2f}, ease: "none" }}, 0);')
    t = c.T(d.get("gatilho"), 1.0)
    if ar < 0.95:
        _chave(c, d.get("chave"), t, 150 if lado > 0 else 1060, 470, 760)
    else:
        _chave(c, d.get("chave"), t, 120, 900, 1100)
    _credito(c, d.get("_credito"))


def t_documento(c, d):
    """papel real da epoca (jornal, ingresso, sumula, carta): entra na mesa e a camera desce lendo."""
    rel, ar = _img(c, d)
    bw = min(1100, 1500 * ar) if ar < 1 else min(1300, 900 * ar)
    bh = bw / ar
    x = (1920 - bw) / 2
    e, im = c.uid("doc"), c.uid("im")
    fita = lambda l, r: f'<div style="position:absolute;left:{l};top:-26px;width:190px;height:52px;background:rgba(232,185,49,0.75);transform:rotate({r}deg)"></div>'
    c.back.append(f'<div id="{e}" style="position:absolute;left:{x:.0f}px;top:90px;width:{bw:.0f}px;height:{bh:.0f}px;background:#fff;border:5px solid {TI};'
                  f'box-shadow:16px 16px 0 {TI}"><img id="{im}" src="{rel}" style="width:100%;height:100%;object-fit:cover;filter:sepia(0.25) contrast(1.05)">'
                  f'{fita("8%", -6)}{fita("72%", 5)}</div>')
    desce = max(0.0, bh - 900)
    c.js.append(f'tl.fromTo("#{e}", {{ opacity: 0, scale: 1.25, rotation: -4 }}, {{ opacity: 1, scale: 1, rotation: -1, duration: 0.7, ease: "power3.out" }}, 0.05);')
    c.js.append(f'tl.to("#{e}", {{ y: {-desce:.0f}, rotation: 0.6, scale: 1.04, duration: {max(1.0, c.d - 0.8):.2f}, ease: "sine.inOut" }}, 0.8);')
    _chave(c, d.get("chave"), c.T(d.get("gatilho"), 1.2), 110, 880, 1100, AZ)
    _credito(c, d.get("_credito"))


def t_jornal(c, d):
    """pagina de jornal da epoca: nome do jornal, data, manchete gigante (texto de verdade) e foto/desenho."""
    man = str(d.get("manchete") or "").strip()
    if not man:
        raise ValueError("jornal sem manchete")
    rel = d.get("_img")
    pw, ph = 1240, 1500
    e = c.uid("jn")
    fs = fit(man, pw - 120, 190, k=0.42, minimo=90)
    img = (f'<div style="margin:22px 60px 0;height:560px;border:4px solid {TI};overflow:hidden"><img id="{e}i" src="{rel}" style="width:100%;height:100%;object-fit:cover;'
           f'filter:grayscale(0.55) sepia(0.3) contrast(1.1)"></div>') if rel else ""
    col = "".join(f'<div style="flex:1;height:14px;margin:12px 0;background:#cfc6b2"></div>' for _ in range(3))
    c.back.append(f'<div id="{e}" style="position:absolute;left:{(1920 - pw) / 2:.0f}px;top:40px;width:{pw}px;height:{ph}px;background:#f4eedf;border:5px solid {TI};'
                  f'box-shadow:20px 20px 0 {TI};transform-origin:50% 0%">'
                  f'<div style="margin:30px 60px 0;text-align:center;font-family:\'League Gothic\';font-size:96px;line-height:1;color:{TI};border-bottom:6px double {TI};padding-bottom:10px">GAZETA DO FUTEBOL RAIZ</div>'
                  f'<div style="margin:8px 60px 0;font-family:Oswald;font-weight:700;font-size:26px;letter-spacing:0.12em;color:{TI};display:flex;justify-content:space-between">'
                  f'<span>{esc(d.get("data") or "")}</span><span>EDIÇÃO EXTRA</span></div>'
                  f'<div style="margin:18px 60px 0;text-align:center;font-family:\'League Gothic\';font-size:{fs}px;line-height:0.95;color:{TI}">{esc(man.upper())}</div>'
                  f'<div style="margin:10px 60px 0;text-align:center;font-family:Oswald;font-weight:700;font-size:{fit(d.get("subtitulo") or "", pw - 140, 40, k=0.5)}px;color:{VM}">{esc(d.get("subtitulo") or "")}</div>'
                  f'{img}<div style="margin:16px 60px;display:flex;gap:30px;flex-direction:column">{col}{col}</div></div>')
    c.js.append(f'tl.fromTo("#{e}", {{ scale: 2.2, rotation: 16, opacity: 0 }}, {{ scale: 0.68, rotation: -2, opacity: 1, duration: 0.8, ease: "power4.out" }}, 0.05);')
    c.js.append(f'tl.to("#{e}", {{ scale: 0.74, y: -120, rotation: -1, duration: {max(1.0, c.d - 1.0):.2f}, ease: "sine.inOut" }}, 0.9);')
    if rel:
        c.js.append(f'tl.fromTo("#{e}i", {{ scale: 1 }}, {{ scale: 1.1, duration: {c.d:.2f}, ease: "none" }}, 0);')
    _credito(c, d.get("_credito"))


TIPOS = {"titulo": t_titulo, "lista": t_lista, "placares": t_placares, "cartoes": t_cartoes, "selos": t_selos,
         "citacao": t_citacao, "linha_do_tempo": t_linha, "numero": t_numero, "lance": t_lance,
         "escalacao": t_escalacao, "placar": t_placar,
         "foto": t_foto, "documento": t_documento, "jornal": t_jornal}


def palavras_fortes(narr, n=5):
    w = re.findall(r"[\wÀ-ÿ]+", narr)
    return " ".join(w[:n])


def montar_cena(pid, d_cena, narr, vd, cores):
    """devolve (html, gols_locais, tipo_usado)."""
    spec = d_cena if isinstance(d_cena, dict) else {}
    tipo = norm(str(spec.get("tipo") or "").replace("_", " ").replace("-", " ")).replace(" ", "_")
    tipo = {"cartao": "cartoes", "selo": "selos", "linha": "linha_do_tempo", "placar_final": "placar", "photo": "foto", "imagem": "foto",
            "manchete": "jornal", "newspaper": "jornal", "document": "documento"}.get(tipo, tipo)
    try:
        c = Cena(pid, round(vd + 0.45, 2), narr, vd, cores)
        TIPOS[tipo](c, spec)
        return c.html(), c.gols, tipo
    except Exception as e:  # noqa: BLE001  qualquer dado ruim vira cena de texto
        print(f"cena {pid}: tipo {tipo!r} falhou ({e}); usando titulo", flush=True)
        c = Cena(pid, round(vd + 0.45, 2), narr, vd, cores)
        txt = spec.get("titulo") or spec.get("legenda") or spec.get("texto") or palavras_fortes(narr)
        t_titulo(c, {"linhas": [{"texto": txt}]})
        return c.html(), [], "titulo*"


CAP_HTML = """<template>
  <style>
    #root { position: absolute; inset: 0; background: #efe6d2; overflow: hidden; }
    #P-tex { position: absolute; inset: 0; background-image: radial-gradient(rgba(30,26,22,0.10) 1.2px, transparent 1.6px); background-size: 7px 7px; }
    #P-faixa { position: absolute; left: 0; top: 330px; width: 1920px; height: 420px; background: #2f5d3a; border-top: 10px solid #1e1a16; border-bottom: 10px solid #1e1a16; }
    #P-num { position: absolute; left: 200px; top: 395px; font-family: "Oswald"; font-weight: 700; font-size: 64px; letter-spacing: 0.18em; color: #e8b931; }
    #P-tit { position: absolute; left: 196px; top: 470px; width: 1340px; font-family: "League Gothic"; font-size: SIZEpx; line-height: 1; color: #efe6d2; letter-spacing: 0.02em; white-space: nowrap; }
    #P-linha { position: absolute; left: 200px; top: 690px; width: 1100px; height: 10px; background: #e8b931; transform-origin: left center; }
    #P-bola { position: absolute; left: 1560px; top: 420px; width: 240px; height: 240px; }
  </style>
  <div id="root" data-composition-id="P" data-width="1920" data-height="1080">
    <div id="P-faixa"></div>
    <div id="P-num">CAPÍTULO NUM</div>
    <div id="P-tit">TITULO</div>
    <div id="P-linha"></div>
    <svg id="P-bola" viewBox="0 0 100 100">
      <circle cx="50" cy="50" r="45" fill="#efe6d2" stroke="#1e1a16" stroke-width="5"/>
      <polygon points="50,30 66,42 60,61 40,61 34,42" fill="#1e1a16"/>
      <path d="M50 30 L50 7 M66 42 L88 34 M60 61 L74 82 M40 61 L26 82 M34 42 L12 34" stroke="#1e1a16" stroke-width="4"/>
    </svg>
    <div id="P-tex"></div>
  </div>
  <script>
    const tl = gsap.timeline({ paused: true });
    tl.fromTo("#P-faixa", { scaleY: 0 }, { scaleY: 1, duration: 0.45, ease: "power3.out" }, 0);
    tl.fromTo("#P-num", { opacity: 0, x: -60 }, { opacity: 1, x: 0, duration: 0.4, ease: "power3.out" }, 0.35);
    tl.fromTo("#P-tit", { opacity: 0, y: 50 }, { opacity: 1, y: 0, duration: 0.5, ease: "back.out(1.4)" }, 0.5);
    tl.fromTo("#P-linha", { scaleX: 0 }, { scaleX: 1, duration: 0.6, ease: "power2.inOut" }, 0.9);
    tl.fromTo("#P-bola", { opacity: 0, x: 400, rotation: 0 }, { opacity: 1, x: 0, rotation: -360, duration: 0.9, ease: "power3.out" }, 0.6);
    tl.to("#P-bola", { rotation: -400, duration: 2.0, ease: "none" }, 1.5);
    tl.to(["#P-num", "#P-tit", "#P-linha", "#P-bola"], { opacity: 0, duration: 0.3, ease: "power2.in" }, 3.1);
    window.__timelines["P"] = tl;
  </script>
</template>
"""


def capitulo_html(pid, n, titulo):
    return (CAP_HTML.replace("SIZE", str(fit(titulo, 1340, 210))).replace("CAPÍTULO NUM", f"CAPÍTULO {n}")
            .replace("TITULO", esc(titulo)).replace("P-", f"{pid}-").replace('"P"', f'"{pid}"'))


def capa_html(texto, sub, placar=None):
    """capa 1280x720 (renderizada em 1920x1080 e reduzida)."""
    pal = str(texto or "").upper().split()
    meio = max(1, (len(pal) + 1) // 2)
    l1, l2 = " ".join(pal[:meio]), " ".join(pal[meio:])
    s1 = fit(l1, 1000, 330, minimo=120)
    s2 = fit(l2, 1000, 300, minimo=110) if l2 else 0
    if placar and placar.get("a") and str(placar.get("ga", "")).strip() != "":
        direita = f'''<div style="position:absolute;left:1150px;top:250px;width:700px;height:560px;background:#1e1a16;border:12px solid #e8b931">
        <div style="position:absolute;left:0;top:40px;width:330px;text-align:center;font-family:'League Gothic';font-size:{fit(placar['a'], 320, 96)}px;color:#efe6d2">{esc(placar['a'])}</div>
        <div style="position:absolute;left:350px;top:40px;width:330px;text-align:center;font-family:'League Gothic';font-size:{fit(placar['b'], 320, 96)}px;color:#efe6d2">{esc(placar['b'])}</div>
        <div style="position:absolute;left:50px;top:170px;width:230px;height:300px;background:#efe6d2;border:8px solid #e8b931;font-family:'League Gothic';font-size:300px;line-height:290px;text-align:center;color:#1e1a16">{esc(placar['ga'])}</div>
        <div style="position:absolute;left:315px;top:250px;font-family:'League Gothic';font-size:110px;color:#e8b931">×</div>
        <div style="position:absolute;left:400px;top:170px;width:230px;height:300px;background:#efe6d2;border:8px solid #e8b931;font-family:'League Gothic';font-size:300px;line-height:290px;text-align:center;color:#1e1a16">{esc(placar['gb'])}</div></div>'''
    else:
        direita = '''<svg style="position:absolute;left:1240px;top:230px;width:600px;height:600px" viewBox="0 0 100 100">
      <circle cx="50" cy="50" r="45" fill="#efe6d2" stroke="#1e1a16" stroke-width="4"/>
      <polygon points="50,30 66,42 60,61 40,61 34,42" fill="#1e1a16"/>
      <path d="M50 30 L50 7 M66 42 L88 34 M60 61 L74 82 M40 61 L26 82 M34 42 L12 34" stroke="#1e1a16" stroke-width="3.5"/></svg>'''
    t2 = f'<div style="position:absolute;left:70px;top:{170 + int(s1 * 0.92)}px;font-family:\'League Gothic\';font-size:{s2}px;line-height:0.92;color:#e8b931;transform:rotate(-3deg);white-space:nowrap" data-layout-allow-overflow>{esc(l2)}</div>' if l2 else ""
    return f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="UTF-8" /><meta name="viewport" content="width=1920, height=1080" />
<style>* {{ margin: 0; padding: 0; box-sizing: border-box; }} html, body {{ width: 1920px; height: 1080px; overflow: hidden; background: #efe6d2; }}</style></head>
<body>
  <div id="root" data-composition-id="main" data-start="0" data-duration="1" data-width="1920" data-height="1080" data-no-timeline style="position:absolute;inset:0;background:#efe6d2">
    <div style="position:absolute;left:-40px;top:120px;width:1150px;height:840px;background:#b5452f;border:14px solid #1e1a16;transform:rotate(-3deg)"></div>
    <div style="position:absolute;left:70px;top:170px;font-family:'League Gothic';font-size:{s1}px;line-height:0.92;color:#efe6d2;transform:rotate(-3deg);white-space:nowrap" data-layout-allow-overflow>{esc(l1)}</div>
    {t2}
    <div style="position:absolute;left:90px;top:800px;font-family:'Oswald';font-weight:700;font-size:{fit(sub, 950, 70, k=0.62, minimo=36)}px;letter-spacing:0.08em;color:#efe6d2;transform:rotate(-3deg);white-space:nowrap">{esc(sub)}</div>
    {direita}
    <div style="position:absolute;inset:0;background-image:radial-gradient(rgba(30,26,22,0.12) 1.6px, transparent 2px);background-size:9px 9px"></div>
  </div>
</body></html>
"""


def raiz_html(total, hosts, audios):
    return f"""<!doctype html>
<html lang="pt-BR">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1920, height=1080" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>* {{ margin: 0; padding: 0; box-sizing: border-box; }} html, body {{ width: 1920px; height: 1080px; overflow: hidden; background: {CR}; }}</style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{total}" data-width="1920" data-height="1080">
      {chr(10).join('      ' + h for h in hosts).strip()}
      {chr(10).join('      ' + a for a in audios).strip()}
    </div>
    <script>window.__timelines["main"] = gsap.timeline({{ paused: true }});</script>
  </body>
</html>
"""


def montar_projeto(pasta, cenas, duracoes, capitulos, cores):
    """cenas: [{"narration", "cena"}]; duracoes: segundos de voz por cena (assets/audio/fNN.mp3 ja na pasta);
    capitulos: {indice_cena: (n, titulo)}. Devolve (total, marcas de capitulo, tempos absolutos de gol, tipos)."""
    import os
    os.makedirs(f"{pasta}/compositions", exist_ok=True)
    PASTA[0] = pasta
    try:  # fotos reais / desenho (imagens.py do motor do Dux Mundi, em ./motor ou MOTOR)
        import sys
        sys.path.insert(0, os.environ.get("MOTOR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "motor"))
        os.environ.setdefault("MARCA", "futebol")
        import imagens
        imagens.preparar(cenas, pasta, "pt", "retro 1970s sports magazine illustration, flat muted colors (mustard, faded red, navy, grass green) on cream paper",
                         vertical=False, jornal_foto=True)
    except Exception as e:  # noqa: BLE001  sem imagem, a cena vira titulo
        print("imagens: preparo falhou:", e, flush=True)
    t, hosts, audios, marcas, gols, tipos = 0.0, [], [], [], [], []
    for i, (c, vd) in enumerate(zip(cenas, duracoes)):
        if i in capitulos:
            n, tit = capitulos[i]
            m, sec = divmod(int(t), 60)
            marcas.append(f"{m}:{sec:02d} {tit}")
            if i > 0:
                pid = f"cap{n}"
                open(f"{pasta}/compositions/{pid}.html", "w").write(capitulo_html(pid, n, tit))
                hosts.append(f'<div id="{pid}" data-composition-id="{pid}" data-composition-src="compositions/{pid}.html" data-start="{t:.2f}" data-duration="{CARD}" data-track-index="1" data-track-kind="graphics" data-width="1920" data-height="1080"></div>')
                t = round(t + CARD, 2)
        pid = f"c{i}"
        h, gl, tipo = montar_cena(pid, c.get("cena"), c.get("narration", ""), vd, cores)
        tipos.append(tipo)
        d = round(vd + 0.45, 2)
        open(f"{pasta}/compositions/{pid}.html", "w").write(h)
        hosts.append(f'<div id="{pid}" data-composition-id="{pid}" data-composition-src="compositions/{pid}.html" data-start="{t:.2f}" data-duration="{d}" data-track-index="1" data-track-kind="graphics" data-width="1920" data-height="1080"></div>')
        audios.append(f'<audio id="voz{i}" src="assets/audio/f{i:02d}.mp3" data-start="{t:.2f}" data-duration="{vd:.2f}" data-track-index="3"></audio>')
        gols += [round(t + g, 2) for g in gl]
        t = round(t + d, 2)
    open(f"{pasta}/index.html", "w").write(raiz_html(t, hosts, audios))
    json.dump({"$schema": "https://hyperframes.heygen.com/schema/hyperframes.json",
               "paths": {"blocks": "compositions", "components": "compositions/components", "assets": "assets"}},
              open(f"{pasta}/hyperframes.json", "w"))
    return t, marcas, gols, tipos
