
(function () {
  var REL = document.body.getAttribute('data-arel') || '';
  var EN = document.documentElement.lang === 'en', NI = EN ? 1 : 0;   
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

  
  CALCS.heat = {
    title: 'Heat calculator: Q = mass × SHC × ΔT',
    html: function () {
      return '<div class="row"><label>Substance<select name="el"><option>Loading…</option></select></label>' +
        field('Mass (kg, or kg/s for a flow)', 'm', 1000) + field('Temperature change ΔT (°C)', 'dt', 10) +
        field('Start temperature (°C, for phase-change warnings)', 't0', 20, 'step="any"') + '</div>';
    },
    init: function (box, go) {
      var sel = box.querySelector('[name=el]');
      loadEl(function () {
        var ids = Object.keys(EL).filter(function (k) { return EL[k][2] !== 'Solid' || ['Copper', 'Steel', 'Iron', 'Gold', 'Aluminum', 'IgneousRock', 'Granite', 'Ceramic', 'Glass', 'Tungsten', 'SandStone', 'Obsidian', 'Katairite'].indexOf(k) >= 0; });
        ids.sort(function (a, b) { return EL[a][NI].localeCompare(EL[b][NI], EN ? 'en' : 'zh'); });
        sel.innerHTML = ids.map(function (k) { return '<option value="' + k + '"' + (k === 'Water' ? ' selected' : '') + '>' + EL[k][NI] + ' (' + EL[k][1 - NI] + ')</option>'; }).join('');
        go();
      });
    },
    run: function (box) {
      if (!EL) return '';
      var e = EL[val(box, 'el')]; if (!e) return '';
      var m = num(box, 'm'), dt = num(box, 'dt'), t0 = num(box, 't0');
      var q = m * 1000 * e[3] * dt; 
      var t1 = t0 + dt;
      var warn = '';
      if (e[6] !== null && t1 >= e[6]) warn += '<div class="note bad">Heating to ' + f(t1, 1) + ' °C passes its high transition point of ' + f(e[6], 1) + ' °C: it becomes something else!</div>';
      if (e[5] !== null && t1 <= e[5]) warn += '<div class="note bad">Cooling to ' + f(t1, 1) + ' °C goes below its low transition point of ' + f(e[5], 1) + ' °C!</div>';
      return table([
        ['SHC (DTU/g/°C)', e[3]], ['Thermal conductivity', e[4]],
        ['Heat needed / released', f(q / 1000, 1) + ' kDTU (kDTU/s if you entered a flow)'],
        ['Equals this much Thermo Aquatuner time (water, full flow)', f(q / 1000 / (10 * 4.179 * 14), 2) + ' aquatuner-seconds'],
        ['Equals this many seconds of a Steam Turbine at full load', f(q / 1000 / 877.59, 1) + ' s']
      ]) + warn + '<div class="note">1 kDTU = 1000 DTU. A Thermo Aquatuner on water at full flow (10 kg/s, −14 °C) moves about 585 kDTU/s; a Steam Turbine at full load deletes about 878 kDTU/s.</div>';
    }
  };

  
  CALCS.spom = {
    title: 'SPOM / electrolyzer calculator',
    html: function () {
      return '<div class="row">' + field('Standard Duplicants', 'n', 8) + field('Bionic Duplicants (also 100 g/s)', 'b', 0) +
        field('Electrolyzers', 'e', 1) + field('Gas Pumps per Electrolyzer', 'p', 2) + field('Hydrogen Generators', 'g', 1) +
        '<label>Gas Filter?<select name="flt"><option value="1">Yes (120 W each)</option><option value="0">No (rely on layering)</option></select></label></div>';
    },
    run: function (box) {
      var n = num(box, 'n'), b = num(box, 'b'), e = num(box, 'e'), p = num(box, 'p'), g = num(box, 'g'), flt = val(box, 'flt') === '1';
      var o2 = e * 888, need = (n + b) * 100, h2 = e * 112, burn = Math.min(h2, g * 100);
      var use = e * 120 + e * p * 240 * Math.min(1, (e * 1000) / Math.max(1, e * p * 500)) + (flt ? 120 * Math.max(1, Math.ceil(e / 2)) : 0);
      var gen = burn / 100 * 800;
      var water = e * 1000;
      return table([
        ['Oxygen made', f(o2) + ' g/s'],
        ['Oxygen needed', f(need) + ' g/s'],
        ['Surplus', okbad(o2 >= need * 1.1, f(o2 - need) + ' g/s (' + f(o2 / Math.max(1, need) * 100, 0) + '%)', f(o2 - need) + ' g/s: not enough, or under 10% spare')],
        ['Water use', f(water / 1000, 1) + ' kg/s = ' + f(water * 0.6) + ' kg/cycle'],
        ['Hydrogen made / burned', f(h2) + ' / ' + f(burn) + ' g/s'],
        ['Spare Hydrogen (needs an overflow)', okbad(h2 - burn <= 0.01, '0', f(h2 - burn) + ' g/s: add Hydrogen storage or another generator')],
        ['Pump capacity', okbad(e * p * 500 >= e * 1000, f(e * p * 500) + ' g/s, enough', f(e * p * 500) + ' g/s, cannot keep up with ' + f(e * 1000) + ' g/s of gas; the Electrolyzer will stop on overpressure')],
        ['Power use (Electrolyzers + pumps + filter)', f(use) + ' W'],
        ['Power made (Hydrogen Generators)', f(gen) + ' W'],
        ['Net power', okbad(gen - use >= 0, '+' + f(gen - use) + ' W', f(gen - use) + ' W (needs outside power)')]
      ]) + '<div class="note">Data: Electrolyzer 1 kg/s Water → 888 g/s Oxygen + 112 g/s Hydrogen, 120 W; Gas Pump 500 g/s, 240 W (scaled to the gas actually pumped); Hydrogen Generator 100 g/s → 800 W. One filter is assumed per two Electrolyzers.</div>';
    }
  };

  
  CALCS.oil = {
    title: 'Oil chain calculator: wells → refining → power / Plastic',
    html: function () {
      return '<div class="row">' + field('Oil Wells', 'w', 3) + field('Extra Crude Oil (fissures etc., kg/s)', 'x', 0) +
        field('Share of Petroleum made into Plastic (%)', 'pl', 0) +
        '<label>Natural Gas<select name="ng"><option value="1">Burn in Natural Gas Generators</option><option value="0">Not used</option></select></label>' +
        '<label>Crude Oil → Petroleum by<select name="mode"><option value="ref">Oil Refinery (2:1)</option><option value="boil">Petroleum boiler (1:1, late game)</option></select></label>' +
        field('Liquid Pumps (240 W each)', 'pumps', 2) + '</div>';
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
        ['Crude Oil', f(crude, 2) + ' kg/s (' + f(crude * 600) + ' kg/cycle)'],
        [mode === 'ref' ? 'Oil Refineries' : 'Petroleum boiler', mode === 'ref' ? f(refN, 0) + ' (average load ' + f(crude / Math.max(1, refN) * 10, 0) + '%)' : 'Crude Oil heated to 400 °C becomes Petroleum directly (see 3.3)'],
        ['Petroleum', f(petro, 2) + ' kg/s'],
        ['Natural Gas (wells + refining)', f(ng * 1000, 0) + ' g/s'],
        ['Petroleum Generators', f(gens, 2) + ' → ' + f(gens * 2000) + ' W'],
        ['Natural Gas Generators', useNg ? f(ngGens, 0) + ' → ' + f(ngGens * 800) + ' W (spare ' + f((ng - ngGens * 0.09) * 1000, 0) + ' g/s)' : 'not used'],
        ['Polymer Presses', f(presses, 2) + ' → Plastic ' + f(plastic, 2) + ' kg/s = ' + f(plastic * 600) + ' kg/cycle'],
        ['Total power made', f(genW) + ' W'],
        ['Total power used (wells, refining, presses, pumps)', f(useW) + ' W'],
        ['Net power', okbad(genW - useW >= 0, '+' + f(genW - useW) + ' W', f(genW - useW) + ' W')],
        ['Carbon Dioxide', f(co2, 2) + ' kg/s (above 110 °C)'],
        ['Polluted Water made / Water used by wells', f(pw, 2) + ' / ' + f(water, 2) + ' kg/s → ' + okbad(pw >= water, 'water surplus ' + f(pw - water, 2) + ' kg/s', 'short ' + f(water - pw, 2) + ' kg of Water per second')]
      ]) + '<div class="note">Data: Oil Well 1 kg/s Water → 3.33 kg/s Crude Oil + 33.3 g/s Natural Gas, 240 W; Oil Refinery 10 kg/s Crude Oil → 5 kg/s Petroleum + 90 g/s Natural Gas, 480 W; Petroleum Generator 2 kg/s → 2000 W + 0.5 kg/s Carbon Dioxide + 0.75 kg/s Polluted Water; Natural Gas Generator 90 g/s → 800 W; Polymer Press 0.833 kg/s Petroleum → 0.5 kg/s Plastic, 240 W. Power for water sieves and cooling is not included.</div>';
    }
  };

  
  CALCS.geyser = {
    title: 'Geyser average output calculator',
    html: function () {
      return '<p class="note" style="margin-top:0">After you analyze a geyser, its details panel shows these numbers.</p><div class="row">' +
        field('Erupting rate (g/s)', 'r', 6000) + field('Eruption length (s)', 'on', 300) + field('Full round length (s)', 'it', 700) +
        field('Active period (cycles)', 'act', 60) + field('Active + dormant (cycles)', 'yr', 100) + '</div>';
    },
    run: function (box) {
      var r = num(box, 'r'), on = num(box, 'on'), it = num(box, 'it'), act = num(box, 'act'), yr = num(box, 'yr');
      var actAvg = r * on / it;
      var avg = actAvg * act / yr;
      var dormant = (yr - act) * 600;
      var idle = it - on;
      return table([
        ['Active average', f(actAvg) + ' g/s'],
        ['Long-term average (what you can rely on)', '<b>' + f(avg) + ' g/s = ' + f(avg * 0.6) + ' kg/cycle</b>'],
        ['Storage needed to keep the average flowing through dormancy', f(avg * dormant / 1000) + ' kg'],
        ['Amount to catch per eruption (pumps, pipes, buffer)', f(r * on / 1000) + ' kg; while erupting you need ' + f(r / 1000, 2) + ' kg/s of pumping'],
        ['Idle time', f(idle, 0) + ' s'],
        ['That sustains', '' + f(avg / 1000, 2) + ' Electrolyzers (if Water), or ' + f(avg / 90, 2) + ' Natural Gas Generators (if Natural Gas)']
      ]) + '<div class="note">Long-term average = erupting rate × (eruption ÷ round) × (active ÷ total cycles). Size production by the long-term average; size pumps and pipes by the erupting rate.</div>';
    }
  };

  
  CALCS.turbine = {
    title: 'Steam Turbine + Thermo Aquatuner calculator',
    html: function () {
      return '<div class="row">' + field('Steam temperature (°C)', 't', 200) + field('Unblocked inlets (1–5)', 'n', 5, 'min="1" max="5" step="1"') +
        '<label>Aquatuner coolant<select name="cool"><option value="4.179">Water / Polluted Water (4.179)</option><option value="1.76">Petroleum (1.76)</option><option value="2.46">Ethanol (2.46)</option><option value="8.44">Super Coolant (8.44)</option><option value="1.69">Crude Oil (1.69)</option><option value="4.1">Salt Water (4.1)</option><option value="3.4">Brine (3.4)</option></select></label>' +
        field('Coolant flow (kg/s, full pipe = 10)', 'flow', 10) + field('Thermo Aquatuners', 'at', 1) + '</div>';
    },
    run: function (box) {
      var t = num(box, 't'), n = Math.max(1, Math.min(5, Math.round(num(box, 'n')))), shc = parseFloat(val(box, 'cool')), flow = num(box, 'flow'), at = num(box, 'at');
      var mdot = n * 0.4;
      var p = 0, q = 0, ok = t >= 125;
      if (ok) {
        q = 4.179 * mdot * (t - 95);
        
        p = Math.min(n === 1 ? 425 : 850, 85 / 21 * mdot * (t - 95));
      }
      var heatOut = ok ? q / 10 + 4 : 0;
      var atMove = shc * flow * 14 * at;
      
      
      var total = atMove;
      var N = ok ? Math.max(1, Math.ceil(total / Math.max(1, q) - 1e-9)) : 1;
      var powerEq = ok ? Math.min(N * p, total * 85 / 21 / 4.179) : 0;
      var useful = atMove - (total / 10 + 4 * N);
      return table([
        ['Will the turbine run?', okbad(ok, 'Yes (Steam ≥ 125 °C; the turbine itself must stay below 100 °C)', 'No: Steam is below 125 °C')],
        ['Steam used per turbine', f(mdot, 1) + ' kg/s'],
        ['Power per turbine at full load', f(p) + ' W'],
        ['Heat deleted per turbine at full load', f(q) + ' kDTU/s'],
        ['Turbine’s own heat (full load, must be cooled)', f(heatOut) + ' kDTU/s'],
        ['Heat moved by the aquatuners (' + at + ')', f(atMove) + ' kDTU/s, using ' + f(1200 * at) + ' W'],
        ['Turbines needed', ok ? f(N, 0) + ' (about ' + f(total / (N * Math.max(1, q)) * 100, 0) + '% load each)' : '—'],
        ['Cooling left for everything else, after the turbine’s own heat', f(useful) + ' kDTU/s'],
        ['Turbine power at balance', f(powerEq) + ' W'],
        ['Net power (turbines − aquatuners)', okbad(powerEq - 1200 * at >= 0, '+' + f(powerEq - 1200 * at) + ' W', f(powerEq - 1200 * at) + ' W (cooling costs power, which is normal)')]
      ]) + '<div class="note">Formulas from the Wiki mechanics page: power P = (85/21) × flow × (T − 95) W, capped at 850 W at 2 kg/s and 200 °C; with one inlet open the turbine only runs half the time. Heat deleted = 4.179 × flow × (T − 95); the turbine’s own heat = deleted ÷ 10 + 4, carried off by the coolant. An aquatuner cools each packet by 14 °C, so heat moved = SHC × flow × 14. At balance, heat deleted = heat moved.</div>';
    }
  };

  
  CALCS.wire = {
    title: 'Circuit load check',
    html: function () {
      return '<div class="row"><label>Wire on this circuit<select name="wt"><option value="1000">Wire 1 kW</option><option value="2000" selected>Conductive Wire 2 kW</option><option value="4000">Insulated Conductive Wire 4 kW</option><option value="20000">Heavi-Watt Wire 20 kW</option><option value="50000">Heavi-Watt Conductive Wire 50 kW</option></select></label>' +
        field('Consumers running at once (W)', 'load', 1800) +
        '<label>Is this circuit fed through a transformer?<select name="tr"><option value="0">No</option><option value="1000">Power Transformer (1 kW)</option><option value="4000">Large Power Transformer (4 kW)</option></select></label></div>';
    },
    run: function (box) {
      var cap = num(box, 'wt'), load = num(box, 'load'), tr = num(box, 'tr');
      var rows = [['Wire capacity', f(cap) + ' W'], ['Consumer load', f(load) + ' W'],
        ['Will it overload?', okbad(load <= cap, 'No, spare ' + f(cap - load) + ' W', 'Yes! Over by ' + f(load - cap) + ' W; wire segments will burn out')]];
      if (tr) rows.push(['Transformer limit', f(tr) + ' W → ' + okbad(load <= tr, 'enough', 'not enough; the excess consumers lose power (but nothing burns)')]);
      return table(rows) + '<div class="note">Wire load counts <b>consumers</b> only: generators never overload a wire, however much they make (Wiki guide “Power Circuits”). So control the total consumers on each circuit: split them into districts with transformers, and keep each district’s load within its wire.</div>';
    }
  };

  
  var CROPS = [
    ['Mealwood → raw Meal Lice', 200, '10 kg Dirt/cycle'],
    ['Mealwood → Pickled Meal (3 Meal Lice → 1800)', 200, 'Electric Grill'],
    ['Bristle Blossom → raw Bristle Berry', 266.7, '20 kg Water/cycle, needs light'],
    ['Bristle Blossom → Gristle Berry (1 → 2000, quality 1)', 333.3, 'Electric Grill'],
    ['Dusk Cap → raw Mushroom', 320, '4 kg Slime/cycle, in Carbon Dioxide, needs dark'],
    ['Dusk Cap → Fried Mushroom (1 → 2800, quality 1)', 373.3, 'Electric Grill'],
    ['Bog Bucket → raw', 278.8, '40 kg Polluted Water/cycle, needs dark'],
    ['Waterweed → raw Lettuce', 400, '20 kg Salt Water/cycle'],
    ['Sleet Wheat → Frost Bun (3 grain → 1200, quality 2)', 400, '20 kg Water + 5 kg Dirt/cycle'],
    ['Plume Squash (raw 4000)', 444.4, '15 kg Ethanol/cycle, −55 to −14 °C']
  ];
  CALCS.farm = {
    title: 'Farm calculator: plants per Duplicant',
    html: function () {
      return '<div class="row">' + field('Standard Duplicants', 'n', 8) + field('kcal per Duplicant per cycle', 'kcal', 1000) +
        '<label>Crop and dish<select name="crop">' + CROPS.map(function (c, i) { return '<option value="' + i + '">' + c[0] + '</option>'; }).join('') + '</select></label>' +
        field('Cycles of stock to keep', 'buf', 10) + '</div>';
    },
    run: function (box) {
      var n = num(box, 'n'), k = num(box, 'kcal'), c = CROPS[parseInt(val(box, 'crop'))], buf = num(box, 'buf');
      var need = n * k, plants = need / c[1];
      return table([
        ['Needed per cycle', f(need) + ' kcal'],
        ['Per plant (domestic) per cycle', f(c[1], 1) + ' kcal'],
        ['Plants needed', '<b>' + f(Math.ceil(plants), 0) + '</b> (' + f(plants, 1) + ')'],
        ['Each plant needs', c[2]],
        ['Suggested stock', f(need * buf) + ' kcal (' + buf + ' cycles)']
      ]) + '<div class="note">Domestic growth speed (wild plants run at 1/4). Cooked dishes are converted to kcal per plant per cycle. Data from the game’s crops and recipes; see 2.7.</div>';
    }
  };

  
  var ENGINES = [
    ['Steam Engine', 27, 15, 15, 25, 'Steam', 0],
    ['Carbon Dioxide Engine', 23, 3, 16.7, 10, 'Carbon Dioxide', 0],
    ['Sugar Engine', 16, 1, 75, 16, 'Sucrose', 1],
    ['Small Petroleum Engine', 31, 5, 45, 20, 'Petroleum', 1],
    ['Petroleum Engine', 48, 6, 90, 35, 'Petroleum', 1],
    ['Biodiesel Engine', 31, 7, 69.23, 35, 'Biodiesel', 1],
    ['Hydrogen Engine', 55, 7, 56.25, 35, 'Liquid Hydrogen', 1],
    ['Radbolt Engine', 34, 5, 200, 20, 'Radbolts', 0]
  ];
  CALCS.rocket = {
    title: 'Rocket calculator: speed, range, oxidizer',
    html: function () {
      return '<div class="row"><label>Engine<select name="eng">' + ENGINES.map(function (e, i) { return '<option value="' + i + '"' + (i === 4 ? ' selected' : '') + '>' + e[0] + '</option>'; }).join('') + '</select></label>' +
        field('Burden of all other modules (without engine)', 'bur', 15) + field('Fuel on board (kg, or Radbolts)', 'fuel', 1800) +
        '<label>Oxidizer<select name="ox"><option value="1">Fertilizer (1:1)</option><option value="0.5">Oxylite (1:2)</option><option value="0.25" selected>Liquid Oxygen (1:4)</option></select></label>' +
        field('Distance (hexes, one way)', 'dist', 8) + '</div>';
    },
    run: function (box) {
      var e = ENGINES[parseInt(val(box, 'eng'))], bur = num(box, 'bur'), fuel = num(box, 'fuel'), ox = parseFloat(val(box, 'ox')), dist = num(box, 'dist');
      var speed = e[1] / (e[2] + bur), range = fuel / e[3];
      return table([
        ['Speed', f(speed, 2) + ' hexes/cycle'],
        ['Range', f(range, 1) + ' hexes'],
        ['Enough for a round trip (' + dist + ' hexes each way)?', okbad(range >= dist * 2, 'Yes, the round trip uses ' + f(dist * 2 * e[3]) + ' ' + (e[0].indexOf('Radbolt') >= 0 ? 'Radbolts' : 'kg'), 'Not for a round trip (one way only: ' + f(range, 1) + ' hexes); you need fuel at the destination')],
        ['One-way time', f(dist / speed, 1) + ' cycles'],
        ['Oxidizer needed', e[6] ? f(fuel * ox) + ' kg' : 'none'],
        ['Maximum rocket height', e[4] + ' tiles (the sum of all module heights)']
      ]) + '<div class="note">Speed = engine power ÷ total burden (engine + other modules). Range = fuel ÷ fuel per hex. Data from the Wiki page “Rocketry (Spaced Out)”; see 3.6.</div>';
    }
  };

  
  function loadEl(cb) {
    if (EL) return cb();
    fetch(REL + 'assets/data/elements.json').then(function (r) { return r.json(); }).then(function (j) { EL = j; cb(); }).catch(function () { });
  }
  document.querySelectorAll('.calc[data-calc]').forEach(function (box) {
    var c = CALCS[box.dataset.calc];
    if (!c) { box.innerHTML = '<b>Unknown calculator: ' + box.dataset.calc + '</b>'; return; }
    box.innerHTML = '<h4>' + c.title + '</h4>' + c.html() + '<div class="out"></div>';
    var out = box.querySelector('.out');
    function go() { try { out.innerHTML = c.run(box) || ''; } catch (e) { out.textContent = 'Cannot calculate: ' + e.message; } }
    box.addEventListener('input', go);
    box.addEventListener('change', go);
    if (c.init) c.init(box, go);
    go();
  });
})();
