(function () {
  "use strict";
  const prefix = "reps-workout-outbox:";
  const sending = new Set();

  function workoutId(clientId, startedAt) {
    if (!clientId || !Number.isSafeInteger(startedAt) || startedAt <= 0) {
      throw new Error("Identidad de entrenamiento incompleta");
    }
    return "r_" + encodeURIComponent(clientId) + "_" + startedAt;
  }

  function enqueue(owner, clientId, startedAt, items, delivery) {
    const workout = workoutId(clientId, startedAt);
    const previous = entries(owner).find(item => item.workout === workout && !item.conflict);
    if (previous) return previous.attempt;
    const attempt = crypto.randomUUID();
    const docs = items.map(({path, data}) => ({
      path,
      data: {...data, clientId, startedAt, workoutId: workout, saveAttempt: attempt}
    }));
    localStorage.setItem(prefix + attempt, JSON.stringify({owner, clientId, startedAt, workout, attempt, docs, delivery}));
    return attempt;
  }

  function entries(owner) {
    return Object.keys(localStorage).filter(key => key.startsWith(prefix)).map(key => {
      try { return JSON.parse(localStorage.getItem(key)); }
      catch { return null; }
    }).filter(item => item?.owner === owner);
  }

  function show(owner, confirmed = false) {
    let status = document.getElementById("workout-sync-status");
    const list = entries(owner);
    if (!status && (list.length || confirmed)) {
      status = document.createElement("div");
      status.id = "workout-sync-status";
      status.setAttribute("role", "status");
      status.style.cssText = "position:fixed;top:env(safe-area-inset-top,0px);left:50%;transform:translateX(-50%);z-index:120;color:white;background:#202632;border:1px solid #667185;border-radius:12px;padding:7px 12px;font:600 12px system-ui;text-align:center;pointer-events:none";
      document.body.append(status);
    }
    if (!status) return;
    const conflicts = list.filter(item => item.conflict).length;
    const pending = list.length - conflicts;
    const message = [
      conflicts && "Cierre en conflicto · copia local conservada",
      pending && "Guardado en el teléfono · pendiente de sincronizar",
      !list.length && confirmed && "Entrenamiento confirmado por el servidor"
    ].filter(Boolean).join(" · ");
    status.textContent = message;
    status.hidden = !message;
    if (!list.length && confirmed) setTimeout(() => {
      if (status.textContent === message) status.hidden = true;
    }, 5000);
  }

  async function flush(db, owner) {
    if (!owner) return;
    show(owner);
    if (!db || navigator.onLine === false) return;
    for (const item of entries(owner)) {
      if (item.conflict || sending.has(item.attempt)) continue;
      const key = prefix + item.attempt;
      sending.add(item.attempt);
      try {
        const state = await db.commitWorkout(item);
        if (state === "conflict") {
          localStorage.setItem(key, JSON.stringify({...item, conflict: true}));
          show(owner);
          continue;
        }
        if (localStorage.getItem(key)) {
          localStorage.removeItem(key);
          show(owner, true);
          if (item.delivery) dispatchEvent(new CustomEvent("reps-workout-confirmed", {detail:item.delivery}));
        }
        db.clearWorkoutLive(item.clientId, item.startedAt).catch(() => {});
      } catch {
        // Network, authentication and server failures keep the operation available for retry.
      } finally {
        sending.delete(item.attempt);
      }
    }
  }

  function mergeLogged(previous, incoming, previousExercises, incomingExercises) {
    const next = incoming.map(row => row.slice());
    let changed = false;
    for (const [ei, row] of previous.entries()) {
      if (!row.some(Boolean)) continue;
      const priorExercise = previousExercises[ei], exercise = incomingExercises[ei];
      if (!exercise || exercise.name !== priorExercise.name ||
          (priorExercise.variantKey && exercise.variantKey && priorExercise.variantKey !== exercise.variantKey)) return null;
      for (const [si, set] of row.entries()) {
        if (!set) continue;
        if (si >= next[ei].length) return null;
        const other = next[ei][si];
        if (!other || (set.loggedAt||0) > (other.loggedAt||0)) {
          next[ei][si] = set;
          changed = true;
        }
      }
    }
    return {next, changed};
  }

  function watch(connection, owner) {
    const retry = () => { try { flush(connection(), owner()).catch(() => {}); } catch {} };
    addEventListener("online", retry);
    document.addEventListener("visibilitychange", () => { if (!document.hidden) retry(); });
    setInterval(retry, 12000);
  }

  const pending = (owner, clientId, startedAt) => entries(owner).some(item => item.clientId === clientId && item.startedAt === startedAt);
  window.REPS_SYNC = {workoutId, enqueue, flush, watch, pending, mergeLogged};
})();
