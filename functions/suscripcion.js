const site='https://grafcetconnect.com', owner='grafcetconnect@outlook.com';
const day=86400000;
const encoder=new TextEncoder();
const hash=async s=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',encoder.encode(s))),v=>v.toString(16).padStart(2,'0')).join('');
const reply=(status=200)=>new Response(null,{status,headers:{
 'Cache-Control':'no-store','Content-Security-Policy':"default-src 'none'; frame-ancestors 'none'",
 'X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer','Cross-Origin-Resource-Policy':'same-origin'
}});
const texts={
 'es':['Tu enlace de descarga','Descargar GRAFCET Connect','Te has suscrito a las novedades de GRAFCET Connect. Si no has sido tú o ya no quieres recibirlas, cancela la suscripción aquí'],
 'en':['Your download link','Download GRAFCET Connect','You are subscribed to GRAFCET Connect updates. If this was not you, or you no longer want them, unsubscribe here'],
 'fr':['Votre lien de téléchargement','Télécharger GRAFCET Connect','Vous êtes abonné aux actualités de GRAFCET Connect. Si ce n’était pas vous ou si vous ne souhaitez plus les recevoir, désabonnez-vous ici'],
 'de':['Dein Downloadlink','GRAFCET Connect herunterladen','Du hast Neuigkeiten zu GRAFCET Connect abonniert. Falls du das nicht warst oder keine mehr möchtest, melde dich hier ab'],
 'it':['Il tuo link per il download','Scarica GRAFCET Connect','Hai attivato l’iscrizione alle novità di GRAFCET Connect. Se non sei stato tu o non vuoi più riceverle, annulla l’iscrizione qui'],
 'pl':['Twój link do pobrania','Pobierz GRAFCET Connect','Ten adres zapisano na aktualności GRAFCET Connect. Jeśli to pomyłka lub nie chcesz ich otrzymywać, wypisz się tutaj'],
 'pt-br':['Seu link para download','Baixar GRAFCET Connect','Você está inscrito nas novidades do GRAFCET Connect. Se não foi você ou não quer mais recebê-las, cancele a inscrição aqui'],
 'zh-cn':['您的下载链接','下载 GRAFCET Connect','您已订阅 GRAFCET Connect 的最新消息。若非本人操作或不想继续接收，请在此退订']
};
async function send(key,to,subject,text,id){
 const r=await fetch('https://api.brevo.com/v3/smtp/email',{method:'POST',
  headers:{'api-key':key,'Content-Type':'application/json',Accept:'application/json'},
  body:JSON.stringify({sender:{name:'GRAFCET Connect',email:'avisos@correo.grafcetconnect.com'},
   replyTo:{email:owner},to:[{email:to}],subject,textContent:text,headers:{idempotencyKey:(await hash(id)).replace(/^(.{8})(.{4}).(.{3}).(.{3})(.{12}).*/,'$1-$2-4$3-8$4-$5')}}),
  signal:AbortSignal.timeout(8000)});
 if(!r.ok)throw Error('correo-'+r.status+'-'+String((await r.json().catch(()=>({}))).code).replace(/[^a-z_]/g,'').slice(0,40));
}
async function run(request,env){
 const u=new URL(request.url), h=request.headers,db=env.METRICAS,key=env.BREVO_API_KEY;
 if(![site,'https://www.grafcetconnect.com'].includes(u.origin)||u.search)return reply(403);

 if(request.method!=='POST'||h.get('Origin')!==u.origin||h.get('Content-Type')!=='application/json')return reply(403);
 if(!db)return reply(503);
 if(!/^[0-9]{1,4}$/.test(h.get('Content-Length')||'')||Number(h.get('Content-Length'))>1024)return reply(413);
 const data=await request.json().catch(()=>null);
 if(!data)return reply(400);
 const {action,token,lang}=data, now=Date.now();
 const q=(sql,...args)=>db.prepare(sql).bind(...args);
 if(action==='baja'){
  if(typeof token!=='string'||!/^[a-f0-9-]{36}$/.test(token))return reply(400);
  await q('DELETE FROM gc_news WHERE cancel=?',await hash(token)).run();
  return reply();
 }
 if(!key)return reply(503);
 if(action!=='solicitar'||data.consent!==true||typeof lang!=='string'||!Object.hasOwn(texts,lang)||typeof data.email!=='string')return reply(400);
 const email=data.email.trim().toLowerCase();
 if(email.length>254||!/^[-a-z0-9_+.]{1,64}@[a-z0-9-]+(?:\.[a-z0-9-]+)*\.[a-z]{2,63}$/.test(email)||email.includes('..')||email.startsWith('.')||email.includes('.@'))return reply(400);
 if(data.website)return reply();
 const ip=h.get('CF-Connecting-IP');
 if(!ip)return reply(403);
 const bucket=Math.floor(now/day);
 // Atomic budgets.
 const limit=async (id,max)=>!!(await q('INSERT INTO gc_budget(k,n,period) VALUES(?,1,?) ON CONFLICT(k) DO UPDATE SET n=n+1 WHERE n<? RETURNING n',id,bucket,max).first());
 if(!await limit(await hash(key+'|'+bucket+'|'+ip),6))return reply(429);
 // One welcome per address: only the mailbox owner can remove the row and ask again.
 if((await q('SELECT confirmed FROM gc_news WHERE email=?',email).first())?.confirmed)return reply();
 if(!await limit('day-'+bucket,30))return reply(429);
 const cancel=crypto.randomUUID(), digest=await hash(cancel);
 const added=await q("INSERT INTO gc_news(email,lang,created,confirmed,cancel,policy) VALUES(?,?,?,?,?,'gc-news-v4') ON CONFLICT(email) DO UPDATE SET lang=excluded.lang,created=excluded.created,confirmed=excluded.confirmed,challenge=NULL,cancel=excluded.cancel,policy=excluded.policy WHERE confirmed IS NULL RETURNING created",email,lang,now,now,digest).first();
 if(!added)return reply();
 const page=site+'/'+(lang==='es'?'':lang+'/'), [subject,download,note]=texts[lang];
 try{
  await send(key,email,'GRAFCET Connect · '+subject,[download,page+'#descarga','',note,page+'#baja='+cancel,'','Diego Laguarta Craver · '+owner].join('\n'),'welcome-'+digest);
 }catch(e){
  await q('DELETE FROM gc_news WHERE cancel=?',digest).run();
  throw e;
 }
 // The signup stands even if the notice to the owner fails; notified stays 0.
 try{
  await send(key,owner,'GRAFCET Connect · Nueva suscripción','Nueva suscripción\n'+email+'\nIdioma '+lang,'alta-'+digest);
  await q('UPDATE gc_news SET notified=1 WHERE cancel=?',digest).run();
 }catch{}
 return reply();
}
export async function onRequest({request,env}){
 try{return await run(request,env)}catch(e){const r=reply(503);if(/^correo-/.test(e?.message))r.headers.set('X-Motivo',e.message);return r}
}
