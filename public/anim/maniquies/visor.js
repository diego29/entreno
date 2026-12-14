(() => {
  'use strict';
  const element = id => document.getElementById(id);
  const frames = [element('hombre'), element('mujer')];
  const exercise = element('exercise'), angle = element('angle'), speed = element('speed');
  const status = element('status'), play = element('play'), phase = element('phase');
  const percentage = element('percentage'), muscles = element('muscles');
  const animate = !matchMedia('(prefers-reduced-motion: reduce)').matches;
  const state = {exercise:exercise.value, phase:0, view:angle.value, orbit:0, tilt:0, muscles:false};
  const choices = Array.from(exercise.options, option => option.value).join(',');
  let playing = false, dirty = true, last = null, viewers = null;

  function loadFrame(frame) {
    const query = new URLSearchParams({ej:state.exercise, vars:choices, modelo:frame.id, compact:'1', control:'rig'});
    if (typeof window.startRepsFrame === 'function') window.startRepsFrame(frame, query);
    else frame.src = '../visor-ejercicios.html?' + query;
  }

  function setPlaying(value) {
    playing = value;
    last = null;
    play.textContent = value ? 'Pausar' : 'Reproducir';
  }

  function failure(message) {
    status.textContent = message;
    status.hidden = false;
    setPlaying(false);
    play.disabled = phase.disabled = true;
  }

  function refresh(now) {
    requestAnimationFrame(refresh);
    if (!viewers) return;
    if (playing && last !== null && now - last < 32 && !dirty) return;
    if (!playing && !dirty) return;
    if (playing && last !== null) {
      state.phase = (state.phase + Math.min(100, now - last) * Number(speed.value) / viewers[0].duration) % 1;
    }
    last = now;
    dirty = false;
    try {
      viewers.forEach(viewer => viewer.update(state));
      phase.value = Math.round(state.phase * 1000);
      percentage.value = Math.round(state.phase * 100) + ' %';
    } catch (error) {
      console.error(error);
      viewers = null;
      failure('No se pudo dibujar el movimiento. Recarga el visor.');
    }
  }

  play.addEventListener('click', () => setPlaying(!playing));
  phase.addEventListener('input', () => {
    setPlaying(false);
    state.phase = Number(phase.value) / 1000;
    dirty = true;
  });
  exercise.addEventListener('change', () => {
    state.exercise = exercise.value;
    state.phase = state.orbit = state.tilt = 0;
    state.view = angle.value = 'angulo';
    last = null;
    dirty = true;
  });
  angle.addEventListener('change', () => {
    state.view = angle.value;
    state.orbit = state.tilt = 0;
    dirty = true;
  });
  muscles.addEventListener('click', () => {
    state.muscles = !state.muscles;
    muscles.setAttribute('aria-pressed', state.muscles);
    dirty = true;
  });
  document.querySelectorAll('.camera').forEach(camera => {
    let previous;
    camera.addEventListener('pointerdown', event => {
      if (!event.isPrimary || event.button !== 0) return;
      camera.setPointerCapture(event.pointerId);
      previous = [event.clientX, event.clientY];
    });
    camera.addEventListener('pointermove', event => {
      if (!previous || !event.isPrimary) return;
      state.orbit -= (event.clientX - previous[0]) * .012;
      state.tilt = Math.max(-.55, Math.min(.85, state.tilt + (event.clientY - previous[1]) * .008));
      previous = [event.clientX, event.clientY];
      dirty = true;
    });
    camera.addEventListener('lostpointercapture', () => { previous = null; });
  });
  frames.forEach(loadFrame);
  const started = performance.now();
  const loadCheck = setInterval(() => {
    const candidates = frames.map(frame => frame.contentWindow.RepsRigViewer);
    if (candidates.every(Boolean)) {
      clearInterval(loadCheck);
      if (candidates.some(viewer => viewer.avatar !== 'hyper')) {
        failure('Uno de los modelos nuevos no cargó. Recarga el visor para reintentar.');
        return;
      }
      viewers = candidates;
      status.hidden = true;
      play.disabled = phase.disabled = false;
      setPlaying(animate);
    } else if (performance.now() - started > 45000) {
      clearInterval(loadCheck);
      failure('No se pudo cargar el visor 3D. Ábrelo en un navegador con WebGL.');
    }
  }, 100);
  requestAnimationFrame(refresh);
})();
