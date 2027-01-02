'use strict';
const $=s=>document.querySelector(s),all=s=>[...document.querySelectorAll(s)];
const root=document.documentElement;
const copyrightYear=$('[data-copyright-year]');
if(copyrightYear)copyrightYear.textContent=String(Math.max(2027,new Date().getFullYear()));
try {root.classList.toggle('dark',localStorage.getItem('gc-theme')==='dark')}catch{}
$('#theme').onclick=()=>{
  root.classList.toggle('dark');
  try{localStorage.setItem('gc-theme',root.classList.contains('dark')?'dark':'light')}catch{}
};
const menu=$('#menu'),nav=$('nav');
function toggleMenu(show){
  nav.classList.toggle('open',show);
  menu.setAttribute('aria-expanded',String(show));
}
menu.onclick=()=>toggleMenu(!nav.classList.contains('open'));
document.addEventListener('click',e=>{if(!menu.contains(e.target))toggleMenu(false)});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&nav.classList.contains('open')){toggleMenu(false);menu.focus()}});
function showLicense(){if(location.hash==='#license')$('#license').open=true}
window.addEventListener('hashchange',showLicense);showLicense();

const locale = $('.locale');
const trigger = locale.querySelector('summary');
locale.addEventListener('toggle',()=>{if(locale.open)toggleMenu(false)});
for (const link of locale.querySelectorAll('a')) {
  link.addEventListener('click',e=>{
    if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
    e.preventDefault();
    locale.open=false;
    const lang=link.lang;
    const browser=navigator.language||navigator.languages?.[0]||'';
    try{localStorage.setItem('gc-idioma-v2',JSON.stringify({lang,browser}))}catch{}
    if(link.hasAttribute('aria-current')){trigger.focus();return}
    const url=new URL(link.href);
    url.hash=location.hash;
    location.assign(url.href);
  });
}
for(const type of ['click','focusin']) document.addEventListener(type,e=>{
  if(locale.open&&!locale.contains(e.target))locale.open=false;
});
document.addEventListener('keydown',e=>{
  if(e.key==='Escape'&&locale.open){locale.open=false;trigger.focus()}
});
const dialog=$('dialog');
all('a.photo').forEach(el=>el.onclick=e=>{
  if(e.ctrlKey||e.metaKey||e.shiftKey)return;
  e.preventDefault();
  const im=$('dialog img');
  im.src=el.href;im.alt=el.querySelector('img')?.alt||el.innerText;
  dialog.showModal();
});
dialog.onclick=()=>dialog.close();
/* El vídeo arranca solo al verse y para al salir de la pantalla; el botón manda sobre lo automático. */
for(const ver of all('.video .ver')){
  const video=ver.parentElement.querySelector('video'),reproducir=ver.getAttribute('aria-label');
  let quiere=!matchMedia('(prefers-reduced-motion: reduce)').matches&&!navigator.connection?.saveData;
  const pintar=()=>{
    const marcha=!video.paused;
    ver.classList.toggle('marcha',marcha);
    ver.setAttribute('aria-label',marcha?ver.dataset.pausa:reproducir);
    ver.hidden=false;
  };
  const arrancar=()=>video.play().catch(e=>{if(e.name!=='AbortError'){quiere=false;pintar()}});
  video.controls=false;video.muted=true;
  video.addEventListener('playing',pintar);
  video.addEventListener('pause',()=>{if(!quiere)pintar()});
  ver.onclick=()=>{quiere=video.paused;if(quiere)arrancar();else video.pause()};
  if(!quiere)pintar();
  new IntersectionObserver(avisos=>{
    if(!avisos.at(-1).isIntersecting)video.pause();else if(quiere)arrancar();
  },{threshold:.35}).observe(video);
}

(function(){
  /* Demo interactiva del GRAFCET «Marcha y paro» */
  var svg = document.getElementById("grafcet-demo");
  var btnMarcha = document.getElementById("var-marcha");
  var btnParo = document.getElementById("var-paro");
  var filaMotor = document.getElementById("var-motor");
  var btnAuto = document.getElementById("btn-demo-auto");
  var btnReset = document.getElementById("btn-demo-reset");
  var txtEstado = document.getElementById("demo-estado-texto");

  if (!svg || !btnMarcha || !btnParo || !filaMotor) {
    return;
  }

  const strings=$(".classic").dataset;
  var etapa = 0;
  var ultima = "";
  var marcha = 0;
  var paro = 1;
  var pulsado = { marcha: false, paro: false };
  var enclavado = { marcha: false, paro: false };
  var modoAuto = false;
  var temporizador = null;
  var pasoAuto = 0;

  function actualizarPastilla(el, val, estaEnclavado) {
    el.classList.toggle("activa", val === 1);
    el.classList.toggle("enclavada", Boolean(estaEnclavado));
    var pastilla = el.querySelector(".pastilla-bool");
    if (pastilla) {
      pastilla.textContent = String(val);
    }
    if (el.tagName === "BUTTON") {
      el.setAttribute("aria-pressed", val === 1 ? "true" : "false");
      if (estaEnclavado) {
        el.setAttribute("title", strings.latch);
      } else {
        el.removeAttribute("title");
      }
    }
  }

  function render() {
    svg.setAttribute("data-ultima", ultima);
    svg.setAttribute("data-estado", etapa === 1 ? "e1" : "e0");
    svg.setAttribute("data-marcha", marcha === 1 ? "1" : "0");
    svg.setAttribute("data-paro", paro === 1 ? "1" : "0");
    actualizarPastilla(btnMarcha, marcha, enclavado.marcha);
    actualizarPastilla(btnParo, paro, enclavado.paro);
    actualizarPastilla(filaMotor, etapa === 1 ? 1 : 0, false);

    var chip = filaMotor.querySelector(".chip-etapa");
    if (chip) {
      chip.hidden = etapa !== 1;
    }

    if (txtEstado) {
      txtEstado.textContent =
        strings.step+" "+etapa+" · "+strings.motor+" = "+etapa;
    }

    if (btnAuto) {
      btnAuto.setAttribute("aria-pressed", modoAuto ? "true" : "false");
      btnAuto.textContent = modoAuto ? btnAuto.dataset.pause : btnAuto.dataset.start;
    }
  }

  function evaluar() {
    if (etapa === 0 && marcha === 1 && paro === 1) {
      etapa = 1;
      ultima = "t1";
    } else if (etapa === 1 && paro === 0) {
      etapa = 0;
      ultima = "t2";
    }
    render();
  }

  function detenerAuto() {
    modoAuto = false;
    if (temporizador) {
      clearInterval(temporizador);
      temporizador = null;
    }
    render();
  }

  function sincronizarEntradas() {
    marcha = pulsado.marcha || enclavado.marcha ? 1 : 0;
    paro = pulsado.paro || enclavado.paro ? 0 : 1;
  }

  function reiniciarEntradas() {
    pulsado.marcha = false;
    pulsado.paro = false;
    enclavado.marcha = false;
    enclavado.paro = false;
    sincronizarEntradas();
  }

  function liberarPulsador(clave) {
    if (!pulsado[clave]) {
      return;
    }
    pulsado[clave] = false;
    sincronizarEntradas();
    evaluar();
  }

  function conectarPulsador(el, clave) {
    el.addEventListener("pointerdown", function (ev) {
      if (ev.pointerType === "mouse" && ev.button !== 0) {
        return;
      }
      detenerAuto();
      if (ev.ctrlKey || ev.metaKey) {
        enclavado[clave] = !enclavado[clave];
        pulsado[clave] = false;
        sincronizarEntradas();
        evaluar();
        return;
      }
      pulsado[clave] = true;
      if (el.setPointerCapture && ev.pointerId !== undefined) {
        try {
          el.setPointerCapture(ev.pointerId);
        } catch (e) {
          /* Puntero sintético sin captura */
        }
      }
      sincronizarEntradas();
      evaluar();
    });

    el.addEventListener("pointerup", function () {
      liberarPulsador(clave);
    });
    el.addEventListener("pointerleave", function (ev) {
      if (el.hasPointerCapture && ev.pointerId !== undefined) {
        try {
          if (el.hasPointerCapture(ev.pointerId)) {
            return;
          }
        } catch (e) {
          /* Ignorar si el pointerId no es válido */
        }
      }
      liberarPulsador(clave);
    });
    el.addEventListener("pointercancel", function () {
      liberarPulsador(clave);
    });
    el.addEventListener("blur", function () {
      liberarPulsador(clave);
    });

    el.addEventListener("keydown", function (ev) {
      if (ev.key !== " " && ev.key !== "Enter") {
        return;
      }
      ev.preventDefault();
      if (ev.repeat) {
        return;
      }
      detenerAuto();
      if (ev.ctrlKey || ev.metaKey) {
        enclavado[clave] = !enclavado[clave];
        pulsado[clave] = false;
        sincronizarEntradas();
        evaluar();
        return;
      }
      pulsado[clave] = true;
      sincronizarEntradas();
      evaluar();
    });

    el.addEventListener("keyup", function (ev) {
      if (ev.key !== " " && ev.key !== "Enter") {
        return;
      }
      ev.preventDefault();
      liberarPulsador(clave);
    });

    el.addEventListener("contextmenu", function (ev) {
      ev.preventDefault();
    });
  }

  function iniciarAuto() {
    if (temporizador) {
      clearInterval(temporizador);
    }
    modoAuto = true;
    pasoAuto = 0;
    etapa = 0;
    ultima = "";
    reiniciarEntradas();
    render();

    temporizador = setInterval(function () {
      pasoAuto = (pasoAuto + 1) % 4;
      if (pasoAuto === 1) {
        marcha = 1;
        paro = 1;
        evaluar();
      } else if (pasoAuto === 2) {
        marcha = 0;
        paro = 1;
        render();
      } else if (pasoAuto === 3) {
        marcha = 0;
        paro = 0;
        evaluar();
      } else {
        marcha = 0;
        paro = 1;
        render();
      }
    }, 1500);
  }

  const bar=$('#rec-t2-paro-barra');
  function ajustarBarra(){
    const n=$('#rec-t2-paro').getComputedTextLength();
    if(n)bar.setAttribute('x2',152+n);
  }
  document.fonts.ready.then(ajustarBarra);

  conectarPulsador(btnMarcha, "marcha");
  conectarPulsador(btnParo, "paro");

  window.addEventListener("blur", function () {
    liberarPulsador("marcha");
    liberarPulsador("paro");
  });

  if (btnReset) {
    btnReset.addEventListener("click", function () {
      detenerAuto();
      etapa = 0;
      ultima = "";
      reiniciarEntradas();
      render();
    });
  }

  if (btnAuto) {
    btnAuto.addEventListener("click", function () {
      if (modoAuto) {
        detenerAuto();
      } else {
        iniciarAuto();
      }
    });
  }

  render();
  if (!matchMedia('(prefers-reduced-motion: reduce)').matches) {
    const observer = new IntersectionObserver(entries=>{
      if(entries[0].isIntersecting){
        observer.disconnect();
        iniciarAuto();
      }
    });
    observer.observe(svg);
  }
})();


// Compartir desde el dispositivo sin recopilar direcciones.
(()=>{
  const button=document.getElementById('compartir');
  if(!button)return;
  const box=button.parentElement;
  const status=box.querySelector('[role=status]');
  const field=box.querySelector('input');
  const lang=document.documentElement.lang;
  const url='https://grafcetconnect.com/'+(lang==='es'?'?lang=es':lang+'/')+'#descarga';
  const data={title:'GRAFCET Connect',url};
  let share=typeof navigator.share==='function'&&(!navigator.canShare||navigator.canShare(data));
  function copyMode(){
    share=false;
    button.querySelector('span').textContent=button.dataset.copy;
    const icon=button.querySelector('svg');
    const outline=document.createElementNS('http://www.w3.org/2000/svg','path');
    outline.setAttribute('d','M10 8h9q2 0 2 2v9q0 2-2 2h-9q-2 0-2-2v-9q0-2 2-2ZM4 16H3V3h13v1');
    icon.replaceChildren(outline);
  }
  if(!share)copyMode();
  box.hidden=false;
  button.addEventListener('click',async()=>{
    status.textContent='';
    field.hidden=true;
    if(share){
      try{await navigator.share(data);return}
      catch(err){
        if(err.name==='AbortError')return;
        copyMode();
      }
    } else {
      try{
        await navigator.clipboard.writeText(url);
        status.textContent=button.dataset.ok;
        return;
      }catch{}
    }
    field.value=url;
    field.hidden=false;
    status.textContent=button.dataset.manual;
    field.focus();
    field.select();
  });
})();
