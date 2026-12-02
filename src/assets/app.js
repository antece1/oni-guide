/* 导航、深浅色、搜索、学习进度、表格筛选。不连外部服务。 */
(function () {
  var REL = document.body.getAttribute('data-rel') || '';
  var EN = document.documentElement.lang === 'en';
  function L(zh, en) { return EN ? en : zh; }
  function store(k, v) {
    try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) { return null; }
  }

  // 手机目录
  var nb = document.querySelector('.nav-btn');
  if (nb) nb.addEventListener('click', function () { document.body.classList.toggle('nav-open'); });
  document.addEventListener('click', function (e) {
    if (document.body.classList.contains('nav-open') && !e.target.closest('.side') && !e.target.closest('.nav-btn')) document.body.classList.remove('nav-open');
  });

  // 深浅色
  var tb = document.querySelector('.theme-btn');
  if (tb) tb.addEventListener('click', function () {
    var cur = document.documentElement.dataset.theme;
    var dark = cur ? cur === 'dark' : window.matchMedia('(prefers-color-scheme: dark)').matches;
    var nxt = dark ? 'light' : 'dark';
    document.documentElement.dataset.theme = nxt;
    store('oni-theme', nxt);
  });

  // 学习进度
  var done = {};
  try { done = JSON.parse(store('oni-done') || '{}') || {}; } catch (e) { done = {}; }
  function paint() {
    document.querySelectorAll('.nav-ch[data-id]').forEach(function (a) { a.classList.toggle('done', !!done[a.dataset.id]); });
    document.querySelectorAll('.tick[data-id]').forEach(function (t) { t.classList.toggle('on', !!done[t.dataset.id]); });
    var ticks = document.querySelectorAll('.tick[data-id]');
    if (ticks.length) {
      var n = 0; ticks.forEach(function (t) { if (done[t.dataset.id]) n++; });
      var bar = document.querySelector('.progress i'); if (bar) bar.style.width = (100 * n / ticks.length).toFixed(1) + '%';
      var txt = document.querySelector('.progress-txt'); if (txt) txt.textContent = L('已学会 ' + n + ' / ' + ticks.length + ' 章', n + ' / ' + ticks.length + ' chapters learned');
    }
  }
  document.querySelectorAll('input.done').forEach(function (cb) {
    cb.checked = !!done[cb.dataset.id];
    cb.addEventListener('change', function () {
      if (cb.checked) done[cb.dataset.id] = Date.now(); else delete done[cb.dataset.id];
      store('oni-done', JSON.stringify(done)); paint();
    });
  });
  paint();

  // 本页目录高亮
  var tocLinks = Array.prototype.slice.call(document.querySelectorAll('.toc a'));
  if (tocLinks.length && 'IntersectionObserver' in window) {
    var map = {};
    tocLinks.forEach(function (a) { map[a.getAttribute('href').slice(1)] = a; });
    var obs = new IntersectionObserver(function (ents) {
      ents.forEach(function (en) {
        if (en.isIntersecting) { tocLinks.forEach(function (a) { a.classList.remove('on'); }); var a = map[en.target.id]; if (a) a.classList.add('on'); }
      });
    }, { rootMargin: '-60px 0px -70% 0px' });
    Object.keys(map).forEach(function (id) { var h = document.getElementById(id); if (h) obs.observe(h); });
  }

  // 表格筛选
  document.querySelectorAll('[data-filter]').forEach(function (inp) {
    var tbl = document.querySelector(inp.dataset.filter);
    var hideDlc = document.querySelector('[data-hide-dlc]');
    function run() {
      var q = inp.value.trim().toLowerCase();
      var only = hideDlc && hideDlc.checked;
      tbl.querySelectorAll('tbody tr').forEach(function (tr) {
        var ok = !q || (tr.dataset.s || '').indexOf(q) >= 0;
        if (ok && only && tr.querySelector('em')) ok = false;
        tr.style.display = ok ? '' : 'none';
      });
    }
    inp.addEventListener('input', run);
    if (hideDlc) hideDlc.addEventListener('change', run);
    var h = decodeURIComponent(location.hash.slice(1));
    if (h) { var row = document.getElementById(h); if (row) setTimeout(function () { row.scrollIntoView({ block: 'center' }); }, 50); }
  });

  // 搜索
  var box = document.querySelector('.search input');
  var res = document.querySelector('.search .results');
  var idx = null, sel = -1;
  function load(cb) {
    if (idx) return cb();
    fetch(REL + 'search.json').then(function (r) { return r.json(); }).then(function (j) { idx = j; cb(); }).catch(function () { res.innerHTML = L('<a>搜索索引读不到（本地直接双击打开时会这样，用 GitHub 网页版或本地服务器打开）</a>', '<a>The search index could not be loaded. Opening the file directly does this; use the website or a local server.</a>'); res.classList.add('on'); });
  }
  function escH(s) { return s.replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function hl(s, q) { var i = s.toLowerCase().indexOf(q); if (i < 0) return escH(s); return escH(s.slice(0, i)) + '<mark>' + escH(s.slice(i, i + q.length)) + '</mark>' + escH(s.slice(i + q.length)); }
  function search() {
    var q = box.value.trim().toLowerCase();
    if (!q) { res.classList.remove('on'); return; }
    load(function () {
      var out = [];
      idx.forEach(function (it) {
        var s = 0, snip = '';
        var t = it.t.toLowerCase();
        if (t.indexOf(q) >= 0) s += 100 - Math.min(60, t.indexOf(q));
        it.h.forEach(function (h) { if (h.toLowerCase().indexOf(q) >= 0) { s += 30; if (!snip) snip = '§ ' + h; } });
        var xi = it.x ? it.x.toLowerCase().indexOf(q) : -1;
        if (xi >= 0) { s += 10; if (!snip) snip = '…' + it.x.slice(Math.max(0, xi - 24), xi + 40) + '…'; }
        if (s) out.push([s, it, snip]);
      });
      out.sort(function (a, b) { return b[0] - a[0]; });
      sel = -1;
      res.innerHTML = out.slice(0, 14).map(function (o) { return '<a href="' + REL + o[1].u + '">' + hl(o[1].t, q) + (o[2] ? '<small>' + hl(o[2], q) + '</small>' : '') + '</a>'; }).join('') || L('<a>没找到。试试英文名或更短的词。</a>', '<a>Nothing found. Try a shorter word.</a>');
      res.classList.add('on');
    });
  }
  if (box) {
    box.addEventListener('input', search);
    box.addEventListener('focus', search);
    box.addEventListener('keydown', function (e) {
      var as = res.querySelectorAll('a[href]');
      if (e.key === 'ArrowDown') { sel = Math.min(as.length - 1, sel + 1); e.preventDefault(); }
      else if (e.key === 'ArrowUp') { sel = Math.max(0, sel - 1); e.preventDefault(); }
      else if (e.key === 'Enter' && as.length) { location.href = as[Math.max(0, sel)].href; return; }
      else if (e.key === 'Escape') { res.classList.remove('on'); box.blur(); return; }
      as.forEach(function (a, i) { a.classList.toggle('sel', i === sel); });
    });
    document.addEventListener('click', function (e) { if (!e.target.closest('.search')) res.classList.remove('on'); });
    document.addEventListener('keydown', function (e) {
      if (e.key === '/' && document.activeElement.tagName !== 'INPUT') { e.preventDefault(); box.focus(); }
    });
  }
})();
