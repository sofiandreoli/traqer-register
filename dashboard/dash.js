// Lo mínimo del `dash` del dashboard de claude.ai que usa la página, para que corra sola.
// Las fuentes salen de window.TQ_DATOS (datos.js, lo genera actualizar.py).
(function () {
  const fuentes = window.TQ_DATOS || {};
  const calcs = {};
  const draws = {};
  let cache = {};

  function data(id) {
    if (id in cache) return cache[id];
    let d;
    if (calcs[id]) {
      try {
        d = { status: 'ok', data: calcs[id].fn(...calcs[id].inputs.map((i) => data(i).data)) };
      } catch (e) {
        console.error('dash.calc ' + id, e);
        d = { status: 'error', data: [], message: String(e) };
      }
    } else if (Array.isArray(fuentes[id])) {
      d = { status: 'ok', data: fuentes[id] };
    } else {
      d = { status: 'error', data: [], message: 'Falta la fuente ' + id + ' en datos.js' };
    }
    cache[id] = d;
    return d;
  }

  function render() {
    cache = {};
    for (const el of document.querySelectorAll('[data-draw]')) {
      const fn = draws[el.dataset.draw];
      if (!fn) continue;
      try {
        fn(el);
      } catch (e) {
        console.error('dash.draw ' + el.dataset.draw, e);
      }
    }
  }

  window.dash = {
    colors: ['var(--tq-serie)'],
    calc: (id, def) => { calcs[id] = def; },
    draw: (name, fn) => { draws[name] = fn; },
    data,
  };

  document.addEventListener('DOMContentLoaded', () => {
    if (!window.TQ_DATOS) console.error('No se cargó datos.js: corré dashboard/actualizar.py');
    render();
    let ancho = window.innerWidth;
    let timer;
    window.addEventListener('resize', () => {
      if (window.innerWidth === ancho) return;
      ancho = window.innerWidth;
      clearTimeout(timer);
      timer = setTimeout(render, 150);
    });
  });
})();
