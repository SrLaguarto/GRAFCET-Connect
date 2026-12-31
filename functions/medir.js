const valid = /^(?:pagina-(?:es|en|de|it|fr|pl|pt-br|zh-cn)|descarga-(?:portada|instalador|portable)|foto-(?:hero|factory|condiciones|planos|modbus)|demo-(?:marcha|paro|auto|reset)|idioma|ver-demo|ver-descargas|error-js|compartir)$/;
const hosts = new Set(['grafcetconnect.com','www.grafcetconnect.com']);
export async function onRequest({request,env}) {
  const url = new URL(request.url);
  const event = url.searchParams.get('e');
  if (request.method !== 'POST' || !hosts.has(url.hostname) ||
      request.headers.get('Origin') !== url.origin || !event || !valid.test(event) ||
      url.search !== '?e='+event || Number(request.headers.get('Content-Length')) !== 0) return new Response(null,{status:400});
  if (!env.METRICAS) return new Response(null,{status:503});
  await env.METRICAS.prepare(
    "INSERT INTO recuentos(dia,evento,total) VALUES(date('now'),?,1) ON CONFLICT(dia,evento) DO UPDATE SET total=total+1"
  ).bind(event).run();
  return new Response(null,{status:204});
}
