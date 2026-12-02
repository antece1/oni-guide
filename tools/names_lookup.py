"""查官方中英文名：python3 -I tools/names_lookup.py 密封圈 [更多词…]（中文或英文都行，子串匹配）。"""
import gzip, json, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
names = json.load(open(os.path.join(R, 'data', 'names.json'), encoding='utf-8'))
S = json.load(gzip.open(os.path.join(R, 'raw', 'strings_zh_en.json.gz'), 'rt', encoding='utf-8'))
cl = lambda s: re.sub(r'<[^>]+>|\[\[(?:[^|\]]*\|)?|\]\]', '', s or '').strip()
for q in sys.argv[1:]:
    seen = set()
    print('==', q)
    for i, v in names.items():
        if q.lower() in (v[0] + '|' + v[1]).lower():
            seen.add((v[0], v[1])); print('  ', v[0], '|', v[1], '| id', i)
    n = 0
    for k, v in S.items():
        z, e = cl(v.get('zh')), cl(v.get('en'))
        if len(z) <= 24 and q.lower() in (z + '|' + e).lower() and (z, e) not in seen:
            seen.add((z, e)); n += 1
            print('  ', z, '|', e, '|', k.replace('STRINGS.', '')[:60])
            if n >= 12: break
