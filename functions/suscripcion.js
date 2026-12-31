const site='https://grafcetconnect.com', owner='grafcetconnect@outlook.com';
const day=86400000;
const encoder=new TextEncoder();
const hash=async s=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',encoder.encode(s))),v=>v.toString(16).padStart(2,'0')).join('');
const reply=(status=200)=>new Response(null,{status,headers:{
 'Cache-Control':'no-store','Content-Security-Policy':"default-src 'none'; frame-ancestors 'none'",
 'X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer','Cross-Origin-Resource-Policy':'same-origin'
}});
const texts={
 es:['Tu enlace de descarga','Descargar GRAFCET Connect','Confirmar mi suscripción a las novedades','Si no lo has solicitado, ignora el mensaje. El enlace de confirmación caduca en 24 horas.','Cancelar la suscripción'],
 en:['Your download link','Download GRAFCET Connect','Confirm my subscription to updates','If you did not request this, ignore this email. Confirmation expires in 24 hours.','Unsubscribe'],
 fr:['Votre lien de téléchargement','Télécharger GRAFCET Connect','Confirmer mon abonnement aux actualités','Si vous n’avez rien demandé, ignorez ce message. La confirmation expire dans 24 heures.','Se désabonner'],
 de:['Dein Downloadlink','GRAFCET Connect herunterladen','Anmeldung zum Newsletter bestätigen','Falls du dies nicht angefordert hast, ignoriere die E-Mail. Die Bestätigung ist 24 Stunden gültig.','Abmelden'],
 it:['Il tuo link per il download','Scarica GRAFCET Connect','Conferma la mia iscrizione alle novità','Se non hai richiesto questa email, ignorala. La conferma scade tra 24 ore.','Annulla iscrizione'],
 pl:['Twój link do pobrania','Pobierz GRAFCET Connect','Potwierdź subskrypcję aktualności','Jeśli nie wysłano takiej prośby, zignoruj tę wiadomość. Potwierdzenie wygasa po 24 godzinach.','Wypisz się'],
 'pt-br':['Seu link para download','Baixar GRAFCET Connect','Confirmar minha inscrição para receber novidades','Se não fez esta solicitação, ignore este e-mail. A confirmação expira em 24 horas.','Cancelar inscrição'],
 'zh-cn':['您的下载链接','下载 GRAFCET Connect','确认订阅最新消息','若非本人申请，请忽略此邮件。确认链接将在 24 小时后失效。','退订']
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
 if(action==='baja'||action==='alta'){
  if(typeof token!=='string'||!/^([a-f0-9-]{36})$/.test(token))return reply(400);
  const digest=await hash(token);
  if(action==='baja'){
   await q('DELETE FROM gc_news WHERE cancel=?',digest).run();
   return reply();
  }
  if(!key)return reply(503);
  const row=await q('UPDATE gc_news SET confirmed=coalesce(confirmed,?) WHERE challenge=? AND created>? AND notified=0 RETURNING email,lang',now,digest,now-day).first();
  if(!row)return reply(410);
  await send(key,owner,'GRAFCET Connect · Alta confirmada','Nueva suscripción confirmada\n'+row.email+'\nIdioma '+row.lang,'alta-'+digest);
  await q('UPDATE gc_news SET notified=1,challenge=NULL WHERE challenge=?',digest).run();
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
 // Atomic budgets. Leave capacity for notifications of yesterday's signups.
 const limit=async (id,max)=>!!(await q('INSERT INTO gc_budget(k,n,period) VALUES(?,1,?) ON CONFLICT(k) DO UPDATE SET n=n+1 WHERE n<? RETURNING n',id,bucket,max).first());
 if(!await limit(await hash(key+'|'+bucket+'|'+ip),6))return reply(429);
 const existing=await q('SELECT confirmed,created FROM gc_news WHERE email=?',email).first();
 if(existing&&(existing.confirmed||existing.created>now-day))return reply();
 // Keep a short-lived pseudonymous cooldown even after immediate unsubscribe.
 const cooldown=await hash(key+'|address|'+email);
 if(!await q('INSERT INTO gc_budget(k,n,period) VALUES(?,?,?) ON CONFLICT(k) DO UPDATE SET n=excluded.n,period=excluded.period WHERE n<=? RETURNING n',cooldown,now,bucket+1,now-day).first())return reply();
 if(!await limit('day-'+bucket,30)){
  await q('DELETE FROM gc_budget WHERE k=? AND n=?',cooldown,now).run();
  return reply(429);
 }
 const code=crypto.randomUUID(), cancel=crypto.randomUUID(), challenge=await hash(code);
 const added=await q("INSERT INTO gc_news(email,lang,created,challenge,cancel,policy) VALUES(?,?,?,?,?,'gc-news-v3') ON CONFLICT(email) DO UPDATE SET lang=excluded.lang,created=excluded.created,challenge=excluded.challenge,cancel=excluded.cancel,policy=excluded.policy WHERE confirmed IS NULL AND created<=? RETURNING created",email,lang,now,challenge,await hash(cancel),now-day).first();
 if(!added)return reply();
 const page=site+'/'+(lang==='es'?'':lang+'/'), [subject,download,confirm,note,remove]=texts[lang];
 try{
  await send(key,email,'GRAFCET Connect · '+subject,[download,page+'#descarga','',confirm,page+'#alta='+code,'',note,'',remove,page+'#baja='+cancel,'','Diego Laguarta Craver · '+owner].join('\n'),'welcome-'+challenge);
 }catch(e){
  await q('DELETE FROM gc_news WHERE challenge=? AND confirmed IS NULL',challenge).run();
  await q('DELETE FROM gc_budget WHERE k=? AND n=?',cooldown,now).run();
  throw e;
 }
 return reply();
}
export async function onRequest({request,env}){
 try{return await run(request,env)}catch(e){const r=reply(503);if(/^correo-/.test(e?.message))r.headers.set('X-Motivo',e.message);return r}
}
