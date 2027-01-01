/* One count per event per page except accumulated playback seconds. No cookies, session IDs or free-form values. */
(()=>{
  if(!['grafcetconnect.com','www.grafcetconnect.com'].includes(location.hostname)
      ||navigator.globalPrivacyControl||navigator.doNotTrack==='1')return;
  const lang=document.documentElement.lang.toLowerCase();
  const seen=new Set();
  function count(event,seconds=0){
    if(!seconds){if(seen.has(event))return;seen.add(event)}
    const extra=event.startsWith('pagina-')?'':'&l='+lang;
    fetch('/medir?e='+event+extra+(seconds?'&s='+seconds:''),{method:'POST',credentials:'omit',referrerPolicy:'origin',keepalive:true}).catch(()=>{});
  }
  function page(){if(!document.hidden){count('pagina-'+lang);document.removeEventListener('visibilitychange',page)}}
  document.addEventListener('visibilitychange',page);
  page();
  // The clip loops. Count continuous visible playback, never time spent buffering or hidden.
  const video=document.querySelector('#factory video');
  let sample=()=>{};
  if(video && 'IntersectionObserver' in window){
    let visible=false,running=false,last=null,stamp=0,cycle=0,seconds=0;
    function flush(){
      const n=Math.min(60,Math.floor(seconds));
      if(n){seconds-=n;count('video-tiempo',n)}
    }
    function reset(){last=null;cycle=0}
    sample=()=>{
      if(!visible||document.hidden||!running)return;
      const pos=video.currentTime, duration=video.duration, now=performance.now();
      if(!(duration>0 && Number.isFinite(duration)))return;
      if(last!==null){
        const elapsed=(now-stamp)/1000;
        const delta=pos-last+(pos<last?duration:0);
        if(elapsed>2||delta>elapsed*video.playbackRate+0.15){cycle=0}
        else if(delta>0){
          seconds+=Math.min(elapsed,delta/video.playbackRate);
          cycle+=delta;
          count('video-visto');
          if(cycle+1e-6>=duration){
            count(seen.has('video-ciclo')?'video-repite':'video-ciclo');
            cycle-=duration;
            flush();
          }
          if(seconds>=30)flush();
        }
      }
      last=pos;stamp=now;
    };
    new IntersectionObserver(entries=>{
      visible=entries.at(-1).intersectionRatio>=0.5;
      if(visible)sample();else{reset();flush()}
    },{threshold:0.5}).observe(video);
    video.addEventListener('playing',()=>{running=true;sample()});
    video.addEventListener('timeupdate',sample);
    for(const ev of ['pause','waiting','ended'])video.addEventListener(ev,()=>{
      sample();running=false;if(ev!=='waiting')last=null;flush();
    });
    document.addEventListener('visibilitychange',()=>{
      if(document.hidden){reset();flush()}else sample();
    });
    window.addEventListener('pagehide',()=>{reset();flush()});
  }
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
    if(video&&a.matches('#factory .video .ver'))count(video.paused?'video-play':'video-pausa');
    if(store||github){
      sample();
      if(!seen.has('clic-descarga')&&seen.has('video-ciclo'))count('video-descarga');
      count('clic-descarga');
    }
    if(store)count('descarga-store');
    if(github)
      count('descarga-'+(a.closest('.hero')?'portada':a.pathname.endsWith('.zip')?'portable':'instalador'));
    if(a.hash==='#grafcet-vivo')count('ver-demo');
    if(a.hash==='#descarga')count('ver-descargas');
    if(a.id==='compartir')count('compartir');
  },true);
  window.addEventListener('error',e=>{if(e.filename?.startsWith(location.origin+'/'))count('error-js')});
})();
