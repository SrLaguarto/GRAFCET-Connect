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
  var modoAuto = !movimientoReducido;
  var temporizador = null;
  var pasoAuto = 0;

  function actualizarPastilla(el, val) {
    el.classList.toggle("activa", val === 1);
    var pastilla = el.querySelector(".pastilla-bool");
    if (pastilla) {
      pastilla.textContent = String(val);
    }
    if (el.tagName === "BUTTON") {
      el.setAttribute("aria-pressed", val === 1 ? "true" : "false");
    }
  }

  function render() {
    svg.setAttribute("data-estado", etapa === 1 ? "e1" : "e0");
    svg.setAttribute("data-marcha", marcha === 1 ? "1" : "0");
    svg.setAttribute("data-paro", paro === 1 ? "1" : "0");
    actualizarPastilla(btnMarcha, marcha);
    actualizarPastilla(btnParo, paro);
    actualizarPastilla(filaMotor, etapa === 1 ? 1 : 0);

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

  function iniciarAuto() {
    if (temporizador) {
      clearInterval(temporizador);
    }
    modoAuto = true;
    pasoAuto = 0;
    etapa = 0;
    marcha = 0;
    paro = 1;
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

  btnMarcha.addEventListener("click", function () {
    detenerAuto();
    marcha = marcha === 1 ? 0 : 1;
    evaluar();
  });

  btnParo.addEventListener("click", function () {
    detenerAuto();
    paro = paro === 1 ? 0 : 1;
    evaluar();
  });

  if (btnReset) {
    btnReset.addEventListener("click", function () {
      detenerAuto();
      etapa = 0;
      marcha = 0;
      paro = 1;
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
