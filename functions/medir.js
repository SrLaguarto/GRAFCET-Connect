const valid = /^(?:pagina-(?:es|en|de|it|fr|pl|pt-br|zh-cn)|descarga-(?:portada|instalador|portable)|foto-(?:hero|factory|condiciones|planos|modbus)|demo-(?:marcha|paro|auto|reset)|idioma|ver-demo|ver-descargas|error-js|compartir)$/;
const hosts = new Set(['grafcetconnect.com','www.grafcetconnect.com']);
// Best-effort burst limit per isolate. Shared school networks may open the
// demo on a whole classroom at once. No addresses are written to D1 or logs.
const bursts = new Map();
let windowId = -1;
function allowed(ip, now) {
  const id = Math.floor(now / 10000);
  if (id !== windowId) {
    bursts.clear();
    windowId = id;
  }
  if (!bursts.has(ip) && bursts.size >= 4096) return false;
  const n = bursts.get(ip) || 0;
  if (n >= 180) return false;
  bursts.set(ip, n + 1);
  return true;
}

function reply(status) {
  const headers = {
    'Cache-Control':'no-store',
    'Content-Security-Policy':"default-src 'none'; frame-ancestors 'none'; base-uri 'none'",
    'X-Content-Type-Options':'nosniff',
    'Strict-Transport-Security':'max-age=31536000',
    'Cross-Origin-Resource-Policy':'same-origin',
    'Referrer-Policy':'no-referrer'
  };
  if (status === 405) headers.Allow = 'POST';
  return new Response(null, {status, headers});
}

// One atomic statement across all locations. Only today's fixed list is read.
const increment = [
  "INSERT INTO recuentos(dia,evento,total) SELECT date('now'), ?, 1",
  "WHERE (SELECT COALESCE(SUM(total),0) FROM recuentos WHERE dia=date('now')) < 40000",
  "ON CONFLICT(dia,evento) DO UPDATE SET total=total+1"
].join(' ');

export async function onRequest({request,env}) {
  if (request.method !== 'POST') return reply(405);
  const url = new URL(request.url);
  const h = request.headers;
  if (url.protocol !== 'https:' || !hosts.has(url.hostname) || url.port ||
      h.get('Origin') !== url.origin ||
      (h.has('Sec-Fetch-Site') && h.get('Sec-Fetch-Site') !== 'same-origin')) return reply(403);
  if (url.pathname !== '/medir' || url.search.length > 40 || h.has('Transfer-Encoding') ||
      (h.has('Content-Length') && h.get('Content-Length') !== '0')) return reply(400);
  const event = url.searchParams.get('e');
  if (!event || !valid.test(event) || url.search !== '?e='+event) return reply(400);
  if (!env.METRICAS) return reply(503);
  if (!allowed(h.get('CF-Connecting-IP'), Date.now())) return reply(429);
  try {
    const result = await env.METRICAS.prepare(increment).bind(event).run();
    return reply(result.meta.changes ? 204 : 429);
  } catch {
    return reply(503);
  }
}
