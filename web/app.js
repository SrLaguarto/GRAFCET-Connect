(function () {
  "use strict";

  var raiz = document.documentElement;
  var btnTema = document.getElementById("btn-tema");
  var btnMenu = document.getElementById("btn-menu");
  var nav = document.getElementById("nav-principal");

  function aplicarTema(tema) {
    var oscuro = tema === "oscuro";
    if (oscuro) {
      raiz.setAttribute("data-tema", "oscuro");
    } else {
      raiz.removeAttribute("data-tema");
    }
    if (btnTema) {
      btnTema.setAttribute("aria-pressed", oscuro ? "true" : "false");
      btnTema.setAttribute(
        "aria-label",
        oscuro ? "Cambiar a tema claro" : "Cambiar a tema oscuro"
      );
      btnTema.title = oscuro ? "Tema claro" : "Tema oscuro";
    }
  }

  try {
    var guardado = localStorage.getItem("gc-tema");
    if (guardado === "oscuro" || guardado === "claro") {
      aplicarTema(guardado);
    }
  } catch (e) {
    /* Almacenamiento no disponible */
  }

  if (btnTema) {
    btnTema.addEventListener("click", function () {
      var siguiente =
        raiz.getAttribute("data-tema") === "oscuro" ? "claro" : "oscuro";
      aplicarTema(siguiente);
      try {
        localStorage.setItem("gc-tema", siguiente);
      } catch (e) {
        /* Almacenamiento no disponible */
      }
    });
  }

  if (btnMenu && nav) {
    btnMenu.addEventListener("click", function () {
      var abierto = nav.classList.toggle("abierta");
      btnMenu.setAttribute("aria-expanded", abierto ? "true" : "false");
    });

    nav.addEventListener("click", function (ev) {
      if (ev.target && ev.target.tagName === "A") {
        nav.classList.remove("abierta");
        btnMenu.setAttribute("aria-expanded", "false");
      }
    });
  }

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

  var movimientoReducido =
    window.matchMedia &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  var etapa = movimientoReducido ? 1 : 0;
  var marcha = 0;
  var paro = 1;
  var pulsado = { marcha: false, paro: false };
  var enclavado = { marcha: false, paro: false };
  var modoAuto = !movimientoReducido;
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
        el.setAttribute("title", "Enclavado (Ctrl+clic para soltar)");
      } else {
        el.removeAttribute("title");
      }
    }
  }

  function render() {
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
        etapa === 1 ? "Etapa 1 activa · motor = 1" : "Etapa 0 activa · en espera";
    }

    if (btnAuto) {
      btnAuto.setAttribute("aria-pressed", modoAuto ? "true" : "false");
      btnAuto.textContent = modoAuto ? "Pausar ciclo" : "Ciclo automático";
    }
  }

  function evaluar() {
    if (etapa === 0 && marcha === 1 && paro === 1) {
      etapa = 1;
    } else if (etapa === 1 && paro === 0) {
      etapa = 0;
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

  if (modoAuto) {
    iniciarAuto();
  } else {
    render();
  }
})();
