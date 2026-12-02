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

# 双语：英文放在 docs/（默认），中文放在 docs/zh/。LANG 在构建时切换，T(中文, 英文) 取当前语言。
LANG = 'zh'
PREF = {'ref': '../ref/', 'ch': ''}   # 当前页面到数据表 / 章节目录的相对前缀


def T(zh, en):
    return en if LANG == 'en' else zh


def site_title():
    return T('缺氧进阶学习手册', 'Oxygen Not Included Advanced Guide')


def game_version():
    return T('U60-763796（2026-11-19 · 2026 年 11 月生活质量更新）', 'U60-763796 (2026-11-19, November 2026 Quality of Life Update)')


# 阶段 id, 中文名, 中文说明, 英文名, 英文说明
STAGES = [
    ('1', '第一阶段 · 中期入口', '氧气、气压服、下到油区', 'Stage 1 · Entering the mid game', 'Oxygen, Atmo Suits, down to the oil'),
    ('2', '第二阶段 · 中期', '电网、管道、自动化、工业链', 'Stage 2 · Mid game', 'Power, pipes, automation, industry'),
    ('3', '第三阶段 · 后期', '主动冷却、钢、太空', 'Stage 3 · Late game', 'Active cooling, steel, space'),
    ('4', '第四阶段 · 大后期', '顶级材料、核能、巨型殖民地', 'Stage 4 · Endgame', 'Top materials, nuclear, mega colonies'),
    ('D', 'DLC 专章', '四个行星包 + 新机制', 'DLC chapters', 'The four packs and new mechanics'),
    ('A', '附录 · 工具与数据', '计算器、数据表、术语', 'Appendix · Tools and data', 'Calculators, data tables, resources'),
]


def stage_name(st):
    return T(st[1], st[3])


def stage_desc(st):
    return T(st[2], st[4])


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
DLC_EN = {'SO': 'Spaced Out!', 'FP': 'Frosty Planet Pack', 'BB': 'Bionic Booster Pack', 'PP': 'Prehistoric Planet Pack', 'AP': 'Aquatic Planet Pack'}


def dlc_name(d):
    return (DLC_EN if LANG == 'en' else DLC_ZH).get(d, d)


def dlc_list(ds):
    return T('、', ', ').join(dlc_name(d) for d in ds)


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
    k = 1 if LANG == 'en' else 0
    if i in NAMES:
        return NAMES[i][k] or NAMES[i][0]
    if i in B:
        return B[i]['en' if LANG == 'en' else 'zh']
    t = 'tag:' + i.upper()
    if t in NAMES:
        return NAMES[t][k] or NAMES[t][0]
    return i


def mat_name(n, zh):
    """建材名：数据里存的是中文，英文按类别 id 现查。"""
    if LANG == 'zh':
        return zh
    return ' or '.join((NAMES.get('tag:' + x.upper()) or NAMES.get(x) or ['', x])[1] or x for x in n.split('&'))


# ---------------------------------------------------------------- 名字记号
def ref_building(i, text=None):
    b = B.get(i)
    if not b:
        raise SystemExit(f'未知建筑 id：{i}')
    tip = [T(b['en'], b['zh']), f"{b['w']}×{b['h']}"]
    if b['use']:
        tip.append(T('耗电 ', 'uses ') + f"{fmt(b['use'])} W")
    if b['gen']:
        tip.append(T('发电 ', 'makes ') + f"{fmt(b['gen'])} W")
    if b['heat']:
        tip.append(T('发热 ', 'heat ') + f"{fmt(b['heat'])} kDTU/s")
    if b['dlc']:
        tip.append(dlc_list(b['dlc']))
    return f'<a class="ref rb" href="{PREF["ref"]}buildings.html#{esc(i)}" title="{esc(" · ".join(tip))}">{esc(text or T(b["zh"], b["en"]))}</a>'


def ref_element(i, text=None):
    e = EL.get(i)
    if not e:
        if i in NAMES:
            return f'<span class="ref rn" title="{esc(T(NAMES[i][1], NAMES[i][0]))}">{esc(text or name_of(i))}</span>'
        raise SystemExit(f'未知元素 id：{i}')
    tip = [T(e['en'], e['zh']), T('比热 ', 'SHC ') + str(e['shc']), T('导热 ', 'TC ') + str(e['tc'])]
    if e['lo'] is not None:
        tip.append(T(f"≤{e['lo']}°C 变 ", f"≤{e['lo']}°C becomes ") + name_of(e['loTo']))
    if e['hi'] is not None:
        tip.append(T(f"≥{e['hi']}°C 变 ", f"≥{e['hi']}°C becomes ") + name_of(e['hiTo']))
    return f'<a class="ref re" href="{PREF["ref"]}elements.html#{esc(i)}" title="{esc(" · ".join(tip))}">{esc(text or T(e["zh"], e["en"]))}</a>'


def ref_name(i, text=None):
    if i in NAMES:
        z, en, kind = NAMES[i]
        if kind == 'b':
            return ref_building(i, text)
        if kind == 'e' and i in EL:
            return ref_element(i, text)
        if kind == 'g':
            return f'<a class="ref rg" href="{PREF["ref"]}geysers.html#{esc(i)}" title="{esc(T(en, z))}">{esc(text or T(z, en))}</a>'
        return f'<span class="ref rn" title="{esc(T(en, z))}">{esc(text or T(z, en))}</span>'
    raise SystemExit(f'未知名字 id：{i}')


# ---------------------------------------------------------------- 数据卡
def recipe_side(items):
    out = []
    for x in items:
        a, n = x[0], x[1]
        t = x[2] if len(x) > 2 else None
        out.append(f"{fmt(a)} {name_of(n)}" + (T(f"（≥{fmt(t)}°C）", f" (≥{fmt(t)}°C)") if t else ''))
    return ' + '.join(out)


def materials(b):
    out = []
    for a, n, z in b['mat']:
        nm = mat_name(n, z)
        out.append(T(f"{fmt(a)} 个{nm}", f"{fmt(a)} × {nm}") if n == 'BuildingGasket' else f"{fmt(a)} kg {nm}")
    return T('，', ', ').join(out)


def card(i):
    b = B.get(i)
    if not b:
        raise SystemExit(f'card: 未知建筑 {i}')
    rows = [(T('尺寸', 'Size'), T(f"{b['w']} 宽 × {b['h']} 高", f"{b['w']} wide × {b['h']} tall"))]
    if b['use']:
        rows.append((T('耗电', 'Power use'), f"{fmt(b['use'])} W"))
    if b['gen']:
        rows.append((T('发电', 'Output'), f"{fmt(b['gen'])} W" + T('（最大）', ' (max)')))
    if b['bat']:
        rows.append((T('储电', 'Stores'), f"{fmt(b['bat'])} J" + (T('，每秒自损 ', ', loses ') + f"{fmt(b['batLeak'])} J" + T('', '/s') if b.get('batLeak') else '')))
    if b['heat']:
        rows.append((T('发热', 'Heat'), f"{fmt(b['heat'])} kDTU/s" + T('（运行时）', ' (while running)')))
    if b['oh'] is not None:
        rows.append((T('过热', 'Overheats'), f"{fmt(b['oh'])} °C" + T('（用不同材料会变）', ' (depends on material)')))
    if b['mat']:
        rows.append((T('材料', 'Materials'), esc(materials(b))))
    ib = b.get('ib') or {}
    if ib.get('requires'):
        rows.append((T('需要', 'Needs'), esc(ib['requires'])))
    if ib.get('effects'):
        rows.append((T('效果', 'Effects'), esc(ib['effects'])))
    for r in b['rec'][:4]:
        unit = T('每秒', 'per second') if r['t'] in (1, 1.0) else T(f"每次 {fmt(r['t'])} 秒", f"every {fmt(r['t'])} s")
        rows.append((T('配方', 'Recipe'), f"{unit}{T('：', ': ')}{esc(recipe_side(r['in']))} → {esc(recipe_side(r['out']))}"))
    if len(b['rec']) > 4:
        rows.append(('', T(f"……共 {len(b['rec'])} 个配方，见建筑数据表", f"… {len(b['rec'])} recipes or more in all, see the building table")))
    if b['tech']:
        rows.append((T('研究', 'Research'), esc(name_of(b['tech'][0]))))
    if b['dlc']:
        rows.append(('DLC', esc(dlc_list(b['dlc']))))
    body = ''.join(f'<tr><th>{k}</th><td>{v}</td></tr>' for k, v in rows)
    return (f'<div class="card"><div class="card-h"><b>{esc(T(b["zh"], b["en"]))}</b><span>{esc(T(b["en"], b["zh"]))}</span>'
            f'<a href="{PREF["ref"]}buildings.html#{esc(i)}">{T("数据表 ›", "Data table ›")}</a></div><table>{body}</table></div>')


# ---------------------------------------------------------------- 网格示意图
TILE = {
    '#': ('tile', '砖块', 'Tile'), 'I': ('ins', '隔热砖', 'Insulated Tile'), 'M': ('metal', '金属砖', 'Metal Tile'), 'W': ('glass', '窗户砖', 'Window Tile'),
    '=': ('mesh', '网孔砖/透气砖', 'Mesh/Airflow Tile'), 'D': ('door', '门', 'Door'), 'L': ('ladder', '梯子', 'Ladder'), 'R': ('rock', '天然岩石', 'Natural rock'),
    'A': ('abyss', '深渊晶石', 'Abyssalite'), 'N': ('neut', '中子质', 'Neutronium'), 'T': ('plate', '变温板/导热板', 'Tempshift/conduction plate'), 'F': ('farm', '土培砖/液培砖', 'Farm/Hydroponic Tile'),
    'o': ('o2', '氧气', 'Oxygen'), 'h': ('h2', '氢气', 'Hydrogen'), 'c': ('co2', '二氧化碳', 'Carbon Dioxide'), 'n': ('ng', '天然气', 'Natural Gas'), 's': ('steam', '蒸汽', 'Steam'),
    'x': ('po2', '污染氧', 'Polluted Oxygen'), 'v': ('vac', '真空', 'Vacuum'), 'g': ('cl', '氯气', 'Chlorine Gas'), 'a': ('gas', '气体', 'Gas'),
    'w': ('water', '水', 'Water'), 'p': ('pwater', '污染水', 'Polluted Water'), 'u': ('crude', '原油', 'Crude Oil'), 'e': ('petro', '石油', 'Petroleum'),
    'b': ('brine', '盐水', 'Salt water'), 'm': ('magma', '岩浆', 'Magma'), 'k': ('cool', '冷却液', 'Coolant'), 'l': ('liq', '液体', 'Liquid'),
    'z': ('ice', '冰/固体', 'Ice/solid'), '.': ('air', '空气', 'Air'),
}
BOX = {'m': ('机器', 'Machine'), 'p': ('发电/电力', 'Power'), 's': ('传感器/自动化', 'Sensor/automation'), 't': ('储存', 'Storage'), 'k': ('动植物', 'Critter/plant'), 'd': ('门/气闸', 'Door/airlock'), 'x': ('其它', 'Other')}
PIPE = {'liquid': ('液体管道', 'Liquid pipe'), 'gas': ('气体管道', 'Gas pipe'), 'ins': ('隔热管道', 'Insulated pipe'), 'rad': ('导热管道', 'Radiant pipe'), 'power': ('电线/导线', 'Wire'), 'hpower': ('高负荷电线', 'Heavi-Watt wire'), 'auto': ('信号线', 'Automation wire'), 'rail': ('运输轨道', 'Conveyor rail'), 'hep': ('辐射粒子', 'Radbolts')}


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
            cls = TILE[ch][0]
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
            full = label.replace('\\n', T('', ' '))
            sizes = {(bd['w'], bd['h']) for bd in B.values() if bd[T('zh', 'en')] == full}
            if sizes and (int(w), int(h)) not in sizes and (int(h), int(w)) not in sizes:
                print(f"⚠ 示意图「{attrs.get('title')}」里 {full} 画成 {int(w)}×{int(h)}，游戏里是 {sorted(sizes)}")
            if kind not in used_box:
                used_box.append(kind)
            px, py = pad + x * CS, pad + y * CS
            over.append(f'<rect class="bx bx-{kind}" x="{px+1.5}" y="{py+1.5}" width="{w*CS-3}" height="{h*CS-3}" rx="3"/>')
            ls = label.split('\\n')
            units = max(sum(1.0 if ord(c) > 0x2e7f else 0.66 for c in ln) for ln in ls) or 1
            fs = min(10.5, max(6.5, (w * CS - 4) / units))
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
        cls = TILE[ch][0]
        legend.append(f'<span><i class="lg t-{cls}"></i>{T(TILE[ch][1], TILE[ch][2])}</span>')
    for k in used_box:
        legend.append(f'<span><i class="lg bx-{k}"></i>{T(*BOX[k])}</span>')
    for t in used_pipe:
        legend.append(f'<span><i class="lg pl p-{t}"></i>{T(*PIPE[t])}</span>')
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


def load_chapters(lang=None):
    """某种语言的全部章节。英文缺的章节先用中文顶上，并标 missing。"""
    lang = lang or LANG
    d = os.path.join(SRC, 'chapters')
    chs = []
    for f in sorted(os.listdir(d)):
        if not f.endswith('.html'):
            continue
        path = os.path.join(d, f)
        missing = False
        if lang == 'en':
            en = os.path.join(SRC, 'en', 'chapters', f)
            if os.path.exists(en):
                path = en
            else:
                missing = True
        c = parse_chapter(path)
        c['missing'] = missing
        chs.append(c)
    order = {s[0]: k for k, s in enumerate(STAGES)}
    chs.sort(key=lambda c: (order[c['stage']], float(c.get('order', 0))))
    cnt = {}
    for c in chs:   # 编号：每阶段内 1,2,3…
        cnt[c['stage']] = cnt.get(c['stage'], 0) + 1
        c['no'] = f"{c['stage']}.{cnt[c['stage']]}" if c['stage'] not in ('D', 'A') else f"{c['stage']}{cnt[c['stage']]}"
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
        return f'<div class="quiz"><div class="quiz-h">{T("自测（先自己想，再点开）", "Check yourself (think first, then open)")}</div>{items}</div>'
    body = re.sub(r'<quiz>(.*?)</quiz>', quiz_sub, body, flags=re.S)
    body = re.sub(r'<calc type="([^"]+)"([^>]*)></calc>', lambda m: f'<div class="calc" data-calc="{m.group(1)}"{m.group(2)}><noscript>{T("这个计算器需要 JavaScript。", "This calculator needs JavaScript.")}</noscript></div>', body)

    def nm_sub(m):
        kind, i, text = m.group(1), m.group(2), m.group(3)
        return {'b': ref_building, 'e': ref_element, 'n': ref_name}[kind](i, text)
    body = re.sub(r'\{\{([ben]):([A-Za-z0-9_\-]+)(?:\|([^}]*))?\}\}', nm_sub, body)

    def ch_sub(m):
        cid = m.group(1)
        if cid not in chmap:
            raise SystemExit(f'未知章节链接 [[{cid}]]')
        c = chmap[cid]
        return f'<a class="xref" href="{PREF["ch"]}{cid}.html">{esc(c["no"])} {esc(c["title"])}</a>'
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


def page(title, body, nav_html, rel, path, toc=None, page_id=''):
    """rel = 到本语言根目录的相对路径；path = 页面在本语言内的路径（两种语言相同，用来生成切换链接）。"""
    arel = rel if LANG == 'en' else '../' + rel                       # 到站点根目录（assets 所在）
    alt = (rel + 'zh/' + path) if LANG == 'en' else ('../' + rel + path)  # 另一种语言的同一页
    toc_html = ''
    if toc:
        toc_html = f'<nav class="toc"><div class="toc-h">{T("本页目录", "On this page")}</div>' + ''.join(
            f'<a class="l{lvl}" href="#{hid}">{esc(t)}</a>' for lvl, hid, t in toc) + '</nav>'
    brand = T('缺氧<span>进阶学习手册</span>', 'ONI<span>Advanced Guide</span>')
    desc = T(f'缺氧（Oxygen Not Included）中后期到大后期系统学习手册，基于 {game_version()}，全 DLC。',
             f'A structured Oxygen Not Included guide from mid game to endgame, for {game_version()}, all DLC.')
    return f'''<!doctype html>
<html lang="{T('zh-CN', 'en')}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} · {site_title()}</title>
<meta name="description" content="{esc(desc)}">
<link rel="alternate" hreflang="{T('en', 'zh-CN')}" href="{alt}">
<link rel="stylesheet" href="{arel}assets/style.css">
<script>try{{var t=localStorage.getItem('oni-theme');if(t)document.documentElement.dataset.theme=t}}catch(e){{}}</script>
</head>
<body data-page="{esc(page_id)}" data-rel="{rel}" data-arel="{arel}">
<header class="top">
  <button class="nav-btn" aria-label="{T('打开目录', 'Open contents')}">☰</button>
  <a class="brand" href="{rel}index.html">{brand}</a>
  <div class="search"><input type="search" placeholder="{T('搜章节、建筑、元素…', 'Search chapters, buildings, elements…')}" aria-label="{T('搜索', 'Search')}"><div class="results"></div></div>
  <a class="lang-btn" href="{alt}" hreflang="{T('en', 'zh-CN')}" lang="{T('en', 'zh-CN')}" title="{T('Switch to English', '切换到中文')}">{T('English', '中文')}</a>
  <button class="theme-btn" aria-label="{T('切换深浅色', 'Toggle light/dark')}">◐</button>
</header>
<div class="wrap">
<aside class="side">{nav_html}</aside>
<main class="main">{body}</main>
{toc_html}
</div>
<script src="{arel}assets/app.js"></script>
<script src="{arel}assets/{T('calc.js', 'calc.en.js')}"></script>
</body>
</html>
'''


def nav(chs, current, rel):
    out = [f'<a class="nav-home{" on" if current == "index" else ""}" href="{rel}index.html">{T("首页 · 学习路线", "Home · Roadmap")}</a>']
    for st in STAGES:
        items = [c for c in chs if c['stage'] == st[0]]
        if not items:
            continue
        out.append(f'<div class="nav-stage"><div class="nav-sh">{esc(stage_name(st))}<small>{esc(stage_desc(st))}</small></div>')
        for c in items:
            on = ' on' if c['id'] == current else ''
            out.append(f'<a class="nav-ch{on}" data-id="{c["id"]}" href="{rel}ch/{c["id"]}.html"><span class="no">{esc(c["no"])}</span>{esc(c.get("short") or c["title"])}</a>')
        out.append('</div>')
    refs = [('buildings', 'ref-b', '建筑数据表', 'Buildings'), ('elements', 'ref-e', '元素物性表', 'Elements'), ('geysers', 'ref-g', '喷口数据表', 'Geysers and vents'),
            ('foods', 'ref-f', '食物数据表', 'Foods'), ('glossary', 'ref-n', '中英名称对照', 'English–Chinese names')]
    out.append(f'<div class="nav-stage"><div class="nav-sh">{T("数据表", "Data tables")}</div>' + ''.join(
        f'<a class="nav-ch{" on" if current == pid else ""}" href="{rel}ref/{k}.html">{T(z, e)}</a>' for k, pid, z, e in refs) + '</div>')
    return ''.join(out)


def strip_text(h):
    t = re.sub(r'<figure.*?</figure>', ' ', h, flags=re.S)
    t = re.sub(r'<[^>]+>', ' ', t)
    t = html.unescape(t)
    return re.sub(r'\s+', ' ', t).strip()


# ---------------------------------------------------------------- 数据表页面
def two(zh, en):
    """表格里的名字：当前语言粗体，另一种语言小字。"""
    a, b = (en, zh) if LANG == 'en' else (zh, en)
    return f'<b>{esc(a)}</b><small>{esc(b)}</small>'


def dlc_tag(ds):
    return f'<em>{esc(dlc_list(ds))}</em>' if ds else ''


def table_page(title, lead, ph, tid, heads, rows, extra=''):
    return (f'<h1>{title}</h1><p class="lead">{lead}</p><div class="filter"><input type="search" placeholder="{ph}" data-filter="#{tid}">{extra}</div>'
            f'<div class="tbl-scroll"><table class="data" id="{tid}"><thead><tr>' + ''.join(f'<th>{h}</th>' for h in heads) + '</tr></thead><tbody>' + ''.join(rows) + '</tbody></table></div>')


def ref_pages(chs):
    pages = {}
    # 建筑
    cats = {}
    for i, b in B.items():
        cats.setdefault(T(b['cat'], b['caten']) or T('其它', 'Other'), []).append((i, b))
    rows = []
    for cat, items in cats.items():
        for i, b in sorted(items, key=lambda t: (T(t[1]['sub'], t[1]['suben']), T(t[1]['zh'], t[1]['en']))):
            ib = b.get('ib') or {}
            eff, req = esc(ib.get('effects', '')), esc(ib.get('requires', ''))
            recs = '<br>'.join(esc(recipe_side([x[:2] for x in r['in']]) + ' → ' + recipe_side([x[:2] for x in r['out']])) for r in b['rec'][:6])
            rows.append(f'<tr id="{esc(i)}" data-s="{esc((b["zh"] + b["en"] + i + b["cat"] + b["caten"]).lower())}"><td>{two(b["zh"], b["en"])}{dlc_tag(b["dlc"])}</td>'
                        f'<td>{esc(cat)}<small>{esc(T(b["sub"], b["suben"]))}</small></td><td>{b["w"]}×{b["h"]}</td><td>{fmt(b["use"]) if b["use"] else ""}</td><td>{fmt(b["gen"]) if b["gen"] else ""}</td>'
                        f'<td>{fmt(b["heat"]) if b["heat"] else ""}</td><td>{fmt(b["oh"]) if b["oh"] is not None else ""}</td><td>{esc(materials(b))}</td>'
                        f'<td class="wide">{eff}{("<br><i>" + T("需要：", "Needs: ") + "</i>" + req) if req else ""}{("<br>" + recs) if recs else ""}</td><td>{esc(name_of(b["tech"][0])) if b["tech"] else ""}</td></tr>')
    n = len(B)
    pages['buildings'] = (T('建筑数据表', 'Building table'), table_page(
        T('建筑数据表', 'Building table'),
        T(f'全部 {n} 个建筑（含所有 DLC），数据来自缺氧 Wiki 的游戏数据挖掘模块和游戏内官方简体中文名。耗电/发电单位 W，发热单位 kDTU/s（千热量单位每秒），过热温度是默认材料下的 °C。用上面的筛选框按名字、英文名或分类找。',
          f'All {n} buildings, every DLC included. Values come from the data modules of the Oxygen Not Included Wiki; names are the official in-game ones. Power is in W, heat in kDTU/s, overheat temperature in °C for the default material. Filter by English name, Chinese name or category.'),
        T('筛选：电解、Pump、发电…', 'Filter: pump, generator, 电解…'), 'tb',
        [T('建筑', 'Building'), T('分类', 'Category'), T('尺寸', 'Size'), T('耗电', 'Use'), T('发电', 'Output'), T('发热', 'Heat'), T('过热', 'Overheat'), T('材料', 'Materials'), T('效果 / 需要 / 配方', 'Effects / needs / recipes'), T('研究', 'Research')],
        rows, f'<label><input type="checkbox" data-hide-dlc> {T("只看本体（不含任何 DLC 独有）", "Base game only (hide DLC-exclusive)")}</label>'), 'ref-b')
    # 元素
    st_zh = {'Solid': T('固', 'Solid'), 'Liquid': T('液', 'Liquid'), 'Gas': T('气', 'Gas')}
    rows = []
    for i, e in sorted(EL.items(), key=lambda t: ({'Gas': 0, 'Liquid': 1, 'Solid': 2}.get(t[1]['st'], 3), T(t[1]['zh'], t[1]['en']))):
        lo = f"{fmt(e['lo'])} °C → {name_of(e['loTo'])}" if e['lo'] is not None and e['loTo'] else ''
        hi = f"{fmt(e['hi'])} °C → {name_of(e['hiTo'])}" if e['hi'] is not None and e['hiTo'] else ''
        rows.append(f'<tr id="{esc(i)}" data-s="{esc((e["zh"] + e["en"] + i).lower())}"><td>{two(e["zh"], e["en"])}{dlc_tag([e["dlc"]] if e["dlc"] else [])}</td><td>{st_zh.get(e["st"], e["st"])}</td>'
                    f'<td>{e["shc"]}</td><td>{e["tc"]}</td><td>{esc(lo)}</td><td>{esc(hi)}</td><td>{e["hard"] if e["hard"] is not None else ""}</td></tr>')
    pages['elements'] = (T('元素物性表', 'Element table'), table_page(
        T('元素物性表', 'Element table'),
        T('比热（SHC，单位 DTU/g/°C）决定「同样质量升高 1 °C 要多少热」；导热（TC）决定热传得多快。低温/高温一栏是相变点：到了这个温度它会变成右边那种物质。挑冷却剂、隔热材料、建筑材料都靠这张表。',
          'Specific heat capacity (SHC, DTU/g/°C) sets how much heat a given mass needs per degree; thermal conductivity (TC) sets how fast heat moves. The low/high columns are phase-change points: at that temperature it turns into the substance on the right. Use this table to pick coolants, insulation and building materials.'),
        T('筛选：水、Steel、钨…', 'Filter: water, steel, 钨…'), 'te',
        [T('元素', 'Element'), T('态', 'State'), T('比热', 'SHC'), T('导热', 'TC'), T('低温相变', 'Low transition'), T('高温相变', 'High transition'), T('硬度', 'Hardness')], rows), 'ref-e')
    # 喷口
    rows = []
    for i, g in sorted(GEY.items(), key=lambda t: T(t[1]['zh'], t[1]['en'])):
        on, act, avg = g['on'], g['act'], g['avg']
        rows.append(f'<tr id="{esc(i)}" data-s="{esc((g["zh"] + g["en"] + g["elzh"] + name_of(g["el"])).lower())}"><td>{two(g["zh"], g["en"])}{dlc_tag(g["dlc"])}</td><td>{esc(name_of(g["el"]))}</td><td>{fmt(g["T"])}</td>'
                    f'<td>{avg[0]*1000:,.0f}–{avg[1]*1000:,.0f}<small>{avg[0]*600:,.0f}–{avg[1]*600:,.0f} {T("kg/周期", "kg/cycle")}</small></td>'
                    f'<td>{act[0]*1000:,.0f}–{act[1]*1000:,.0f}</td><td>{on[0]*1000:,.0f}–{on[1]*1000:,.0f}</td><td>{fmt(g["maxP"])}</td>'
                    + T(f'<td>{fmt(g["iter"][0])}–{fmt(g["iter"][1])} 秒一轮，其中喷 {g["iterPct"][0]*100:.0f}–{g["iterPct"][1]*100:.0f}%</td><td>{fmt(g["year"][0]/600)}–{fmt(g["year"][1]/600)} 周期一轮，其中活跃 {g["yearPct"][0]*100:.0f}–{g["yearPct"][1]*100:.0f}%</td></tr>',
                        f'<td>{fmt(g["iter"][0])}–{fmt(g["iter"][1])} s per round, erupting {g["iterPct"][0]*100:.0f}–{g["iterPct"][1]*100:.0f}%</td><td>{fmt(g["year"][0]/600)}–{fmt(g["year"][1]/600)} cycles per round, active {g["yearPct"][0]*100:.0f}–{g["yearPct"][1]*100:.0f}%</td></tr>'))
    pages['geysers'] = (T('喷口数据表', 'Geyser table'), table_page(
        T('喷口数据表', 'Geyser and vent table'),
        T('每个喷口生成时会在范围内随机抽一组参数。三档速率（单位 g/s）：<b>长期平均</b>是把喷发、间歇、休眠全部摊平后的数，决定它能养活多少东西；<b>活跃期平均</b>是活跃期内（含间歇）的平均；<b>喷发时</b>是正在喷的那一刻的速率，决定你的泵和管道要多粗。范围来自 Wiki 按游戏随机分布算出的上下限。自己地图上的喷口，让有「实地研究」技能的复制人分析后看到准确数字，再用 [[a1]] 里的喷口计算器算。',
          'Each geyser rolls its own values when the map is made. Three rates, all in g/s: the <b>long-term average</b> spreads output over eruption, idle and dormancy, and decides what it can sustain; the <b>active average</b> covers the active period including idle time; the <b>erupting rate</b> is the flow while it is erupting, and decides how big your pumps and pipes must be. Ranges are the Wiki’s limits for the game’s random distribution. Have a Duplicant with Field Research analyze your own geyser for exact numbers, then use the geyser calculator in [[a1]].'),
        T('筛选：蒸汽、Volcano、天然气…', 'Filter: steam, volcano, 天然气…'), 'tg',
        [T('喷口', 'Geyser'), T('产物', 'Output'), T('温度 °C', 'Temp °C'), T('长期平均 g/s', 'Long-term avg g/s'), T('活跃期平均 g/s', 'Active avg g/s'), T('喷发时 g/s', 'Erupting g/s'), T('停喷气压 kg', 'Overpressure kg'), T('喷发周期', 'Eruption cycle'), T('活跃/休眠', 'Active/dormant')], rows), 'ref-g')
    # 食物
    rows = []
    for i, f in sorted(FOODS.items(), key=lambda t: (-t[1]['q'], -t[1]['kcal'])):
        keep = T("会腐烂，" + fmt(f["spoil"]/600) + " 周期", "spoils in " + fmt(f["spoil"]/600) + " cycles") if f["rot"] else T("不腐烂", "does not spoil")
        rows.append(f'<tr data-s="{esc((f["zh"] + f["en"]).lower())}"><td>{two(f["zh"], f["en"])}{dlc_tag(f["dlc"])}</td><td>{fmt(f["kcal"])}</td><td>{f["q"]}</td><td>{keep}</td></tr>')
    pages['foods'] = (T('食物数据表', 'Food table'), table_page(
        T('食物数据表', 'Food table'),
        T('kcal 是每份热量；品质越高士气加成越大（−1 到 6）。一个标准复制人每周期吃 1000 kcal。腐烂时间是常温、没有保鲜条件下从新鲜到坏掉的周期数，冷藏（低于 4 °C）或放在二氧化碳/真空等无菌环境能大幅延长。',
          'kcal is per serving; higher quality (−1 to 6) gives more Morale. A standard Duplicant eats 1000 kcal per cycle. Spoil time is at room temperature with no preservation; refrigeration (below 4 °C) or a sterile atmosphere such as Carbon Dioxide or vacuum extends it a lot.'),
        T('筛选：烤、Berry…', 'Filter: berry, bread, 烤…'), 'tf', [T('食物', 'Food'), T('kcal/份', 'kcal/serving'), T('品质', 'Quality'), T('保鲜', 'Shelf life')], rows), 'ref-f')
    # 对照
    kinds = {'b': ('建筑', 'Building'), 'e': ('元素', 'Element'), 'i': ('物品', 'Item'), 'f': ('食物', 'Food'), 'c': ('小动物', 'Critter'), 'p': ('植物', 'Plant'), 'q': ('装备', 'Equipment'), 't': ('科技', 'Tech'), 'g': ('喷口', 'Geyser')}
    rows, seen = [], set()
    for i, (z, en, k) in sorted(NAMES.items(), key=lambda t: (t[1][2], t[1][1].lower())):
        if not z or not en or (z, en) in seen or k == 'tag':
            continue
        seen.add((z, en))
        rows.append(f'<tr data-s="{esc((z + en).lower())}"><td>{esc(en)}</td><td><b>{esc(z)}</b></td><td>{T(*kinds[k]) if k in kinds else k}</td></tr>')
    pages['glossary'] = (T('中英名称对照', 'English–Chinese names'), table_page(
        T('中英名称对照', 'English–Chinese names'),
        T('游戏内官方简体中文名 ↔ 英文名。看英文攻略、Wiki、Reddit 或者 B 站搬运视频时用它对照。', 'Official in-game names in English and Simplified Chinese. Handy when you follow a guide or video in the other language.'),
        T('筛选：Aquatuner、液温…', 'Filter: aquatuner, 液温…'), 'tn', ['English', T('简体中文', 'Simplified Chinese'), T('类型', 'Type')], rows), 'ref-n')
    return pages


# ---------------------------------------------------------------- 主流程
def check(langs=('zh', 'en'), only=None):
    """只检查章节记号（名字 id、示意图、章节链接），不写任何文件。"""
    global LANG
    bad = 0
    for lang in langs:
        LANG = lang
        PREF.update(ref='../ref/', ch='')
        chs = load_chapters()
        chmap = {c['id']: c for c in chs}
        for c in chs:
            if only and c['id'] != only:
                continue
            if c['missing']:
                print(f"[{lang} {c['id']}] 还没有英文版"); bad += 1
                continue
            if re.search(r'caption="[^"]*[<>]', c['body']):
                print(f"[{lang} {c['id']}] 示意图 caption 里不能有 < 或 >"); bad += 1
            if lang == 'en':
                han = re.findall(r'[\u4e00-\u9fff]+', c['body'] + c.get('title', '') + c.get('short', '') + c.get('summary', '') + c.get('time', ''))
                if han:
                    print(f"[{lang} {c['id']}] 还有中文没翻：{han[:6]}"); bad += 1
            try:
                transform(c['body'], chmap)
            except SystemExit as e:
                print(f"[{lang} {c['id']}] {e}"); bad += 1
    print('OK' if not bad else f'{bad} 个问题')
    return bad


def build_lang(lang, out):
    global LANG
    LANG = lang
    chs = load_chapters()
    chmap = {c['id']: c for c in chs}
    os.makedirs(os.path.join(out, 'ch'))
    os.makedirs(os.path.join(out, 'ref'))

    def write(path, text):
        with open(os.path.join(out, path), 'w', encoding='utf-8') as f:
            f.write(text)
    search = []
    PREF.update(ref='../ref/', ch='')
    for k, c in enumerate(chs):
        try:
            body = transform(c['body'], chmap)
        except SystemExit as e:
            print(f'⚠ [{lang} {c["id"]}] {e} —— 这一章先用占位输出')
            body = T('<p>（这一章正在编写中。）</p>', '<p>(This chapter is being written.)</p>')
        if c['missing']:
            print(f'⚠ [{lang} {c["id"]}] 没有英文版，先用中文内容')
        body, toc = add_heading_ids(body)
        prev_c = chs[k - 1] if k > 0 else None
        next_c = chs[k + 1] if k + 1 < len(chs) else None
        st = next(x for x in STAGES if x[0] == c['stage'])
        pre = [chmap[p] for p in c.get('pre', '').split() if p in chmap]
        meta = ''
        if pre:
            meta += '<span>' + T('前置：', 'Read first: ') + T('、', ', ').join(f'<a href="{p["id"]}.html">{esc(p["no"])} {esc(p["title"])}</a>' for p in pre) + '</span>'
        if c.get('time'):
            meta += '<span>' + T('用时：', 'Time: ') + esc(c['time']) + '</span>'
        head = (f'<div class="crumb">{esc(stage_name(st))}</div><h1><span class="chno">{esc(c["no"])}</span>{esc(c["title"])}</h1>'
                f'<p class="summary">{esc(c.get("summary", ""))}</p><div class="meta">{meta}</div>')
        foot = (f'<div class="done-box"><label><input type="checkbox" class="done" data-id="{c["id"]}"> {T("这一章我学会了（进度存在你自己的浏览器里）", "I have learned this chapter (progress stays in your own browser)")}</label></div>'
                '<nav class="pn">' + (f'<a class="prev" href="{prev_c["id"]}.html">‹ {esc(prev_c["no"])} {esc(prev_c["title"])}</a>' if prev_c else '<span></span>')
                + (f'<a class="next" href="{next_c["id"]}.html">{esc(next_c["no"])} {esc(next_c["title"])} ›</a>' if next_c else '<span></span>') + '</nav>')
        write(f'ch/{c["id"]}.html', page(c['title'], f'<article class="chapter">{head}{body}{foot}</article>', nav(chs, c['id'], '../'), '../', f'ch/{c["id"]}.html', toc, c['id']))
        search.append({'u': f'ch/{c["id"]}.html', 't': f'{c["no"]} {c["title"]}', 'h': [t for _, _, t in toc], 'x': strip_text(body)[:6000]})
    # 数据表
    PREF.update(ref='', ch='../ch/')
    for key, (title, body, pid) in ref_pages(chs).items():
        write(f'ref/{key}.html', page(title, f'<article class="chapter refpage">{transform(body, chmap)}</article>', nav(chs, pid, '../'), '../', f'ref/{key}.html', None, pid))
        search.append({'u': f'ref/{key}.html', 't': title, 'h': [], 'x': ''})
    # 首页
    PREF.update(ref='ref/', ch='ch/')
    src = os.path.join(SRC, 'en', 'index.html') if lang == 'en' and os.path.exists(os.path.join(SRC, 'en', 'index.html')) else os.path.join(SRC, 'index.html')
    road = []
    for st in STAGES:
        items = [c for c in chs if c['stage'] == st[0]]
        if not items:
            continue
        lis = ''.join(f'<li><a href="ch/{c["id"]}.html"><span class="no">{esc(c["no"])}</span>{esc(c["title"])}</a><small>{esc(c.get("summary", ""))}</small><i class="tick" data-id="{c["id"]}"></i></li>' for c in items)
        road.append(f'<section class="road-stage s{st[0]}"><h2>{esc(stage_name(st))}<small>{esc(stage_desc(st))}</small></h2><ol>{lis}</ol></section>')
    idx = open(src, encoding='utf-8').read().replace('<!--ROADMAP-->', ''.join(road)).replace('<!--VERSION-->', esc(game_version())).replace('<!--NCH-->', str(len(chs)))
    write('index.html', page(T('首页', 'Home'), transform(idx, chmap), nav(chs, 'index', ''), '', 'index.html', None, 'index'))
    # 搜索：章节 + 建筑 + 元素名字（两种语言的名字都能搜到）
    for kind, table, zh, en in (('buildings', B, '建筑', 'Building'), ('elements', EL, '元素', 'Element')):
        for i, v in table.items():
            search.append({'u': f'ref/{kind}.html#{i}', 't': T(f'{v["zh"]}（{v["en"]}）', f'{v["en"]} ({v["zh"]})'), 'h': [T(zh, en)], 'x': ''})
    write('search.json', json.dumps(search, ensure_ascii=False, separators=(',', ':')))
    return len(chs)


def main():
    import sys
    if '--check' in sys.argv:
        rest = sys.argv[sys.argv.index('--check') + 1:]
        langs = ('zh', 'en')
        if rest and rest[0] in ('zh', 'en'):
            langs = (rest[0],)
            rest = rest[1:]
        raise SystemExit(1 if check(langs, rest[0] if rest else None) else 0)
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    shutil.copytree(os.path.join(SRC, 'assets'), os.path.join(OUT, 'assets'))
    os.makedirs(os.path.join(OUT, 'assets', 'data'), exist_ok=True)   # 计算器要用的数据
    el_small = {i: [e['zh'], e['en'], e['st'], e['shc'], e['tc'], e['lo'], e['hi']] for i, e in EL.items()}
    with open(os.path.join(OUT, 'assets', 'data', 'elements.json'), 'w', encoding='utf-8') as f:
        json.dump(el_small, f, ensure_ascii=False, separators=(',', ':'))
    calc = open(os.path.join(SRC, 'assets', 'calc.js'), encoding='utf-8').read()
    for zh, en in sorted(json.load(open(os.path.join(SRC, 'en', 'calc.json'), encoding='utf-8')).items(), key=lambda t: -len(t[0])):
        calc = calc.replace(zh, en)
    calc = re.sub(r'(^|\s)//[^\n]*|/\*.*?\*/', r'\1', calc, flags=re.S)   # 去掉中文注释
    left = re.findall(r'[^\n]*[\u4e00-\u9fff][^\n]*', calc)
    if left:
        raise SystemExit('calc.en.js 还有没翻的中文（补到 src/en/calc.json）：\n' + '\n'.join(x.strip()[:160] for x in left[:20]))
    with open(os.path.join(OUT, 'assets', 'calc.en.js'), 'w', encoding='utf-8') as f:
        f.write(calc)
    n = build_lang('en', OUT)
    build_lang('zh', os.path.join(OUT, 'zh'))
    open(os.path.join(OUT, '.nojekyll'), 'w').close()
    print(f'built {n} chapters × 2 languages -> {OUT}')


if __name__ == '__main__':
    main()
