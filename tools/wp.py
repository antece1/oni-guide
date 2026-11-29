"""Print wiki pages from en_pages.json with light cleanup.  wp.py <pages.json> list | show <title> [maxchars] | grep <regex>"""
import json, sys, re
P = json.load(open(sys.argv[1]))
def clean(t):
    t = re.sub(r'<!--.*?-->', '', t, flags=re.S)
    t = re.sub(r'<ref[^>]*>.*?</ref>|<ref[^>]*/>', '', t, flags=re.S)
    t = re.sub(r'\[\[(?:File|Image):[^\]]*\]\]', '', t)
    t = re.sub(r'\[\[(?:[^|\]]*\|)?([^\]]*)\]\]', r'\1', t)
    t = re.sub(r"'''?", '', t)
    t = re.sub(r'<br\s*/?>', ' / ', t)
    t = re.sub(r'\n{3,}', '\n\n', t)
    return t
cmd = sys.argv[2]
if cmd == 'list':
    for k, v in sorted(P.items()): print(f'{len(v):7d}  {k}')
elif cmd == 'show':
    m = int(sys.argv[4]) if len(sys.argv) > 4 else 20000
    print(clean(P[sys.argv[3]])[:m])
elif cmd == 'grep':
    rx = re.compile(sys.argv[3], re.I)
    for k, v in P.items():
        for line in clean(v).split('\n'):
            if rx.search(line): print(f'[{k}] {line[:400]}')
