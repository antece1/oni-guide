/* 交互计算器。每个 <div class="calc" data-calc="类型"> 由这里渲染。数字全部来自游戏数据（见各计算器下方说明）。 */
(function () {
  var REL = document.body.getAttribute('data-arel') || '';
  var EN = document.documentElement.lang === 'en', NI = EN ? 1 : 0;   // 英文页用 calc.en.js（构建时按 src/en/calc.json 替换生成）
  var EL = null;
  function f(x, d) {
    if (x === null || x === undefined || isNaN(x)) return '—';
    d = d === undefined ? (Math.abs(x) >= 100 ? 0 : Math.abs(x) >= 10 ? 1 : 2) : d;
    return Number(x).toLocaleString(EN ? 'en-US' : 'zh-CN', { minimumFractionDigits: d, maximumFractionDigits: d });
  }
  function el(tag, attrs, html) { var e = document.createElement(tag); for (var k in attrs || {}) e.setAttribute(k, attrs[k]); if (html !== undefined) e.innerHTML = html; return e; }
  function num(box, name) { var i = box.querySelector('[name="' + name + '"]'); return i ? parseFloat(i.value) : NaN; }
  function val(box, name) { var i = box.querySelector('[name="' + name + '"]'); return i ? i.value : ''; }
  function field(label, name, value, extra) {
    return '<label>' + label + '<input type="number" name="' + name + '" value="' + value + '" ' + (extra || 'min="0" step="any"') + '></label>';
  }
  function table(rows) {
    return '<table>' + rows.map(function (r) { return '<tr><td>' + r[0] + '</td><td>' + r[1] + '</td></tr>'; }).join('') + '</table>';
  }
  function okbad(v, okText, badText) { return v ? '<span class="ok">' + okText + '</span>' : '<span class="bad">' + badText + '</span>'; }

  var CALCS = {};

  // ---------------------------------------------------------------- 热量
  CALCS.heat = {
    title: '热量计算器：Q = 质量 × 比热 × 温差',
    html: function () {
      return '<div class="row"><label>物质<select name="el"><option>载入中…</option></select></label>' +
        field('质量（kg，或者 kg/s 流量）', 'm', 1000) + field('温度变化 ΔT（°C）', 'dt', 10) +
        field('起始温度（°C，用来提醒相变）', 't0', 20, 'step="any"') + '</div>';
    },
    init: function (box, go) {
      var sel = box.querySelector('[name=el]');
      loadEl(function () {
        var ids = Object.keys(EL).filter(function (k) { return EL[k][2] !== 'Solid' || ['Copper', 'Steel', 'Iron', 'Gold', 'Aluminum', 'IgneousRock', 'Granite', 'Ceramic', 'Glass', 'Tungsten', 'SandStone', 'Obsidian', 'Katairite'].indexOf(k) >= 0; });
        ids.sort(function (a, b) { return EL[a][NI].localeCompare(EL[b][NI], EN ? 'en' : 'zh'); });
        sel.innerHTML = ids.map(function (k) { return '<option value="' + k + '"' + (k === 'Water' ? ' selected' : '') + '>' + EL[k][NI] + '（' + EL[k][1 - NI] + '）</option>'; }).join('');
        go();
      });
    },
    run: function (box) {
      if (!EL) return '';
      var e = EL[val(box, 'el')]; if (!e) return '';
      var m = num(box, 'm'), dt = num(box, 'dt'), t0 = num(box, 't0');
      var q = m * 1000 * e[3] * dt; // DTU
      var t1 = t0 + dt;
      var warn = '';
      if (e[6] !== null && t1 >= e[6]) warn += '<div class="note bad">升到 ' + f(t1, 1) + ' °C 会超过它的高温相变点 ' + f(e[6], 1) + ' °C，变成别的物质！</div>';
      if (e[5] !== null && t1 <= e[5]) warn += '<div class="note bad">降到 ' + f(t1, 1) + ' °C 会低于它的低温相变点 ' + f(e[5], 1) + ' °C！</div>';
      return table([
        ['比热（DTU/g/°C）', e[3]], ['导热系数', e[4]],
        ['需要/放出的热量', f(q / 1000, 1) + ' kDTU（若质量填的是 kg/s，就是 kDTU/s）'],
        ['相当于多少台液温调节器（用水、满流量）', f(q / 1000 / (10 * 4.179 * 14), 2) + ' 台·秒'],
        ['相当于蒸汽涡轮机满负荷几秒的删热量', f(q / 1000 / 877.59, 1) + ' 秒']
      ]) + warn + '<div class="note">1 kDTU = 1000 DTU。液温调节器用水满流量（10 kg/s、降 14 °C）每秒搬约 585 kDTU；蒸汽涡轮机满负荷每秒删约 878 kDTU。</div>';
    }
  };

  // ---------------------------------------------------------------- SPOM
  CALCS.spom = {
    title: 'SPOM / 电解制氧计算器',
    html: function () {
      return '<div class="row">' + field('标准复制人', 'n', 8) + field('仿生复制人（也吸 100 g/s）', 'b', 0) +
        field('电解器台数', 'e', 1) + field('每台电解器配几台气泵', 'p', 2) + field('氢气发电机台数', 'g', 1) +
        '<label>有气体筛选器吗<select name="flt"><option value="1">有（每台 120 W）</option><option value="0">没有（靠分层）</option></select></label></div>';
    },
    run: function (box) {
      var n = num(box, 'n'), b = num(box, 'b'), e = num(box, 'e'), p = num(box, 'p'), g = num(box, 'g'), flt = val(box, 'flt') === '1';
      var o2 = e * 888, need = (n + b) * 100, h2 = e * 112, burn = Math.min(h2, g * 100);
      var use = e * 120 + e * p * 240 * Math.min(1, (e * 1000) / Math.max(1, e * p * 500)) + (flt ? 120 * Math.max(1, Math.ceil(e / 2)) : 0);
      var gen = burn / 100 * 800;
      var water = e * 1000;
      return table([
        ['氧气产量', f(o2) + ' g/s'],
        ['氧气需求', f(need) + ' g/s'],
        ['富余', okbad(o2 >= need * 1.1, f(o2 - need) + ' g/s（' + f(o2 / Math.max(1, need) * 100, 0) + '%）', f(o2 - need) + ' g/s —— 不够，或余量低于 10%')],
        ['用水', f(water / 1000, 1) + ' kg/s = ' + f(water * 0.6) + ' kg/周期'],
        ['氢气产量 / 被发电机烧掉', f(h2) + ' / ' + f(burn) + ' g/s'],
        ['多余氢气（要溢流去处）', okbad(h2 - burn <= 0.01, '0', f(h2 - burn) + ' g/s，需要储氢间或更多发电机')],
        ['气泵能力', okbad(e * p * 500 >= e * 1000, f(e * p * 500) + ' g/s，够抽', f(e * p * 500) + ' g/s，抽不完 ' + f(e * 1000) + ' g/s 产气，电解器会因气压停机')],
        ['耗电（电解器 + 气泵 + 筛选器）', f(use) + ' W'],
        ['发电（氢气发电机）', f(gen) + ' W'],
        ['净电力', okbad(gen - use >= 0, '+' + f(gen - use) + ' W', f(gen - use) + ' W（需要外部供电）')]
      ]) + '<div class="note">数据：电解器 1 kg/s 水 → 888 g/s 氧 + 112 g/s 氢，120 W；气泵 500 g/s，240 W（按实际要抽的量折算负荷）；氢气发电机 100 g/s → 800 W。筛选器按每两台电解器一个估算。</div>';
    }
  };

  // ---------------------------------------------------------------- 石油电厂
  CALCS.oil = {
    title: '石油链计算器：油井 → 精炼 → 发电 / 塑料',
    html: function () {
      return '<div class="row">' + field('油井口数', 'w', 3) + field('额外原油（渗油裂缝等，kg/s）', 'x', 0) +
        field('石油拿去做塑料的比例（%）', 'pl', 0) +
        '<label>天然气<select name="ng"><option value="1">送去天然气发电机</option><option value="0">不用</option></select></label>' +
        '<label>原油→石油的方式<select name="mode"><option value="ref">原油精炼器（2:1）</option><option value="boil">石油沸腾器（1:1，后期）</option></select></label>' +
        field('液泵台数（每台 240 W）', 'pumps', 2) + '</div>';
    },
    run: function (box) {
      var w = num(box, 'w'), x = num(box, 'x'), pl = Math.min(100, Math.max(0, num(box, 'pl'))) / 100, useNg = val(box, 'ng') === '1', mode = val(box, 'mode'), pumps = num(box, 'pumps');
      var crude = w * 10 / 3 + x;
      var refN = mode === 'ref' ? Math.ceil(crude / 10 - 1e-9) : 0;
      var petro = mode === 'ref' ? crude * 0.5 : crude;
      var ng = w * 100 / 3 / 1000 + (mode === 'ref' ? crude * 0.009 : 0);
      var toPower = petro * (1 - pl), toPlastic = petro * pl;
      var gens = toPower / 2;
      var presses = toPlastic / (0.8333333);
      var plastic = presses * 0.5;
      var ngGens = useNg ? Math.floor(ng / 0.09 + 1e-9) : 0;
      var genW = gens * 2000 + ngGens * 800;
      var useW = w * 240 + (mode === 'ref' ? crude / 10 * 480 : 0) + Math.ceil(presses - 1e-9) * 240 * (presses / Math.max(1, Math.ceil(presses - 1e-9))) + pumps * 240;
      var co2 = gens * 0.5 + ngGens * 0.0225 + presses * 0.0083333;
      var pw = gens * 0.75 + ngGens * 0.0675;
      var water = w * 1;
      return table([
        ['原油', f(crude, 2) + ' kg/s（' + f(crude * 600) + ' kg/周期）'],
        [mode === 'ref' ? '原油精炼器' : '石油沸腾器', mode === 'ref' ? f(refN, 0) + ' 台（平均运转 ' + f(crude / Math.max(1, refN) * 10, 0) + '%）' : '原油加热到 400 °C 直接变石油（见 3.3 章）'],
        ['石油', f(petro, 2) + ' kg/s'],
        ['天然气（油井 + 精炼）', f(ng * 1000, 0) + ' g/s'],
        ['石油发电机', f(gens, 2) + ' 台 → ' + f(gens * 2000) + ' W'],
        ['天然气发电机', useNg ? f(ngGens, 0) + ' 台 → ' + f(ngGens * 800) + ' W（剩 ' + f((ng - ngGens * 0.09) * 1000, 0) + ' g/s）' : '不用'],
        ['聚合物压塑器', f(presses, 2) + ' 台 → 塑料 ' + f(plastic, 2) + ' kg/s = ' + f(plastic * 600) + ' kg/周期'],
        ['总发电', f(genW) + ' W'],
        ['总耗电（油井、精炼、压塑、液泵）', f(useW) + ' W'],
        ['净电力', okbad(genW - useW >= 0, '+' + f(genW - useW) + ' W', f(genW - useW) + ' W')],
        ['二氧化碳', f(co2, 2) + ' kg/s（110 °C 以上）'],
        ['污染水产出 / 油井吃水', f(pw, 2) + ' / ' + f(water, 2) + ' kg/s → ' + okbad(pw >= water, '水有盈余 ' + f(pw - water, 2) + ' kg/s', '每秒净亏 ' + f(water - pw, 2) + ' kg 水')]
      ]) + '<div class="note">数据：油井 1 kg/s 水 → 3.33 kg/s 原油 + 33.3 g/s 天然气，240 W；精炼器 10 kg/s 原油 → 5 kg/s 石油 + 90 g/s 天然气，480 W；石油发电机 2 kg/s → 2000 W + 0.5 kg/s 二氧化碳 + 0.75 kg/s 污染水；天然气发电机 90 g/s → 800 W；聚合物压塑器 0.833 kg/s 石油 → 0.5 kg/s 塑料，240 W。没算净水器、冷却的耗电。</div>';
    }
  };

  // ---------------------------------------------------------------- 喷口
  CALCS.geyser = {
    title: '喷口平均产量计算器',
    html: function () {
      return '<p class="note" style="margin-top:0">分析喷口后，在它的信息面板里能看到这几个数。</p><div class="row">' +
        field('喷发时速率（g/s）', 'r', 6000) + field('每轮喷发时长（秒）', 'on', 300) + field('每轮总时长（秒）', 'it', 700) +
        field('活跃期（周期）', 'act', 60) + field('活跃+休眠总长（周期）', 'yr', 100) + '</div>';
    },
    run: function (box) {
      var r = num(box, 'r'), on = num(box, 'on'), it = num(box, 'it'), act = num(box, 'act'), yr = num(box, 'yr');
      var actAvg = r * on / it;
      var avg = actAvg * act / yr;
      var dormant = (yr - act) * 600;
      var idle = it - on;
      return table([
        ['活跃期平均', f(actAvg) + ' g/s'],
        ['长期平均（真正能长期用的量）', '<b>' + f(avg) + ' g/s = ' + f(avg * 0.6) + ' kg/周期</b>'],
        ['要平滑供应长期平均量，休眠期需要的储量', f(avg * dormant / 1000) + ' kg'],
        ['每轮喷发要接住的量（泵/管道/缓冲）', f(r * on / 1000) + ' kg，喷发时要 ' + f(r / 1000, 2) + ' kg/s 的抽取能力'],
        ['间歇时长', f(idle, 0) + ' 秒'],
        ['这个量能养活', '电解器 ' + f(avg / 1000, 2) + ' 台（若是水）；或 ' + f(avg / 90, 2) + ' 台天然气发电机（若是天然气）']
      ]) + '<div class="note">长期平均 = 喷发速率 × (喷发时长 ÷ 每轮总时长) × (活跃周期 ÷ 总周期)。设计系统按长期平均算产量，按喷发时速率算泵和管道。</div>';
    }
  };

  // ---------------------------------------------------------------- 蒸汽涡轮机
  CALCS.turbine = {
    title: '蒸汽涡轮机 + 液温调节器计算器',
    html: function () {
      return '<div class="row">' + field('蒸汽温度（°C）', 't', 200) + field('没被挡住的进气口（1–5）', 'n', 5, 'min="1" max="5" step="1"') +
        '<label>液温调节器用的冷却液<select name="cool"><option value="4.179">水 / 污染水（4.179）</option><option value="1.76">石油（1.76）</option><option value="2.46">乙醇（2.46）</option><option value="8.44">超级冷却剂（8.44）</option><option value="1.69">原油（1.69）</option><option value="4.1">盐水（4.1）</option><option value="3.4">浓盐水（3.4）</option></select></label>' +
        field('冷却液流量（kg/s，满管 10）', 'flow', 10) + field('液温调节器台数', 'at', 1) + '</div>';
    },
    run: function (box) {
      var t = num(box, 't'), n = Math.max(1, Math.min(5, Math.round(num(box, 'n')))), shc = parseFloat(val(box, 'cool')), flow = num(box, 'flow'), at = num(box, 'at');
      var mdot = n * 0.4;
      var p = 0, q = 0, ok = t >= 125;
      if (ok) {
        q = 4.179 * mdot * (t - 95);
        // 只开 1 个口时每两个 tick 才工作一次，封顶 425 W（Wiki 表格：357.5 °C 时 425 W）
        p = Math.min(n === 1 ? 425 : 850, 85 / 21 * mdot * (t - 95));
      }
      var heatOut = ok ? q / 10 + 4 : 0;
      var atMove = shc * flow * 14 * at;
      // 热平衡（稳定时）：涡轮机删掉的热 = 液温调节器搬进蒸汽房的热。
      // 涡轮机自身发热（删热/10 + 4）由冷却液带走，占用液温调节器那份搬热量，不额外进蒸汽房。
      var total = atMove;
      var N = ok ? Math.max(1, Math.ceil(total / Math.max(1, q) - 1e-9)) : 1;
      var powerEq = ok ? Math.min(N * p, total * 85 / 21 / 4.179) : 0;
      var useful = atMove - (total / 10 + 4 * N);
      return table([
        ['涡轮机能工作吗', okbad(ok, '能（蒸汽 ≥ 125 °C，且涡轮机本身要低于 100 °C）', '不能：蒸汽低于 125 °C')],
        ['每台涡轮机吃蒸汽', f(mdot, 1) + ' kg/s'],
        ['每台涡轮机满负荷发电', f(p) + ' W'],
        ['每台满负荷从蒸汽里删掉的热', f(q) + ' kDTU/s'],
        ['涡轮机自己发的热（满负荷，要被冷却掉）', f(heatOut) + ' kDTU/s'],
        ['液温调节器搬运的热（' + at + ' 台）', f(atMove) + ' kDTU/s，耗电 ' + f(1200 * at) + ' W'],
        ['需要几台涡轮机', ok ? f(N, 0) + ' 台（各约 ' + f(total / (N * Math.max(1, q)) * 100, 0) + '% 负荷）' : '—'],
        ['扣掉涡轮机自身发热后，真正能给别处降温的冷却量', f(useful) + ' kDTU/s'],
        ['平衡时涡轮机总发电', f(powerEq) + ' W'],
        ['整套净电力（涡轮机 − 液温调节器）', okbad(powerEq - 1200 * at >= 0, '+' + f(powerEq - 1200 * at) + ' W', f(powerEq - 1200 * at) + ' W（冷却要倒贴电，这很正常）')]
      ]) + '<div class="note">公式来自 Wiki 机制页：发电 P = (85/21) × 流量 × (T − 95) W，满 2 kg/s 时在 200 °C 封顶 850 W；只开 1 个口时实际只有一半时间在工作。删热 = 4.179 × 流量 × (T − 95)；涡轮机自身发热 = 删热 ÷ 10 + 4，由冷却液带走。液温调节器每个液体包降 14 °C，搬热 = 比热 × 流量 × 14；稳定时涡轮机删热 = 液温调节器搬热。</div>';
    }
  };

  // ---------------------------------------------------------------- 导线
  CALCS.wire = {
    title: '电路负载检查',
    html: function () {
      return '<div class="row"><label>这段电路用的导线<select name="wt"><option value="1000">电线 1 kW</option><option value="2000" selected>导线 2 kW</option><option value="4000">绝缘导线 4 kW</option><option value="20000">高负荷电线 20 kW</option><option value="50000">高负荷导线 50 kW</option></select></label>' +
        field('同时开着的用电器合计（W）', 'load', 1800) +
        '<label>这段电路是不是经过变压器接出来的<select name="tr"><option value="0">不是</option><option value="1000">变压器（1 kW）</option><option value="4000">大型变压器（4 kW）</option></select></label></div>';
    },
    run: function (box) {
      var cap = num(box, 'wt'), load = num(box, 'load'), tr = num(box, 'tr');
      var rows = [['导线容量', f(cap) + ' W'], ['用电器负载', f(load) + ' W'],
        ['会不会烧线', okbad(load <= cap, '不会，余量 ' + f(cap - load) + ' W', '会！超出 ' + f(load - cap) + ' W，导线会一段段烧坏')]];
      if (tr) rows.push(['变压器能送过来的上限', f(tr) + ' W → ' + okbad(load <= tr, '够用', '供不上，超出部分的用电器会断电（但不会烧线）')]);
      return table(rows) + '<div class="note">导线的负载只按<b>用电器</b>算：发电机发多少电都不会让导线过载（Wiki「Power Circuits」指南）。所以要控制的是每段电路上同时开着的用电器总功率 —— 用变压器把用电器分成小区，每个小区的负载不超过它那段导线的容量。</div>';
    }
  };

  // ---------------------------------------------------------------- 种地
  var CROPS = [
    ['米虱木 → 生吃米虱', 200, '10 kg 泥土/周期'],
    ['米虱木 → 腌制米虱（3 个米虱 → 1800）', 200, '电动烤炉'],
    ['毛刺花 → 生吃浆果', 266.7, '20 kg 水/周期，要光'],
    ['毛刺花 → 炙烤刺果（1 → 2000，品质 1）', 333.3, '电动烤炉'],
    ['夜幕菇 → 生吃蘑菇', 320, '4 kg 菌泥/周期，二氧化碳里，要黑'],
    ['夜幕菇 → 煎蘑菇（1 → 2800，品质 1）', 373.3, '电动烤炉'],
    ['沼浆笼 → 生吃', 278.8, '40 kg 污染水/周期，要黑'],
    ['水草 → 海生菜（生吃）', 400, '20 kg 盐水/周期'],
    ['冰霜小麦 → 冰霜面包（3 粒 → 1200，品质 2）', 400, '20 kg 水 + 5 kg 泥土/周期'],
    ['羽叶果薯（生吃 4000）', 444.4, '15 kg 乙醇/周期，−55~−14 °C']
  ];
  CALCS.farm = {
    title: '种地计算器：每人要几株',
    html: function () {
      return '<div class="row">' + field('标准复制人', 'n', 8) + field('每人每周期 kcal', 'kcal', 1000) +
        '<label>作物和吃法<select name="crop">' + CROPS.map(function (c, i) { return '<option value="' + i + '">' + c[0] + '</option>'; }).join('') + '</select></label>' +
        field('库存要撑几个周期', 'buf', 10) + '</div>';
    },
    run: function (box) {
      var n = num(box, 'n'), k = num(box, 'kcal'), c = CROPS[parseInt(val(box, 'crop'))], buf = num(box, 'buf');
      var need = n * k, plants = need / c[1];
      return table([
        ['每周期需要', f(need) + ' kcal'],
        ['每株（驯化）每周期提供', f(c[1], 1) + ' kcal'],
        ['需要几株', '<b>' + f(Math.ceil(plants), 0) + '</b>（' + f(plants, 1) + '）'],
        ['每株需要', c[2]],
        ['建议库存', f(need * buf) + ' kcal（' + buf + ' 个周期）']
      ]) + '<div class="note">按驯化作物速度（野生只有 1/4）。做成料理时按配方里的热量换算到每株每周期。数据来自游戏作物数据和食谱，见 2.7 章。</div>';
    }
  };

  // ---------------------------------------------------------------- 火箭
  var ENGINES = [
    ['蒸汽引擎', 27, 15, 15, 25, '蒸汽', 0],
    ['二氧化碳引擎', 23, 3, 16.7, 10, '二氧化碳', 0],
    ['糖素引擎', 16, 1, 75, 16, '蔗糖', 1],
    ['小型石油引擎', 31, 5, 45, 20, '石油', 1],
    ['石油引擎', 48, 6, 90, 35, '石油', 1],
    ['生物柴油引擎', 31, 7, 69.23, 35, '生物柴油', 1],
    ['液氢引擎', 55, 7, 56.25, 35, '液氢', 1],
    ['辐射粒子引擎', 34, 5, 200, 20, '辐射粒子（个）', 0]
  ];
  CALCS.rocket = {
    title: '火箭计算器：速度、射程、氧化剂',
    html: function () {
      return '<div class="row"><label>引擎<select name="eng">' + ENGINES.map(function (e, i) { return '<option value="' + i + '"' + (i === 4 ? ' selected' : '') + '>' + e[0] + '</option>'; }).join('') + '</select></label>' +
        field('其它模块负重合计（不含引擎）', 'bur', 15) + field('可用燃料（kg，或辐射粒子个数）', 'fuel', 1800) +
        '<label>氧化剂<select name="ox"><option value="1">肥料（1:1）</option><option value="0.5">氧石（1:2）</option><option value="0.25" selected>液氧（1:4）</option></select></label>' +
        field('目的地距离（格，单程）', 'dist', 8) + '</div>';
    },
    run: function (box) {
      var e = ENGINES[parseInt(val(box, 'eng'))], bur = num(box, 'bur'), fuel = num(box, 'fuel'), ox = parseFloat(val(box, 'ox')), dist = num(box, 'dist');
      var speed = e[1] / (e[2] + bur), range = fuel / e[3];
      return table([
        ['速度', f(speed, 2) + ' 格/周期'],
        ['射程', f(range, 1) + ' 格'],
        ['往返 ' + dist + ' 格够不够', okbad(range >= dist * 2, '够，往返用掉 ' + f(dist * 2 * e[3]) + ' ' + (e[0].indexOf('辐射粒子') >= 0 ? '个' : 'kg'), '不够往返（只够单程 ' + f(range, 1) + ' 格），目的地要能补给')],
        ['单程耗时', f(dist / speed, 1) + ' 周期'],
        ['需要氧化剂', e[6] ? f(fuel * ox) + ' kg' : '不需要'],
        ['火箭最高高度', e[4] + ' 格（所有模块高度之和不能超过）']
      ]) + '<div class="note">速度 = 推力 ÷ 总负重（引擎自重 + 其它模块）。射程 = 燃料 ÷ 每格油耗。数据来自 Wiki「Rocketry (Spaced Out)」，见 3.6 章。</div>';
    }
  };

  // ---------------------------------------------------------------- 渲染
  function loadEl(cb) {
    if (EL) return cb();
    fetch(REL + 'assets/data/elements.json').then(function (r) { return r.json(); }).then(function (j) { EL = j; cb(); }).catch(function () { });
  }
  document.querySelectorAll('.calc[data-calc]').forEach(function (box) {
    var c = CALCS[box.dataset.calc];
    if (!c) { box.innerHTML = '<b>未知计算器：' + box.dataset.calc + '</b>'; return; }
    box.innerHTML = '<h4>' + c.title + '</h4>' + c.html() + '<div class="out"></div>';
    var out = box.querySelector('.out');
    function go() { try { out.innerHTML = c.run(box) || ''; } catch (e) { out.textContent = '算不出来：' + e.message; } }
    box.addEventListener('input', go);
    box.addEventListener('change', go);
    if (c.init) c.init(box, go);
    go();
  });
})();
