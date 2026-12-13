(function () {
  "use strict";
  const range = (min, max) => min + "-" + max;
  const stop = new Set(["dolor", "tecnica", "agotamiento"]);
  const easy = "facil";
  const normalized = value => String(value || "").trim().toLowerCase();
  const reduced = ["sueno", "alimentacion", "estres", "recuperacion"];

  function next({reps, load, feel, limit, target, step, cap = 12, frozen, same, experience, approval, maxLoad, format, unilateral}) {
    const out = (w, value, why, kind) => ({w, range: value, why, kind});
    const stay = why => out(load, target, why, "igual");
    if (stop.has(limit)) return stay("Revisa " + ({dolor:"el dolor",tecnica:"la técnica",agotamiento:"el agotamiento"})[limit] + " antes de ajustar la carga");
    if (frozen) return stay("Mantén la carga de referencia durante la descarga");
    if (same && !(experience >= 2)) return stay("El siguiente ajuste se aplica entre sesiones");
    if (reps < 6) return stay("Se registraron menos de 6 reps. Revisa la carga antes de la próxima serie.");
    if (reps >= cap && (feel === easy || feel === "media" || (feel === "dificil" && limit === "cardio"))) {
      if (unilateral && limit !== "ambos" && limit !== "cardio") {
        return stay("Confirma que ambos lados completaron las repeticiones con control");
      }
      if (same && approval) return stay("La subida de carga requiere aprobación del Coach");
      const nextLoad = Math.round((load + step) * 1000) / 1000;
      if (load <= 0 || step <= 0 || (maxLoad && nextLoad > maxLoad)) return stay("Conserva la carga disponible");
      const value = feel === easy ? range(8, 10) : range(6, 8);
      const reason = feel === "dificil" ? "La dificultad fue por falta de aire con técnica estable" :
        reps + " reps " + (feel === easy ? "fáciles" : "con esfuerzo medio");
      return out(nextLoad, value, reason + " · siguiente carga " + format(nextLoad) + " · meta " + value, "peso");
    }
    if (feel === easy && reps >= 8 && reps < cap) {
      const hi = reps >= 10 ? 12 : 10;
      const value = range(hi - 2, hi);
      const currentHi = Number(target.split("-").at(-1));
      if (hi > currentHi) return out(load, value, reps + " reps fáciles · misma carga · meta " + value, "rango");
    }
    return stay(reps + " reps · conserva la carga y busca " + target);
  }

  function weightInLb(load, unit) {
    return Number(load || 0) * (unit === "kg" ? 2.20462262185 : 1);
  }

  function comparable(log, exercise) {
    if (normalized(log.exName) !== normalized(exercise.name)) return false;
    return !log.exerciseVariant || !exercise.variantKey || log.exerciseVariant === exercise.variantKey;
  }

  function recordBest(logs, exercise, readWeight) {
    return Math.max(0, ...logs.filter(log => !log.dl && !log.example && comparable(log, exercise))
      .flatMap(log => (log.sets || []).filter(set => !set.prExcluded).map(readWeight)));
  }

  function recovery(sessions, planned) {
    const attempts = sessions.filter(s => !s.dl);
    const flagged = attempts.filter(s => s.energyStart === "bajo" &&
      (reduced.includes(s.energyReason) || (s.energyEnd === "bajo" && s.incomplete)));
    if (flagged.length < Math.max(2, Math.min(3, planned || 3))) return null;
    return flagged.length >= 4 ? "moderada" : "ligera";
  }

  function deloadSets(sets, level) {
    return Math.max(1, Math.round(Number(sets) * ({ligera:0.75, moderada:0.6, profunda:0.42}[level] || 0.75)));
  }

  function stagnation(logs, experience) {
    const count = experience >= 3 ? 5 : 4;
    const comparable = logs.filter(log => !log.dl && !log.example && Number(log.score) > 0).slice(0, count);
    if (comparable.length !== count) return false;
    return comparable.slice(0, -1).every(log => log.score <= comparable.at(-1).score * 1.015);
  }

  function plateau(logs, exercise, experience, readWeight) {
    const seen = new Set();
    const comparableLogs = logs.filter(log => comparable(log, exercise) && !log.dl && !log.example)
      .slice().sort((a,b) => b.date.localeCompare(a.date) || (b.createdAt||0)-(a.createdAt||0));
    const scores = [];
    for (const log of comparableLogs) {
      const key=log.workoutId||log.date;
      if (seen.has(key)) continue;
      seen.add(key);
      const score=Math.max(0, ...(log.sets||[]).filter(set=>!stop.has(set.limit))
        .map(set => readWeight(set) * (1 + Number(set.reps||0)/30)));
      scores.push({score});
    }
    return stagnation(scores,experience);
  }

  function rest(seconds, feel, limit) {
    if (!seconds || (feel !== "dificil" && limit !== "cardio" && limit !== "agotamiento")) return seconds;
    return Math.min(300, seconds + 30);
  }

  function effortHTML(unilateral) {
    return '<label class="f">¿Qué limitó la serie? <select id="reps-effort-limit" class="inp">' +
      '<option value="">Esfuerzo normal</option>' +
      (unilateral ? '<option value="ambos">Ambos lados completados con control</option>' : '') +
      '<option value="cardio">' + (unilateral ? 'Falta de aire · ambos lados con control' : 'Falta de aire · técnica estable') + '</option>' +
      '<option value="tecnica">Pérdida de técnica</option><option value="agotamiento">Agotamiento general</option>' +
      '<option value="dolor">Dolor o molestia</option></select></label>';
  }

  const energyReasons = {
    sueno: "Dormí poco", alimentacion: "Alimentación", estres: "Estrés", recuperacion: "Recuperación insuficiente",
    descansos: "Descansos cortos", otro: "Otro motivo", omitir: "Prefiero omitir"
  };

  function energyHTML(title = "¿Por qué tienes poca energía?", attribute = "energy-reason") {
    return '<div class="card stack"><div class="eyebrow">' + title + '</div>' +
      Object.entries(energyReasons).map(([key, label]) => '<button class="btn" data-' + attribute + '="' + key + '">' + label + '</button>').join("") + '</div>';
  }

  const trophy = `<svg aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128"><defs><linearGradient id="repsCup" x1="0" y1="0" x2="1" y2="1" gradientUnits="objectBoundingBox"><stop stop-color="#FFE789"/><stop offset=".44" stop-color="#FFBF2D"/><stop offset="1" stop-color="#C77710"/></linearGradient><linearGradient id="repsRim" x1="0" y1="0" x2="0" y2="1" gradientUnits="objectBoundingBox"><stop stop-color="#FFF1AB"/><stop offset="1" stop-color="#E9A21E"/></linearGradient><linearGradient id="repsBase" x1="0" y1="0" x2="0" y2="1" gradientUnits="objectBoundingBox"><stop stop-color="#394354"/><stop offset="1" stop-color="#151A25"/></linearGradient></defs><ellipse cx="64" cy="116" rx="39" ry="4" fill="#6E4108" opacity=".16"/><path d="M36 25H16v7c0 17 11 28 29 28m47-35h20v7c0 17-11 28-29 28" fill="none" stroke="#8E500B" stroke-width="8" stroke-linejoin="round"/><path d="M35 24H16v7c0 16 10 26 27 28m50-35h19v7c0 16-10 26-27 28" fill="none" stroke="#E8A520" stroke-width="5" stroke-linejoin="round"/><path d="M54 69h20v9c0 7 4 12 11 16v5H43v-5c7-4 11-9 11-16Z" fill="url(#repsCup)" stroke="#9D590C" stroke-width="1.8" stroke-linejoin="round"/><path d="M58 76h7v9l-9 9h-7c6-6 9-11 9-18Z" fill="#FFE286"/><path d="M31 19h66l-3 21C91 61 79 75 64 75S37 61 34 40Z" fill="url(#repsCup)" stroke="#9D590C" stroke-width="1.8" stroke-linejoin="round"/><path d="M86 22h10l-3 18C90 60 79 73 65 74c11-8 17-24 21-52Z" fill="#B56A0E" opacity=".72"/><path d="M38 25h10c0 23 6 38 16 46-13-4-22-18-26-46Z" fill="#FFF1AA" opacity=".75"/><path d="m64 33 3.7 7.5 8.3 1.2-6 5.9 1.4 8.3-7.4-4-7.4 4 1.4-8.3-6-5.9 8.3-1.2Z" fill="#F3A51C" stroke="#AB6610" stroke-width="1.25" stroke-linejoin="round"/><path d="m64 33 3.7 7.5 8.3 1.2-12 1.7-7.4 12.5 1.4-8.3-6-5.9 8.3-1.2Z" fill="#FFDB6A"/><rect x="27" y="14" width="74" height="9" rx="4.5" fill="url(#repsRim)" stroke="#A8600B" stroke-width="1.4"/><path d="M34 17.3h53" stroke="#FFF2AA" stroke-width="1.5" stroke-linecap="round"/><path d="M39 97a3 3 0 0 1 3-3h44a3 3 0 0 1 3 3v14H39Z" fill="url(#repsBase)" stroke="#121722" stroke-width="1.2"/><rect x="48" y="98" width="32" height="9" rx="2" fill="url(#repsRim)"/><path d="M54 102.5h20" stroke="#875016" stroke-width="1.2" stroke-linecap="round"/><rect x="33" y="110" width="62" height="6" rx="2" fill="#151A24"/><path d="M108 8v8m-4-4h8M20 65v6m-3-3h6" stroke="#A75E12" stroke-width="1.45" stroke-linecap="round"/></svg>`;

  window.REPS_TRAINING = {trophy, next, weightInLb, comparable, recordBest, recovery, deloadSets, plateau, rest, effortHTML, energyHTML};
})();
