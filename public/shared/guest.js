(function () {
  "use strict";
  const key = "reps-guest-v1";
  const modeKey = "reps-guest-active";

  function read() {
    const raw = localStorage.getItem(key);
    if (raw === null) return {profile: null, workouts: {}};
    const data = JSON.parse(raw);
    if (!data || typeof data.workouts !== "object" || !data.workouts) {
      throw new Error("No se pudo leer el perfil de prueba");
    }
    return data;
  }

  function saveProfile(profile) {
    const data = read();
    localStorage.setItem(key, JSON.stringify({...data, profile}));
  }

  function saveWorkout(id, items) {
    const data = read();
    if (Object.hasOwn(data.workouts, id)) return data;
    const summary = items.find(item => item.path === "sessions/" + id)?.data;
    if (!summary) throw new Error("Falta el resumen del entrenamiento");
    const logs = items.filter(item => item.path.startsWith("logs/")).map(item => ({
      ...item.data, workoutId: id
    }));
    data.workouts[id] = {summary: {...summary, workoutId: id}, logs};
    localStorage.setItem(key, JSON.stringify(data));
    return data;
  }

  async function library() {
    const get = async url => {
      const response = await fetch(url);
      if (!response.ok) throw new Error("No se pudo abrir el catálogo de ejercicios");
      return response.json();
    };
    const [seed, catalogue] = await Promise.all([
      get("../seed/inicial.json"),
      get("../anim/catalogo.json")
    ]);
    const exercises = Object.fromEntries(Object.entries(seed.library || {}).map(
      ([id, exercise]) => [id, {id, ...exercise}]
    ));
    for (const exercise of catalogue.ejercicios || []) {
      if (!exercise.lib?.pattern) continue;
      const id = exercise.lib.libId || "guest_" + exercise.id;
      exercises[id] = {...exercises[id], ...exercise.lib, id, img: "anim:" + exercise.id};
    }
    return exercises;
  }

  const active = () => localStorage.getItem(modeKey) === "1";
  function setActive(enabled) {
    if (enabled) localStorage.setItem(modeKey, "1");
    else localStorage.removeItem(modeKey);
  }

  window.REPS_GUEST = {id:"guest-local", read, saveProfile, saveWorkout, library, active, setActive};
})();
