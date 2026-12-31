(()=>{
 const lang=document.documentElement.lang;
 const copy={
 es:['Recibir novedades por correo','Quiero recibir novedades de GRAFCET Connect.','Correo electrónico','Suscribirme y recibir el enlace','Suscripción hecha. Te enviamos el enlace de descarga. Mira también en correo no deseado. Si ya estabas en la lista, no recibirás otro correo.','Cancelar suscripción','Suscripción cancelada.','No se ha podido completar. Inténtalo más tarde.','Con tu consentimiento usaremos tu correo para enviarte el enlace y las novedades hasta que te des de baja. Proveedores','Acceso, rectificación, supresión y retirada del consentimiento','Puedes reclamar ante la AEPD.'],
 en:['Get updates by email','I want to receive GRAFCET Connect news.','Email address','Subscribe and get the link','You are subscribed. The download link is on its way. Check your spam folder too. If you were already on the list, no new email is sent.','Unsubscribe','Unsubscribed.','Could not complete the request. Try again later.','With your consent, your email is used for the link and updates until you unsubscribe. Providers','Access, correction, erasure and withdrawal of consent','You can lodge a complaint with the AEPD.'],
 fr:['Recevoir les actualités par e-mail','Je souhaite recevoir les actualités de GRAFCET Connect.','Adresse e-mail','M’abonner et recevoir le lien','Abonnement enregistré. Le lien de téléchargement arrive par e-mail. Vérifiez aussi les courriers indésirables. Si vous étiez déjà inscrit, aucun nouvel e-mail n’est envoyé.','Se désabonner','Désabonnement effectué.','Échec de la demande. Réessayez plus tard.','Avec votre accord, votre adresse sert à envoyer le lien et les actualités jusqu’au désabonnement. Prestataires','Accès, rectification, suppression et retrait du consentement','Réclamation possible auprès de l’AEPD.'],
 de:['Neuigkeiten per E-Mail','Ich möchte Neuigkeiten zu GRAFCET Connect erhalten.','E-Mail-Adresse','Anmelden und Link erhalten','Anmeldung abgeschlossen. Der Downloadlink ist unterwegs. Sieh auch im Spam-Ordner nach. Wenn du schon angemeldet warst, kommt keine weitere E-Mail.','Abmelden','Abgemeldet.','Vorgang fehlgeschlagen. Versuche es später erneut.','Mit deiner Einwilligung wird deine Adresse für den Link und Neuigkeiten bis zur Abmeldung verwendet. Anbieter','Auskunft, Berichtigung, Löschung und Widerruf','Beschwerden sind bei der AEPD möglich.'],
 it:['Ricevi novità via email','Desidero ricevere le novità di GRAFCET Connect.','Indirizzo email','Iscrivimi e ricevi il link','Iscrizione completata. Ti inviamo il link per il download. Controlla anche la posta indesiderata. Se eri già iscritto, non riceverai un’altra email.','Annulla iscrizione','Iscrizione annullata.','Operazione non riuscita. Riprova più tardi.','Con il tuo consenso, la tua email serve per il link e le novità fino alla disiscrizione. Fornitori','Accesso, rettifica, cancellazione e revoca del consenso','Puoi presentare reclamo all’AEPD.'],
 pl:['Otrzymuj wiadomości e-mail','Chcę otrzymywać aktualności GRAFCET Connect.','Adres e-mail','Zapisz mnie i wyślij link','Subskrypcja aktywna. Wysyłamy link do pobrania. Sprawdź też folder ze spamem. Jeśli adres był już na liście, nie wyślemy kolejnej wiadomości.','Wypisz się','Anulowano subskrypcję.','Nie udało się. Spróbuj później.','Za Twoją zgodą adres służy do wysyłania linku i aktualności do czasu rezygnacji. Dostawcy','Dostęp, sprostowanie, usunięcie i cofnięcie zgody','Możesz złożyć skargę do AEPD.'],
 'pt-br':['Receber novidades por e-mail','Quero receber novidades do GRAFCET Connect.','E-mail','Inscrever-me e receber o link','Inscrição concluída. Enviamos o link para download. Veja também a pasta de spam. Se você já estava na lista, não receberá outro e-mail.','Cancelar inscrição','Inscrição cancelada.','Não foi possível concluir. Tente mais tarde.','Com seu consentimento, seu e-mail será usado para o link e as novidades até o cancelamento. Provedores','Acesso, correção, exclusão e retirada do consentimento','Você pode reclamar à AEPD.'],
 'zh-cn':['通过邮件接收更新','我希望接收 GRAFCET Connect 的最新消息。','电子邮箱','订阅并获取链接','订阅成功。下载链接已发送，也请查看垃圾邮件文件夹。如果您已在列表中，则不会再收到邮件。','退订','已退订。','操作失败，请稍后重试。','经您同意，我们将使用邮箱发送链接和最新消息，直至您退订。服务商','访问、更正、删除及撤回同意','您可向 AEPD 投诉。']
 }[lang];
 const match=location.hash.match(/^#(baja)=([a-f0-9-]{36})$/);
 const root=document.querySelector('#descarga details');
 if(!root||!copy)return;
 const el=(tag,text)=>{const e=document.createElement(tag);if(text)e.textContent=text;return e};
 const box=el('details'), form=el('form'),status=el('p'),email=el('input'),check=el('input');
 const action=match?.[1]||'solicitar';
 const button=el('button',copy[match?5:3]);
 box.id='novedades';
 box.append(el('summary',copy[0]),form,status);
 status.setAttribute('role','status');
 button.className='btn primary';button.type='submit';
 if(!match){
  email.type='email';email.required=true;email.maxLength=254;email.autocomplete='email';
  email.placeholder=copy[2];email.setAttribute('aria-label',copy[2]);
  check.type='checkbox';check.required=true;
  const privacy={
   es:['Tengo 16 años o más.','Privacidad y derechos','Puedes descargar sin suscribirte. Guardamos el correo, idioma, fechas y versión del consentimiento. Enviamos tu dirección al buzón de gestión de Outlook. Para evitar abusos, usamos identificadores seudónimos de IP durante un máximo de 49 h por interés legítimo. Brevo conserva registros 30 días. La baja elimina la dirección de la lista activa. Los avisos del buzón se gestionan por separado. Puedes solicitar limitación, oposición, portabilidad y copia de las garantías. Retirar el consentimiento no afecta a los usos anteriores lícitos. Puede haber transferencias a EE. UU. con cláusulas contractuales tipo o decisión de adecuación aplicable.'],
   en:['I am at least 16.','Privacy and rights','Downloads require no subscription. We store email, language, dates and consent version. Subscribed addresses go to our Outlook inbox. To prevent abuse we keep pseudonymous IP identifiers for up to 49 hours under legitimate interests. Brevo retains logs for 30 days. Unsubscribing removes you from the active list. Inbox alerts are managed separately. You may restrict processing, object or request portability and copies of safeguards. Withdrawal does not affect prior lawful use. US transfers may rely on standard contractual clauses or an applicable adequacy decision.'],
   fr:['J’ai au moins 16 ans.','Confidentialité et droits','Téléchargement sans abonnement. Nous gardons e-mail, langue, dates et version du consentement. Les adresses inscrites sont envoyées à notre boîte Outlook. Intérêt légitime contre les abus, identifiants pseudonymisés d’IP pendant 49 h maximum. Brevo conserve les journaux 30 jours. La résiliation supprime votre adresse de la liste active. Les alertes Outlook sont gérées séparément. Limitation, opposition, portabilité et copie des garanties sur demande. Le retrait ne change pas la licéité des usages antérieurs. Transferts possibles aux États-Unis sous clauses types ou décision d’adéquation applicable.'],
   de:['Ich bin mindestens 16 Jahre alt.','Datenschutz und Rechte','Download ohne Anmeldung möglich. Wir speichern E-Mail, Sprache, Zeitpunkte und Einwilligungsversion. Angemeldete Adressen gehen an unser Outlook-Postfach. Zur Missbrauchsabwehr speichern wir pseudonyme IP-Kennungen höchstens 49 Stunden im berechtigten Interesse. Brevo speichert Protokolle 30 Tage. Abmeldung entfernt die Adresse aus der aktiven Liste. Postfachmeldungen werden getrennt verwaltet. Einschränkung, Widerspruch, Datenübertragbarkeit und Kopien der Garantien auf Anfrage. Der Widerruf wirkt nicht rückwirkend. US-Transfers ggf. über Standardvertragsklauseln oder Angemessenheitsbeschluss.'],
   it:['Ho almeno 16 anni.','Privacy e diritti','Download senza iscrizione. Conserviamo email, lingua, date e versione del consenso. Gli indirizzi iscritti sono inviati alla nostra casella Outlook. Per legittimo interesse contro gli abusi conserviamo identificativi pseudonimi di IP fino a 49 ore. Brevo conserva i registri 30 giorni. La cancellazione rimuove dalla lista attiva. Gli avvisi Outlook sono gestiti separatamente. Puoi chiedere limitazione, opposizione, portabilità e copia delle garanzie. La revoca non pregiudica gli usi leciti anteriori. Possibili trasferimenti negli USA con clausole tipo o decisione di adeguatezza applicabile.'],
   pl:['Mam co najmniej 16 lat.','Prywatność i prawa','Pobranie bez subskrypcji. Zapisujemy e-mail, język, daty i wersję zgody. Zapisane adresy trafiają do naszej skrzynki Outlook. W uzasadnionym interesie zapobiegania nadużyciom przechowujemy pseudonimowe identyfikatory IP do 49 godzin. Brevo przechowuje logi 30 dni. Rezygnacja usuwa adres z aktywnej listy. Powiadomienia Outlook są obsługiwane osobno. Można żądać ograniczenia, przeniesienia i kopii zabezpieczeń oraz wnieść sprzeciw. Wycofanie zgody nie wpływa na legalność wcześniejszego przetwarzania. Możliwy transfer do USA na podstawie standardowych klauzul lub decyzji o adekwatności.'],
   'pt-br':['Tenho pelo menos 16 anos.','Privacidade e direitos','Download sem inscrição. Guardamos e-mail, idioma, datas e versão do consentimento. Endereços inscritos seguem para nossa caixa Outlook. Por interesse legítimo contra abusos, mantemos identificadores pseudônimos de IP por até 49 h. Brevo mantém registros por 30 dias. Cancelar remove seu endereço da lista ativa. Alertas Outlook são geridos separadamente. Você pode solicitar limitação, oposição, portabilidade e cópia das garantias. A retirada não afeta usos lícitos anteriores. Transferências aos EUA podem usar cláusulas contratuais padrão ou decisão de adequação aplicável.'],
   'zh-cn':['我已年满 16 岁。','隐私和权利','下载无需订阅。我们保存邮箱、语言、日期和同意版本。订阅后的地址会发到我们的 Outlook 管理邮箱。基于防止滥用的合法利益，IP 的假名标识最多保留 49 小时。Brevo 保存日志 30 天。退订将移除有效列表中的地址。Outlook 通知单独管理。您可请求限制处理、反对处理、携带数据及获得保障措施副本。撤回同意不影响先前合法处理。向美国传输数据可能依据标准合同条款或适用的充分性决定。']
  }[lang];
  const label=el('label');label.append(check,' '+privacy[0]+' '+copy[1]);
  const legal=el('small','Diego Laguarta Craver · '+copy[8]+' · Cloudflare / Brevo / Microsoft Outlook. '+copy[9]+' · grafcetconnect@outlook.com. '+copy[10]);
  const more=el('details');
  more.append(el('summary',privacy[1]),el('small',privacy[2]));
  const sources=el('small');
  for(const [name,url] of Object.entries({Cloudflare:'https://www.cloudflare.com/cloudflare-customer-dpa/',Brevo:'https://help.brevo.com/hc/en-us/articles/360001258744-How-does-Brevo-comply-with-the-GDPR',Microsoft:'https://privacy.microsoft.com/privacystatement',AEPD:'https://www.aepd.es/'})){
   const a=el('a',name);a.href=url;a.rel='noreferrer';a.target='_blank';sources.append(a,' ');
  }
  more.append(el('br'),sources);
  form.append(email,label,legal,more);
 }
 form.append(button);root.before(box);
 if(match){history.replaceState(null,'','#novedades');box.open=true;box.scrollIntoView();button.focus({preventScroll:true})}
 form.addEventListener('submit',async e=>{
  e.preventDefault();if(button.disabled)return;
  status.textContent='…';button.disabled=true;
  try{
   const r=await fetch('/suscripcion',{method:'POST',credentials:'omit',headers:{'Content-Type':'application/json'},
    body:JSON.stringify(match?{action,token:match[2]}:{action,email:email.value,lang,consent:check.checked})});
   if(!r.ok){status.textContent=copy[7];return}
   form.remove();status.textContent=copy[match?6:4];
  }catch{status.textContent=copy[7]}finally{button.disabled=false}
 });
})();
