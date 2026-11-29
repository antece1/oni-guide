"""Query helper over wiki-mined ONI data.  usage: q.py b|e|c|p|g|f|t|s|find <id or text> ..."""
import json, sys, os, re, glob
DB = sys.argv[1] if len(sys.argv) > 1 and os.path.isdir(sys.argv[1]) else os.environ.get('ONIDB')
args = sys.argv[2:] if DB == (sys.argv[1] if len(sys.argv)>1 else None) else sys.argv[1:]
def L(n): return json.load(open(os.path.join(DB, n + '.json')))
_S = None
def strings():
    global _S
    if _S is None:
        cache = os.path.join(DB, '_strings.json')
        if os.path.exists(cache): _S = json.load(open(cache))
        else:
            _S = {}
            for f in glob.glob(os.path.join(DB, 'I18n__*.json')):
                d = json.load(open(f))
                for lang in ('en', 'zh'):
                    for k, v in (d.get(lang) or {}).items():
                        _S.setdefault(k, {})[lang] = v
            json.dump(_S, open(cache, 'w'), ensure_ascii=False)
    return _S
def clean(s): return re.sub(r'<[^>]+>', '', re.sub(r'\[\[(?:[^|\]]*\|)?([^\]]*)\]\]', r'\1', s or ''))
def nm(key):
    v = strings().get(key, {})
    return f"{clean(v.get('zh','?'))} / {clean(v.get('en','?'))}"
BLD = None
def bname(i): return nm(f'STRINGS.BUILDINGS.PREFABS.{i.upper()}.NAME')
_EL = None
def ename(i):
    global _EL
    if _EL is None: _EL = L('Data__Elements')
    e = _EL.get(i)
    if e: return nm(e['localizationID'])
    for k in (f'STRINGS.ITEMS.FOOD.{i.upper()}.NAME', f'STRINGS.ITEMS.INGREDIENTS.{i.upper()}.NAME', f'STRINGS.ITEMS.INDUSTRIAL_PRODUCTS.{i.upper()}.NAME', f'STRINGS.CREATURES.SPECIES.{i.upper()}.NAME', f'STRINGS.MISC.TAGS.{i.upper()}', f'STRINGS.EQUIPMENT.PREFABS.{i.upper()}.NAME'):
        if k in strings(): return nm(k)
    return i
def C(k): return f'{k-273.15:.1f}°C'
def building(i):
    b = L('buildings_zh')
    if i not in b:
        cands = [k for k in b if i.lower() in k.lower()]; print('not found; candidates:', cands[:30]); return
    d = b[i]
    print(f"## {i}  {bname(i)}  {d['WidthInCells']}x{d['HeightInCells']}  dlc={d.get('requiredDlcIds')}  deprecated={d.get('Deprecated')}")
    print(f"  power use {d['EnergyConsumptionWhenActive']} W | gen {d['GeneratorWattageRating']} W | heat exhaust {d['ExhaustKilowattsWhenActive']} + self {d['SelfHeatKilowattsWhenActive']} kDTU/s | overheat {C(d['OverheatTemperature']) if d['Overheatable'] else 'no'} | decor {d['BaseDecor']} r{d['BaseDecorRadius']} | build {d['ConstructionTime']}s | HP {d['HitPoints']}")
    print('  materials:', ', '.join(f"{x['amount']} kg {nm('STRINGS.MISC.TAGS.'+x['name'].upper()) if 'STRINGS.MISC.TAGS.'+x['name'].upper() in strings() else ename(x['name'])}" for x in (d.get('ingredients') or [])))
    print('  tech:', d.get('tech'), nm(f"STRINGS.RESEARCH.TECHS.{(d.get('tech') or '').upper()}.NAME"), '| skill:', d.get('requiredGrantSkill'), '| rotations', d.get('PermittedRotations'), '| floodable', d['Floodable'])
    for k in ('storage', 'battery', 'rocketModule', 'rocketEngineCluster', 'effects'):
        if d.get(k): print(f'  {k}:', json.dumps(d[k], ensure_ascii=False)[:600])
    for r in (d.get('recipes') or [])[:40]:
        ins = ' + '.join(f"{x['amount']:g} {ename(x.get('element') or x.get('item') or x.get('tag',''))}" for x in r.get('input', []))
        outs = ' + '.join(f"{x['amount']:g} {ename(x.get('element') or x.get('item') or '')}" + (f" (≥{C(x['minTemperature'])})" if x.get('minTemperature') else '') + (f" (T={C(x['outputTemperature'])})" if x.get('outputTemperature') else '') for x in r.get('output', []))
        print(f"  recipe[{r.get('workTime')}s]: {ins} -> {outs}")
def element(i):
    E = L('Data__Elements')
    if i not in E:
        print('candidates:', [k for k in E if i.lower() in k.lower() or i in nm(E[k]['localizationID'])][:30]); return
    e = E[i]
    print(f"## {i} {nm(e['localizationID'])} [{e['state']}] SHC {e['specificHeatCapacity']} TC {e['thermalConductivity']} molar {e.get('molarMass')} hardness {e.get('hardness')}")
    if 'lowTemp' in e: print(f"  low {C(e['lowTemp'])} -> {e.get('lowTempTransitionTarget')}")
    if 'highTemp' in e: print(f"  high {C(e['highTemp'])} -> {e.get('highTempTransitionTarget')}  oreCompound {e.get('highTempTransitionOreId')} {e.get('highTempTransitionOreMassConversion')}")
    print('  ', {k: e[k] for k in e if k in ('materialCategory','tags','dlcId','radiationAbsorptionFactor','lightAbsorptionFactor','maxMass','defaultTemperature','sublimateId','sublimateRate','sublimateEfficiency','toxicity','isDisabled')})
def find(text):
    S = strings(); n = 0
    for k, v in S.items():
        if not k.endswith('.NAME'): continue
        if text.lower() in (v.get('en','')+'|'+v.get('zh','')).lower():
            print(k, '=>', clean(v.get('zh')), '/', clean(v.get('en'))); n += 1
            if n > 60: break
def raw(mod, i, maxlen=4000):
    d = L(mod); print(json.dumps(d.get(i), ensure_ascii=False, indent=1)[:maxlen])
def s(key):
    S = strings()
    for k, v in S.items():
        if re.fullmatch(key, k): print(k, '=>', clean(v.get('zh')), '||', clean(v.get('en')))
cmd = args[0]
for a in args[1:]:
    {'b': building, 'e': element, 'find': find, 's': s,
     'c': lambda i: raw('Data__Critters', i), 'p': lambda i: raw('Data__Plants', i), 'g': lambda i: raw('Data__Geysers', i),
     'f': lambda i: raw('Data__Food', i), 't': lambda i: raw('Data__Techs', i), 'eq': lambda i: raw('Data__Equipments', i)}[cmd](a)
