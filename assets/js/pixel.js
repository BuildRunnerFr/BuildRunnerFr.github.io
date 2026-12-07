/* Le nom du haut de page, dessiné sur une grille fine, et une route qui le contourne.
   1. Le texte est dessiné hors écran puis découpé en petites cases : les lettres gardent leur vraie forme.
   2. Une lueur violette suit le curseur à travers les lettres.
   3. Un plus court chemin (Dijkstra, l'algorithme d'OSPF) part du coin et rejoint le curseur en passant
      autour des lettres et entre elles ; il est recalculé à chaque déplacement.
   Sans JavaScript, le titre reste un texte normal. */
(function () {
  'use strict';

  var host = document.getElementById('pxname');
  if (!host) return;
  var canvas = document.createElement('canvas');
  var ctx = canvas.getContext && canvas.getContext('2d');
  if (!ctx) return;

  var text = host.getAttribute('data-text') || host.textContent.trim();
  var cap = document.getElementById('net-cap');
  var capText = cap && cap.querySelector('span');
  var still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var PADX = 4, PADY = 5;   // cases libres autour du nom : la route a la place de passer
  var SS = 3;               // finesse du dessin hors écran : 3 × 3 points par case
  var SHADES = 20;

  var grid = null, shades = [], accent = '#5b4ff0';
  var gx = 0, gy = 0;               // centre de la lueur, en cases
  var goal = -1, path = [], pathCost = 0, pathTurns = 0;
  var pointerOn = false, visible = true, raf = 0, born = 0, lastW = 0, nextWander = 0, capAt = 0;

  canvas.setAttribute('aria-hidden', 'true');
  host.appendChild(canvas);

  function fontOf(px) { return '800 ' + px + 'px "Geist", system-ui, -apple-system, "Helvetica Neue", Arial, sans-serif'; }
  function hash(c, r, k) { var n = Math.sin(c * 127.1 + r * 311.7 + k * 74.7) * 43758.5453; return n - Math.floor(n); }

  function rgb(hex) {
    hex = hex.replace('#', '');
    if (hex.length === 3) hex = hex.replace(/(.)/g, '$1$1');
    var n = parseInt(hex, 16);
    return [n >> 16 & 255, n >> 8 & 255, n & 255];
  }
  function mix(a, b, t) { return 'rgb(' + a.map(function (v, i) { return Math.round(v + (b[i] - v) * t); }).join(',') + ')'; }

  // les teintes de la lueur : de l'encre au violet, puis un violet plus clair au centre
  function readColors() {
    var cs = getComputedStyle(host);
    function v(name, fallback) { var s = (cs.getPropertyValue(name) || '').trim(); return /^#[0-9a-f]{3,6}$/i.test(s) ? s : fallback; }
    accent = v('--accent', '#5b4ff0');
    var stops = [rgb(v('--ink', '#0b0d0e')), rgb(v('--accent-deep', '#3f33c9')), rgb(accent), rgb('#9d95fb')];
    shades = [];
    for (var i = 0; i < SHADES; i++) {
      var t = i / (SHADES - 1) * (stops.length - 1), k = Math.min(stops.length - 2, Math.floor(t));
      shades.push(mix(stops[k], stops[k + 1], t - k));
    }
  }

  // une ligne de texte → rangées de cases (0 ou 1), sans les rangées vides du haut et du bas
  function raster(line, px, cols) {
    var c = document.createElement('canvas');
    c.width = cols * SS;
    c.height = Math.ceil(px * 1.4 / SS) * SS;
    var x = c.getContext('2d', { willReadFrequently: true });
    x.font = fontOf(px);
    x.textBaseline = 'alphabetic';
    x.fillText(line, 0, Math.round(px * 1.05));
    var data = x.getImageData(0, 0, c.width, c.height).data;
    var rows = c.height / SS, out = [], first = -1, last = -1;
    for (var r = 0; r < rows; r++) {
      var row = new Uint8Array(cols), any = false;
      for (var col = 0; col < cols; col++) {
        var sum = 0;
        for (var yy = 0; yy < SS; yy++) for (var xx = 0; xx < SS; xx++) sum += data[((r * SS + yy) * c.width + col * SS + xx) * 4 + 3];
        if (sum / (SS * SS) > 120) { row[col] = 1; any = true; }
      }
      if (any) { if (first < 0) first = r; last = r; }
      out.push(row);
    }
    return first < 0 ? [] : out.slice(first, last + 1);
  }

  function build() {
    var W = host.clientWidth;
    if (!W) return;
    lastW = W;
    readColors();
    var narrow = W < 640;
    var lines = narrow ? text.split(' ') : [text];
    var cols = Math.max(48, Math.min(260, Math.round(W / (narrow ? 3.7 : 5.2))));

    var probe = document.createElement('canvas').getContext('2d');
    probe.font = fontOf(100);
    var widest = 1;
    lines.forEach(function (l) { widest = Math.max(widest, probe.measureText(l).width); });
    var px = 100 * (cols * SS) / widest * 0.985;

    var blocks = lines.map(function (l) { return raster(l, px, cols); });
    var gap = 4, rows = 0;
    blocks.forEach(function (b, i) { rows += b.length + (i ? gap : 0); });
    if (!rows) return;

    var gc = cols + PADX * 2, gr = rows + PADY * 2, n = gc * gr;
    var on = new Uint8Array(n), wall = new Uint8Array(n), cost = new Float32Array(n), delay = new Float32Array(n);
    var y = PADY, r, c, i;
    blocks.forEach(function (b) {
      b.forEach(function (row, rr) { for (var cc = 0; cc < cols; cc++) if (row[cc]) on[(y + rr) * gc + cc + PADX] = 1; });
      y += b.length + gap;
    });
    for (r = 0; r < gr; r++) {
      for (c = 0; c < gc; c++) {
        i = r * gc + c;
        delay[i] = (c / gc) * 0.5 + hash(c, r, 2) * 0.3;
        // le coût de passage varie doucement d'une zone à l'autre : la route ne file pas tout droit
        var fx = c / 9, fy = r / 9, x0 = Math.floor(fx), y0 = Math.floor(fy), sx = fx - x0, sy = fy - y0;
        sx = sx * sx * (3 - 2 * sx); sy = sy * sy * (3 - 2 * sy);
        var top = hash(x0, y0, 5) + (hash(x0 + 1, y0, 5) - hash(x0, y0, 5)) * sx;
        var bot = hash(x0, y0 + 1, 5) + (hash(x0 + 1, y0 + 1, 5) - hash(x0, y0 + 1, 5)) * sx;
        cost[i] = 1 + 2.4 * (top + (bot - top) * sy);
        // les lettres, élargies d'une case, sont des murs
        var blocked = 0;
        for (var dy = -1; dy <= 1 && !blocked; dy++) {
          for (var dx = -1; dx <= 1; dx++) {
            var rr2 = r + dy, cc2 = c + dx;
            if (rr2 >= 0 && rr2 < gr && cc2 >= 0 && cc2 < gc && on[rr2 * gc + cc2]) { blocked = 1; break; }
          }
        }
        wall[i] = blocked;
      }
    }

    var cell = W / cols, dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(gc * cell * dpr);
    canvas.height = Math.round(gr * cell * dpr);
    canvas.style.width = gc * cell + 'px';
    canvas.style.height = gr * cell + 'px';
    canvas.style.margin = (-(PADY - 2) * cell) + 'px 0 ' + (-(PADY - 3) * cell) + 'px ' + (-PADX * cell) + 'px';

    var fresh = !grid;
    grid = {
      gc: gc, gr: gr, cell: cell, dpr: dpr, on: on, wall: wall, cost: cost, delay: delay,
      dist: new Float64Array(n), prev: new Int32Array(n), from: gc + PADX, radius: Math.max(14, gc * 0.15)
    };
    if (fresh) {
      gx = gc * 0.3; gy = gr * 0.5;
      born = performance.now();
      host.classList.add('is-live');
    }
    goal = -1;
    aim(Math.round(gc * 0.62), gr - 3);
    draw(performance.now());
    loop();
  }

  // plus court chemin de la source à la case visée (Dijkstra, avec un tas binaire)
  function shortest(to) {
    var g = grid, gc = g.gc, gr = g.gr, dist = g.dist, prev = g.prev, heapI = [], heapD = [];
    dist.fill(Infinity); prev.fill(-1);
    function push(i, d) {
      var k = heapI.length; heapI.push(i); heapD.push(d);
      while (k > 0) {
        var p = (k - 1) >> 1;
        if (heapD[p] <= d) break;
        heapI[k] = heapI[p]; heapD[k] = heapD[p]; k = p;
      }
      heapI[k] = i; heapD[k] = d;
    }
    function pop() {
      var top = heapI[0], li = heapI.pop(), ld = heapD.pop(), len = heapI.length, k = 0;
      if (len) {
        for (;;) {
          var a = 2 * k + 1;
          if (a >= len) break;
          if (a + 1 < len && heapD[a + 1] < heapD[a]) a++;
          if (heapD[a] >= ld) break;
          heapI[k] = heapI[a]; heapD[k] = heapD[a]; k = a;
        }
        heapI[k] = li; heapD[k] = ld;
      }
      return top;
    }
    dist[g.from] = 0; push(g.from, 0);
    while (heapI.length) {
      var d0 = heapD[0], i = pop();
      if (d0 > dist[i]) continue;
      if (i === to) break;
      var r = (i / gc) | 0, c = i - r * gc;
      for (var dy = -1; dy <= 1; dy++) {
        var rr = r + dy; if (rr < 0 || rr >= gr) continue;
        for (var dx = -1; dx <= 1; dx++) {
          if (!dx && !dy) continue;
          var cc = c + dx; if (cc < 0 || cc >= gc) continue;
          var j = rr * gc + cc;
          if (g.wall[j]) continue;
          if (dx && dy && (g.wall[r * gc + cc] || g.wall[rr * gc + c])) continue;   // pas de passage en coin entre deux murs
          var nd = d0 + g.cost[j] * (dx && dy ? 1.414 : 1);
          if (nd < dist[j]) { dist[j] = nd; prev[j] = i; push(j, nd); }
        }
      }
    }
    var out = [];
    if (dist[to] === Infinity) return out;
    for (var k = to; k !== -1; k = prev[k]) out.push(k);
    return out.reverse();
  }

  // viser une case : si elle est dans une lettre, on prend la case libre la plus proche
  function aim(c, r) {
    var g = grid; if (!g) return;
    c = Math.max(0, Math.min(g.gc - 1, c)); r = Math.max(0, Math.min(g.gr - 1, r));
    var best = -1;
    for (var rad = 0; rad < 14 && best < 0; rad++) {
      for (var dy = -rad; dy <= rad && best < 0; dy++) {
        for (var dx = -rad; dx <= rad; dx++) {
          if (Math.max(Math.abs(dx), Math.abs(dy)) !== rad) continue;
          var rr = r + dy, cc = c + dx;
          if (rr >= 0 && rr < g.gr && cc >= 0 && cc < g.gc && !g.wall[rr * g.gc + cc]) { best = rr * g.gc + cc; break; }
        }
      }
    }
    if (best < 0 || best === goal) return;
    goal = best;
    path = shortest(goal);
    pathCost = path.length ? g.dist[goal] : 0;
    pathTurns = 1;
    for (var k = 2; k < path.length; k++) if (path[k] - path[k - 1] !== path[k - 1] - path[k - 2]) pathTurns++;
    caption();
  }

  function caption() {
    if (!capText || !path.length) return;
    var now = performance.now();
    if (now - capAt < 140) return;
    capAt = now;
    var words = (cap.getAttribute('data-hop') || 'hop|hops').split('|');
    var tpl = cap.getAttribute(pointerOn ? 'data-you' : 'data-auto') || '';
    capText.textContent = tpl.replace('{hops}', pathTurns + ' ' + (pathTurns > 1 ? words[1] : words[0])).replace('{cost}', Math.round(pathCost));
  }

  function draw(now) {
    var g = grid; if (!g) return;
    var c = g.cell, gc = g.gc, sq = Math.max(1, c - Math.max(0.8, c * 0.16)), off = (c - sq) / 2;
    var age = still ? 99 : (now - born) / 1000;
    var R = g.radius, last = '', i, r, col;
    ctx.setTransform(g.dpr, 0, 0, g.dpr, 0, 0);
    ctx.clearRect(0, 0, gc * c, g.gr * c);

    // la route : des points fins, puis un paquet qui la parcourt
    if (path.length > 1 && age > 0.8) {
      var dot = Math.max(1.2, c * 0.4), o = (c - dot) / 2;
      ctx.fillStyle = accent;
      ctx.globalAlpha = 0.5;
      for (i = 0; i < path.length; i++) {
        r = (path[i] / gc) | 0; col = path[i] - r * gc;
        ctx.fillRect(col * c + o, r * c + o, dot, dot);
      }
      if (!still) {
        var head = Math.floor((now / 1000 * 70) % (path.length + 24));
        for (var t = 0; t < 5; t++) {
          var k = head - t;
          if (k < 0 || k >= path.length) continue;
          r = (path[k] / gc) | 0; col = path[k] - r * gc;
          ctx.globalAlpha = 1 - t * 0.2;
          ctx.fillRect(col * c + off, r * c + off, sq, sq);
        }
      }
      ctx.globalAlpha = 1;
      // la source : un carré plein ; la cible : un carré vide
      r = (g.from / gc) | 0; col = g.from - r * gc;
      ctx.fillRect((col - 0.5) * c, (r - 0.5) * c, c * 2, c * 2);
      r = (goal / gc) | 0; col = goal - r * gc;
      ctx.strokeStyle = accent; ctx.lineWidth = Math.max(1.2, c * 0.3);
      ctx.strokeRect((col - 1) * c, (r - 1) * c, c * 3, c * 3);
    }

    // les lettres, case par case ; la lueur les teinte autour de son centre
    for (r = 0; r < g.gr; r++) {
      for (col = 0; col < gc; col++) {
        i = r * gc + col;
        if (!g.on[i] || age < g.delay[i]) continue;
        var dx = col + 0.5 - gx, dy = r + 0.5 - gy, d = Math.sqrt(dx * dx + dy * dy);
        var s = d < R ? 1 - d / R : 0;
        var fill = shades[Math.round(s * s * (3 - 2 * s) * (SHADES - 1))];
        if (fill !== last) { ctx.fillStyle = fill; last = fill; }
        ctx.fillRect(col * c + off, r * c + off, sq, sq);
      }
    }
  }

  function frame(now) {
    raf = 0;
    var g = grid; if (!g) return;
    if (!pointerOn && now > nextWander) {
      nextWander = now + 2800;
      aim(Math.floor(Math.random() * g.gc), Math.floor(Math.random() * g.gr));
    }
    if (goal >= 0) {
      var r = (goal / g.gc) | 0, c = goal - r * g.gc;
      gx += (c + 0.5 - gx) * 0.08;
      gy += (r + 0.5 - gy) * 0.08;
    }
    draw(now);
    loop();
  }

  function loop() {
    if (still || raf || !visible || document.hidden || !grid) return;
    raf = requestAnimationFrame(frame);
  }

  var zone = host.closest('.hero') || document.body;
  zone.addEventListener('pointermove', function (e) {
    var g = grid;
    if (!g || e.pointerType === 'touch') return;
    var b = canvas.getBoundingClientRect();
    pointerOn = true;
    aim(Math.floor((e.clientX - b.left) / g.cell), Math.floor((e.clientY - b.top) / g.cell));
    if (still) { gx = (goal % g.gc) + 0.5; gy = ((goal / g.gc) | 0) + 0.5; draw(performance.now()); }
  });
  zone.addEventListener('pointerleave', function () { pointerOn = false; nextWander = performance.now() + 1200; });

  if ('IntersectionObserver' in window) {
    new IntersectionObserver(function (entries) { visible = entries[0].isIntersecting; loop(); }).observe(host);
  }
  document.addEventListener('visibilitychange', loop);

  var timer = 0;
  function rebuild() { clearTimeout(timer); timer = setTimeout(function () { if (host.clientWidth !== lastW) build(); }, 120); }
  if ('ResizeObserver' in window) new ResizeObserver(rebuild).observe(host);
  else window.addEventListener('resize', rebuild);

  build();
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { if (host.clientWidth) build(); });
})();
