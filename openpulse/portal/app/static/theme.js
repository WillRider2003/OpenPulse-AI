"use strict";

(() => {
  const raiz = document.documentElement;
  const sistema = window.matchMedia("(prefers-color-scheme: dark)");
  const clave = "openpulse-theme";
  let guardado;
  try { guardado = localStorage.getItem(clave); } catch (_) {}
  const aplicar = (tema) => {
    raiz.dataset.theme = tema;
    document.querySelectorAll("[data-theme-toggle]").forEach((boton) => {
      const oscuro = tema === "dark";
      boton.setAttribute("aria-pressed", String(oscuro));
      boton.setAttribute("aria-label", oscuro ? "Cambiar a modo claro" : "Cambiar a modo oscuro");
      boton.title = boton.getAttribute("aria-label");
    });
  };
  aplicar(guardado || (sistema.matches ? "dark" : "light"));
  sistema.addEventListener("change", (evento) => { if (!guardado) aplicar(evento.matches ? "dark" : "light"); });
  document.addEventListener("DOMContentLoaded", () => {
    aplicar(raiz.dataset.theme);
    document.querySelectorAll("[data-theme-toggle]").forEach((boton) => {
      boton.addEventListener("click", () => {
        guardado = raiz.dataset.theme === "dark" ? "light" : "dark";
        try { localStorage.setItem(clave, guardado); } catch (_) {}
        aplicar(guardado);
      });
    });
    const aviso = document.querySelector("[data-login-error]");
    if (aviso && new URLSearchParams(location.search).has("error")) aviso.hidden = false;
    document.querySelectorAll("[data-year]").forEach((el) => { el.textContent = new Date().getFullYear(); });
    if ("IntersectionObserver" in window && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      raiz.classList.add("animate");
      const observer = new IntersectionObserver((entries) => entries.forEach((entry) => {
        if (entry.isIntersecting) { entry.target.classList.add("visible"); observer.unobserve(entry.target); }
      }), { threshold: 0.08 });
      document.querySelectorAll("[data-reveal]").forEach((el) => observer.observe(el));
    }
  });
})();
