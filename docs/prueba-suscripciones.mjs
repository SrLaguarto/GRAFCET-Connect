import {DatabaseSync} from 'node:sqlite';
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {onRequest} from '../functions/suscripcion.js';
const db=new DatabaseSync(':memory:');
db.exec('CREATE TABLE vigilancia(tarea TEXT)');
db.exec(readFileSync(new URL('./suscripciones.sql',import.meta.url),'utf8'));
const env={BREVO_API_KEY:'fake',METRICAS:{prepare(sql){
 const stmt=db.prepare(sql);return {bind:(...args)=>({run:()=>stmt.run(...args),first:()=>stmt.get(...args)})};
}}};
let out=[],fail=false;
globalThis.fetch=async (url,options)=>{
 assert.equal(url,'https://api.brevo.com/v3/smtp/email');
 assert.equal(options.headers['api-key'],'fake');
 const body=JSON.parse(options.body);
 assert.equal(body.sender.email,'avisos@correo.grafcetconnect.com');
 assert.equal(body.replyTo.email,'grafcetconnect@outlook.com');
 assert.match(body.headers.idempotencyKey,/^[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}$/);
 assert.ok(body.textContent && !body.htmlContent);
 if(fail)return new Response(null,{status:500});
 out.push(JSON.parse(options.body));return new Response();
};
const origin='https://grafcetconnect.com';
let ip=1;
async function post(data,source=origin){
 const body=JSON.stringify(data);
 const request=new Request(origin+'/suscripcion',{method:'POST',headers:{Origin:source,'Content-Type':'application/json','Content-Length':String(Buffer.byteLength(body)),'CF-Connecting-IP':'192.0.2.'+ip},body});
 return (await onRequest({request,env})).status;
}
const count=(table)=>db.prepare('SELECT count(*) AS n FROM '+table).get().n;
const input={email:'test@example.com',lang:'es',consent:true,action:'solicitar'};
assert.equal(await post(input,'https://example.net'),403);
assert.equal(await post({...input,consent:false}),400);
assert.equal(await post({...input,email:'bad'}),400);
for(const lang of ['es','fr','en','de','it','pt-br','pl','zh-cn']){
 ip++;out=[];input.email=lang+'@example.com';
 assert.equal(await post({...input,lang}),200);
 assert.equal(out.length,2);assert.equal(count('gc_active'),1);
 assert.equal(await post({...input,lang}),200);assert.equal(out.length,2);
 assert.equal(out[0].to[0].email,input.email);assert.ok(!out[0].textContent.includes('#alta='));
 assert.ok(out[0].textContent.includes(origin+'/'+(lang==='es'?'':lang+'/')+'#descarga'));
 assert.equal(out[1].to[0].email,'grafcetconnect@outlook.com');assert.ok(out[1].textContent.includes(input.email));
 assert.equal(db.prepare('SELECT notified FROM gc_news').get().notified,1);
 const token=out[0].textContent.match(/#baja=(\S+)/)[1];
 assert.equal(await post({action:'baja',token:crypto.randomUUID()}),200);assert.equal(count('gc_news'),1);
 assert.equal(await post({action:'baja',token}),200);assert.equal(count('gc_news'),0);
 assert.equal(await post({...input,lang}),200);assert.equal(out.length,4);
 db.exec('DELETE FROM gc_news');
}
assert.equal(await post({action:'alta',token:crypto.randomUUID()}),400);
input.email='test@example.com';ip++;fail=true;assert.equal(await post(input),503);assert.equal(count('gc_news'),0);
fail=false;assert.equal(await post(input),200);
db.exec("UPDATE gc_news SET created=0; INSERT INTO vigilancia VALUES('github')");
assert.equal(count('gc_active'),1);
for(let i=0;i<28;i++)assert.equal(await post(input),200);
assert.equal(await post(input),429);
const used=()=>db.prepare("SELECT n FROM gc_budget WHERE k LIKE 'day-%'").get().n;
while(used()<60){ip++;assert.equal(await post({...input,email:'d'+ip+'@example.com'}),200)}
ip++;assert.equal(await post({...input,email:'d'+ip+'@example.com'}),429);
console.log('OK: 8 idiomas, consentimiento, origen, validacion, duplicados, alta directa, aviso, baja, nueva alta, fallo del proveedor, limite');
