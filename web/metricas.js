/* One count per event per page. No cookies, session IDs or free-form values. */
(()=>{
  if(!['grafcetconnect.com','www.grafcetconnect.com'].includes(location.hostname)
      ||navigator.globalPrivacyControl||navigator.doNotTrack==='1')return;
  const lang=document.documentElement.lang.toLowerCase();
  const seen=new Set();
  function count(event){
    if(seen.has(event))return;
    seen.add(event);
    const extra=event.startsWith('pagina-')?'':'&l='+lang;
    fetch('/medir?e='+event+extra,{method:'POST',credentials:'omit',referrerPolicy:'origin',keepalive:true}).catch(()=>{});
  }
  function page(){if(!document.hidden){count('pagina-'+lang);document.removeEventListener('visibilitychange',page)}}
  document.addEventListener('visibilitychange',page);
  page();
  const controls={'var-marcha':'demo-marcha','var-paro':'demo-paro','btn-demo-auto':'demo-auto','btn-demo-reset':'demo-reset'};
  document.addEventListener('pointerdown',e=>{
    if(!e.isTrusted)return;
    const id=e.target.closest('button')?.id;
    if(id==='var-marcha'||id==='var-paro')count(controls[id]);
  },true);
  document.addEventListener('keydown',e=>{
    if(e.isTrusted&&['Enter',' '].includes(e.key)&&Object.hasOwn(controls,e.target.id))count(controls[e.target.id]);
  },true);
  document.addEventListener('click',e=>{
    if(!e.isTrusted)return;
    const a=e.target.closest('a,button');
    if(!a)return;
    if(Object.hasOwn(controls,a.id))count(controls[a.id]);
    if(a.matches('.locale a:not([aria-current])'))count('idioma');
    if(a.matches('a.photo'))count('foto-'+(a.closest('section')?.id||'hero'));
    const store=a.hostname==='apps.microsoft.com'&&a.pathname.toUpperCase().includes('9NT5P57613PZ');
    const github=a.hostname==='github.com'&&a.pathname.includes('/releases/latest/download/');
    if(store||github)count('clic-descarga');
    if(store)count('descarga-store');
    if(github)
      count('descarga-'+(a.closest('.hero')?'portada':a.pathname.endsWith('.zip')?'portable':'instalador'));
    if(a.hash==='#grafcet-vivo')count('ver-demo');
    if(a.hash==='#descarga')count('ver-descargas');
    if(a.id==='compartir')count('compartir');
  },true);
  window.addEventListener('error',e=>{if(e.filename?.startsWith(location.origin+'/'))count('error-js')});
})();
