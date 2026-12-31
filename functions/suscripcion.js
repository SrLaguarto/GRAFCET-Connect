const site='https://grafcetconnect.com', owner='grafcetconnect@outlook.com';
const day=86400000;
const encoder=new TextEncoder();
const hash=async s=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',encoder.encode(s))),v=>v.toString(16).padStart(2,'0')).join('');
const reply=(status=200)=>new Response(null,{status,headers:{
 'Cache-Control':'no-store','Content-Security-Policy':"default-src 'none'; frame-ancestors 'none'",
 'X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer','Cross-Origin-Resource-Policy':'same-origin'
}});
const texts={
 'es':['Tu descarga de GRAFCET Connect','Hola:','Gracias por apuntarte a las novedades de GRAFCET Connect. Aquí tienes la descarga gratuita para Windows:','Te escribiré solo cuando haya novedades del programa o formaciones y productos relacionados. Si tienes alguna duda, responde a este correo y la leeré yo.','Recibes este mensaje porque alguien puso esta dirección en grafcetconnect.com. Si no has sido tú o quieres darte de baja, entra aquí:'],
 'en':['Your GRAFCET Connect download','Hello,','Thank you for signing up for GRAFCET Connect news. Here is the free download for Windows:','I will only write when there is news about the program or related training and products. If you have any questions, reply to this email and I will read it myself.','You are receiving this message because someone entered this address at grafcetconnect.com. If it was not you, or you want to unsubscribe, go here:'],
 'fr':['Votre téléchargement de GRAFCET Connect','Bonjour,','Merci de vous être inscrit aux actualités de GRAFCET Connect. Voici le téléchargement gratuit pour Windows :','Je vous écrirai seulement pour les nouveautés du programme ou des formations et produits en lien. Si vous avez une question, répondez à cet e-mail et je la lirai moi-même.','Vous recevez ce message parce que quelqu’un a saisi cette adresse sur grafcetconnect.com. Si ce n’était pas vous ou si vous voulez vous désabonner, c’est ici :'],
 'de':['Dein Download von GRAFCET Connect','Hallo,','danke für deine Anmeldung zu den Neuigkeiten von GRAFCET Connect. Hier ist der kostenlose Download für Windows:','Ich schreibe dir nur, wenn es Neues zum Programm oder passende Schulungen und Produkte gibt. Bei Fragen antworte einfach auf diese E-Mail, ich lese sie selbst.','Du bekommst diese Nachricht, weil jemand diese Adresse auf grafcetconnect.com eingetragen hat. Falls du das nicht warst oder dich abmelden möchtest, geht es hier:'],
 'it':['Il tuo download di GRAFCET Connect','Ciao,','grazie per l’iscrizione alle novità di GRAFCET Connect. Ecco il download gratuito per Windows:','Ti scriverò solo quando ci saranno novità del programma o corsi e prodotti correlati. Se hai domande, rispondi a questa email e la leggerò io.','Ricevi questo messaggio perché qualcuno ha inserito questo indirizzo su grafcetconnect.com. Se non sei stato tu o vuoi cancellarti, vai qui:'],
 'pl':['GRAFCET Connect do pobrania','Dzień dobry,','dziękuję za zapisanie się na nowości o GRAFCET Connect. Oto bezpłatna wersja dla Windows:','Napiszę tylko wtedy, gdy pojawią się nowości o programie lub powiązane szkolenia i produkty. W razie pytań wystarczy odpowiedzieć na tę wiadomość, czytam je osobiście.','Ta wiadomość dotarła, ponieważ ktoś podał ten adres na grafcetconnect.com. Jeśli to pomyłka lub chcesz się wypisać, kliknij tutaj:'],
 'pt-br':['Seu download do GRAFCET Connect','Olá,','Obrigado por se inscrever nas novidades do GRAFCET Connect. Aqui está o download gratuito para Windows:','Só vou escrever quando houver novidades do programa ou cursos e produtos relacionados. Se tiver alguma dúvida, responda a este e-mail e eu mesmo vou ler.','Você recebeu esta mensagem porque alguém informou este endereço em grafcetconnect.com. Se não foi você ou se quiser sair da lista, acesse:'],
 'zh-cn':['您的 GRAFCET Connect 下载链接','您好：','感谢您订阅 GRAFCET Connect 的消息。以下是 Windows 免费下载链接：','只有软件有新消息或相关培训和产品时我才会写信给您。如有疑问，直接回复此邮件即可，我会亲自阅读。','您收到此邮件，是因为有人在 grafcetconnect.com 填写了这个地址。如果不是您本人，或您想退订，请点击这里：']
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
 if(!await limit(await hash(key+'|'+bucket+'|'+ip),30))return reply(429);
 // One welcome per address: only the mailbox owner can remove the row and ask again.
 if((await q('SELECT confirmed FROM gc_news WHERE email=?',email).first())?.confirmed)return reply();
 if(!await limit('day-'+bucket,60))return reply(429);
 const cancel=crypto.randomUUID(), digest=await hash(cancel);
 const added=await q("INSERT INTO gc_news(email,lang,created,confirmed,cancel,policy) VALUES(?,?,?,?,?,'gc-news-v7') ON CONFLICT(email) DO UPDATE SET lang=excluded.lang,created=excluded.created,confirmed=excluded.confirmed,challenge=NULL,cancel=excluded.cancel,policy=excluded.policy WHERE confirmed IS NULL RETURNING created",email,lang,now,now,digest).first();
 if(!added)return reply();
 const page=site+'/'+(lang==='es'?'':lang+'/'), [subject,hello,download,promise,note]=texts[lang];
 try{
  await send(key,email,subject,[hello,'',download,page+'#descarga','',promise,'','Diego Laguarta Craver','GRAFCET Connect','','--',note,page+'#baja='+cancel].join('\n'),'welcome-'+digest);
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
