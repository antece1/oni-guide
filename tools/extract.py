"""从 raw/ 里的 Wiki 数据模块（游戏数据挖掘结果 + 官方中英文字符串）生成网站用的精简数据 data/*.json。

数据来源：Oxygen Not Included Wiki（oxygennotincluded.wiki.gg）的 Module:Data/* 与 Module:I18n/*，
内容许可 CC BY-SA 4.0。用法：python3 tools/extract.py
"""
import gzip, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RAW = os.path.join(ROOT, 'raw')
OUT = os.path.join(ROOT, 'data')


def load(name):
    with gzip.open(os.path.join(RAW, name + '.json.gz'), 'rt', encoding='utf-8') as f:
        return json.load(f)


S = load('strings_zh_en')
B = load('buildings_zh')
E = load('Data__Elements')
CR = load('Data__Critters')
PL = load('Data__Plants')
GE = load('Data__Geysers')
FO = load('Data__Food')
TE = load('Data__Techs')
IT = load('Data__Items')
EQ = load('Data__Equipments')
WIKI_B = load('wiki_building_pages')

DLC = {'EXPANSION1_ID': 'SO', 'DLC2_ID': 'FP', 'DLC3_ID': 'BB', 'DLC4_ID': 'PP', 'DLC5_ID': 'AP'}


def clean(s):
    s = s or ''
    s = re.sub(r'\[\[(?:[^|\]]*\|)?([^\]]*)\]\]', r'\1', s)
    s = re.sub(r'<br\s*/?>', '；', s)
    s = re.sub(r'<[^>]+>', '', s)
    return s.strip()


def st(key):
    v = S.get(key)
    if not v:
        return None
    return [clean(v.get('zh', '')), clean(v.get('en', ''))]


names = {}  # id -> [zh, en, kind]


def put(i, key, kind):
    v = st(key)
    if v and i not in names:
        names[i] = [v[0], v[1], kind]


for k in B:
    put(k, f'STRINGS.BUILDINGS.PREFABS.{k.upper()}.NAME', 'b')
for k, e in E.items():
    put(k, e.get('localizationID', ''), 'e')
for k, it in IT.items():
    if it.get('msgctxt'):
        put(k, it['msgctxt'], 'i')
for k in FO:
    put(k, f'STRINGS.ITEMS.FOOD.{k.upper()}.NAME', 'f')
for k in CR:
    put(k, f'STRINGS.CREATURES.SPECIES.{k.upper()}.NAME', 'c')
for k in PL:
    put(k, f'STRINGS.CREATURES.SPECIES.{k.upper()}.NAME', 'p')
# 变种 / id 和字符串 key 不一致的小动物、植物：按「去掉 . _ VARIANT 后相同」匹配
_sp = {}
for key in S:
    if re.fullmatch(r'STRINGS\.CREATURES\.SPECIES\.[A-Z0-9_.]+\.NAME', key) and '.SEEDS.' not in key and '.BABY.' not in key:
        _sp[re.sub(r'[._]|VARIANT', '', key[len('STRINGS.CREATURES.SPECIES.'):-5])] = key
_by_en = {clean(v.get('en', '')): key for key, v in S.items() if key.startswith('STRINGS.CREATURES.SPECIES.') and key.endswith('.NAME')}
MANUAL = {'BasicFabricPlant': 'STRINGS.CREATURES.SPECIES.BASICFABRICMATERIALPLANT.NAME',
          'ForestTree': _by_en.get('Arbor Tree', ''), 'GoldBelly': _by_en.get('Gold Belly', '') or _by_en.get('Regal Bammoth', '')}
for src, kind in ((CR, 'c'), (PL, 'p')):
    for k in src:
        if k in names:
            continue
        key = MANUAL.get(k) or _sp.get(k.upper())
        if key:
            put(k, key, kind)
for k in EQ:
    put(k, f'STRINGS.EQUIPMENT.PREFABS.{k.upper()}.NAME', 'q')
for k in TE:
    put(k, f'STRINGS.RESEARCH.TECHS.{k.upper()}.NAME', 't')
for k, g in GE.items():
    put(k, f"STRINGS.CREATURES.SPECIES.GEYSER.{g['geyserType']['id'].upper()}.NAME", 'g')
# 材料类别标签（金属矿石、精炼金属……）
for key, v in S.items():
    m = re.fullmatch(r'STRINGS\.MISC\.TAGS\.([A-Z0-9_]+)', key)
    if m:
        tag = m.group(1)
        names.setdefault('tag:' + tag, [clean(v.get('zh', '')), clean(v.get('en', '')), 'tag'])
# 一些常见物品 id 和字符串 key 不同名
EXTRA = {
    'BasicFabric': 'STRINGS.ITEMS.INDUSTRIAL_PRODUCTS.BASIC_FABRIC.NAME',
    'FeatherFabric': 'STRINGS.ITEMS.INDUSTRIAL_PRODUCTS.FEATHER_FABRIC.NAME',
    'Gasket': 'STRINGS.ITEMS.INDUSTRIAL_PRODUCTS.PLASTIC_GASKET.NAME',
    'PlasticGasket': 'STRINGS.ITEMS.INDUSTRIAL_PRODUCTS.PLASTIC_GASKET.NAME',
    'RubberGasket': 'STRINGS.ITEMS.INDUSTRIAL_PRODUCTS.RUBBER_GASKET.NAME',
}
for k, key in EXTRA.items():
    put(k, key, 'i')


def nm(i):
    """id -> zh（找不到就原样返回）"""
    if i in names:
        return names[i][0]
    t = 'tag:' + re.sub(r'(?<!^)(?=[A-Z])', '_', i).upper()
    if t in names:
        return names[t][0]
    t2 = 'tag:' + i.upper()
    if t2 in names:
        return names[t2][0]
    return i


def mat_name(n):
    if '&' in n:
        return '或'.join(mat_name(x) for x in n.split('&'))
    for cand in ('tag:' + n.upper(), n):
        if cand in names:
            return names[cand][0]
    return nm(n)


# ---------- 建筑信息框（Wiki 页面里的 power / effects / requires 等字段） ----------
def infobox(text):
    i = text.find('{{Infobox')
    if i < 0:
        return {}
    depth = 0
    j = i
    while j < len(text):
        if text.startswith('{{', j):
            depth += 1
            j += 2
            continue
        if text.startswith('}}', j):
            depth -= 1
            j += 2
            if depth == 0:
                break
            continue
        j += 1
    body = text[i:j - 2]
    out = {}
    # 只在顶层 | 处切分
    parts, buf, d = [], '', 0
    k = 0
    while k < len(body):
        if body.startswith('{{', k):
            d += 1; buf += '{{'; k += 2; continue
        if body.startswith('}}', k):
            d -= 1; buf += '}}'; k += 2; continue
        if body.startswith('[[', k):
            d += 1; buf += '[['; k += 2; continue
        if body.startswith(']]', k):
            d -= 1; buf += ']]'; k += 2; continue
        if body[k] == '|' and d == 1:
            parts.append(buf); buf = ''; k += 1; continue
        buf += body[k]; k += 1
    parts.append(buf)
    for p in parts[1:]:
        if '=' in p:
            a, b = p.split('=', 1)
            out[a.strip()] = wclean(b.strip())
    return out


def wclean(v):
    v = re.sub(r'\{\{Unit\|([^|}]*)\|temp\}\}', r'\1 °C', v)
    v = re.sub(r'\{\{Unit\|([^|}]*)\|([^|}]*)\}\}', r'\1 \2', v)
    v = re.sub(r'\{\{(?:ElementTooltip|DlcIcon|Tooltip|Link|ItemTooltip|BuildingTooltip)\|([^|}]*)(?:\|[^}]*)?\}\}', r'\1', v)
    v = re.sub(r'\{\{[^{}]*\}\}', '', v)
    v = re.sub(r'\[\[(?:[^|\]]*\|)?([^\]]*)\]\]', r'\1', v)
    v = re.sub(r'<br\s*/?>', '; ', v)
    v = re.sub(r'<[^>]+>', '', v)
    v = re.sub(r"'''?", '', v)
    return re.sub(r'\s+', ' ', v).strip()


def C(k):
    return round(k - 273.15, 1)


buildings = {}
for k, d in B.items():
    if d.get('Deprecated') or d.get('DebugOnly') or k not in names:
        continue
    zh, en, _ = names[k]
    ib = infobox(WIKI_B.get(en, ''))
    rec = []
    for r in (d.get('recipes') or [])[:12]:
        ins = [[x['amount'], x.get('element') or x.get('item') or x.get('tag', '')] for x in r.get('input', [])]
        outs = [[x['amount'], x.get('element') or x.get('item') or '', C(x['minTemperature']) if x.get('minTemperature') else None] for x in r.get('output', [])]
        rec.append({'t': r.get('workTime'), 'in': ins, 'out': outs})
    cat = st(d.get('category') or '') or ['', '']
    sub = st(d.get('subCategory') or '') or ['', '']
    tech = d.get('tech')
    buildings[k] = {
        'zh': zh, 'en': en,
        'w': d['WidthInCells'], 'h': d['HeightInCells'],
        'use': d['EnergyConsumptionWhenActive'] or 0,
        'gen': d['GeneratorWattageRating'] or 0,
        'heat': round((d['ExhaustKilowattsWhenActive'] or 0) + (d['SelfHeatKilowattsWhenActive'] or 0), 3),
        'oh': C(d['OverheatTemperature']) if d.get('Overheatable') else None,
        'flood': bool(d.get('Floodable')),
        'decor': [d.get('BaseDecor'), d.get('BaseDecorRadius')],
        'mat': [[x['amount'], x['name'], mat_name(x['name'])] for x in (d.get('ingredients') or [])],
        'tech': [tech, nm(tech)] if tech else None,
        'dlc': [DLC.get(x, x) for x in (d.get('requiredDlcIds') or [])],
        'cat': cat[0], 'sub': sub[0], 'caten': cat[1], 'suben': sub[1],
        'rec': rec,
        'bat': (d.get('battery') or {}).get('capacity'),
        'batLeak': (d.get('battery') or {}).get('joulesLostPerSecond'),
        'store': (d.get('storage') or {}).get('capacityKg'),
        'ib': {x: ib[x] for x in ('power', 'heat', 'effects', 'requires', 'pipeIn', 'pipeOut', 'capacity', 'rotation', 'decor', 'storageCap') if ib.get(x)},
    }

elements = {}
for k, e in E.items():
    if e.get('isDisabled') or k not in names:
        continue
    elements[k] = {
        'zh': names[k][0], 'en': names[k][1], 'st': e['state'],
        'shc': e['specificHeatCapacity'], 'tc': e['thermalConductivity'],
        'lo': C(e['lowTemp']) if 'lowTemp' in e else None, 'loTo': e.get('lowTempTransitionTarget'),
        'hi': C(e['highTemp']) if 'highTemp' in e else None, 'hiTo': e.get('highTempTransitionTarget'),
        'cat': e.get('materialCategory'), 'hard': e.get('hardness'), 'molar': e.get('molarMass'),
        'dlc': DLC.get(e.get('dlcId'), e.get('dlcId') or ''),
        'tags': e.get('tags') or [],
    }

geysers = {}
for k, g in GE.items():
    gt = g['geyserType']
    om = g.get('outputMass') or {}
    geysers[k] = {
        'zh': nm(k), 'en': names.get(k, ['', k])[1], 'el': gt['element'], 'elzh': nm(gt['element']),
        'T': C(gt['temperature']), 'rate': [gt['minRatePerCycle'], gt['maxRatePerCycle']],
        'maxP': gt['maxPressure'],
        'iter': [gt['minIterationLength'], gt['maxIterationLength']], 'iterPct': [gt['minIterationPercent'], gt['maxIterationPercent']],
        'year': [gt['minYearLength'], gt['maxYearLength']], 'yearPct': [gt['minYearPercent'], gt['maxYearPercent']],
        'dlc': [DLC.get(x, x) for x in (gt.get('requiredDlcIds') or [])],
        'w': g.get('width'), 'h': g.get('height'),
        'tuner': ((g.get('geotunerEffect') or {}).get('material'), (g.get('geotunerEffect') or {}).get('quantity')),
        # Wiki 按游戏的随机分布算好的范围（kg/s）：喷发时 / 活跃期平均 / 长期平均
        'on': [round((g.get('outputRate') or {}).get('rateIterationOn', {}).get(x, 0), 4) for x in ('min', 'max')],
        'act': [round((g.get('outputRate') or {}).get('rateYearOn', {}).get(x, 0), 4) for x in ('min', 'max')],
        'avg': [round((g.get('outputRate') or {}).get('rateYear', {}).get(x, 0), 4) for x in ('min', 'max')],
    }

foods = {}
for k, f in FO.items():
    if not f.get('Display', True) or k not in names:
        continue
    foods[k] = {'zh': names[k][0], 'en': names[k][1], 'kcal': round(f['CaloriesPerUnit'] / 1000), 'q': f['Quality'],
                'spoil': f['SpoilTime'], 'rot': f.get('CanRot'),
                'dlc': [DLC.get(x, x) for x in (f.get('requiredDlcIds') or [])]}

techs = {}
for k, tv in TE.items():
    t = tv.get('EXPANSION1_ID') or tv.get('') or next(iter(tv.values()))   # 全 DLC 玩法用「眼冒金星！」的科技树
    techs[k] = {'zh': nm(k), 'en': names.get(k, ['', k])[1], 'tier': t.get('tier'),
                'req': t.get('requiredTechIDs') or [], 'cost': t.get('costsByResearchTypeID') or {},
                'cat': t.get('category'), 'base': '' in tv, 'so': 'EXPANSION1_ID' in tv,
                'unlocks': [u for u in (t.get('unlockedItemIDs') or [])]}

os.makedirs(OUT, exist_ok=True)
for fn, obj in [('names', names), ('buildings', buildings), ('elements', elements), ('geysers', geysers), ('foods', foods), ('techs', techs)]:
    with open(os.path.join(OUT, fn + '.json'), 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
    print(fn, len(obj))
