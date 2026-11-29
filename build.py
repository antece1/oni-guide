"""把 src/ 的章节源文件 + data/ 的游戏数据拼成静态网站 docs/（GitHub Pages 直接用）。

用法：python3 build.py        （只用 Python 标准库）

章节源文件 src/chapters/*.html：开头一段 --- 包住的头信息，后面是正文 HTML，支持这些记号：
  {{b:Electrolyzer}}        建筑官方中文名，悬停显示英文名和关键数据，点击跳到建筑数据表
  {{b:Electrolyzer|显示文字}}
  {{e:CrudeOil}}            元素名（悬停显示比热、导热、相变温度）
  {{n:Hatch}}               任意名字（小动物、植物、物品、食物、喷口、科技）
  [[s1-2]]                  链接到别的章节（自动填标题）
  <card b="ID"></card>      建筑数据卡（尺寸、功率、发热、材料、配方，全部来自数据）
  <bp title=".." caption="..">…</bp>   网格示意图，语法见 render_bp() 的说明
  <quiz><q>…</q><a>…</a>…</quiz>       自测题（点开看答案）
  <calc type="..."></calc>  交互计算器占位，assets/calc.js 负责
"""
import html
import json
import os
import re
import shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, 'src')
OUT = os.path.join(ROOT, 'docs')
DATA = os.path.join(ROOT, 'data')

SITE_TITLE = '缺氧进阶学习手册'
GAME_VERSION = 'U60-763796（2026-11-19 · 2026 年 11 月生活质量更新）'

STAGES = [
    ('1', '第一阶段 · 中期入口', '氧气、气压服、下到油区'),
    ('2', '第二阶段 · 中期', '电网、管道、自动化、工业链'),
    ('3', '第三阶段 · 后期', '主动冷却、钢、太空'),
    ('4', '第四阶段 · 大后期', '顶级材料、核能、巨型殖民地'),
    ('D', 'DLC 专章', '四个行星包 + 新机制'),
    ('A', '附录 · 工具与数据', '计算器、数据表、术语'),
]


def load(n):
    with open(os.path.join(DATA, n + '.json'), encoding='utf-8') as f:
        return json.load(f)


B = load('buildings')
EL = load('elements')
NAMES = load('names')
GEY = load('geysers')
FOODS = load('foods')
TECHS = load('techs')

DLC_ZH = {'SO': '眼冒金星！', 'FP': '寒霜行星包', 'BB': '仿生增幅包', 'PP': '史前行星包', 'AP': '水生行星包'}


def esc(s):
    return html.escape(str(s), quote=True)


def fmt(x):
    if x is None:
        return '—'
    if isinstance(x, float):
        if abs(x - round(x)) < 1e-6:
            return f'{int(round(x)):,}'
        if abs(x) >= 100:
            return f'{x:,.0f}'
        return f'{x:.3g}' if abs(x) < 1 else f'{x:.4g}'
    if isinstance(x, int):
        return f'{x:,}'
    return str(x)


def name_of(i):
    if i in NAMES:
        return NAMES[i][0]
    if i in B:
        return B[i]['zh']
    return i


# ---------------------------------------------------------------- 名字记号
def ref_building(i, text=None, prefix=''):
    b = B.get(i)
    if not b:
        raise SystemExit(f'未知建筑 id：{i}')
    tip = [b['en'], f"{b['w']}×{b['h']}"]
    if b['use']:
        tip.append(f"耗电 {fmt(b['use'])} W")
    if b['gen']:
        tip.append(f"发电 {fmt(b['gen'])} W")
    if b['heat']:
        tip.append(f"发热 {fmt(b['heat'])} kDTU/s")
    if b['dlc']:
        tip.append('·'.join(DLC_ZH.get(d, d) for d in b['dlc']))
    return f'<a class="ref rb" href="{prefix}../ref/buildings.html#{esc(i)}" title="{esc(" · ".join(tip))}">{esc(text or b["zh"])}</a>'


def ref_element(i, text=None, prefix=''):
    e = EL.get(i)
    if not e:
        if i in NAMES:
            return f'<span class="ref rn" title="{esc(NAMES[i][1])}">{esc(text or NAMES[i][0])}</span>'
        raise SystemExit(f'未知元素 id：{i}')
    tip = [e['en'], f"比热 {e['shc']}", f"导热 {e['tc']}"]
    if e['lo'] is not None:
        tip.append(f"≤{e['lo']}°C 变 {name_of(e['loTo'])}")
    if e['hi'] is not None:
        tip.append(f"≥{e['hi']}°C 变 {name_of(e['hiTo'])}")
    return f'<a class="ref re" href="{prefix}../ref/elements.html#{esc(i)}" title="{esc(" · ".join(tip))}">{esc(text or e["zh"])}</a>'


def ref_name(i, text=None, prefix=''):
    if i in NAMES:
        z, en, kind = NAMES[i]
        if kind == 'b':
            return ref_building(i, text, prefix)
        if kind == 'e' and i in EL:
            return ref_element(i, text, prefix)
        if kind == 'g':
            return f'<a class="ref rg" href="{prefix}../ref/geysers.html#{esc(i)}" title="{esc(en)}">{esc(text or z)}</a>'
        return f'<span class="ref rn" title="{esc(en)}">{esc(text or z)}</span>'
    raise SystemExit(f'未知名字 id：{i}')


# ---------------------------------------------------------------- 数据卡
def card(i):
    b = B.get(i)
    if not b:
        raise SystemExit(f'card: 未知建筑 {i}')
    rows = []
    rows.append(('尺寸', f"{b['w']} 宽 × {b['h']} 高"))
    if b['use']:
        rows.append(('耗电', f"{fmt(b['use'])} W"))
    if b['gen']:
        rows.append(('发电', f"{fmt(b['gen'])} W（最大）"))
    if b['bat']:
        rows.append(('储电', f"{fmt(b['bat'])} J" + (f"，每秒自损 {fmt(b['batLeak'])} J" if b.get('batLeak') else '')))
    if b['heat']:
        rows.append(('发热', f"{fmt(b['heat'])} kDTU/s（运行时）"))
    if b['oh'] is not None:
        rows.append(('过热', f"{fmt(b['oh'])} °C（用不同材料会变）"))
    if b['mat']:
        rows.append(('材料', '，'.join(f"{fmt(a)} kg {esc(z)}" if n not in ('BuildingGasket',) else f"{fmt(a)} 个{esc(z)}" for a, n, z in b['mat'])))
    ib = b.get('ib') or {}
    if ib.get('requires'):
        rows.append(('需要', esc(ib['requires'])))
    if ib.get('effects'):
        rows.append(('效果', esc(ib['effects'])))
    for r in b['rec'][:4]:
        ins = ' + '.join(f"{fmt(a)} {name_of(n)}" for a, n in r['in'])
        outs = ' + '.join(f"{fmt(a)} {name_of(n)}" + (f"（≥{fmt(t)}°C）" if t else '') for a, n, t in r['out'])
        unit = '每秒' if r['t'] in (1, 1.0) else f"每次 {fmt(r['t'])} 秒"
        rows.append(('配方', f"{unit}：{esc(ins)} → {esc(outs)}"))
    if len(b['rec']) > 4:
        rows.append(('', f"……共 {len(b['rec'])} 个配方，见建筑数据表"))
    if b['tech']:
        rows.append(('研究', esc(b['tech'][1])))
    if b['dlc']:
        rows.append(('DLC', '、'.join(DLC_ZH.get(d, d) for d in b['dlc'])))
    body = ''.join(f'<tr><th>{k}</th><td>{v}</td></tr>' for k, v in rows)
    return (f'<div class="card"><div class="card-h"><b>{esc(b["zh"])}</b><span>{esc(b["en"])}</span>'
            f'<a href="../ref/buildings.html#{esc(i)}">数据表 ›</a></div><table>{body}</table></div>')


# ---------------------------------------------------------------- 网格示意图
TILE = {
    '#': ('tile', '砖块'), 'I': ('ins', '隔热砖'), 'M': ('metal', '金属砖'), 'W': ('glass', '窗户砖'),
    '=': ('mesh', '网孔砖/透气砖'), 'D': ('door', '门'), 'L': ('ladder', '梯子'), 'R': ('rock', '天然岩石'),
    'A': ('abyss', '深渊晶石'), 'N': ('neut', '中子质'), 'T': ('plate', '变温板/导热板'), 'F': ('farm', '土培砖/液培砖'),
    'o': ('o2', '氧气'), 'h': ('h2', '氢气'), 'c': ('co2', '二氧化碳'), 'n': ('ng', '天然气'), 's': ('steam', '蒸汽'),
    'x': ('po2', '污染氧'), 'v': ('vac', '真空'), 'g': ('cl', '氯气'), 'a': ('gas', '气体'),
    'w': ('water', '水'), 'p': ('pwater', '污染水'), 'u': ('crude', '原油'), 'e': ('petro', '石油'),
    'b': ('brine', '盐水'), 'm': ('magma', '岩浆'), 'k': ('cool', '冷却液'), 'l': ('liq', '液体'),
    'z': ('ice', '冰/固体'), '.': ('air', '空气'),
}
BOX = {'m': '机器', 'p': '发电/电力', 's': '传感器/自动化', 't': '储存', 'k': '动植物', 'd': '门/气闸', 'x': '其它'}
PIPE = {'liquid': '液体管道', 'gas': '气体管道', 'ins': '隔热管道', 'rad': '导热管道', 'power': '电线/导线', 'hpower': '高负荷电线', 'auto': '信号线', 'rail': '运输轨道', 'hep': '辐射粒子'}


def render_bp(attrs, body):
    """网格示意图。body 每行一条指令：

    grid:            下面每行一排格子，直到空行；字符含义见 TILE（空格=空白）
    box X Y W H 名字 [类]     建筑方块，左上角坐标，类 = m 机器(默认) p 电力 s 自动化 t 储存 k 动植物 d 门 x 其它
    pipe 类型 x,y x,y ...     管线经过的格子中心，类型 = liquid gas ins rad power auto rail hep
    flow x,y x,y ... [文字]   箭头（流向），可带说明
    text X Y 文字 [small]     文字（格子坐标，可以是小数）
    mark X Y 数字             编号圆点，配合 caption 说明
    坐标从左上角 (0,0) 起，向右 x+，向下 y+。名字里用 \\n 换行。
    """
    lines = body.strip('\n').split('\n')
    grid = []
    cmds = []
    i = 0
    while i < len(lines):
        ln = lines[i].rstrip()
        if ln.strip() == 'grid:':
            i += 1
            while i < len(lines) and lines[i].strip() != '' and lines[i].split()[0] not in ('box', 'pipe', 'flow', 'text', 'mark'):
                grid.append(lines[i].rstrip('\n'))
                i += 1
            continue
        if ln.strip():
            cmds.append(ln.strip())
        i += 1
    # 去掉公共缩进
    if grid:
        ind = min(len(g) - len(g.lstrip(' ')) for g in grid if g.strip())
        grid = [g[ind:] for g in grid]
    W = max([len(g) for g in grid] + [int(attrs.get('w', 0))])
    H = max(len(grid), int(attrs.get('h', 0)))
    CS = 24
    pad = 6
    used_tiles, used_box, used_pipe = [], [], []
    svg = []
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            if ch == ' ':
                continue
            if ch not in TILE:
                raise SystemExit(f'示意图未知字符 {ch!r}（{attrs.get("title")}）')
            cls, _ = TILE[ch]
            if ch not in used_tiles:
                used_tiles.append(ch)
            px, py = pad + x * CS, pad + y * CS
            if cls == 'ladder':
                svg.append(f'<g class="t-ladder"><line x1="{px+6}" y1="{py}" x2="{px+6}" y2="{py+CS}"/><line x1="{px+CS-6}" y1="{py}" x2="{px+CS-6}" y2="{py+CS}"/>'
                           f'<line x1="{px+6}" y1="{py+8}" x2="{px+CS-6}" y2="{py+8}"/><line x1="{px+6}" y1="{py+16}" x2="{px+CS-6}" y2="{py+16}"/></g>')
            elif cls == 'door':
                svg.append(f'<rect class="t-door" x="{px+2}" y="{py}" width="{CS-4}" height="{CS}"/>')
            elif cls == 'mesh':
                svg.append(f'<rect class="t-mesh" x="{px}" y="{py}" width="{CS}" height="{CS}"/>')
            else:
                svg.append(f'<rect class="t-{cls}" x="{px}" y="{py}" width="{CS}" height="{CS}"/>')
    over = []
    for c in cmds:
        parts = c.split()
        op = parts[0]
        if op == 'box':
            x, y, w, h = (float(v) for v in parts[1:5])
            rest = parts[5:]
            kind = 'm'
            if rest and rest[-1] in BOX:
                kind = rest[-1]
                rest = rest[:-1]
            label = ' '.join(rest)
            full = label.replace('\\n', '')
            sizes = {(bd['w'], bd['h']) for bd in B.values() if bd['zh'] == full}
            if sizes and (int(w), int(h)) not in sizes and (int(h), int(w)) not in sizes:
                print(f"⚠ 示意图「{attrs.get('title')}」里 {full} 画成 {int(w)}×{int(h)}，游戏里是 {sorted(sizes)}")
            if kind not in used_box:
                used_box.append(kind)
            px, py = pad + x * CS, pad + y * CS
            over.append(f'<rect class="bx bx-{kind}" x="{px+1.5}" y="{py+1.5}" width="{w*CS-3}" height="{h*CS-3}" rx="3"/>')
            ls = label.split('\\n')
            fs = 10.5 if max(len(s) for s in ls) * 10.5 <= w * CS - 4 else max(7.5, (w * CS - 4) / max(len(s) for s in ls))
            cy = py + h * CS / 2 - (len(ls) - 1) * fs * 0.6
            for k, s in enumerate(ls):
                over.append(f'<text class="bxl" x="{px + w*CS/2}" y="{cy + k*fs*1.2 + fs*0.35}" font-size="{fs:.1f}">{esc(s)}</text>')
        elif op in ('pipe', 'flow'):
            if op == 'pipe':
                typ = parts[1]
                pts = parts[2:]
                if typ not in PIPE:
                    raise SystemExit(f'未知管线类型 {typ}')
                if typ not in used_pipe:
                    used_pipe.append(typ)
                label = ''
            else:
                typ = 'flow'
                pts = [p for p in parts[1:] if re.fullmatch(r'-?[\d.]+,-?[\d.]+', p)]
                label = ' '.join(p for p in parts[1:] if not re.fullmatch(r'-?[\d.]+,-?[\d.]+', p))
            xy = []
            for p in pts:
                a, b = p.split(',')
                xy.append((pad + (float(a) + 0.5) * CS, pad + (float(b) + 0.5) * CS))
            d = ' '.join(f'{x:.1f},{y:.1f}' for x, y in xy)
            if typ == 'flow':
                over.append(f'<polyline class="p-flow" points="{d}" marker-end="url(#ah)"/>')
                if label:
                    lx, ly = xy[-1]
                    over.append(f'<text class="lbl small" x="{lx + 6}" y="{ly - 6}">{esc(label)}</text>')
            else:
                over.append(f'<polyline class="p-{typ}" points="{d}"/>')
        elif op == 'text':
            x, y = float(parts[1]), float(parts[2])
            cls = 'lbl'
            rest = parts[3:]
            if rest and rest[-1] in ('small', 'big', 'warn'):
                cls += ' ' + rest[-1]
                rest = rest[:-1]
            over.append(f'<text class="{cls}" x="{pad + x*CS}" y="{pad + y*CS}">{esc(" ".join(rest))}</text>')
        elif op == 'mark':
            x, y, n = float(parts[1]), float(parts[2]), parts[3]
            cx, cy = pad + (x + 0.5) * CS, pad + (y + 0.5) * CS
            over.append(f'<circle class="mk" cx="{cx}" cy="{cy}" r="8"/><text class="mk-t" x="{cx}" y="{cy+3.6}">{esc(n)}</text>')
        else:
            raise SystemExit(f'示意图未知指令 {op}（{attrs.get("title")}）')
    vw, vh = W * CS + pad * 2, H * CS + pad * 2
    defs = '<defs><marker id="ah" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" class="ahd"/></marker></defs>'
    legend = []
    for ch in used_tiles:
        cls, zh = TILE[ch]
        legend.append(f'<span><i class="lg t-{cls}"></i>{zh}</span>')
    for k in used_box:
        legend.append(f'<span><i class="lg bx-{k}"></i>{BOX[k]}</span>')
    for t in used_pipe:
        legend.append(f'<span><i class="lg pl p-{t}"></i>{PIPE[t]}</span>')
    title = attrs.get('title', '')
    cap = attrs.get('caption', '')
    maxw = min(vw * 1.25, 900)
    return (f'<figure class="bp"><div class="bp-scroll"><svg viewBox="0 0 {vw} {vh}" style="max-width:{maxw:.0f}px" role="img" aria-label="{esc(title)}">'
            f'{defs}<g>{"".join(svg)}</g><g>{"".join(over)}</g></svg></div>'
            f'<figcaption><b>{esc(title)}</b>{(" — " + cap) if cap else ""}<div class="legend">{"".join(legend)}</div></figcaption></figure>')


# ---------------------------------------------------------------- 章节
def parse_chapter(path):
    s = open(path, encoding='utf-8').read()
    m = re.match(r'---\n(.*?)\n---\n', s, re.S)
    if not m:
        raise SystemExit(f'{path} 缺头信息')
    meta = {}
    for ln in m.group(1).split('\n'):
        if ':' in ln:
            k, v = ln.split(':', 1)
            meta[k.strip()] = v.strip()
    meta['body'] = s[m.end():]
    meta['src'] = os.path.basename(path)
    return meta


def load_chapters():
    chs = []
    d = os.path.join(SRC, 'chapters')
    for f in sorted(os.listdir(d)):
        if f.endswith('.html'):
            chs.append(parse_chapter(os.path.join(d, f)))
    order = {s[0]: k for k, s in enumerate(STAGES)}
    chs.sort(key=lambda c: (order[c['stage']], float(c.get('order', 0))))
    return chs


def transform(body, chmap):
    def bp_sub(m):
        attrs = dict(re.findall(r'(\w+)="([^"]*)"', m.group(1)))
        return render_bp(attrs, m.group(2))
    body = re.sub(r'<bp\b([^>]*)>(.*?)</bp>', bp_sub, body, flags=re.S)
    body = re.sub(r'<card b="([^"]+)"></card>', lambda m: card(m.group(1)), body)

    def quiz_sub(m):
        inner = m.group(1)
        qs = re.findall(r'<q>(.*?)</q>\s*<a>(.*?)</a>', inner, re.S)
        items = ''.join(f'<details class="qz"><summary><span class="qn">{k}</span>{q.strip()}</summary><div class="qa">{a.strip()}</div></details>' for k, (q, a) in enumerate(qs, 1))
        return f'<div class="quiz"><div class="quiz-h">自测（先自己想，再点开）</div>{items}</div>'
    body = re.sub(r'<quiz>(.*?)</quiz>', quiz_sub, body, flags=re.S)
    body = re.sub(r'<calc type="([^"]+)"([^>]*)></calc>', lambda m: f'<div class="calc" data-calc="{m.group(1)}"{m.group(2)}><noscript>这个计算器需要 JavaScript。</noscript></div>', body)

    def nm_sub(m):
        kind, i, text = m.group(1), m.group(2), m.group(3)
        return {'b': ref_building, 'e': ref_element, 'n': ref_name}[kind](i, text)
    body = re.sub(r'\{\{([ben]):([A-Za-z0-9_\-]+)(?:\|([^}]*))?\}\}', nm_sub, body)

    def ch_sub(m):
        cid = m.group(1)
        if cid not in chmap:
            raise SystemExit(f'未知章节链接 [[{cid}]]')
        c = chmap[cid]
        return f'<a class="xref" href="{cid}.html">{esc(c["no"])} {esc(c["title"])}</a>'
    body = re.sub(r'\[\[([A-Za-z0-9\-]+)\]\]', ch_sub, body)
    if '{{' in body:
        raise SystemExit('有没处理的 {{ 记号：' + body[body.index('{{'):body.index('{{') + 60])
    return body


def add_heading_ids(body):
    toc = []
    n = [0]

    def sub(m):
        lvl, attrs, text = m.group(1), m.group(2), m.group(3)
        if 'id=' in attrs:
            hid = re.search(r'id="([^"]+)"', attrs).group(1)
        else:
            n[0] += 1
            hid = f'h{n[0]}'
            attrs = attrs + f' id="{hid}"'
        plain = re.sub(r'<[^>]+>', '', text)
        toc.append((lvl, hid, plain))
        return f'<h{lvl}{attrs}>{text}<a class="hl" href="#{hid}">#</a></h{lvl}>'
    body = re.sub(r'<h([23])([^>]*)>(.*?)</h\1>', sub, body)
    return body, toc


def page(title, body, nav_html, rel='../', toc=None, extra_head='', page_id=''):
    toc_html = ''
    if toc:
        toc_html = '<nav class="toc"><div class="toc-h">本页目录</div>' + ''.join(
            f'<a class="l{lvl}" href="#{hid}">{esc(t)}</a>' for lvl, hid, t in toc) + '</nav>'
    return f'''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} · {SITE_TITLE}</title>
<meta name="description" content="缺氧（Oxygen Not Included）中后期到大后期系统学习手册，基于 {esc(GAME_VERSION)}，全 DLC。">
<link rel="stylesheet" href="{rel}assets/style.css">
<script>try{{var t=localStorage.getItem('oni-theme');if(t)document.documentElement.dataset.theme=t}}catch(e){{}}</script>
{extra_head}
</head>
<body data-page="{esc(page_id)}" data-rel="{rel}">
<header class="top">
  <button class="nav-btn" aria-label="打开目录">☰</button>
  <a class="brand" href="{rel}index.html">缺氧<span>进阶学习手册</span></a>
  <div class="search"><input type="search" placeholder="搜章节、建筑、元素…" aria-label="搜索"><div class="results"></div></div>
  <button class="theme-btn" aria-label="切换深浅色">◐</button>
</header>
<div class="wrap">
<aside class="side">{nav_html}</aside>
<main class="main">{body}</main>
{toc_html}
</div>
<script src="{rel}assets/app.js"></script>
<script src="{rel}assets/calc.js"></script>
</body>
</html>
'''


def nav(chs, current, rel):
    out = [f'<a class="nav-home{" on" if current == "index" else ""}" href="{rel}index.html">首页 · 学习路线</a>']
    for sid, sname, sdesc in STAGES:
        items = [c for c in chs if c['stage'] == sid]
        if not items:
            continue
        out.append(f'<div class="nav-stage"><div class="nav-sh">{esc(sname)}<small>{esc(sdesc)}</small></div>')
        for c in items:
            on = ' on' if c['id'] == current else ''
            out.append(f'<a class="nav-ch{on}" data-id="{c["id"]}" href="{rel}ch/{c["id"]}.html"><span class="no">{esc(c["no"])}</span>{esc(c.get("short") or c["title"])}</a>')
        out.append('</div>')
    out.append(f'<div class="nav-stage"><div class="nav-sh">数据表</div>'
               f'<a class="nav-ch{" on" if current == "ref-b" else ""}" href="{rel}ref/buildings.html">建筑数据表</a>'
               f'<a class="nav-ch{" on" if current == "ref-e" else ""}" href="{rel}ref/elements.html">元素物性表</a>'
               f'<a class="nav-ch{" on" if current == "ref-g" else ""}" href="{rel}ref/geysers.html">喷口数据表</a>'
               f'<a class="nav-ch{" on" if current == "ref-f" else ""}" href="{rel}ref/foods.html">食物数据表</a>'
               f'<a class="nav-ch{" on" if current == "ref-n" else ""}" href="{rel}ref/glossary.html">中英名称对照</a></div>')
    return ''.join(out)


def strip_text(h):
    t = re.sub(r'<figure.*?</figure>', ' ', h, flags=re.S)
    t = re.sub(r'<[^>]+>', ' ', t)
    t = html.unescape(t)
    return re.sub(r'\s+', ' ', t).strip()


# ---------------------------------------------------------------- 数据表页面
def ref_pages(chs):
    pages = {}
    # 建筑
    cats = {}
    for i, b in B.items():
        cats.setdefault(b['cat'] or '其它', []).append((i, b))
    rows = []
    for cat, items in cats.items():
        for i, b in sorted(items, key=lambda t: (t[1]['sub'], t[1]['zh'])):
            mats = '，'.join(f"{fmt(a)} {z}" for a, n, z in b['mat'])
            ib = b.get('ib') or {}
            eff = esc(ib.get('effects', ''))
            req = esc(ib.get('requires', ''))
            recs = '<br>'.join(esc(' + '.join(f"{fmt(a)} {name_of(n)}" for a, n in r['in']) + ' → ' + ' + '.join(f"{fmt(a)} {name_of(n)}" for a, n, t in r['out'])) for r in b['rec'][:6])
            dlc = '、'.join(DLC_ZH.get(d, d) for d in b['dlc'])
            rows.append(f'<tr id="{esc(i)}" data-s="{esc((b["zh"] + b["en"] + i + cat).lower())}"><td><b>{esc(b["zh"])}</b><small>{esc(b["en"])}</small>{"<em>" + dlc + "</em>" if dlc else ""}</td>'
                        f'<td>{esc(cat)}<small>{esc(b["sub"])}</small></td><td>{b["w"]}×{b["h"]}</td><td>{fmt(b["use"]) if b["use"] else ""}</td><td>{fmt(b["gen"]) if b["gen"] else ""}</td>'
                        f'<td>{fmt(b["heat"]) if b["heat"] else ""}</td><td>{fmt(b["oh"]) if b["oh"] is not None else ""}</td><td>{esc(mats)}</td>'
                        f'<td class="wide">{eff}{("<br><i>需要：</i>" + req) if req else ""}{("<br>" + recs) if recs else ""}</td><td>{esc(b["tech"][1]) if b["tech"] else ""}</td></tr>')
    body = ('<h1>建筑数据表</h1><p class="lead">全部 {n} 个建筑（含所有 DLC），数据来自缺氧 Wiki 的游戏数据挖掘模块和游戏内官方简体中文名。'
            '耗电/发电单位 W，发热单位 kDTU/s（千热量单位每秒），过热温度是默认材料下的 °C。用上面的筛选框按名字、英文名或分类找。</p>'
            '<div class="filter"><input type="search" placeholder="筛选：电解、Pump、发电…" data-filter="#tb"><label><input type="checkbox" data-hide-dlc> 只看本体（不含任何 DLC 独有）</label></div>'
            '<div class="tbl-scroll"><table class="data" id="tb"><thead><tr><th>建筑</th><th>分类</th><th>尺寸</th><th>耗电</th><th>发电</th><th>发热</th><th>过热</th><th>材料 (kg)</th><th>效果 / 需要 / 配方</th><th>研究</th></tr></thead><tbody>'
            + ''.join(rows) + '</tbody></table></div>').replace('{n}', str(len(B)))
    pages['buildings'] = ('建筑数据表', body, 'ref-b')
    # 元素
    st_zh = {'Solid': '固', 'Liquid': '液', 'Gas': '气'}
    rows = []
    for i, e in sorted(EL.items(), key=lambda t: ({'Gas': 0, 'Liquid': 1, 'Solid': 2}.get(t[1]['st'], 3), t[1]['zh'])):
        lo = f"{fmt(e['lo'])} °C → {name_of(e['loTo'])}" if e['lo'] is not None and e['loTo'] else ''
        hi = f"{fmt(e['hi'])} °C → {name_of(e['hiTo'])}" if e['hi'] is not None and e['hiTo'] else ''
        rows.append(f'<tr id="{esc(i)}" data-s="{esc((e["zh"] + e["en"] + i).lower())}"><td><b>{esc(e["zh"])}</b><small>{esc(e["en"])}</small>{"<em>" + DLC_ZH.get(e["dlc"], e["dlc"]) + "</em>" if e["dlc"] else ""}</td><td>{st_zh.get(e["st"], e["st"])}</td>'
                    f'<td>{e["shc"]}</td><td>{e["tc"]}</td><td>{esc(lo)}</td><td>{esc(hi)}</td><td>{e["hard"] if e["hard"] is not None else ""}</td></tr>')
    body = ('<h1>元素物性表</h1><p class="lead">比热（SHC，单位 DTU/g/°C）决定「同样质量升高 1 °C 要多少热」；导热（TC）决定热传得多快。'
            '低温/高温一栏是相变点：到了这个温度它会变成右边那种物质。挑冷却剂、隔热材料、建筑材料都靠这张表。</p>'
            '<div class="filter"><input type="search" placeholder="筛选：水、Steel、钨…" data-filter="#te"></div>'
            '<div class="tbl-scroll"><table class="data" id="te"><thead><tr><th>元素</th><th>态</th><th>比热</th><th>导热</th><th>低温相变</th><th>高温相变</th><th>硬度</th></tr></thead><tbody>'
            + ''.join(rows) + '</tbody></table></div>')
    pages['elements'] = ('元素物性表', body, 'ref-e')
    # 喷口
    rows = []
    for i, g in sorted(GEY.items(), key=lambda t: t[1]['zh']):
        dlc = '、'.join(DLC_ZH.get(d, d) for d in g['dlc'])
        on, act, avg = g['on'], g['act'], g['avg']
        rows.append(f'<tr id="{esc(i)}" data-s="{esc((g["zh"] + g["en"] + g["elzh"]).lower())}"><td><b>{esc(g["zh"])}</b><small>{esc(g["en"])}</small>{"<em>" + dlc + "</em>" if dlc else ""}</td><td>{esc(g["elzh"])}</td><td>{fmt(g["T"])}</td>'
                    f'<td>{avg[0]*1000:,.0f}–{avg[1]*1000:,.0f}<small>{avg[0]*600:,.0f}–{avg[1]*600:,.0f} kg/周期</small></td>'
                    f'<td>{act[0]*1000:,.0f}–{act[1]*1000:,.0f}</td><td>{on[0]*1000:,.0f}–{on[1]*1000:,.0f}</td><td>{fmt(g["maxP"])}</td>'
                    f'<td>{fmt(g["iter"][0])}–{fmt(g["iter"][1])} 秒一轮，其中喷 {g["iterPct"][0]*100:.0f}–{g["iterPct"][1]*100:.0f}%</td>'
                    f'<td>{fmt(g["year"][0]/600)}–{fmt(g["year"][1]/600)} 周期一轮，其中活跃 {g["yearPct"][0]*100:.0f}–{g["yearPct"][1]*100:.0f}%</td></tr>')
    body = ('<h1>喷口数据表</h1><p class="lead">每个喷口生成时会在范围内随机抽一组参数。三档速率（单位 g/s）：<b>长期平均</b>是把喷发、间歇、休眠全部摊平后的数，决定它能养活多少东西；'
            '<b>活跃期平均</b>是活跃期内（含间歇）的平均；<b>喷发时</b>是正在喷的那一刻的速率，决定你的泵和管道要多粗。范围来自 Wiki 按游戏随机分布算出的上下限。'
            '自己地图上的喷口，让有「实地研究」技能的复制人分析后看到准确数字，再用 [[a1]] 里的喷口计算器算。</p>'
            '<div class="filter"><input type="search" placeholder="筛选：蒸汽、Volcano、天然气…" data-filter="#tg"></div>'
            '<div class="tbl-scroll"><table class="data" id="tg"><thead><tr><th>喷口</th><th>产物</th><th>温度 °C</th><th>长期平均 g/s</th><th>活跃期平均 g/s</th><th>喷发时 g/s</th><th>停喷气压 kg</th><th>喷发周期</th><th>活跃/休眠</th></tr></thead><tbody>'
            + ''.join(rows) + '</tbody></table></div>')
    pages['geysers'] = ('喷口数据表', body, 'ref-g')
    # 食物
    rows = []
    for i, f in sorted(FOODS.items(), key=lambda t: (-t[1]['q'], -t[1]['kcal'])):
        dlc = '、'.join(DLC_ZH.get(d, d) for d in f['dlc'])
        rows.append(f'<tr data-s="{esc((f["zh"] + f["en"]).lower())}"><td><b>{esc(f["zh"])}</b><small>{esc(f["en"])}</small>{"<em>" + dlc + "</em>" if dlc else ""}</td><td>{fmt(f["kcal"])}</td><td>{f["q"]}</td>'
                    f'<td>{"会腐烂，" + fmt(f["spoil"]/600) + " 周期" if f["rot"] else "不腐烂"}</td></tr>')
    body = ('<h1>食物数据表</h1><p class="lead">kcal 是每份热量；品质越高士气加成越大（−1 到 6）。一个标准复制人每周期吃 1000 kcal。'
            '腐烂时间是常温、没有保鲜条件下从新鲜到坏掉的周期数，冷藏（低于 4 °C）或放在二氧化碳/真空等无菌环境能大幅延长。</p>'
            '<div class="filter"><input type="search" placeholder="筛选：烤、Berry…" data-filter="#tf"></div>'
            '<div class="tbl-scroll"><table class="data" id="tf"><thead><tr><th>食物</th><th>kcal/份</th><th>品质</th><th>保鲜</th></tr></thead><tbody>'
            + ''.join(rows) + '</tbody></table></div>')
    pages['foods'] = ('食物数据表', body, 'ref-f')
    # 对照
    kind_zh = {'b': '建筑', 'e': '元素', 'i': '物品', 'f': '食物', 'c': '小动物', 'p': '植物', 'q': '装备', 't': '科技', 'g': '喷口', 'tag': '类别'}
    rows = []
    seen = set()
    for i, (z, en, k) in sorted(NAMES.items(), key=lambda t: (t[1][2], t[1][1].lower())):
        if not z or not en or (z, en) in seen or k == 'tag':
            continue
        seen.add((z, en))
        rows.append(f'<tr data-s="{esc((z + en).lower())}"><td>{esc(en)}</td><td><b>{esc(z)}</b></td><td>{kind_zh.get(k, k)}</td></tr>')
    body = ('<h1>中英名称对照</h1><p class="lead">游戏内官方简体中文名 ↔ 英文名。看英文攻略、Wiki、Reddit 或者 B 站搬运视频时用它对照。</p>'
            '<div class="filter"><input type="search" placeholder="筛选：Aquatuner、液温…" data-filter="#tn"></div>'
            '<div class="tbl-scroll"><table class="data" id="tn"><thead><tr><th>English</th><th>简体中文</th><th>类型</th></tr></thead><tbody>'
            + ''.join(rows) + '</tbody></table></div>')
    pages['glossary'] = ('中英名称对照', body, 'ref-n')
    return pages


# ---------------------------------------------------------------- 主流程
def check(only=None):
    """只检查章节记号（名字 id、示意图、章节链接），不写任何文件。子代理并行写章节时用它验证。"""
    chs = load_chapters()
    cnt = {}
    for c in chs:
        cnt[c['stage']] = cnt.get(c['stage'], 0) + 1
        c['no'] = f"{c['stage']}.{cnt[c['stage']]}" if c['stage'] not in ('D', 'A') else f"{c['stage']}{cnt[c['stage']]}"
    chmap = {c['id']: c for c in chs}
    bad = 0
    for c in chs:
        if only and c['id'] != only:
            continue
        if re.search(r'caption="[^"]*[<>]', c['body']):
            print(f"[{c['id']}] 示意图 caption 里不能有 < 或 >"); bad += 1
        try:
            transform(c['body'], chmap)
        except SystemExit as e:
            print(f"[{c['id']}] {e}"); bad += 1
    print('OK' if not bad else f'{bad} 个问题')
    return bad


def main():
    import sys
    if '--check' in sys.argv:
        only = sys.argv[sys.argv.index('--check') + 1] if len(sys.argv) > sys.argv.index('--check') + 1 else None
        raise SystemExit(1 if check(only) else 0)
    chs = load_chapters()
    # 编号：每阶段内 1,2,3…
    cnt = {}
    for c in chs:
        cnt[c['stage']] = cnt.get(c['stage'], 0) + 1
        c['no'] = f"{c['stage']}.{cnt[c['stage']]}" if c['stage'] not in ('D', 'A') else f"{c['stage']}{cnt[c['stage']]}"
    chmap = {c['id']: c for c in chs}
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(os.path.join(OUT, 'ch'))
    os.makedirs(os.path.join(OUT, 'ref'))
    shutil.copytree(os.path.join(SRC, 'assets'), os.path.join(OUT, 'assets'))
    # 计算器要用的数据
    os.makedirs(os.path.join(OUT, 'assets', 'data'), exist_ok=True)
    el_small = {i: [e['zh'], e['en'], e['st'], e['shc'], e['tc'], e['lo'], e['hi']] for i, e in EL.items()}
    with open(os.path.join(OUT, 'assets', 'data', 'elements.json'), 'w', encoding='utf-8') as f:
        json.dump(el_small, f, ensure_ascii=False, separators=(',', ':'))
    search = []
    for k, c in enumerate(chs):
        try:
            body = transform(c['body'], chmap)
        except SystemExit as e:
            print(f'⚠ [{c["id"]}] {e} —— 这一章先用占位输出')
            body = f'<p>（这一章正在编写中。）</p>'
        body, toc = add_heading_ids(body)
        prev_c = chs[k - 1] if k > 0 else None
        next_c = chs[k + 1] if k + 1 < len(chs) else None
        stage_name = dict((s[0], s[1]) for s in STAGES)[c['stage']]
        head = (f'<div class="crumb">{esc(stage_name)}</div><h1><span class="chno">{esc(c["no"])}</span>{esc(c["title"])}</h1>'
                f'<p class="summary">{esc(c.get("summary", ""))}</p>'
                f'<div class="meta">{("<span>前置：" + "、".join(f"<a href=" + chr(34) + p + ".html" + chr(34) + ">" + esc(chmap[p]["no"] + " " + chmap[p]["title"]) + "</a>" for p in c.get("pre", "").split() if p in chmap) + "</span>") if c.get("pre") else ""}'
                f'{("<span>用时：" + esc(c["time"]) + "</span>") if c.get("time") else ""}</div>')
        foot = ('<div class="done-box"><label><input type="checkbox" class="done" data-id="' + c['id'] + '"> 这一章我学会了（进度存在你自己的浏览器里）</label></div>'
                '<nav class="pn">' + (f'<a class="prev" href="{prev_c["id"]}.html">‹ {esc(prev_c["no"])} {esc(prev_c["title"])}</a>' if prev_c else '<span></span>')
                + (f'<a class="next" href="{next_c["id"]}.html">{esc(next_c["no"])} {esc(next_c["title"])} ›</a>' if next_c else '<span></span>') + '</nav>')
        full = f'<article class="chapter">{head}{body}{foot}</article>'
        with open(os.path.join(OUT, 'ch', c['id'] + '.html'), 'w', encoding='utf-8') as f:
            f.write(page(c['title'], full, nav(chs, c['id'], '../'), '../', toc, page_id=c['id']))
        search.append({'u': f'ch/{c["id"]}.html', 't': f'{c["no"]} {c["title"]}', 'h': [t for _, _, t in toc], 'x': strip_text(body)[:6000]})
    # 首页
    idx_src = open(os.path.join(SRC, 'index.html'), encoding='utf-8').read()
    road = []
    for sid, sname, sdesc in STAGES:
        items = [c for c in chs if c['stage'] == sid]
        if not items:
            continue
        lis = ''.join(f'<li><a href="ch/{c["id"]}.html"><span class="no">{esc(c["no"])}</span>{esc(c["title"])}</a><small>{esc(c.get("summary", ""))}</small><i class="tick" data-id="{c["id"]}"></i></li>' for c in items)
        road.append(f'<section class="road-stage s{sid}"><h2>{esc(sname)}<small>{esc(sdesc)}</small></h2><ol>{lis}</ol></section>')
    idx = idx_src.replace('<!--ROADMAP-->', ''.join(road)).replace('<!--VERSION-->', esc(GAME_VERSION)).replace('<!--NCH-->', str(len(chs)))
    idx = transform(idx, chmap).replace('href="../ref/', 'href="ref/').replace('href="s', 'href="ch/s').replace('href="a', 'href="ch/a').replace('href="d', 'href="ch/d')
    with open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(page('首页', idx, nav(chs, 'index', ''), '', None, page_id='index'))
    # 数据表
    for key, (title, body, pid) in ref_pages(chs).items():
        body = transform(body, chmap).replace('href="a1.html"', 'href="../ch/a1.html"')
        with open(os.path.join(OUT, 'ref', key + '.html'), 'w', encoding='utf-8') as f:
            f.write(page(title, f'<article class="chapter refpage">{body}</article>', nav(chs, pid, '../'), '../', None, page_id=pid))
        search.append({'u': f'ref/{key}.html', 't': title, 'h': [], 'x': ''})
    # 搜索：章节 + 建筑 + 元素名字
    for i, b in B.items():
        search.append({'u': f'ref/buildings.html#{i}', 't': f'{b["zh"]}（{b["en"]}）', 'h': ['建筑'], 'x': ''})
    for i, e in EL.items():
        search.append({'u': f'ref/elements.html#{i}', 't': f'{e["zh"]}（{e["en"]}）', 'h': ['元素'], 'x': ''})
    with open(os.path.join(OUT, 'assets', 'search.json'), 'w', encoding='utf-8') as f:
        json.dump(search, f, ensure_ascii=False, separators=(',', ':'))
    open(os.path.join(OUT, '.nojekyll'), 'w').close()
    print(f'built {len(chs)} chapters -> {OUT}')


if __name__ == '__main__':
    main()
