import {allowed,increment} from '../medir.js';

// Return the original stream, including range and cache headers. Never retain the URL.
export async function onRequest({request,env,next,waitUntil}){
  const response=await next();
  const h=request.headers, range=h.get('Range');
  if(request.method!=='GET'||![200,206].includes(response.status)||
     !response.headers.get('Content-Type')?.startsWith('video/mp4')||
     (range&&!/^bytes=0-(?:[0-9]+)?$/i.test(range))||
     h.get('DNT')==='1'||h.get('Sec-GPC')==='1'||!env.METRICAS||
     !allowed(h.get('CF-Connecting-IP'),Date.now()))return response;
  let from='';
  try{from=new URL(h.get('Referer')).hostname}catch{}
  const source=from==='community.factoryio.com'?'foro':
    ['grafcetconnect.com','www.grafcetconnect.com'].includes(from)?'web':from?'externo':'sin-ref';
  waitUntil(env.METRICAS.prepare(increment).bind('mp4-'+source).run().catch(()=>console.warn('mp4 counter unavailable')));
  return response;
}
