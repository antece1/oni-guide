"""Parse Lua table literals ('return { ... }') from wiki data modules into JSON."""
import json, re, sys, os

TOK = re.compile(r'''
  (?P<ws>\s+|--\[\[.*?\]\]|--[^\n]*)
 |(?P<lstr>\[(?P<eq>=*)\[.*?\](?P=eq)\])
 |(?P<str>"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')
 |(?P<num>-?(?:0x[0-9a-fA-F]+|(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?))
 |(?P<name>[A-Za-z_][A-Za-z0-9_.]*)
 |(?P<op>[{}\[\]=,;()\-#])
''', re.S | re.X)

def tokenize(s):
    pos = 0; out = []
    while pos < len(s):
        m = TOK.match(s, pos)
        if not m: raise ValueError(f'bad char at {pos}: {s[pos:pos+40]!r}')
        pos = m.end()
        k = m.lastgroup
        if k == 'ws': continue
        if k == 'eq': k = 'lstr'
        out.append((m.lastgroup if m.lastgroup != 'eq' else 'lstr', m.group(0)))
    return out

def unq(s):
    if s.startswith('['):
        i = s.index('[', 1); return s[i+1:len(s)-(i+1)]
    body = s[1:-1]
    def rep(m):
        c = m.group(1)
        return {'n':'\n','t':'\t','r':'\r','\\':'\\','"':'"',"'":"'"}.get(c, c)
    return re.sub(r'\\(.)', rep, body)

class P:
    def __init__(self, toks): self.t = toks; self.i = 0
    def peek(self, k=0): return self.t[self.i+k] if self.i+k < len(self.t) else (None, None)
    def nxt(self): v = self.t[self.i]; self.i += 1; return v
    def value(self):
        k, v = self.nxt()
        if k == 'op' and v == '{': return self.table()
        if k in ('str',): return unq(v)
        if k == 'lstr': return unq(v)
        if k == 'num':
            return int(v, 16) if v.lower().startswith(('0x','-0x')) else (float(v) if re.search(r'[.eE]', v) else int(v))
        if k == 'op' and v == '-':
            x = self.value(); return -x
        if k == 'name':
            if v == 'nil': return None
            if v == 'true': return True
            if v == 'false': return False
            if v == 'math.huge': return float('inf')
            return {'__ref': v}
        raise ValueError(f'unexpected {k} {v} at {self.i}')
    def table(self):
        arr = []; obj = {}
        while True:
            k, v = self.peek()
            if k == 'op' and v == '}': self.nxt(); break
            if k == 'op' and v in (',', ';'): self.nxt(); continue
            if k == 'op' and v == '[':
                self.nxt(); key = self.value(); self.nxt()  # ]
                self.nxt()  # =
                obj[str(key)] = self.value(); continue
            if k == 'name' and self.peek(1) == ('op', '='):
                self.nxt(); self.nxt(); obj[v] = self.value(); continue
            arr.append(self.value())
        if obj and arr:
            for i, a in enumerate(arr, 1): obj.setdefault(str(i), a)
            return obj
        return obj if obj else arr

def parse_file(path):
    s = open(path, encoding='utf-8').read()
    i = s.find('return')
    toks = tokenize(s[i+len('return'):])
    return P(toks).value()

if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    os.makedirs(dst, exist_ok=True)
    for f in sorted(os.listdir(src)):
        if not f.endswith('.lua'): continue
        try:
            d = parse_file(os.path.join(src, f))
            json.dump(d, open(os.path.join(dst, f[:-4] + '.json'), 'w'), ensure_ascii=False)
            print('ok', f, type(d).__name__, len(d))
        except Exception as e:
            print('FAIL', f, e)
