// Dibujo de un grafcet con la notación gráfica de la norma (tablas 1–11). Lo usan el banco de pruebas y el
// comparador de decisiones. Las proporciones y convenciones se tomaron por inspección visual de las imágenes de la
// norma aportadas por el usuario (fuente IMG del documento 02), también las jerárquicas: forzado «G{…}» en
// rectángulo doble, macroetapa con divisiones horizontales, encapsulante con las esquinas cortadas, «*» de enlace
// de activación, recinto y parciales enmarcados y expansión unida a su macroetapa. No se copia ningún activo; el
// contraste con una copia íntegra sigue pendiente (U-01).
const NS = "http://www.w3.org/2000/svg";
// Unidad: lado de la etapa = 2·H
const SX = 100;       // margen izquierdo del dibujo
const H = 22;         // semilado de la etapa cuadrada
const TB = 8;         // trazo de 16 px frente al lado de etapa de 44 px
// Sentido de la evolución de una transición (`orient` en su vista; lo que falta es «abajo») y el de su trazo: grafcet/routing.py
const SENTIDO = {abajo: [0, 1], derecha: [1, 0], arriba: [0, -1], izquierda: [-1, 0]};
const NORMAL = {abajo: [1, 0], derecha: [0, -1], arriba: [-1, 0], izquierda: [0, 1]};
const orientacion = t => (["derecha", "arriba", "izquierda"].includes(t.orient) ? t.orient : "abajo");
const BARRA_GROSOR = 8;
const ACT_LINK = 26;  // enlace etapa–acción (≈0,6 del lado)
const ACT_MIN = 80;   // anchura mínima de una acción
const ACT_GAP = 36;   // entre cajas de acción de una fila separada
const ACT_BUS = 28;   // de la línea común de una fila separada, por debajo de las cajas
const ACT_COL = 12;   // separación mínima entre cajas de una columna (crece lo que piden sus marcas)
const ACT_CANAL = 7;  // de la derivación a la segunda columna de una matriz, por debajo de su fila
const MARK = 7;       // marcas internas de la encapsulante y divisiones de la macroetapa
const GROSOR_NEGADO = 1.25;  // grosor de la barra de una variable negada (el sobrerrayado del texto no se puede engrosar)
const PASO_NEGADO = 2.5;     // separación vertical entre barras de negaciones apiladas
const TMR_EXTRA = 14;    // lo que sube por encima de la condición o el evento de una acción con temporizador
const BASE_CALIFICADOR = 4;
const ALTO_TALLO_COND = 14;
const ALTO_MASTIL_EVENTO = 18;
const BANDERA_EVENTO_Y = [18, 13, 8];
const ANCHO_BANDERA_EVENTO = 9;
const MARGEN_COMENTARIO = 6;
const MARGEN_SOLAPE = 8;
const MARGEN_MARCO_X = 26;  // lo que se separa el marco de un parcial de todo lo que dibuja de él, a izquierda y derecha...
const MARGEN_MARCO_Y = 22;  // ... y por arriba y por abajo (el mismo de siempre alrededor de sus etapas)
const TALLO_T = 24;       // tramo recto de una transición sin etapa anterior o siguiente (grafcet/routing.py)
const SIMUL = 14;         // de la transición al doble trazo de una simultaneidad
const PASO = 60;          // distancia entre la barra y el centro de la etapa
const SEPARACION_CADENA = 2 * H;
const REJILLA_Y = 4;
const DISTANCIA_TRANSICION_BARRA = PASO - 20;  // se descuenta un paso de rejilla en el hueco exterior
// Como en escritorio: con espacio suficiente se acorta el hueco externo y se conserva el paso hacia la etapa.
function simulD(giro, ty, otros, signo) {
  if (giro !== "abajo") return SIMUL;
  const lejos = otros.map(q => signo * (q.y - ty)).filter(v => v > 0);
  const distancia = lejos.length ? Math.min(...lejos) : 0;
  if (distancia >= PASO + DISTANCIA_TRANSICION_BARRA) {
    return DISTANCIA_TRANSICION_BARRA;
  }
  if (distancia >= SEPARACION_CADENA) {
    return Math.min(SIMUL, distancia - H - BARRA_GROSOR - REJILLA_Y);
  }
  return SIMUL;
}

function puntosEnlace(e, transiciones, pos) {
  const t = transiciones.get(e.tid);
  if (!t || !e.simul || e.orient || !["pre", "post"].includes(e.rol)) return e.pts;
  const signo = e.rol === "pre" ? -1 : 1;
  const ids = e.rol === "pre" ? (t.preDib ?? t.pre) : (t.postDib ?? t.post);
  const ty = t.y, d = simulD("abajo", ty, ids.map(id => pos[id]).filter(Boolean), signo);
  if (d === SIMUL) return e.pts;
  const viejo = ty + signo * (SIMUL + BARRA_GROSOR), nuevo = ty + signo * (d + BARRA_GROSOR);
  const etapa = pos[e.sid];
  if (d < SIMUL && etapa && signo * (etapa.y - ty) >= SEPARACION_CADENA) {
    const borde = [etapa.x, etapa.y - signo * H];
    const barra = [etapa.x, nuevo];
    return signo < 0 ? [borde, barra] : [barra, borde];
  }
  return e.pts.map(([x, y]) => [x, y === viejo ? nuevo : signo < 0 && y === viejo - 30 ? nuevo - 30 : y]);
}

let parcialDeDibujo = null;
function el(tag, attrs={}, parent) { const e = document.createElementNS(NS, tag);
  if (parcialDeDibujo && ["path","line","rect","circle","ellipse","text"].includes(tag)) e.setAttribute("data-parcial", parcialDeDibujo);
  for (const [k,v] of Object.entries(attrs)) e.setAttribute(k, v); if (parent) parent.appendChild(e); return e; }
function txt(parent, x, y, s, attrs={}) { const t = el("text", {x, y, ...attrs}, parent); t.textContent = s; return t; }
// Lo que sube un texto de ese tamaño por encima de su línea base (Arial: igual que en escritorio/diagrama.py)
function ascenso(size) { return Math.round(0.905 * size); }

// Principio o final (x) de un tramo de texto
function extremo(ts, fin) {
  try { const n = ts.getNumberOfChars(); if (n) return fin ? ts.getEndPositionOfChar(n - 1).x : ts.getStartPositionOfChar(0).x; } catch (e) { /* sin caracteres */ }
  const b = ts.getBBox();
  return fin ? b.x + b.width : b.x;
}

// Texto con segmentos {t, o: sobrerrayado (negación), s: subíndice}. La negación es una barra propia de GROSOR_NEGADO
// (class "neg"), arriba del texto, sobre cada tramo de segmentos negados seguidos
function segText(parent, x, y, segs, cls, anchor="start", truth={}) {
  const t = el("text", {x, y, class: cls, "text-anchor": anchor}, parent);
  (segs || []).forEach(s => {
    const sp = el("tspan", {}, t); sp.textContent = s.t;
    if ((s.eval || []).some(k => truth[k] === true)) sp.setAttribute("class", "verdadero");
    if (s.s) { sp.setAttribute("baseline-shift", "sub"); sp.setAttribute("font-size", "75%"); }
  });
  const ts = [...t.children], yb = y - ascenso(parseFloat(getComputedStyle(t).fontSize));
  if (!(segs || []).some(s => s.o || s.neg?.length)) return t;
  const muestra = el("text", {class: cls}, parent);
  muestra.textContent = "n";
  const minimo = muestra.getComputedTextLength();
  muestra.remove();
  const anteriores = new Map();
  function barra(i, j, nivel, verde, independiente = true) {
    let inicio = extremo(ts[i], false), fin = extremo(ts[j], true);
    if (independiente) {
      const extra = Math.max(0, minimo - (fin - inicio)) / 2;
      inicio -= extra;
      fin += extra;
      const ajuste = Math.max(0, (anteriores.get(nivel) ?? -Infinity) + 1.5 - inicio);
      inicio += ajuste;
      fin += ajuste;
    }
    anteriores.set(nivel, fin);
    const yNeg = yb - nivel * PASO_NEGADO;
    el("line", {x1: inicio, x2: fin, y1: yNeg, y2: yNeg, class: verde ? "neg verdadero" : "neg"}, parent);
  }
  if ((segs || []).some(s => Array.isArray(s.neg) && s.neg.length)) {
    const porId = new Map();
    ts.forEach((span, idx) => {
      (segs[idx].neg || []).forEach(g => {
        if (!porId.has(g.id)) porId.set(g.id, {i: idx, j: idx, n: g.n, eval: g.eval});
        else porId.get(g.id).j = idx;
      });
    });
    const barras = [...porId.values()].sort((a, b) => a.n - b.n || a.i - b.i);
    barras.forEach(g => {
      barra(g.i, g.j, g.n, (g.eval || []).some(k => truth[k] === true));
    });
    return t;
  }
  const estrecho = s => /^[Ilij1tf!]$/.test(s.t);
  for (let i = 0; i < ts.length; i++) {
    if (!segs[i].o) continue;
    let j = i;
    while (j + 1 < ts.length && segs[j + 1].o
           && !(estrecho(segs[j]) && estrecho(segs[j + 1]) && !segs[j + 1].s)) j++;
    let inicio = i;
    const verdad = k => (segs[k].eval || []).some(v => truth[v] === true);
    while (inicio <= j) {
      let fin = inicio;
      while (fin < j && verdad(fin + 1) === verdad(inicio)) fin++;
      barra(inicio, fin, 0, verdad(inicio), inicio === i && fin === j);
      inicio = fin + 1;
    }
    i = j;
  }
  return t;
}

// Nombre visible de una variable, etapa, parcial, macroetapa o transición: los ID internos del editor no se muestran
// Comentario entre comillas tipográficas, en cursiva y discreto, a la derecha de x, centrado
// en yc y ajustado a líneas de como mucho ANCHO_COMENTARIO (igual que escritorio/diagrama.py)
const ANCHO_COMENTARIO = 190;
function prepararComentario(g, texto) {
  const t = el("text", {x: 0, y: 0, class: "comentario"}, g);
  const parrafos = `\u201c${texto}\u201d`.split(/\r?\n/), lineas = [];
  let maxAncho = 0;
  parrafos.forEach(par => {
    const palabras = par.split(/\s+/).filter(Boolean);
    if (!palabras.length) { lineas.push(""); return; }
    let linea = "";
    palabras.forEach(pal => {
      const prueba = linea ? linea + " " + pal : pal;
      t.textContent = prueba;
      if (linea && t.getComputedTextLength() > ANCHO_COMENTARIO) {
        t.textContent = linea;
        maxAncho = Math.max(maxAncho, t.getComputedTextLength());
        lineas.push(linea);
        linea = pal;
      } else {
        linea = prueba;
      }
    });
    t.textContent = linea;
    maxAncho = Math.max(maxAncho, t.getComputedTextLength());
    lineas.push(linea);
  });
  t.textContent = "";
  const h = Math.max(1, lineas.length) * 14;
  return {t: t, lineas: lineas, w: maxAncho, h: h};
}

function colocarComentario(item, x, yc) {
  const t = item.t;
  t.setAttribute("x", x);
  t.setAttribute("y", yc);
  const alto = 14, y0 = yc - (item.lineas.length - 1) * alto / 2 + 4;
  item.lineas.forEach((l, i) => {
    const ts = el("tspan", {x: x, y: y0 + i * alto}, t);
    ts.textContent = l;
  });
}

function comentario(g, x, yc, texto) {
  colocarComentario(prepararComentario(g, texto), x, yc);
}

function rectAdjusted(r, izq, arriba, der, abajo) {
  return [r[0] + izq, r[1] + arriba, r[2] + der - izq, r[3] + abajo - arriba];
}

function cajaTextoComentario(texto, estimada) {
  if (typeof SVGGraphicsElement === "undefined") {
    return estimada;
  }
  // El borde visible de algunos caracteres sobresale de lo que mide getComputedTextLength.
  const {x, y, width, height} = texto.getBBox();
  const [izq, arriba, w, h] = estimada;
  const holgura = 2;
  return rectAdjusted(estimada, Math.min(0, x - izq) - holgura, Math.min(0, y - arriba),
    Math.max(0, x + width - izq - w) + holgura, Math.max(0, y + height - arriba - h));
}

function rectIntersects(a, b) {
  if (!a[2] || !a[3] || !b[2] || !b[3]) return false;
  const ax0 = Math.min(a[0], a[0] + a[2]), ax1 = Math.max(a[0], a[0] + a[2]);
  const ay0 = Math.min(a[1], a[1] + a[3]), ay1 = Math.max(a[1], a[1] + a[3]);
  const bx0 = Math.min(b[0], b[0] + b[2]), bx1 = Math.max(b[0], b[0] + b[2]);
  const by0 = Math.min(b[1], b[1] + b[3]), by1 = Math.max(b[1], b[1] + b[3]);
  return ax0 < bx1 && bx0 < ax1 && ay0 < by1 && by0 < ay1;
}

function correrRect([x, y, w, h], dx) {
  return [x + dx, y, w, h];
}

function alrededorComentario(r) {
  const m = MARGEN_COMENTARIO;
  return rectAdjusted(r, -m, -m, m, m);
}

function componentesGrafo(claves, vecinos) {
  const grupos = [], vistos = new Set();
  for (const ident of claves) {
    if (vistos.has(ident)) {
      continue;
    }
    const grupo = [ident];
    vistos.add(ident);
    for (const i of grupo) {
      for (const j of vecinos.get(i) || []) {
        if (!vistos.has(j)) {
          grupo.push(j);
          vistos.add(j);
        }
      }
    }
    grupos.push(grupo);
  }
  return grupos;
}

function unirGrafo(vecinos, a, b) {
  if (a === b) {
    return;
  }
  if (!vecinos.has(a)) {
    vecinos.set(a, []);
  }
  if (!vecinos.has(b)) {
    vecinos.set(b, []);
  }
  vecinos.get(a).push(b);
  vecinos.get(b).push(a);
}

function enlazadosTransicion(t, mapa) {
  return [...(t.preDib || t.pre), ...(t.postDib || t.post)].filter(sid => mapa.has(sid));
}

function jerarquiaColumnas(M, claves, nodos) {
  const vecL1 = new Map();
  for (const t of M.transitions) {
    for (const sid of [...(t.preDib || t.pre), ...(t.postDib || t.post)]) {
      if (nodos.get(sid) === nodos.get(t.id)) {
        unirGrafo(vecL1, t.id, sid);
      }
    }
  }
  const bloquesL1 = componentesGrafo(claves, vecL1);
  const l1De = new Map();
  bloquesL1.forEach((b, n1) => b.forEach(id => l1De.set(id, n1)));

  const vecL2 = new Map();
  for (const t of M.transitions) {
    const n1 = l1De.get(t.id);
    if (n1 !== undefined && bloquesL1[n1].length === 1) {
      const cols = new Set(enlazadosTransicion(t, l1De).map(sid => l1De.get(sid)));
      if (cols.size === 1) {
        unirGrafo(vecL2, n1, [...cols][0]);
      }
    }
  }
  const bloquesL2 = componentesGrafo([...bloquesL1.keys()], vecL2);
  const l2De = new Map();
  bloquesL2.forEach((l1s, n2) => l1s.forEach(n1 => bloquesL1[n1].forEach(id => l2De.set(id, n2))));

  const vecL3 = new Map();
  for (const b of M.bars || []) {
    const b2 = l2De.get(b.id);
    if (b2 === undefined) {
      continue;
    }
    for (const ident of [...(b.arriba || []), ...(b.abajo || [])]) {
      const o2 = l2De.get(ident);
      if (o2 !== undefined) {
        unirGrafo(vecL3, b2, o2);
      }
    }
  }
  for (const t of M.transitions) {
    const n1 = l1De.get(t.id);
    if (orientacion(t) !== "abajo" && n1 !== undefined && bloquesL1[n1].length === 1) {
      const cols2 = new Set(enlazadosTransicion(t, l2De).map(sid => l2De.get(sid)));
      if (cols2.size > 1) {
        const t2 = l2De.get(t.id);
        cols2.forEach(c2 => unirGrafo(vecL3, t2, c2));
      }
    }
  }
  const bloquesL3 = componentesGrafo([...bloquesL2.keys()], vecL3);
  const l3De = new Map();
  bloquesL3.forEach((l2s, n3) => l2s.forEach(n2 => bloquesL2[n2].forEach(n1 => bloquesL1[n1].forEach(id => l3De.set(id, n3)))));
  return {bloquesL1, bloquesL2, bloquesL3, l1De, l2De, l3De};
}

function aplanar(lista, fn) {
  const out = [];
  for (const x of lista) {
    out.push(...fn(x));
  }
  return out;
}

function columnasComentario(M, cajas, notas) {
  const nodos = new Map([...M.steps, ...(M.macros || []), ...M.transitions].map(n => [n.id, n.x + SX]));
  const {bloquesL1, bloquesL2, bloquesL3, l1De, l2De, l3De} = jerarquiaColumnas(M, cajas.keys(), nodos);
  const partidasL3 = new Set(), partidasL2 = new Set(), partidasL1 = new Set();
  for (const [a, nota] of notas) {
    const margen = alrededorComentario(nota);
    const a3 = l3De.get(a), a2 = l2De.get(a), a1 = l1De.get(a);
    for (const [b, rects] of cajas.entries()) {
      if (b === a || l3De.get(b) !== a3) {
        continue;
      }
      if (!rects.some(r => rectIntersects(r, margen))) {
        continue;
      }
      partidasL3.add(a3);
      if (l2De.get(b) === a2) {
        partidasL2.add(a2);
        if (l1De.get(b) === a1) {
          partidasL1.add(a1);
        }
      }
    }
  }
  const grupos = [];
  bloquesL3.forEach((l2s, n3) => {
    if (!partidasL3.has(n3)) {
      grupos.push(aplanar(l2s, n2 => aplanar(bloquesL2[n2], n1 => bloquesL1[n1])));
      return;
    }
    l2s.forEach(n2 => {
      if (!partidasL2.has(n2)) {
        grupos.push(aplanar(bloquesL2[n2], n1 => bloquesL1[n1]));
        return;
      }
      bloquesL2[n2].forEach(n1 => {
        if (!partidasL1.has(n1)) {
          grupos.push(bloquesL1[n1]);
        } else {
          bloquesL1[n1].forEach(i => grupos.push([i]));
        }
      });
    });
  });
  const clave = id => [nodos.get(id) ?? cajas.get(id)[0][0], cajas.get(id)[0][1], id];
  const orden = (a, b) => a[0] - b[0] || a[1] - b[1] || a[2].localeCompare(b[2]);
  const ordenados = grupos.map(ids => [ids.map(clave).sort(orden)[0], ids]);
  ordenados.sort((a, b) => orden(a[0], b[0]));
  return priorizarNotas(ordenados.map(g => g[1]), cajas, notas);
}

function priorizarNotas(grupos, cajas, notas) {
  const porDueno = new Map();
  for (const [id, rect] of notas) {
    if (!porDueno.has(id)) {
      porDueno.set(id, []);
    }
    porDueno.get(id).push(alrededorComentario(rect));
  }
  const reservas = grupos.map(g => aplanar(g, id => porDueno.get(id) || []));
  const elementos = grupos.map(g => {
    const rects = [];
    g.forEach(id => rects.push(...cajas.get(id)));
    return rects;
  });
  const depende = grupos.map(() => []);
  const corta = (i, j) => reservas[i].some(n => elementos[j].some(r => rectIntersects(n, r)));
  for (let i = 0; i < grupos.length; i++) {
    for (let j = i + 1; j < grupos.length; j++) {
      if (corta(i, j)) {
        depende[j].push(i);
      } else if (corta(j, i)) {
        depende[i].push(j);
      }
    }
  }
  const pendientes = new Set(grupos.keys()), resultado = [];
  while (pendientes.size) {
    const indices = [...pendientes];
    const k = indices.find(i => depende[i].every(j => !pendientes.has(j))) ?? indices[0];
    resultado.push(grupos[k]);
    pendientes.delete(k);
  }
  return resultado;
}

function separacionComentario(rects, fijos) {
  let dx = 0;
  for (;;) {
    let tope = dx;
    for (const [r, nota] of rects) {
      const movida = correrRect(r, dx);
      for (const [f, original, otraNota, avance] of fijos) {
        if (rectIntersects(movida, f) && (nota || otraNota || ((dx || avance) && !rectIntersects(r, original)))) {
          tope = Math.max(tope, f[0] + f[2] - r[0]);
        }
      }
    }
    if (tope <= dx + 1e-9) {
      return dx;
    }
    dx = tope;
  }
}

function desplazarPorComentarios(M, candidatos, obstaculos) {
  const cajas = new Map(), dxs = new Map(), fijos = [];
  for (const {dueno, rect} of obstaculos.concat(candidatos.map(c => ({dueno: c.ident, rect: c.rect})))) {
    if (!cajas.has(dueno)) {
      cajas.set(dueno, []);
    }
    cajas.get(dueno).push(rect);
  }
  const notas = candidatos.filter(c => c.etapa).map(c => [c.ident, c.rect]);
  const rectsNotas = new Set(notas.map(([, rect]) => rect));
  for (const grupo of columnasComentario(M, cajas, notas)) {
    const rects = [];
    for (const id of grupo) {
      rects.push(...cajas.get(id).map(r => [r, rectsNotas.has(r)]));
    }
    const dx = separacionComentario(rects, fijos);
    if (dx) {
      for (const id of grupo) {
        dxs.set(id, dx);
      }
    }
    for (const [r, nota] of rects) {
      const f = alrededorComentario(r);
      fijos.push([correrRect(f, dx), f, nota, dx]);
    }
  }
  return dxs;
}

function despejarComentario(rect, obstaculos) {
  const ordenados = [...obstaculos].sort((a, b) => a[0] - b[0]);
  for (const caja of ordenados) {
    if (rectIntersects(rect, alrededorComentario(caja))) {
      rect[0] = caja[0] + caja[2] + MARGEN_COMENTARIO;
    }
  }
}

function comentariosAcciones(g, s, notas, cajas, obstaculos) {
  const candidatos = [];
  for (const a of s.actions) {
    if (!Object.prototype.hasOwnProperty.call(notas, a.id) || !cajas.has(a.id)) {
      continue;
    }
    const [x, cy, w] = cajas.get(a.id);
    const item = prepararComentario(g, notas[a.id][1]);
    const rect = [x + w + 10, cy - item.h / 2, item.w, item.h];
    despejarComentario(rect, obstaculos);
    colocarComentario(item, rect[0], cy);
    const cajaTexto = cajaTextoComentario(item.t, rect);
    candidatos.push({ident: s.id, etapa: true, rect: cajaTexto});
    obstaculos.push(cajaTexto);
  }
  return candidatos;
}

function resolverComentarios(candidatos) {
  // P16: un comentario nunca cambia de altura automáticamente.
  for (const c of candidatos) {
    if (!c.etapa) {
      colocarComentario(c.item, c.rect[0], c.rect[1] + c.rect[3] / 2);
    }
  }
}

function comentariosEstaticos(candidatos) {
  return candidatos.map(c => ({ident: c.ident, rect: c.etapa ? c.rect : (c.rectEstatico || c.rect)}));
}

function moverBarra(b, dxs, nodos) {
  const dxB = dxs.get(b.id) || 0;
  const conectados = [...(b.arriba || []), ...(b.abajo || [])].filter(i => nodos.has(i));
  if (conectados.length && conectados.some(i => (dxs.get(i) || 0) !== dxB)) {
    const izq0 = b.x + SX, der0 = izq0 + b.ancho;
    const holguraIzq = Math.max(0, Math.min(...conectados.map(i => nodos.get(i))) - izq0);
    const holguraDer = Math.max(0, der0 - Math.max(...conectados.map(i => nodos.get(i))));
    const nuevaIzq = Math.min(izq0 + dxB, Math.min(...conectados.map(i => nodos.get(i) + (dxs.get(i) || 0))) - holguraIzq);
    const nuevaDer = Math.max(der0 + dxB, Math.max(...conectados.map(i => nodos.get(i) + (dxs.get(i) || 0))) + holguraDer);
    return Object.assign({}, b, {x: nuevaIzq - SX, ancho: nuevaDer - nuevaIzq});
  }
  return dxB ? Object.assign({}, b, {x: b.x + dxB}) : b;
}

function moverElementos(M, dxs, dxParcial = new Map()) {
  const resultado = Object.assign({}, M);
  const nodos = new Map([...M.steps, ...(M.macros || []), ...M.transitions].map(n => [n.id, n.x + SX]));
  for (const clave of ["steps", "macros", "transitions", "bars", "annotations"]) {
    if (M[clave]) {
      resultado[clave] = M[clave].map(n => {
        if (clave === "bars") {
          return moverBarra(n, dxs, nodos);
        }
        const dx = dxs.get(n.id);
        return dx ? Object.assign({}, n, {x: n.x + dx}) : n;
      });
    }
  }
  if (M.draftActions) {
    resultado.draftActions = M.draftActions.map(a => {
      if (a.etapa) {
        return a;
      }
      const dx = dxs.get(a.grupo || a.id) || dxParcial.get(a.partial) || 0;
      return dx ? Object.assign({}, a, {x: a.x + dx}) : a;
    });
  }
  resultado.links = (M.links || []).map(e => moverEnlace(e, dxs, resultado));
  return resultado;
}

function trasladarEnlaceRigido(e, dx) {
  const nuevo = Object.assign({}, e, {pts: e.pts.map(p => [p[0] + dx, p[1]])});
  if (e.routePts) {
    nuevo.routePts = e.routePts.map(p => [p[0] + dx, p[1]]);
  }
  if (e.arrows) {
    nuevo.arrows = e.arrows.map(a => Object.assign({}, a, {
      pos: a.pos ? [a.pos[0] + dx, a.pos[1]] : a.pos,
      pts: (a.pts || []).map(p => [p[0] + dx, p[1]]),
    }));
  }
  return nuevo;
}

function moverEnlace(e, dxs, M) {
  let paso = dxs.get(e.sid) || 0, transicion = dxs.get(e.tid) || 0;
  let sale = e.rol === "pre";
  if (e.simul && !e.orient) {
    transicion = paso;
  }
  if (e.rol === "barra") {
    const barra = (M.bars || []).find(b => b.id === e.tid);
    if (barra) {
      sale = barra.arriba.includes(e.sid);
      const [x] = e.pts[sale ? 0 : e.pts.length - 1];
      const [ancla] = e.pts[sale ? e.pts.length - 1 : 0];
      const izq = barra.x + SX;
      transicion = Math.min(izq + barra.ancho, Math.max(izq, x + paso)) - ancla;
    }
  }
  if (!paso && !transicion) {
    return e;
  }
  const [ini, fin] = sale ? [paso, transicion] : [transicion, paso];
  if (ini === fin) {
    return trasladarEnlaceRigido(e, ini);
  }
  const puntos = e.pts.map(p => [...p]), n = puntos.length;
  const x0 = puntos[0][0], x1 = puntos[n - 1][0];
  let i = 0, j = n - 1;
  while (i < n && puntos[i][0] === x0) {
    i++;
  }
  while (j >= 0 && puntos[j][0] === x1) {
    j--;
  }
  if (i === n && ini !== fin) {
    const y0 = puntos[0][1], y1 = puntos[n - 1][1], a = x0 + ini, b = x1 + fin;
    const medio = n === 4 ? puntos[1][1] : (y0 + y1) / 2;
    return Object.assign({}, e, {pts: [[a, y0], [a, medio], [b, medio], [b, y1]], repuntar: true});
  }
  for (let k = 0; k < n; k++) {
    puntos[k][0] += k < i ? ini : k > j ? fin : 0;
  }
  return Object.assign({}, e, {pts: puntos, repuntar: true});
}

function segmentoTocaCaja(a, b, r) {
  const x0 = r[0], y0 = r[1], x1 = r[0] + r[2], y1 = r[1] + r[3];
  if (a[0] === b[0]) {
    return x0 < a[0] && a[0] < x1 && Math.max(Math.min(a[1], b[1]), y0) < Math.min(Math.max(a[1], b[1]), y1);
  }
  return y0 < a[1] && a[1] < y1 && Math.max(Math.min(a[0], b[0]), x0) < Math.min(Math.max(a[0], b[0]), x1);
}

function reencaminarRetornos(M, pertenencia, obstaculos) {
  const izqPorParcial = new Map();
  for (const n of [...M.steps, ...(M.macros || []), ...M.transitions]) {
    const pid = n.partial;
    if (!pid || pid === "g") {
      continue;
    }
    const x = n.x + SX;
    izqPorParcial.set(pid, izqPorParcial.has(pid) ? Math.min(izqPorParcial.get(pid), x) : x);
  }
  const estilos = M.linkStyles || {};
  const compartidos = new Set();
  for (const e of M.links || []) {
    if (e.compartidoCon && e.compartidoCon.length) {
      compartidos.add(e.id);
      for (const id of e.compartidoCon) {
        compartidos.add(id);
      }
    }
  }
  let cambio = false;
  const links = (M.links || []).map(e => {
    if (!e.arriba || e.orient || !e.pts || e.pts.length < 6 || compartidos.has(e.id)) {
      return e;
    }
    const rutaManual = estilos[e.id] && estilos[e.id].route && estilos[e.id].route.laneX != null;
    if (rutaManual) {
      return e;
    }
    const p0 = e.pts[0], pFin = e.pts[e.pts.length - 1], laneX = e.pts[2][0];
    if (p0[0] > pFin[0] + 30 || laneX !== e.pts[3][0] || laneX <= Math.max(p0[0], pFin[0])) {
      return e;
    }
    const pid = pertenencia[e.tid];
    if (!pid || pid === "g" || !izqPorParcial.has(pid)) {
      return e;
    }
    const laneIzq = izqPorParcial.get(pid) - 70;
    const yExit = p0[1] + 24, yEntry = pFin[1] - 16;
    const pts = [p0, [p0[0], yExit], [laneIzq, yExit], [laneIzq, yEntry], [pFin[0], yEntry], pFin];
    const propios = obstaculos.filter(o => pertenencia[o.dueno] === pid && o.dueno !== e.sid && o.dueno !== e.tid);
    const choca = pts.slice(1).some((b, idx) => propios.some(o => segmentoTocaCaja(pts[idx], b, o.rect)));
    if (choca) {
      return e;
    }
    cambio = true;
    const fy = (yExit + yEntry) / 2;
    const arrows = (e.arrows || []).map(a => Object.assign({}, a, {
      segment: 2, ratio: 0.5, pos: [laneIzq, fy],
      pts: [[laneIzq, fy - 6], [laneIzq + 5, fy + 5], [laneIzq - 5, fy + 5]],
    }));
    return Object.assign({}, e, {pts, routePts: pts, arrows, repuntar: false});
  });
  return cambio ? Object.assign({}, M, {links}) : M;
}

function arcoReserva(a, b, [x, y, w, h]) {
  const d = x + w, f = y + h, perimetro = 2 * (w + h);
  const esquinas = [[0, [x, y]], [w, [d, y]], [w + h, [d, f]], [2 * w + h, [x, f]]];
  const mod = t => ((t % perimetro) + perimetro) % perimetro;
  const abscisa = ([px, py]) => {
    if (py === y) {
      return px - x;
    }
    if (px === d) {
      return w + py - y;
    }
    return py === f ? w + h + d - px : perimetro - (py - y);
  };
  const u = abscisa(a), v = abscisa(b), giro = mod(v - u);
  const vertical = (a[1] === y && b[1] === f) || (a[1] === f && b[1] === y);
  const inverso = vertical ? a[1] === f : giro > perimetro / 2;
  const pasos = esquinas.map(([t, p]) => [mod(t - (inverso ? v : u)), p])
    .filter(([k]) => k > 0 && k < (inverso ? mod(u - v) : giro)).sort((c, z) => c[0] - z[0]).map(([, p]) => p);
  return [...(inverso ? pasos.reverse() : pasos), b];
}

function rodearReserva(pts, r) {
  const [x, y, w, h] = r, d = x + w, f = y + h;
  if (!pts.some(p => p[0] > x) || !pts.some(p => p[0] < d) ||
      !pts.some(p => p[1] > y) || !pts.some(p => p[1] < f)) {
    return pts;
  }
  const interior = ([px, py]) => x < px && px < d && y < py && py < f;
  if (interior(pts[0]) || interior(pts[pts.length - 1])) {
    return pts;
  }
  pts = apartarVertical(pts, r);
  const cortados = [pts[0]], salida = [pts[0]];
  for (let i = 1; i < pts.length; i++) {
    const a = pts[i - 1], b = pts[i], eje = +(a[0] === b[0]);
    const lo = Math.min(a[eje], b[eje]), hi = Math.max(a[eje], b[eje]);
    const cortes = (eje ? [y, f] : [x, d]).filter(v => lo < v && v < hi);
    if (a[eje] > b[eje]) {
      cortes.reverse();
    }
    cortados.push(...cortes.map(v => eje ? [a[0], v] : [v, a[1]]), b);
  }
  let entrada = null, cambiado = false;
  for (let i = 1; i < cortados.length; i++) {
    const a = cortados[i - 1], b = cortados[i];
    if (interior([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2])) {
      if (!entrada) {
        entrada = a;
      }
      cambiado = true;
    } else {
      if (entrada) {
        salida.push(...arcoReserva(entrada, a, r));
      }
      entrada = null;
      salida.push(b);
    }
  }
  if (entrada) {
    salida.push(...arcoReserva(entrada, pts[pts.length - 1], r));
  }
  return cambiado ? salida : pts;
}

function apartarVertical(pts, [x, y, w, h]) {
  let ajustados = pts;
  for (let i = 1; i < pts.length - 2; i++) {
    const [px, py] = ajustados[i], [qx, qy] = ajustados[i + 1];
    if (px !== qx || px <= x || px >= x + w || Math.min(py, qy) > y || Math.max(py, qy) < y + h) {
      continue;
    }
    if (ajustados[i - 1][1] === py && ajustados[i + 2][1] === qy) {
      ajustados = ajustados.slice();
      ajustados.splice(i, 2, [x + w, py], [x + w, qy]);
    }
  }
  return ajustados;
}

function flechaSobreEnlace(a, pts) {
  let mejor = null;
  for (let i = 1; i < pts.length; i++) {
    const [x, y] = pts[i - 1], [bx, by] = pts[i], dx = bx - x, dy = by - y;
    const largo = Math.hypot(dx, dy);
    if (!largo) {
      continue;
    }
    const ux = dx / largo, uy = dy / largo;
    const k = Math.max(0, Math.min(largo, (a.pos[0] - x) * ux + (a.pos[1] - y) * uy));
    const px = x + ux * k, py = y + uy * k, distancia = Math.hypot(px - a.pos[0], py - a.pos[1]);
    if (!mejor || distancia < mejor.distancia) {
      mejor = {px, py, ux, uy, distancia};
    }
  }
  if (!mejor) {
    return a.pts;
  }
  const {px, py, ux, uy} = mejor;
  return [[px + 6 * ux, py + 6 * uy], [px - 5 * ux - 5 * uy, py - 5 * uy + 5 * ux],
    [px - 5 * ux + 5 * uy, py - 5 * uy - 5 * ux]];
}

function nameOf(M, id) { return ((M && M.names) || {})[id] ?? id; }

// Estado de los temporizadores de una expresión (Vista.state().temporal): el tiempo transcurrido «0,50 s» mientras cuenta
// y «3,00 s ✓» al vencer, en una cápsula azul 6 px por encima de la duración del temporizador (la nth-ésima aparición
// de su «token» en el texto `tx`, escrito con los segmentos `segs`; si no se encuentra, encima de todo el texto) y de su
// barra si está negada. `y` es la línea base del texto. Devuelve las cajas de las cápsulas dibujadas.
function timerText(parent, tx, segs, y, ref, S) {
  const size = parseFloat(getComputedStyle(tx).fontSize);
  return Object.values(S.temporal || {}).filter(t => t.expr === ref && t.shown).map(t => {
    const sitios = (segs || []).map((s, i) => s.t === t.token ? i : -1).filter(i => i >= 0);
    const i = sitios[t.nth || 0];
    const caja = i === undefined ? tx.getBBox() : tx.children[i].getBBox();
    const tramo = i === undefined ? (segs || []) : [segs[i]];
    const niveles = tramo.reduce((m, s) => Math.max(m, nivelesNegado(s)), 0);
    const off = !!t.off;
    const ancla = caja.x + (off ? caja.width : 0);
    const grupo = el("g", {class: `timer-state ${t.estado === "contando" ? "run" : "done"}`}, parent);
    return capsula(grupo, ancla, y - ascenso(size), t.shown, niveles, off);
  });
}

function nivelesNegado(seg) {
  return (Array.isArray(seg.neg) && seg.neg.length) || (seg.o ? 1 : 0);
}

function capsula(grupo, ancla, techo, valor, niveles, off = false, ocupados = []) {
  const extraNeg = niveles ? 3 + (niveles - 1) * PASO_NEGADO : 0;
  const h = 16;
  const y = techo - extraNeg - 6 - h;
  const pill = el("rect", {x: ancla, y, width: 0, height: h, rx: h / 2, ry: h / 2, class: "timer-pill"}, grupo);
  const texto = txt(grupo, ancla, y + h / 2 + 3.5, valor, {"text-anchor": off ? "end" : "start", class: "timer"});
  const w = texto.getComputedTextLength() + 10;
  let x = off ? ancla + 5 - w : ancla - 5;
  const margen = 4;
  [...ocupados].sort((a, b) => a[0] - b[0]).forEach(obs => {
    if (rectIntersects([x - margen, y, w + 2 * margen, h], obs)) x = obs[0] + obs[2] + margen;
  });
  pill.setAttribute("x", x);
  pill.setAttribute("width", w);
  texto.setAttribute("x", off ? x + w - 5 : x + 5);
  return [x, y, w, h];
}

function capsulasNumericas(g, tc, yc, t, M, S, temporales) {
  const lecturas = S.variableReadouts;
  if (!lecturas || !t.numericVars || !t.cond) return [];
  const valores = new Map(t.numericVars.map(id => [nameOf(M, id), lecturas[id]]));
  const ocupados = [...temporales], numericas = [];
  t.cond.forEach((seg, i) => {
    const valor = valores.get(seg.t);
    if (valor == null) return;
    valores.delete(seg.t);
    const grupo = el("g", {class: "timer-state run value-state"}, g);
    const ancla = extremo(tc.children[i], false);
    const rect = capsula(grupo, ancla, yc - ascenso(14), valor, nivelesNegado(seg), false, ocupados);
    numericas.push(rect);
    ocupados.push(rect);
  });
  return numericas;
}

function lecturasAcciones(M, S) {
  const valores = S.values || {};
  return new Map(Object.entries(S.variableReadouts || {})
    .filter(([id]) => Object.prototype.hasOwnProperty.call(valores, id) && typeof valores[id] !== "boolean")
    .map(([id, texto]) => [nameOf(M, id), texto]));
}

function capsulasAccion(g, label, a, ax, cy, ancho, lecturas) {
  if (a.borrador || !lecturas || !lecturas.size) return;
  const vistas = new Set();
  a.text.forEach((seg, i) => {
    const destino = i === 0 && a.kind === "stored";
    const nombre = destino ? seg.t.split(":=", 1)[0].replace(/\s+$/, "") : seg.t;
    if (!lecturas.has(nombre) || vistas.has(nombre)) return;
    vistas.add(nombre);
    const fragmento = label.children[i];
    const inicio = extremo(fragmento, false);
    const fin = destino && label.getSubStringLength
      ? inicio + label.getSubStringLength(0, nombre.length)
      : inicio + (extremo(fragmento, true) - inicio) * nombre.length / seg.t.length;
    const centro = (inicio + fin) / 2;
    const grupo = el("g", {class: "timer-state run value-state"}, g);
    const base = cy - 10;
    const fondo = el("rect", {class: "timer-pill"}, grupo);
    const texto = txt(grupo, centro, base, lecturas.get(nombre), {
      class: "variable-value", "text-anchor": "middle",
    });
    const mitad = texto.getComputedTextLength() / 2;
    const relleno = Math.max(0, Math.min(5, centro - ax - mitad - 1, ax + ancho - centro - mitad - 1));
    const alto = 10;
    fondo.setAttribute("x", centro - mitad - relleno);
    fondo.setAttribute("y", base - 8);
    fondo.setAttribute("width", 2 * (mitad + relleno));
    fondo.setAttribute("height", alto);
    fondo.setAttribute("rx", alto / 2);
  });
}

// M: modelo de la vista (etapas, macroetapas, transiciones, acciones, parciales); S: estado observado del motor;
// opciones.dependencias (apagada por defecto, como `dependencias` de escritorio/diagrama.py): dibuja los trazos discontinuos
// que unen una macroetapa con su expansión y una encapsulante con sus recintos. No cambia nada más del dibujo.
function coloresElementos(M,S) {
  const activos = new Set(S.blocked ? [] : S.situation || []), roles={};
  Object.entries(S.macros || {}).forEach(([k,v])=>{if(v) activos.add(k);});
  activos.forEach(k=>roles[k]="active");
  M.transitions.forEach(t=>{const ob=(S.transitions||{})[t.id]||{};if(ob.fireable||(ob.validated&&(ob.receptivity||(S.truth||{})[t.conditionRef]===true)))roles[t.id]="active";});
  (S.lastCleared||[]).forEach(k=>roles[k]="history");
  const tids=new Set(M.transitions.map(t=>t.id));
  (M.bars||[]).forEach(b=>{
    const vecinos=[...b.arriba,...b.abajo], ts=vecinos.filter(k=>tids.has(k));
    const colores=(ts.length ? ts : vecinos).map(k=>roles[k]);
    if(colores.includes("active")||colores.includes("history")) roles[b.id]=colores.includes("active")?"active":"history";
  });
  (M.partials||[]).forEach(p=>{
    if(activos.has(p.ownerStep)||[...M.steps,...M.macros||[]].some(e=>e.partial===p.id&&activos.has(e.id)))roles[p.id]="active";
  });
  return roles;
}

function prioridadColorEnlace(rol) {
  return rol === "active" ? 2 : rol === "history" ? 1 : 0;
}

function colorEnlace(M, roles, e) {
  if(e.rol==="pre") return roles[e.tid] || roles[e.sid] || "";
  if(e.rol==="barra") {
    const b=M.bars.find(b=>b.id===e.tid);
    return (b.arriba.includes(e.sid) ? roles[e.sid] : roles[e.tid]) || "";
  }
  return roles[e.tid] || "";
}

function drawDiagram(svg, M, S, opciones = {}) {
  dibujarDiagrama(svg, M, S, opciones, 0);
}

function dibujarDiagrama(svg, M, S, opciones, fase) {
  parcialDeDibujo = null;
  const pertenencia = {};
  [...(M.steps||[]),...(M.transitions||[]),...(M.macros||[])].forEach(x=>{pertenencia[x.id]=x.partial || "g";});
  (M.bars||[]).forEach(b=>{
    const partes=[...new Set([...(b.arriba||[]),...(b.abajo||[])].map(i=>pertenencia[i]).filter(Boolean))];
    pertenencia[b.id]=partes.length===1 ? partes[0] : (partes.length ? null : "g");
  });
  const dependencias = !!opciones.dependencias;
  svg.innerHTML = "";
  svg.setAttribute("viewBox", "0 0 640 600");
  const pos = {};
  M.steps.forEach(s => pos[s.id] = {x:s.x+SX, y:s.y});
  (M.macros || []).forEach(m => pos[m.id] = {x:m.x+SX, y:m.y});
  const situation = new Set(S.situation || []), virtual = new Set(S.virtual || []);
  const unstable = new Set(S.unstable || []);
  const cleared = new Set(S.lastCleared || []);
  const blk = S.blocked, reached = new Set(blk ? blk.reached : []);
  const frames = el("g", {}, svg), annotations = el("g", {}, svg), links = el("g", {}, svg), bars = el("g", {}, svg), steps = el("g", {}, svg);
  const obstaculosCom = [], candidatosCom = [];
  (M.annotations || []).forEach(n => {
    const x=n.x+SX, y=n.y, w=n.width, h=n.height;
    obstaculosCom.push({dueno: n.id, rect: [x, y, w, h]});
    if(n.kind === "image") {
      el("image",{x,y,width:w,height:h,href:n.data,preserveAspectRatio:"xMidYMid meet"},annotations);
    } else if(n.kind === "text") {
      const box=el("foreignObject",{x,y,width:w,height:h},annotations);
      const text=document.createElementNS("http://www.w3.org/1999/xhtml","div");
      text.setAttribute("style",`white-space:pre-wrap;overflow-wrap:anywhere;overflow:hidden;box-sizing:border-box;padding:4px;width:100%;height:100%;font-family:${n.font||"Arial"};font-size:${n.size||18}px;color:${n.color||"#172e4d"}`);
      text.textContent=n.text||"";box.appendChild(text);
    }
  });
  const roles = coloresElementos(M,S);
  const geo = {trans: {}, acc: {}};  // lo que ocupa cada transición (con sus textos) y las acciones de cada etapa: lo piden los marcos
  const notasAcciones = M.actionComments || {};
  const etapasConNotaAccion = new Set(Object.values(notasAcciones).map(([sid]) => sid));
  const hayComentariosEtapa = etapasConNotaAccion.size > 0 || M.steps.some(s => s.comment);
  const barrasExplicitas = M.bars || [];
  const talloCubierto = (t, arriba) => barrasExplicitas.some(b => {
    if (!(arriba ? b.abajo : b.arriba)?.includes(t.id) || t.x < b.x || t.x > b.x + b.ancho) {
      return false;
    }
    const borde = arriba ? b.y + (b.kind === "Y" ? BARRA_GROSOR : 0) : b.y;
    const distancia = arriba ? t.y - borde : borde - t.y;
    return distancia >= 0 && distancia < TALLO_T;
  });
  M.transitions.forEach(t => {
    parcialDeDibujo = t.partial;
    const tx = t.x + SX, ty = t.y, ob = (S.transitions||{})[t.id] || {}, rol = roles[t.id] || "";
    const pre = (t.preDib || t.pre).map(p => pos[p]), post = (t.postDib || t.post).map(p => pos[p]);
    const giro = orientacion(t), horizontal = giro === "derecha" || giro === "izquierda";
    if (giro !== "abajo") {  // evolución girada: lo mismo que abajo, sobre el eje de la evolución (grafcet/routing.py: punto_t)
      const [dx, dy] = SENTIDO[giro], [nx, ny] = NORMAL[giro];
      const P = (u, v = 0) => [tx + dx * u + nx * v, ty + dy * u + ny * v];
      const trazo = (a, b) => el("path", {d:`M${a[0]},${a[1]} L${b[0]},${b[1]}`, class:"link " + rol}, links);
      [[-1, pre, t.simulPre || pre.length > 1], [1, post, t.simulPost]].forEach(([signo, otros, hay]) => {
        if (!hay) return;
        const vs = [...otros.map(q => (q.x - tx) * nx + (q.y - ty) * ny), 0], lo = Math.min(...vs) - 8, hi = Math.max(...vs) + 8;
        const u1 = signo * SIMUL, u2 = signo * (SIMUL + BARRA_GROSOR);
        const a = P(u1 + signo, lo), b = P(u2 - signo, hi);
        el("rect", {x:Math.min(a[0], b[0]), y:Math.min(a[1], b[1]), width:Math.abs(b[0] - a[0]), height:Math.abs(b[1] - a[1]), class:"sync-gap"}, bars);
        [u1, u2].forEach(u => { const q = P(u, lo), r = P(u, hi);
          el("line", {x1:q[0], y1:q[1], x2:r[0], y2:r[1], class:"dbl " + rol}, bars); });
        trazo(P(u1), [tx, ty]);
      });
      if (!pre.length) trazo(P(-TALLO_T), [tx, ty]);
      if (!post.length) trazo([tx, ty], P(TALLO_T));
    }
    if (giro === "abajo" && t.simulPre) {
      const xs = [...pre.map(p=>p.x), tx], yy = ty - simulD(giro, ty, pre, -1);
      el("rect", {x:Math.min(...xs)-8,y:yy-BARRA_GROSOR+1,width:Math.max(...xs)-Math.min(...xs)+16,height:BARRA_GROSOR-2,class:"sync-gap"}, bars);
      [yy, yy-BARRA_GROSOR].forEach(y => el("line", {x1:Math.min(...xs)-8, x2:Math.max(...xs)+8, y1:y, y2:y, class:"dbl " + rol}, bars));
      el("path", {d:`M${tx},${yy} V${ty}`, class:"link " + rol}, links);
    }
    if (giro === "abajo" && t.simulPost) {
      const xs = [...post.map(p=>p.x), tx], yy = ty + simulD(giro, ty, post, 1);
      el("rect", {x:Math.min(...xs)-8,y:yy+1,width:Math.max(...xs)-Math.min(...xs)+16,height:BARRA_GROSOR-2,class:"sync-gap"}, bars);
      [yy, yy+BARRA_GROSOR].forEach(y => el("line", {x1:Math.min(...xs)-8, x2:Math.max(...xs)+8, y1:y, y2:y, class:"dbl " + rol}, bars));
      el("path", {d:`M${tx},${ty} V${yy}`, class:"link " + rol}, links);
    }
    if (giro === "abajo" && !pre.length && !talloCubierto(t, true)) {
      el("path", {d:`M${tx},${ty-TALLO_T} V${ty}`, class:"link " + rol}, links);
    }
    if (giro === "abajo" && !post.length && !talloCubierto(t, false)) {
      el("path", {d:`M${tx},${ty} V${ty+TALLO_T}`, class:"link " + rol}, links);
    }
    const cls = ["tr", roles[t.id] || "", ob.validated?"validated":"", ob.fireable?"fireable":"", cleared.has(t.id)?"cleared":"",
                 blk && blk.element === t.id ? "question" : ""].join(" ");
    const g = el("g", {class:cls}, bars);
    el("title", {}, g).textContent = `Transición ${t.label}: validada ${ob.validated?"sí":"no"}, receptividad ${ob.receptivity?"verdadera":"falsa"}` +
      (ob.forced ? "; su parcial está forzado y no evoluciona" : "");
    // Con el trazo vertical (evolución horizontal), la designación va debajo y la receptividad encima, horizontales y centradas
    el("line", horizontal ? {x1:tx, x2:tx, y1:ty-TB, y2:ty+TB, class:"bar"} : {x1:tx-TB, x2:tx+TB, y1:ty, y2:ty, class:"bar"}, g);
    const yc = horizontal ? ty - TB - 9 : ty + 5;
    const tl = t.showLabel !== false ? (horizontal ? txt(g, tx, ty+TB+19, `(${t.label})`, {"text-anchor":"middle", class:"tdes"})
                                                   : txt(g, tx-TB-6, ty+5, `(${t.label})`, {"text-anchor":"end", class:"tdes"})) : null;
    const tc = horizontal ? segText(g, tx, yc, t.cond, "tcond", "middle", S.truth || {})
                          : segText(g, tx+TB+8, yc, t.cond, "tcond", "start", S.truth || {});
    const wl = tl ? tl.getComputedTextLength() : null;
    const wc = t.cond && t.cond.length ? tc.getComputedTextLength() : null;
    geo.trans[t.id] = cajaTransicion(t, tx, ty, pre.filter(q => q), post.filter(q => q), wl, wc);
    const temporales = timerText(g, tc, t.cond, yc, t.conditionRef, S);
    const numericas = capsulasNumericas(g, tc, yc, t, M, S, temporales);
    temporales.concat(numericas).forEach(rect => obstaculosCom.push({dueno: t.id, rect, capsula: true}));
    obstaculosCom.push({dueno: t.id, rect: horizontal ? [tx - 2, ty - TB, 4, 2 * TB] : [tx - TB, ty - 2, 2 * TB, 4]});
    if (wl !== null) {
      const rect = horizontal ? [tx - wl / 2, ty + TB + 2, wl, 21] : [tx - TB - 6 - wl, ty - 12, wl, 21];
      obstaculosCom.push({dueno: t.id, rect: hayComentariosEtapa ? cajaTextoComentario(tl, rect) : rect});
    }
    if (wc !== null) {
      const rect = horizontal ? [tx - wc / 2, ty - TB - 26, wc, 21] : [tx + TB + 8, ty - 12, wc, 21];
      obstaculosCom.push({dueno: t.id, rect: hayComentariosEtapa ? cajaTextoComentario(tc, rect) : rect});
    }
    if (t.comment) {  // a la derecha de la receptividad y sus cápsulas
      const x0 = horizontal ? tx + (wc || 0) / 2 : tx + TB + 8 + (wc || 0);
      const derecha = Math.max(...temporales.concat(numericas).map(rect => rect[0] + rect[2]));
      const xcEst = x0 + (wc ? 14 : 0);
      const xc = Math.max(xcEst, derecha + 8);
      const yc0 = horizontal ? yc - 5 : ty;
      const item = prepararComentario(g, t.comment);
      candidatosCom.push({
        ident: t.id, item: item,
        rect: [xc, yc0 - item.h / 2, item.w, item.h],
        rectEstatico: [xcEst, yc0 - item.h / 2, item.w, item.h],
      });
    }
  });
  (M.bars || []).forEach(b => {
    parcialDeDibujo = pertenencia[b.id];
    const x = b.x + SX, rol = roles[b.id] || "";
    if(b.kind === "Y") el("rect", {x,y:b.y+1,width:b.ancho,height:BARRA_GROSOR-2,class:"sync-gap"}, bars);
    [0, ...(b.kind === "Y" ? [BARRA_GROSOR] : [])].forEach(dy => el("line", {x1:x, x2:x+b.ancho, y1:b.y+dy, y2:b.y+dy, class:"dbl " + rol}, bars));
    obstaculosCom.push({dueno: b.id, rect: [x, b.y, b.ancho, Math.max(b.kind === "Y" ? BARRA_GROSOR : 0, 4)]});
  });
  const lecturas = lecturasAcciones(M, S);
  M.steps.forEach(s => {
    parcialDeDibujo = s.partial || "g";
    const p = pos[s.id], stale = !!blk && situation.has(s.id), act = !blk && situation.has(s.id);
    const cand = !!blk && reached.has(s.id) && !stale, vir = virtual.has(s.id) && !act;
    const uns = !vir && !act && !stale && !cand && unstable.has(s.id);
    const g = el("g", {class:`step ${act?"active":""} ${vir||uns?"virtual":""} ${stale?"stale":""} ${cand?"cand":""}`}, steps);
    const kind = {enclosing:" (encapsulante)", entry:" (entrada de la expansión)", exit:" (salida de la expansión)"}[s.kind] || "";
    el("title", {}, g).textContent = `Etapa ${s.label}${s.initial?" (inicial)":""}${kind}${s.partial?` · parcial ${nameOf(M, s.partial)}`:""}` +
      `${s.activation?" · enlace de activación":""}: ` +
      (stale ? "último estado estable conservado" : cand ? "alcanzada antes del punto en cuestión, sin confirmar" :
       act ? "activa" : vir ? "inestable (en recorrido)" : uns ? "fue inestable en el último instante" : "inactiva");
    el("rect", {x:p.x-H, y:p.y-H, width:2*H, height:2*H, class:"outer"}, g);
    if (s.initial) el("rect", {x:p.x-H+4, y:p.y-H+4, width:2*H-8, height:2*H-8, fill:"none"}, g);
    if (s.kind === "enclosing") {  // encapsulante (P43-01, P44-01): esquinas cortadas en diagonal; si es inicial, las del cuadrado interior
      const h = s.initial ? H - 4 : H, c = Math.round(0.22 * 2 * h);
      const x0 = p.x - h, x1 = p.x + h, y0 = p.y - h, y1 = p.y + h;
      el("path", {d:`M${x0+c},${y0} L${x0},${y0+c} M${x1-c},${y0} L${x1},${y0+c} M${x0},${y1-c} L${x0+c},${y1} M${x1},${y1-c} L${x1-c},${y1}`,
                  class:"hmark"}, g);
    }
    txt(g, p.x, p.y+3, s.label, {"text-anchor":"middle"});
    if (s.activation) txt(g, p.x-H-5, p.y+5, "*", {"text-anchor":"end", class:"amark-act"});
    if (act) el("circle", {cx:p.x, cy:p.y+12, r:3.5, class:"token"}, g);
    if (vir) txt(g, p.x, p.y+H+13, "inestable", {"text-anchor":"middle", class:"tag vtag"});
    if (uns) txt(g, p.x, p.y+H+13, "fue inestable", {"text-anchor":"middle", class:"tag vtag"});
    if (stale) txt(g, p.x, p.y+H+13, "último estable", {"text-anchor":"middle", class:"tag stag"});
    if (cand) txt(g, p.x, p.y+H+13, "alcanzada, sin confirmar", {"text-anchor":"middle", class:"tag ctag"});
    obstaculosCom.push({dueno: s.id, rect: [p.x - H, p.y - H, 2 * H, 2 * H]});
    const cajasAcciones = etapasConNotaAccion.has(s.id) ? new Map() : null;
    const inicio = obstaculosCom.length;
    const xr = drawActions(g, Object.assign({id:s.id},p), s.actions, S, s.actionLayout, geo.acc[s.id] = [], obstaculosCom,
      lecturas, cajasAcciones);
    const notas = cajasAcciones
      ? comentariosAcciones(g, s, notasAcciones, cajasAcciones, obstaculosCom.slice(inicio).map(o => o.rect))
      : [];
    if (s.comment) {
      const xc = (xr ?? p.x + H) + 10;
      const item = prepararComentario(g, s.comment);
      const posicion = [xc, p.y - item.h / 2, item.w, item.h];
      despejarComentario(posicion, notas.map(n => n.rect));
      colocarComentario(item, posicion[0], p.y);
      const rect = cajaTextoComentario(item.t, posicion);
      candidatosCom.push({ident: s.id, etapa: true, rect});
    }
    candidatosCom.push(...notas);
  });
  (M.macros || []).forEach(m => {  // macroetapa: divisiones horizontales superior e inferior
    parcialDeDibujo = m.partial || "g";
    const p = pos[m.id], act = !!(S.macros || {})[m.id];
    const g = el("g", {class:`step macro ${act?"active":""}`}, steps);
    el("title", {}, g).textContent = `Macroetapa ${nameOf(M, m.id)} (expansión ${nameOf(M, m.expansion)}): ${act ? "activa (alguna etapa de su expansión)" : "inactiva"}`;
    el("rect", {x:p.x-H, y:p.y-H, width:2*H, height:2*H, class:"outer"}, g);
    el("line", {x1:p.x-H, x2:p.x+H, y1:p.y-H+MARK, y2:p.y-H+MARK, class:"hmark"}, g);
    el("line", {x1:p.x-H, x2:p.x+H, y1:p.y+H-MARK, y2:p.y+H-MARK, class:"hmark"}, g);
    txt(g, p.x, p.y+5, nameOf(M, m.id), {"text-anchor":"middle"});
    obstaculosCom.push({dueno: m.id, rect: [p.x - H, p.y - H, 2 * H, 2 * H]});
  });
  if (hayComentariosEtapa && fase === 0) {
    const dxs = desplazarPorComentarios(M, candidatosCom, obstaculosCom);
    if ([...dxs.values()].some(Boolean)) {
      dibujarDiagrama(svg, moverElementos(M, dxs), S, opciones, 1);
      return;
    }
  }
  const comentariosEst = candidatosCom.length ? comentariosEstaticos(candidatosCom) : [];
  const reservas = candidatosCom.filter(c => c.etapa).map(c => rectAdjusted(c.rect, -3, -3, 3, 3));
  if (fase < 2 && (M.partials || []).length >= 2) {
    const obstEstaticos = obstaculosCom.filter(o => !o.capsula);
    const MAct = reencaminarRetornos(M, pertenencia, obstEstaticos);
    geo.com = comentariosEst;
    geo.enlaces = rutasEnlaces(MAct, pos, reservas);
    const cajas = cajasParciales(MAct, pos, geo);
    const {dxParcial, dxElems} = separarMarcos(MAct, cajas, pertenencia, obstEstaticos, comentariosEst);
    if (dxParcial.size || MAct !== M) {
      dibujarDiagrama(svg, moverElementos(MAct, dxElems, dxParcial), S, opciones, 2);
      return;
    }
  }
  if (candidatosCom.length) {
    resolverComentarios(candidatosCom);
  }
  geo.com = comentariosEst;
  geo.enlaces = dibujarEnlaces(links, M, pos, pertenencia, roles, reservas);
  drawFrames(frames, M, pos, dependencias, geo, roles);  // (al final, con todo medido; el grupo de los marcos va el primero: queda debajo)
  parcialDeDibujo = null;
  if (opciones.parcial) {
    let fuera = 0;
    svg.querySelectorAll('[data-parcial]').forEach(e => {
      if (e.getAttribute('data-parcial') !== opciones.parcial) {
        if (opciones.filtro === 'ocultar') e.style.display = 'none'; else e.style.opacity = '0.18';
        fuera++;
      }
    });
    const r = svg.getBBox();
    txt(svg,r.x,r.y-10,`Filtro de parcial: ${nameOf(M,opciones.parcial)} · ${opciones.filtro === 'ocultar' ? 'otros elementos ocultos' : 'resto atenuado'} · se simula todo el GRAFCET`,{class:'aviso-filtro'});
  }
  const b = svg.getBBox();
  svg.setAttribute("viewBox", `${b.x-14} ${b.y-14} ${b.width+28} ${b.height+28}`);
}

function rutasEnlaces(M, pos, reservas) {
  const transiciones = new Map(M.transitions.map(t => [t.id, t]));
  return (M.links || []).map(e => {
    const base = puntosEnlace(e, transiciones, pos);
    return {rol: e.rol, sid: e.sid, tid: e.tid, pts: reservas.reduce(rodearReserva, base)};
  });
}

function dibujarEnlaces(links, M, pos, pertenencia, roles, reservas) {
  const transiciones = new Map(M.transitions.map(t => [t.id, t]));
  const dibujados = [];
  const preparados = [];
  for (const e of M.links || []) {
    const rol = colorEnlace(M, roles, e);
    const base = puntosEnlace(e, transiciones, pos);
    const puntos = reservas.reduce(rodearReserva, base);
    dibujados.push({rol: e.rol, sid: e.sid, tid: e.tid, pts: puntos});
    preparados.push({e, rol, base, puntos});
  }
  const path = pts => pts.map((p, i) => `${i ? "L" : "M"}${p[0]},${p[1]}`).join(" ");
  const ordenados = preparados
    .map((item, idx) => ({item, idx}))
    .sort((a, b) => prioridadColorEnlace(a.item.rol) - prioridadColorEnlace(b.item.rol) || a.idx - b.idx);
  for (const {item} of ordenados) {
    const {e, rol, base, puntos} = item;
    parcialDeDibujo = pertenencia[e.tid || e.sid];
    el("path", {d: path(puntos), class: "link " + rol}, links);
    const compacto = base.length !== e.pts.length;
    for (const a of e.arrows || []) {
      if (compacto && !M.linkStyles?.[e.id]?.arrows?.[a.key]?.visible) {
        continue;
      }
      const vertices = a.pos && (compacto || puntos !== base || e.repuntar) ? flechaSobreEnlace(a, puntos) : a.pts;
      el("path", {d: path(vertices) + " Z", class: "arrow " + rol}, links);
    }
  }
  return dibujados;
}

// Lo que ocupa una transición en el dibujo ([x0, y0, x1, y1]): el trazo (y su tramo recto si no tiene etapa anterior o siguiente),
// su designación a la izquierda (ancho wl), su receptividad a la derecha (ancho wc) y el doble trazo de una simultaneidad
function cajaTransicion(t, tx, ty, pre, post, wl, wc) {
  const giro = orientacion(t);
  if (giro !== "abajo") return cajaTransicionGirada(t, giro, tx, ty, pre, post, wl, wc);
  let r = [tx - TB, ty - (pre.length ? 0 : TALLO_T), tx + TB, ty + (post.length ? 0 : TALLO_T)];
  const unir = (x0, y0, x1, y1) => { r = [Math.min(r[0], x0), Math.min(r[1], y0), Math.max(r[2], x1), Math.max(r[3], y1)]; };
  if (wl !== null) unir(tx - TB - 6 - wl, ty - 12, tx - TB - 6, ty + 9);
  if (wc !== null) unir(tx + TB + 8, ty - 12, tx + TB + 8 + wc, ty + 9);
  if (t.simulPre) { const xs = [...pre.map(q => q.x), tx]; const d = simulD(giro, ty, pre, -1); unir(Math.min(...xs) - 8, ty - d - BARRA_GROSOR, Math.max(...xs) + 8, ty - d); }
  if (t.simulPost) { const xs = [...post.map(q => q.x), tx]; const d = simulD(giro, ty, post, 1); unir(Math.min(...xs) - 8, ty + d, Math.max(...xs) + 8, ty + d + BARRA_GROSOR); }
  return r;
}

// La de `cajaTransicion` para una transición girada (grafcet/routing.py: punto_t; escritorio/diagrama.py: _contenido_parciales)
function cajaTransicionGirada(t, giro, tx, ty, pre, post, wl, wc) {
  const [dx, dy] = SENTIDO[giro], [nx, ny] = NORMAL[giro], horizontal = giro === "derecha" || giro === "izquierda";
  const P = (u, v = 0) => [tx + dx * u + nx * v, ty + dy * u + ny * v];
  let r = null;
  const unir = (x0, y0, x1, y1) => { r = r ? [Math.min(r[0], x0), Math.min(r[1], y0), Math.max(r[2], x1), Math.max(r[3], y1)] : [x0, y0, x1, y1]; };
  const punto = q => unir(q[0], q[1], q[0], q[1]);
  [P(0, -TB), P(0, TB), P(pre.length ? 0 : -TALLO_T), P(post.length ? 0 : TALLO_T)].forEach(punto);
  if (wl !== null) horizontal ? unir(tx - wl / 2, ty + TB + 2, tx + wl / 2, ty + TB + 23) : unir(tx - TB - 6 - wl, ty - 12, tx - TB - 6, ty + 9);
  if (wc !== null) horizontal ? unir(tx - wc / 2, ty - TB - 26, tx + wc / 2, ty - TB - 5) : unir(tx + TB + 8, ty - 12, tx + TB + 8 + wc, ty + 9);
  [[-1, pre, t.simulPre || pre.length > 1], [1, post, t.simulPost]].forEach(([signo, otros, hay]) => {
    if (!hay) return;
    const vs = [...otros.map(q => (q.x - tx) * nx + (q.y - ty) * ny), 0];
    [signo * SIMUL, signo * (SIMUL + BARRA_GROSOR)].forEach(u => [Math.min(...vs) - 8, Math.max(...vs) + 8].forEach(v => punto(P(u, v))));
  });
  return r;
}

// Parciales según las figuras de la norma:
// - recinto (P43-02): marco de trazo continuo; arriba, el nombre de la encapsulante y, abajo, el del parcial, los dos a caballo
//   del trazo (el fondo del color del lienzo de `framelabel` lo corta y deja leerlos);
// - parcial (P40-02): marco redondeado con su nombre abajo; un parcial hijo se dibuja dentro de su padre;
// - expansión de macroetapa (P47-03): sin marco; trazos discontinuos de la macroetapa a su entrada y a su salida.
// Esos trazos son las dependencias: solo se dibujan con `dependencias`, y con ellas también los dos que unen una encapsulante
// con las esquinas del lado del marco de cada uno de sus recintos que mira hacia ella (`dependenciasRecinto`).
// El marco rodea todo lo que se dibuja del parcial (`contenidoParciales`) con el margen de siempre, y como mínimo lo de siempre
// alrededor de sus etapas y transiciones: el mismo cálculo que `cajas_parciales` de escritorio/diagrama.py.

// Los dos trazos de dependencia ([[origen], [destino]] cada uno) de una encapsulante centrada en (ox, oy) a su recinto de marco b:
// cada uno llega a una esquina del lado del marco que mira hacia ella (el de la mayor diferencia entre centros; en empate, el
// vertical) y sale de la esquina de la encapsulante más cercana a esa esquina (en una encapsulante cortada, el punto medio de la
// diagonal; en una inicial, la esquina del cuadrado exterior). Igual que `_dependencias_recinto` de escritorio/diagrama.py.
function dependenciasRecinto(b, ox, oy, inicial) {
  const dx = ox - (b.x0 + b.x1) / 2, dy = oy - (b.y0 + b.y1) / 2;
  let destinos;
  if (Math.abs(dy) >= Math.abs(dx)) { const y = dy <= 0 ? b.y0 : b.y1; destinos = [[b.x0, y], [b.x1, y]]; }
  else { const x = dx < 0 ? b.x0 : b.x1; destinos = [[x, b.y0], [x, b.y1]]; }
  const c = inicial ? H : H - Math.round(0.22 * 2 * H) / 2;
  const esquinas = [[-1, -1], [1, -1], [-1, 1], [1, 1]].map(([sx, sy]) => [ox + sx * c, oy + sy * c]);
  const d2 = (e, d) => (e[0] - d[0]) ** 2 + (e[1] - d[1]) ** 2;
  return destinos.map(d => [esquinas.reduce((m, e) => d2(e, d) < d2(m, d) ? e : m), d]);
}

// Por parcial, [x0, y0, x1, y1] de todo lo que se dibuja de él, sin márgenes de marco: sus etapas y macroetapas,
// sus transiciones con sus textos, las acciones y órdenes unidas a sus etapas (con lo que sobresalen sus marcas y
// los trazos que las unen), los recorridos de sus enlaces (también los de retorno y desvíos), las barras que unen
// elementos suyos y el rectángulo final (con MARGEN_COMENTARIO) de cada comentario de etapa y de transición del
// parcial. No cuenta lo que cambia al simular (tiempo de temporizador, etiquetas «inestable»).
function contenidoParciales(M, pos, geo) {
  const out = {}, de = {};
  const anotar = (pid, x0, y0, x1, y1) => {
    if (!pid) return;
    const b = out[pid];
    if (!b) out[pid] = [x0, y0, x1, y1];
    else { b[0] = Math.min(b[0], x0); b[1] = Math.min(b[1], y0); b[2] = Math.max(b[2], x1); b[3] = Math.max(b[3], y1); }
  };
  M.steps.forEach(s => {
    const p = pos[s.id];
    de[s.id] = s.partial;
    anotar(s.partial, p.x - H, p.y - H, p.x + H, p.y + H);
    (geo.acc[s.id] || []).forEach(r => anotar(s.partial, ...r));
  });
  (M.macros || []).forEach(m => { const p = pos[m.id]; de[m.id] = m.partial; anotar(m.partial, p.x - H, p.y - H, p.x + H, p.y + H); });
  M.transitions.forEach(t => { de[t.id] = t.partial; if (geo.trans[t.id]) anotar(t.partial, ...geo.trans[t.id]); });
  (M.links || []).forEach(e => {  // el enlace es del parcial de su transición (el de una barra, del de su elemento)
    const pid = de[e.rol === "barra" ? e.sid : e.tid];
    e.pts.forEach(q => anotar(pid, q[0], q[1], q[0], q[1]));
  });
  (geo.enlaces || []).forEach(e => {
    const pid = de[e.rol === "barra" ? e.sid : e.tid];
    e.pts.forEach(q => anotar(pid, q[0], q[1], q[0], q[1]));
  });
  (M.bars || []).forEach(b => {
    const x = b.x + SX, h = b.kind === "Y" ? BARRA_GROSOR : 0;
    [...b.arriba, ...b.abajo].forEach(i => anotar(de[i], x, b.y, x + b.ancho, b.y + h));
  });
  (geo.com || []).forEach(({ident, rect}) => {
    const m = MARGEN_COMENTARIO;
    anotar(de[ident], rect[0] - m, rect[1] - m, rect[0] + rect[2] + m, rect[1] + rect[3] + m);
  });
  return out;
}

function cajasParciales(M, pos, geo) {
  const parts = M.partials || [];
  const box = {};
  const dibujado = contenidoParciales(M, pos, geo);
  const own = pid => M.steps.filter(s => s.partial === pid).map(s => pos[s.id])
    .concat((M.macros || []).filter(m => m.partial === pid).map(m => pos[m.id]))
    .concat(M.transitions.filter(t => t.partial === pid).map(t => ({x: t.x + SX, y: t.y})));
  function frame(pid) {
    if (box[pid] !== undefined) return box[pid];
    const pts = own(pid);
    let b = pts.length ? {x0: Math.min(...pts.map(p => p.x)) - H - 26, x1: Math.max(...pts.map(p => p.x)) + H + 70,
                          y0: Math.min(...pts.map(p => p.y)) - H - 22, y1: Math.max(...pts.map(p => p.y)) + H + 22} : null;
    if (dibujado[pid]) {  // todo lo que se dibuja de él queda dentro, con margen
      const [x0, y0, x1, y1] = dibujado[pid];
      const e = {x0: x0 - MARGEN_MARCO_X, x1: x1 + MARGEN_MARCO_X, y0: y0 - MARGEN_MARCO_Y, y1: y1 + MARGEN_MARCO_Y};
      b = b ? {x0: Math.min(b.x0, e.x0), x1: Math.max(b.x1, e.x1), y0: Math.min(b.y0, e.y0), y1: Math.max(b.y1, e.y1)} : e;
    }
    parts.filter(c => c.owner === pid && c.kind === "partial").forEach(c => {
      const cb = frame(c.id);
      if (!cb) return;
      const e = {x0: cb.x0 - 12, x1: cb.x1 + 12, y0: cb.y0 - 12, y1: cb.y1 + 16};
      b = b ? {x0: Math.min(b.x0, e.x0), x1: Math.max(b.x1, e.x1), y0: Math.min(b.y0, e.y0), y1: Math.max(b.y1, e.y1)} : e;
    });
    return (box[pid] = b);
  }
  const resultado = {};
  parts.forEach(pt => {
    const b = frame(pt.id);
    if (b) {
      resultado[pt.id] = b;
    }
  });
  return resultado;
}

function padreVisual(parte, porId) {
  if (parte.kind === "partial" && parte.owner && porId.has(parte.owner)) {
    return parte.owner;
  }
  return null;
}

function subarbolVisual(pid, hijos) {
  const nodos = [pid];
  for (const actual of nodos) {
    for (const h of hijos.get(actual) || []) {
      nodos.push(h);
    }
  }
  return nodos;
}

function separarHermanosMarcos(hermanos, cajas, margen) {
  const ordenados = [...hermanos].sort((a, b) =>
    cajas[a].x0 - cajas[b].x0 || cajas[a].y0 - cajas[b].y0 || (a < b ? -1 : a > b ? 1 : 0)
  );
  const colocados = [], dxs = new Map();
  for (const pid of ordenados) {
    const b = cajas[pid];
    const cercanos = colocados.filter(q => q.y0 < b.y1 + margen && b.y0 < q.y1 + margen);
    let dx = 0;
    for (;;) {
      let tope = dx;
      const x0 = b.x0 + dx, x1 = b.x1 + dx;
      for (const q of cercanos) {
        if (x0 < q.x1 + margen && q.x0 < x1 + margen) {
          tope = Math.max(tope, q.x1 + margen - b.x0);
        }
      }
      if (tope <= dx + 1e-9) {
        break;
      }
      dx = tope;
    }
    if (dx) {
      dxs.set(pid, dx);
    }
    colocados.push(dx ? {x0: b.x0 + dx, y0: b.y0, x1: b.x1 + dx, y1: b.y1} : b);
  }
  return dxs;
}

function separarMarcos(M, cajas, pertenencia, obstaculosEstaticos, comentariosEst, margen = MARGEN_SOLAPE) {
  const partes = (M.partials || []).filter(p => cajas[p.id]);
  if (partes.length < 2) {
    return {dxParcial: new Map(), dxElems: new Map()};
  }
  const porId = new Map(partes.map(p => [p.id, p]));
  const hijos = new Map();
  for (const p of partes) {
    const padre = padreVisual(p, porId);
    if (!hijos.has(padre)) {
      hijos.set(padre, []);
    }
    hijos.get(padre).push(p.id);
  }
  const actuales = {};
  for (const pid of porId.keys()) {
    actuales[pid] = Object.assign({}, cajas[pid]);
  }
  const dxParcial = new Map();
  function resolver(padre) {
    const hermanos = hijos.get(padre) || [];
    if (!hermanos.length) {
      return;
    }
    hermanos.forEach(resolver);
    const dxs = separarHermanosMarcos(hermanos, actuales, margen);
    for (const [h, dx] of dxs.entries()) {
      for (const miembro of subarbolVisual(h, hijos)) {
        dxParcial.set(miembro, (dxParcial.get(miembro) || 0) + dx);
        actuales[miembro].x0 += dx;
        actuales[miembro].x1 += dx;
      }
    }
    if (padre !== null && dxs.size) {
      const b = actuales[padre];
      for (const h of hermanos) {
        const cb = actuales[h];
        b.x0 = Math.min(b.x0, cb.x0 - 12);
        b.x1 = Math.max(b.x1, cb.x1 + 12);
        b.y0 = Math.min(b.y0, cb.y0 - 12);
        b.y1 = Math.max(b.y1, cb.y1 + 16);
      }
    }
  }
  resolver(null);
  if (!dxParcial.size) {
    return {dxParcial, dxElems: new Map()};
  }
  const dxElems = new Map();
  for (const [ident, pid] of Object.entries(pertenencia)) {
    if (dxParcial.has(pid)) {
      dxElems.set(ident, dxParcial.get(pid));
    }
  }
  for (const n of M.annotations || []) {
    if (n.partialRef && dxParcial.has(n.partialRef)) {
      dxElems.set(n.id, dxParcial.get(n.partialRef));
    }
  }
  const cajasRaiz = new Map();
  const agregarRaiz = (ident, rect) => {
    if ((pertenencia[ident] || "g") !== "g") {
      return;
    }
    if (!cajasRaiz.has(ident)) {
      cajasRaiz.set(ident, []);
    }
    cajasRaiz.get(ident).push(rect);
  };
  obstaculosEstaticos.forEach(o => agregarRaiz(o.dueno, o.rect));
  comentariosEst.forEach(c => agregarRaiz(c.ident, c.rect));
  if (cajasRaiz.size) {
    const nodos = new Map([...M.steps, ...(M.macros || []), ...M.transitions].map(n => [n.id, n.x + SX]));
    const {bloquesL1, bloquesL2, bloquesL3} = jerarquiaColumnas(M, cajasRaiz.keys(), nodos);
    const movidos = [...dxParcial.entries()].map(([pid, dx]) => [cajas[pid].x0, cajas[pid].y0, cajas[pid].x1 + dx, cajas[pid].y1]);
    for (const l2s of bloquesL3) {
      const grupo = aplanar(l2s, n2 => aplanar(bloquesL2[n2], n1 => bloquesL1[n1]));
      const rects = aplanar(grupo, id => cajasRaiz.get(id) || []);
      if (!rects.length) {
        continue;
      }
      const x0 = Math.min(...rects.map(r => r[0]));
      const y0 = Math.min(...rects.map(r => r[1]));
      const y1 = Math.max(...rects.map(r => r[1] + r[3]));
      let dx = 0;
      for (const [origX0, fy0, fx1, fy1] of movidos) {
        if (x0 >= origX0 && y0 < fy1 + margen && fy0 < y1 + margen && x0 + dx < fx1 + margen) {
          dx = Math.max(dx, fx1 + margen - x0);
        }
      }
      if (dx) {
        grupo.forEach(id => dxElems.set(id, dx));
      }
    }
  }
  return {dxParcial, dxElems};
}

function dependenciaCajas(a, b, superior=true, lado=b.x-a.x) {
  const dx = b.x - a.x, dy = b.y - a.y;
  if (lado === 0) {
    const k = dx || dy ? Math.min(.5, H / Math.max(Math.abs(dx), Math.abs(dy))) : 0;
    return [{x:a.x+dx*k,y:a.y+dy*k},{x:b.x-dx*k,y:b.y-dy*k}];
  }
  const hx = lado > 0 ? H : -H, hy = superior ? -H : H;
  return [{x:a.x+hx,y:a.y+hy},{x:b.x-hx,y:b.y+hy}];
}

function drawFrames(g, M, pos, dependencias, geo, roles={}) {
  const parts = M.partials || [];
  const cajas = cajasParciales(M, pos, geo);
  parts.forEach(pt => {
    parcialDeDibujo = pt.id;
    if (pt.kind === "expansion") {
      const m = (M.macros || []).find(x => x.id === pt.macro);
      if (!dependencias || !m || !pos[m.entry] || !pos[m.exit]) return;
      const mp = pos[m.id], ep = pos[m.entry], sp = pos[m.exit];
      [ep, sp].forEach((p, i) => {
        const [a, b] = dependenciaCajas(mp, p, i === 0, (ep.x + sp.x) / 2 - mp.x);
        el("path", {d: `M${a.x},${a.y} L${b.x},${b.y}`, class:"expline " + (roles[m.id] || "")}, g);
      });
      return;
    }
    const b = cajas[pt.id];
    if (!b) return;
    if (pt.kind === "enclosure") {
      if (dependencias && pos[pt.ownerStep]) {
        const o = pos[pt.ownerStep], dueno = M.steps.find(s => s.id === pt.ownerStep);
        dependenciasRecinto(b, o.x, o.y, !!(dueno && dueno.initial)).forEach(([desde, hasta]) =>
          el("path", {d:`M${desde[0]},${desde[1]} L${hasta[0]},${hasta[1]}`, class:"expline " + (roles[pt.id] || "")}, g));
      }
      el("rect", {x:b.x0, y:b.y0, width:b.x1-b.x0, height:b.y1-b.y0, class:"frame enclosure " + (roles[pt.id] || "")}, g);
      // el nombre de la encapsulante, a la izquierda a caballo del trazo de arriba, y el del recinto, a la izquierda del de abajo: el fondo
      // del color del lienzo de `framelabel` corta el trazo y deja leerlos; igual en escritorio/diagrama.py
      txt(g, b.x0 + 30, b.y0 + 5, nameOf(M, pt.ownerStep), {class:"framelabel " + (roles[pt.id] || "")});
      txt(g, b.x0 + 30, b.y1 + 5, pt.label, {class:"framelabel " + (roles[pt.id] || "")});
    } else {
      el("rect", {x:b.x0, y:b.y0, width:b.x1-b.x0, height:b.y1-b.y0, rx:16, class:"frame " + (roles[pt.id] || "")}, g);
      txt(g, b.x0 + 30, b.y1 + 5, pt.label, {class:"framelabel " + (roles[pt.id] || "")});
    }
  });
}

// Lo que sobresale la marca de una acción por encima y por debajo de su caja (condición, flecha, banderita) y el tiempo
// transcurrido de su temporizador, que va encima de la condición o del evento (a.tmr)
function actionExtra(a) {
  if (a.kind === "continuous" && a.cond) return [20 + (a.tmr ? TMR_EXTRA : 0), 0];
  const [arriba, abajo] = {event:[24, 0], activation:[20, 0], deactivation:[0, 20]}[a.trigger] || [0, 0];
  return [arriba + (a.tmr && a.trigger === "event" ? TMR_EXTRA : 0), abajo];
}

// Una acción con su caja (a la derecha de ax, centrada en cy) y sus marcas. El ancho es el de su texto y, si lleva
// condición o evento encima, el que éstos necesitan para no invadir a la caja vecina; las cajas de una columna miden
// lo mismo (el mayor), por eso se devuelven los rectángulos para ajustarlos al final.
function drawAction(g, ax, cy, a, S, lecturas = new Map()) {
  const on = "activeActions" in S ? S.activeActions.includes(a.id) && !a.borrador : a.kind === "continuous" ? !!(S.outputs && S.outputs[a.target] && S.outputs[a.target].value)
    : a.kind === "force" ? (S.forces || []).some(f => f.order === a.id) : false;
  const ga = el("g", {class:`act ${on?"on":""} ${a.kind === "force" ? "force" : ""}`}, g);
  const rect = el("rect", {x:ax, y:cy-H, height:2*H, width:ACT_MIN}, ga);
  const inner = a.kind === "force" ? el("rect", {x:ax+3, y:cy-H+3, height:2*H-6, width:ACT_MIN-6, class:"inner"}, ga) : null;
  const label = segText(ga, ax + 12, cy + 5, a.text, "atext");
  const valor = (S.variableReadouts || {})[a.target];
  if (a.kind === "stored" && typeof (S.values || {})[a.target] === "boolean" && valor !== undefined) {
    const nombre = a.text[0].t.split(":=", 1)[0].replace(/\s+$/, "");
    const ancho = label.getSubStringLength ? label.getSubStringLength(0, nombre.length)
      : label.children[0].getBBox().width * nombre.length / a.text[0].t.length;
    txt(ga, ax + 12 + ancho / 2, cy - 10, valor, {class: "variable-value", "text-anchor": "middle"});
  }
  let w = Math.max(ACT_MIN, label.getComputedTextLength() + 24);
  const mx = ax + 12, top = cy - H, bottom = cy + H, yBase = top - BASE_CALIFICADOR;
  let marca = null;
  if (a.kind === "continuous" && a.cond) {             // acción condicionada: trazo y condición
    el("line", {x1:mx, x2:mx, y1:top, y2:top-ALTO_TALLO_COND, class:"amark"}, ga);
    const ac = segText(ga, mx+5, yBase, a.cond, "acond", "start", S.truth || {});
    const wAc = ac.getComputedTextLength();
    w = Math.max(w, 12 + 5 + wAc + 8);
    timerText(ga, ac, a.cond, yBase, a.condRef, S);
    marca = [ax + 10, top - ALTO_MASTIL_EVENTO, 7 + wAc + 4, ALTO_MASTIL_EVENTO];
  } else if (a.trigger === "activation") {            // memorizada al activar: flecha hacia arriba
    el("line", {x1:mx, x2:mx, y1:top, y2:top-11, class:"amark"}, ga);
    el("path", {d:`M${mx-5},${top-10} L${mx},${top-19} L${mx+5},${top-10} Z`, class:"ahead"}, ga);
    marca = [ax + 7, top - 20, 10, 20];
  } else if (a.trigger === "deactivation") {          // memorizada al desactivar: flecha hacia abajo
    el("line", {x1:mx, x2:mx, y1:bottom, y2:bottom+11, class:"amark"}, ga);
    el("path", {d:`M${mx-5},${bottom+10} L${mx},${bottom+19} L${mx+5},${bottom+10} Z`, class:"ahead"}, ga);
    marca = [ax + 7, bottom, 10, 20];
  } else if (a.trigger === "event") {                 // memorizada por evento: banderita y evento
    const [yArriba, yMedio, yAbajo] = BANDERA_EVENTO_Y.map(d => top - d);
    el("line", {x1:mx, x2:mx, y1:top, y2:top-ALTO_MASTIL_EVENTO, class:"amark"}, ga);
    el("path", {d:`M${mx},${yArriba} L${mx-ANCHO_BANDERA_EVENTO},${yMedio} L${mx},${yAbajo} Z`, class:"ahead"}, ga);
    const ev = segText(ga, mx+5, yBase, a.event, "acond", "start", S.truth || {});
    const wEv = ev.getComputedTextLength();
    w = Math.max(w, 12 + 5 + wEv + 8);
    timerText(ga, ev, a.event, yBase, a.condRef, S);
    marca = [ax + 3, top - ALTO_MASTIL_EVENTO, 14 + wEv + 4, ALTO_MASTIL_EVENTO];
  }
  const ajustar = ancho => { rect.setAttribute("width", ancho); if (inner) inner.setAttribute("width", ancho - 6); };
  ajustar(w);
  capsulasAccion(ga, label, a, ax, cy, w, lecturas);
  if (g._contornosActivos) g.appendChild(g._contornosActivos);
  if (on) {
    const capa = g._contornosActivos || (g._contornosActivos = el("g", {class:"active-outlines"}, g));
    const borde = el("rect", {x:ax, y:cy-H, height:2*H, width:w}, capa);
    const original = ajustar;
    return {w: w, ajustar: ancho => { original(ancho); borde.setAttribute("width", ancho); }, marca: marca};
  }
  return {w: w, ajustar: ajustar, marca: marca};
}

// Acciones a la derecha de la etapa, del alto de la etapa. Cuatro colocaciones (figuras (1)–(3) de la norma): "fila"
// (por defecto; cajas contiguas, la representación (2)), "fila-separada" (cajas separadas, unidas a una línea común que
// sale de la etapa), "matriz-2" (cuadrícula de dos columnas, de izquierda a derecha y de arriba abajo; una barra vertical
// común a su izquierda con una derivación a cada fila: la de la segunda columna pasa por debajo de la caja de la primera y
// sube a la suya) y "columna" (una debajo de otra, unidas por una línea vertical que sale de la etapa). En `rects` anota
// ([x0, y0, x1, y1]) lo que ocupa cada caja con sus marcas y los puntos de los trazos que las unen: lo piden los marcos
function drawActions(g, p, actions, S, layout = "fila", rects = [], obstaculos = null,
                     lecturas = new Map(), cajas = null) {
  if (!actions.length) return;
  let ax = p.x + H + ACT_LINK;
  const punto = (x, y) => rects.push([x, y, x, y]);
  const caja = (x, cy, w, a) => {
    const [arriba, abajo] = actionExtra(a);
    rects.push([x, cy - H - arriba, x + w, cy + H + abajo]);
    if (cajas) {
      cajas.set(a.id, [x, cy, w]);
    }
  };
  const anotarObst = (x, cy, w, c) => {
    if (!obstaculos) return;
    obstaculos.push({dueno: p.id, rect: [x, cy - H, w, 2 * H]});
    if (c.marca) obstaculos.push({dueno: p.id, rect: c.marca});
  };
  el("line", {x1:p.x+H, x2:ax, y1:p.y, y2:p.y, class:"link " + ((S.situation||[]).includes(p.id) && !S.blocked ? "active" : "")}, g);
  punto(p.x + H, p.y);
  punto(ax, p.y);
  const linea = pts => {
    pts.forEach(q => punto(q[0], q[1]));
    el("path", {d:pts.map((q, i) => `${i ? "L" : "M"}${q[0]},${q[1]}`).join(" "), class:"link " + ((S.situation||[]).includes(p.id) && !S.blocked ? "active" : ""), fill:"none"}, g);
  };
  if (layout === "columna") {
    const ys = [p.y];
    for (let i = 1; i < actions.length; i++)
      ys.push(ys[i-1] + 2*H + Math.max(ACT_COL, actionExtra(actions[i-1])[1] + actionExtra(actions[i])[0] + 4));
    const bx = p.x + H + ACT_LINK / 2;
    if (ys.length > 1) {
      linea([[bx, p.y], [bx, ys[ys.length-1]]]);
      ys.slice(1).forEach(cy => linea([[bx, cy], [ax, cy]]));
    }
    const cajas = actions.map((a, i) => drawAction(g, ax, ys[i], a, S, lecturas));
    const ancho = Math.max(...cajas.map(c => c.w));
    cajas.forEach((c, i) => { c.ajustar(ancho); caja(ax, ys[i], ancho, actions[i]); anotarObst(ax, ys[i], ancho, c); });
    return ax + ancho;
  }
  if (layout === "matriz-2") {
    const filas = [];
    for (let i = 0; i < actions.length; i += 2) filas.push(actions.slice(i, i + 2));
    const alto = (f, k) => Math.max(...f.map(a => actionExtra(a)[k]));
    const ys = [p.y], canales = [];
    filas.forEach((f, n) => {
      if (n) ys.push(ys[n-1] + 2*H + Math.max(ACT_COL, alto(filas[n-1], 1) + alto(f, 0) + 2*ACT_CANAL));
      canales.push(ys[n] + H + alto(f, 1) + ACT_CANAL);
    });
    const bx = p.x + H + ACT_LINK / 2;
    const c1 = filas.map((f, n) => drawAction(g, ax, ys[n], f[0], S, lecturas));
    const w1 = Math.max(...c1.map(c => c.w));
    c1.forEach((c, n) => { c.ajustar(w1); caja(ax, ys[n], w1, filas[n][0]); anotarObst(ax, ys[n], w1, c); });
    const x2 = ax + w1 + ACT_GAP;
    const c2 = filas.map((f, n) => f.length > 1 ? drawAction(g, x2, ys[n], f[1], S, lecturas) : null);
    const w2 = Math.max(0, ...c2.filter(c => c).map(c => c.w));
    c2.forEach((c, n) => { if (c) { c.ajustar(w2); caja(x2, ys[n], w2, filas[n][1]); anotarObst(x2, ys[n], w2, c); } });
    if (actions.length > 1) {
      linea([[bx, p.y], [bx, filas[filas.length-1].length > 1 ? canales[canales.length-1] : ys[ys.length-1]]]);
      ys.slice(1).forEach(cy => linea([[bx, cy], [ax, cy]]));
      filas.forEach((f, n) => { if (f.length > 1) linea([[bx, canales[n]], [x2-14, canales[n]], [x2-14, ys[n]], [x2, ys[n]]]); });
    }
    return c2.some(c => c) ? x2 + w2 : ax + w1;
  }
  if (layout === "fila-separada") {
    const entradas = [];
    actions.forEach((a, i) => {
      if (i) { ax += ACT_GAP; entradas.push(ax - 14); }
      const c = drawAction(g, ax, p.y, a, S, lecturas);
      caja(ax, p.y, c.w, a);
      anotarObst(ax, p.y, c.w, c);
      ax += c.w;
    });
    if (entradas.length) {
      const bx = p.x + H + ACT_LINK / 2, yb = p.y + H + ACT_BUS;
      linea([[bx, p.y], [bx, yb], [entradas[entradas.length-1], yb]]);
      entradas.forEach(ex => linea([[ex, yb], [ex, p.y], [ex+14, p.y]]));
    }
    return ax;
  }
  actions.forEach(a => {
    const c = drawAction(g, ax, p.y, a, S, lecturas);
    caja(ax, p.y, c.w, a);
    anotarObst(ax, p.y, c.w, c);
    ax += c.w;
  });
  return ax;
}
