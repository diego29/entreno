// P0: la clave de una serie es su posición dentro de la sesión.
export function reconcileLive(base, local, remote) {
  const same = (a,b) => JSON.stringify(a) === JSON.stringify(b);
  if (!remote || remote.startedAt !== local.startedAt || base?.startedAt !== local.startedAt)
    return {blocked:true};
  const results = {...remote.results}, conflicts = [];
  const before=base.results || {}, mine=local.results || {};
  const metric = x => x ? [String(x.reps),Number(x.w||0),x.unit||'',x.feel||'',x.xp,x.plates,x.bar,x.load] : null;
  const equal=(x,y)=>same(metric(x),metric(y));
  if (!same(local.plan,remote.plan) && !same(remote.plan,base.plan)) return {blocked:true};
  if (!same(local.plan,base.plan) && remote.rev!==base.rev) return {blocked:true};
  for (const key of new Set([...Object.keys(before),...Object.keys(mine),...Object.keys(results)])) {
    const a=before[key], b=mine[key], c=results[key];
    if (equal(b,c)) continue;
    if (equal(a,b)) continue;
    if(remote.updatedBy===local.updatedBy&&remote.rev<=local.rev){ if(b)results[key]=b;else delete results[key];continue; }
    if (!equal(a,c)) { conflicts.push({key,b,c}); continue; }
    if (b) results[key]=b; else delete results[key];
  }
  const newer = (remote.rev||0) > (base.rev||0) && remote.updatedBy!==local.updatedBy;
  const data = {...local,results,rev:Math.max(local.rev||0,(remote.rev||0)+1)};
  if (newer && (remote.k||0)>=(local.k||0)) {
    for(const k of ['phase','k','restEnd','restTotal','draft','skipped','sskip'])
      if(k in remote)data[k]=remote[k];
  }
  return {data,conflicts};
}
// end-p0
// Merge only the days edited in this form. Firestore may retry this function.
export function mergeRoutine(before, edited, current) {
  const same=(a,b)=>a===b||!!(a&&b&&typeof a==="object"&&typeof b==="object"&&
    Array.isArray(a)===Array.isArray(b)&&Object.keys(a).length===Object.keys(b).length&&
    Object.keys(a).every(k=>Object.hasOwn(b,k)&&same(a[k],b[k])));
  const result={...current};
  for(const day of new Set([...Object.keys(before),...Object.keys(edited)])){
    if(same(before[day],edited[day])||same(current[day],edited[day]))continue;
    if(!same(before[day],current[day]))throw Error("routine-conflict");
    if(Object.hasOwn(edited,day))result[day]=edited[day];
    else delete result[day];
  }
  return result;
}
// end-routine

// Conexión con Firebase para las dos apps. Expone window.FBready (una promesa) con:
//   configured, auth (user, onUser, google, anon, out), db (collection, query, doc, batch), assets (o null)
import * as CFG from "./firebase-config.js";
const { firebaseConfig, storageEnabled } = CFG;

const V = "10.12.2";
const base = `https://www.gstatic.com/firebasejs/${V}/`;

// La app puede pedir la conexión antes o después de que cargue este archivo:
// avisamos por las dos vías (window.FBready y window.__fbResolve) para que nunca se quede esperando.
let resolveFB, api_;
if (!window.FBready) window.FBready = new Promise(r => (resolveFB = r));
const done = api => {
  api_ = api;
  if (resolveFB) resolveFB(api);
  if (window.__fbResolve) window.__fbResolve(api);
  window.__fbApi = api;
};

async function start() {
  // El panel integrado comparte la sesión y el transporte de la app principal.
  if (window.parent !== window && new URLSearchParams(location.search).get("embed") === "1") {
    try {
      const host = window.parent.__fbApi;
      if (host?.configured && host.db?.doc("meta/trainer").getServer) {
        done(host);
        return;
      }
    } catch {} // Un iframe de otro origen debe iniciar su propia sesión.
  }
  if (!firebaseConfig.apiKey || firebaseConfig.apiKey === "PEGA_AQUI") {
    done({ configured: false });
    return;
  }
  const [{ initializeApp }, A, F, St] = await Promise.all([
    import(base + "firebase-app.js"),
    import(base + "firebase-auth.js"),
    import(base + "firebase-firestore.js"),
    storageEnabled ? import(base + "firebase-storage.js") : Promise.resolve(null)
  ]);
  const app = initializeApp(firebaseConfig);
  const auth = A.getAuth(app);
  let fs;
  // Conexión en tiempo real (streaming); si la red la bloquea, Firestore cambia solo a long polling
  try { fs = F.initializeFirestore(app, { experimentalAutoDetectLongPolling: true, localCache: F.persistentLocalCache({ tabManager: F.persistentMultipleTabManager() }) }); }
  catch (e) { try { fs = F.initializeFirestore(app, { experimentalAutoDetectLongPolling: true }); } catch (e2) { fs = F.getFirestore(app); } }

  // Nunca dejar la app colgada esperando al servidor
  const timeout = (p, ms) => Promise.race([p, new Promise((_, rej) => setTimeout(() => rej({ code: "timeout", message: "El servidor no respondió en " + Math.round(ms / 1000) + " s" }), ms))]);
  const writeErr = e => window.dispatchEvent(new CustomEvent("fb-write-error", { detail: errCode(e) }));
  // Escrituras: si el servidor tarda, seguimos (quedan en cola y se envían al reconectar); un rechazo posterior se avisa con fb-write-error
  const write = async (p, confirm) => {
    if (confirm) { try { return await timeout(p, 15000); } catch (e) { throw e.code === "timeout" ? e : errCode(e); } }
    p.catch(writeErr);
    try { await timeout(p, 4000); } catch (e) { if (e.code !== "timeout") throw errCode(e); }
  };

  const clean = d => JSON.parse(JSON.stringify(d, (k, v) => v === undefined ? null : v));
  const wrapSnap = snap => ({ docs: snap.docs.map(d => ({ id: d.id, data: () => d.data() })) });
  const errCode = e => ({ code: e?.code === "permission-denied" ? "permission_denied" : (e?.code || "unavailable"), message: e?.message || "" });
  // Acceso: esperar confirmación real, incluso si primero llega un documento
  // vacío desde caché. El SDK reconecta el listener al recuperar la red.
  function readServer(r, slow) {
    return new Promise((resolve, reject) => {
      let stop, retry, closed = false, attempts = 0;
      const warning = setTimeout(() => slow?.(), 6000);
      const limit = setTimeout(() => finish({code:"timeout", message:"Sin respuesta del servidor en 30 s"}), 30000);
      function finish(error, data) {
        if (closed) return;
        closed = true;
        clearTimeout(warning);
        clearTimeout(limit);
        clearTimeout(retry);
        stop?.();
        if (error) reject(errCode(error));
        else resolve(data);
      }
      function listen() {
        if (closed) return;
        try {
          stop = F.onSnapshot(r, {includeMetadataChanges:true}, snap => {
            if (snap.metadata.fromCache || snap.metadata.hasPendingWrites) return;
            finish(null, snap.exists() ? {id:snap.id, ...snap.data()} : null);
          }, error => {
            if (closed) return;
            // Solo los errores terminales de la suscripción requieren otra alta.
            if (["unavailable","deadline-exceeded","aborted"].includes(error.code) && attempts < 3) {
              retry = setTimeout(listen, 750 * 2 ** attempts++);
            } else finish(error);
          });
        } catch (error) { finish(error); }
      }
      listen();
    });
  }
  const liveChains=new Map();
  const liveKey=(uid,id)=>'reps:p0:'+uid+':'+id;
  function liveNotice(message){
    let n=document.getElementById('reps-sync-p0');
    if(!n){n=document.createElement('div');n.id='reps-sync-p0';n.role='status';
      n.style.cssText='position:fixed;top:env(safe-area-inset-top,0px);left:5%;width:90%;text-align:center;background:#232631;color:white;padding:8px;z-index:999999;pointer-events:none;border-radius:10px';
      document.body.append(n)}
    n.textContent=message;clearTimeout(n.timer);n.hidden=false;n.timer=setTimeout(()=>n.hidden=true,4200);
  }
  window.addEventListener('offline',()=>liveNotice('Sin conexión · cambios pendientes'));
  window.addEventListener('online',()=>liveNotice('Red disponible · reconectando'));
  function pendingLive(id){
    try{
      const uid=auth.currentUser?.uid;
      if(uid)return JSON.parse(localStorage.getItem(liveKey(uid,id))||'null');
    }catch{}
  }
  function liveWrite(r,d,base,role){
    const user=auth.currentUser?.uid;
    if(!user||!d?.startedAt||!d.results)return Promise.reject(Error('invalid-live-session'));
    const pending=pendingLive(r.id);
    if(pending?.d?.startedAt&&pending.d.startedAt!==d.startedAt){
      liveNotice('Hay otra sesión pendiente de sincronización');
      return Promise.reject(Error('session-changed'));
    }
    if(pending?.d?.startedAt===d.startedAt&&pending.role===role){
      // Keep the original common ancestor across consecutive offline edits.
      base=pending.base;
    }else if(!base?.startedAt||!base.results||base.startedAt!==d.startedAt){
      // Initial creation stays in the persistent Firestore queue.
      return write(F.setDoc(r,clean(d)));
    }
    const id=liveKey(user,r.id),item=clean({base,d,role}),raw=JSON.stringify(item);
    try{localStorage.setItem(id,raw)}catch{liveNotice('Sin espacio para la copia local');return Promise.reject(Error('storage-full'))}
    if(!navigator.onLine){liveNotice('Guardado en el celular · envío pendiente');return Promise.resolve('pending')}
    const send=async()=>{
      if(auth.currentUser?.uid!==user||localStorage.getItem(id)!==raw)return;
      let choice=null;
      while(true){
        const outcome=await F.runTransaction(fs,async tx=>{
          const snap=await tx.get(r);
          if(auth.currentUser?.uid!==user||localStorage.getItem(id)!==raw)return 'skip';
          const remote=snap.data();
          const m=reconcileLive(item.base,item.d,remote);
          if(m.blocked)return 'blocked';
          if(m.conflicts.length){
            if(choice?.rev!==remote.rev)return {rev:remote.rev, conflicts:m.conflicts};
            for(const {key,b,c} of m.conflicts){
              const value=choice.mine?b:c;
              if(value)m.data.results[key]=value;else delete m.data.results[key];
            }
          }
          const peer=role==='coach'?'hbC':'hbT';
          m.data[peer]=remote[peer]||0;
          if(JSON.stringify(m.data.results)!==JSON.stringify(item.d.results)||m.data.k!==item.d.k)
            m.data.updatedBy='p0-merge';
          tx.set(r,clean(m.data));return 'saved';
        });
        if(outcome==='skip'||localStorage.getItem(id)!==raw)return;
        if(outcome==='blocked'){localStorage.setItem(id+':backup',raw);if(localStorage.getItem(id)===raw)localStorage.removeItem(id);liveNotice('Sesión diferente · copia local pendiente de revisión');throw Error('session-changed')}
        if(outcome==='saved'){
          if(localStorage.getItem(id)===raw){
            localStorage.removeItem(id);
            if(Date.now()-d.updatedAt>4000)liveNotice('Entrenamiento sincronizado');
          }
          return
        }
        const desc=v=>v?v.reps+' reps · '+(v.w||0)+' '+(v.unit||'kg')+' '+(v.feel||''):'sin registro';
        const lines=outcome.conflicts.map(({key,b,c})=>{const [e,s]=key.split('-').map(Number);return 'Ejercicio '+(e+1)+' · serie '+(s+1)+'\nAquí '+desc(b)+'\nCompartida '+desc(c)}).join('\n');
        if(document.hidden)throw Error('review-on-resume');
        const mine=window.confirm(lines+'\nAceptar para conservar las locales. Cancelar para revisar la compartida.');
        if(!mine&&!window.confirm('¿Conservar las compartidas? Cancelar deja la copia pendiente.'))throw Error('review-later');
        localStorage.setItem(id+':backup',JSON.stringify({item,outcome}));
        choice={mine,rev:outcome.rev};
      }
    };
    const p=(liveChains.get(id)||Promise.resolve()).catch(()=>{}).then(send);
    liveChains.set(id,p);
    p.then(()=>{},()=>liveNotice('Cambios pendientes · revisa tu conexión o la sesión')).finally(()=>{if(liveChains.get(id)===p)liveChains.delete(id)});
    return p;
  }
  const deferred=new Set();
  function retryLive(){
    const user=auth.currentUser?.uid;if(!user||document.hidden||!navigator.onLine)return;
    const prefix='reps:p0:'+user+':';
    for(const key of Object.keys(localStorage)){
      if(!key.startsWith(prefix)||key.endsWith(':backup')||liveChains.has(key)||deferred.has(key))continue;
      try{
        const {base,d,role}=JSON.parse(localStorage.getItem(key));
        if(!d?.clientId||key!==prefix+d.clientId)continue;
        liveWrite(F.doc(fs,'live',d.clientId),d,base,role).catch(e=>{
          if(['review-later','review-on-resume'].includes(e.message))deferred.add(key);
        });
      }catch{}
    }
  }
  A.onAuthStateChanged(auth,()=>setTimeout(retryLive,1200));
  window.addEventListener('online',retryLive);
  window.addEventListener('pageshow',retryLive);
  setInterval(retryLive,30000);
  document.addEventListener('visibilitychange',()=>{deferred.clear();retryLive()});
  const wrapRef = r => ({
    saveRoutine: (before, patch) => {
      const uid=auth.currentUser?.uid;
      if(!uid||auth.currentUser.isAnonymous||r.parent.path!=="clients")throw Error("coach-only");
      const data=clean(patch), base=clean(before);
      return F.runTransaction(fs,async tx=>{
        const trainer=await tx.get(F.doc(fs,"meta/trainer"));
        if(trainer.data()?.uid!==uid||auth.currentUser?.uid!==uid)throw Error("coach-only");
        const snap=await tx.get(r), client=snap.data();
        if(!snap.exists()||client.solo||(client.self&&client.self!==uid))throw Error("coach-only");
        const routine=mergeRoutine(base,data.routine,client.routine||{});
        tx.update(r,{...data,routine});
      });
    },

    pendingLive: startedAt => {
      const pending=pendingLive(r.id);
      return !!pending&&pending.d.startedAt===startedAt;
    },
    liveP0: (d,b,role) => liveWrite(r,d,b,role),
    getServer: slow => readServer(r, slow),
    cached: async () => {
      try {
        const s=await F.getDocFromCache(r);
        return s.exists()&&!s.metadata.hasPendingWrites?{id:s.id,...s.data()}:null;
      } catch {return null}
    },
    // Un fallo de caché no indica que se haya eliminado el plan del cliente.
    watchExisting: (cb,err) => {
      return F.onSnapshot(r, {includeMetadataChanges:true}, s => {
        if (!s.exists() && (s.metadata.fromCache || s.metadata.hasPendingWrites)) return;
        cb(s.exists() ? {id:s.id, ...s.data()} : null);
      }, e => err(errCode(e)));
    },
    watchServer: (cb,err) => F.onSnapshot(r,{includeMetadataChanges:true},s=>{
      if(!s.metadata.fromCache&&!s.metadata.hasPendingWrites)cb(s.exists()?s.data():null)
    },e=>err(errCode(e))),
    get: async () => { try { const s = await timeout(F.getDoc(r), 12000); return s.exists() ? { id: s.id, ...s.data() } : null; } catch (e) { throw e?.code === "timeout" ? e : errCode(e); } },
    // v58: limpia valores "undefined" (Firestore rechaza todo el guardado si hay uno, p. ej. al asignar una rutina base)
    set: (d, opt) => { try { return write(F.setDoc(r, clean(d)), opt?.confirm); } catch (e) { return Promise.reject(errCode(e)); } },
    update: (d, opt) => { try { return write(F.setDoc(r, clean(d), { mergeFields: Object.keys(d) }), opt?.confirm); } catch (e) { return Promise.reject(errCode(e)); } }, // reemplaza solo esos campos
    delete: () => {
      if(r.parent.path==='live'&&auth.currentUser?.uid){
        const key=liveKey(auth.currentUser.uid,r.id);
        try{
          const raw=localStorage.getItem(key);
          if(raw){localStorage.setItem(key+':backup',raw);localStorage.removeItem(key)}
        }catch{liveNotice('No se pudo respaldar la sesión pendiente')}
      }
      return write(F.deleteDoc(r))
    },
    onSnapshot: (cb, err) => F.onSnapshot(r, s => cb(s.exists() ? { id: s.id, ...s.data() } : null), e => err && err(errCode(e)))
  });
  const listen = (q, cb, err) => F.onSnapshot(q, s => cb(wrapSnap(s)), e => err && err(errCode(e)));
  const db = {
    collection: path => ({ onSnapshot: (cb, err) => listen(F.collection(fs, path), cb, err) }),
    query: (path, field, value) => ({
      onSnapshot: (cb, err) => listen(F.query(F.collection(fs, path), F.where(field, "==", value)), cb, err),
      get: async () => wrapSnap(await timeout(F.getDocs(F.query(F.collection(fs, path), F.where(field, "==", value))), 12000))
    }),
    doc: path => wrapRef(F.doc(fs, path)),
    batchSet: async (items) => { // [{path, data}] en bloques de 400
      for (let i = 0; i < items.length; i += 400) {
        const b = F.writeBatch(fs);
        items.slice(i, i + 400).forEach(it => b.set(F.doc(fs, it.path), clean(it.data)));
        await write(b.commit());
      }
    }
  };
  let assets = null;
  if (St) {
    const storage = St.getStorage(app);
    assets = {
      upload: async file => {
        const id = Date.now().toString(36) + "-" + (file.name || "img").replace(/[^\w.-]/g, "_");
        const r = St.ref(storage, "gifs/" + id);
        try { await St.uploadBytes(r, file, { contentType: file.type }); }
        catch (e) { throw { code: e?.code === "storage/unauthorized" ? "not_granted" : "upstream_error" }; }
        return { id, url: await St.getDownloadURL(r) };
      }
    };
  }

  // ---------- Notificaciones push (Firebase Cloud Messaging + worker de Cloudflare) ----------
  const vapidKey = CFG.vapidKey || "", pushUrl = (CFG.pushUrl || "").replace(/\/+$/, "");
  const isIOS = /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  const standalone = matchMedia("(display-mode: standalone)").matches || navigator.standalone === true;
  const devId = () => { let d = ""; try { d = localStorage.getItem("entreno-dev") || ""; if (!d) { d = "d" + Math.random().toString(36).slice(2, 12); localStorage.setItem("entreno-dev", d); } } catch (e) { d = "d" + Math.random().toString(36).slice(2, 12); } return d; };
  let M = null;
  // App de Android (APK): trae su propio token de avisos nativos en ?fcm=... Se guarda y se usa en lugar del de Chrome.
  const NATIVE = (() => { try { const u = new URL(location.href), t = u.searchParams.get("fcm");
      if (t) { localStorage.setItem("entreno-native-fcm", t); u.searchParams.delete("fcm"); history.replaceState(history.state, "", u.pathname + u.search + u.hash); }
      return localStorage.getItem("entreno-native-fcm") || ""; } catch (e) { return ""; } })();
  // ¿Se abrió desde el APK? Android lo marca en document.referrer la primera vez que carga.
  // El APK se anuncia con ?apk=VERSION (y ?fcmerr=... si Android no le dio token). Se guarda para el diagnóstico.
  const APK = (() => { try { const u = new URL(location.href), v = u.searchParams.get("apk"), er = u.searchParams.get("fcmerr");
      if (v) { localStorage.setItem("entreno-apk", v); localStorage.setItem("entreno-apk-err", er || ""); u.searchParams.delete("apk"); u.searchParams.delete("fcmerr"); history.replaceState(history.state, "", u.pathname + u.search + u.hash); }
      else if (/^android-app:\/\/com\.entreno\./.test(document.referrer) && !localStorage.getItem("entreno-apk")) localStorage.setItem("entreno-apk", "1.0/1.1");
      return localStorage.getItem("entreno-apk") || ""; } catch (e) { return ""; } })();
  // v90: app de Android "Reps" (WebView propio): los avisos los maneja Android, no Chrome
  const RN = (() => { try { return window.RepsNative || null; } catch (e) { return null; } })();
  const rnStatus = () => { try { return RN.notifStatus(); } catch (e) { return "ok"; } };
  const token = async () => {
    if (NATIVE) return NATIVE;
    if (RN) throw { code: "sin-token-nativo", message: (() => { try { return RN.tokenError(); } catch (e) { return ""; } })() };
    M = M || await import(base + "firebase-messaging.js");
    if (!(await M.isSupported())) throw { code: "unsupported" };
    const reg = await navigator.serviceWorker.ready;
    return M.getToken(M.getMessaging(app), { vapidKey, serviceWorkerRegistration: reg });
  };
  const saveToken = async (owner, t) => {
    await F.setDoc(F.doc(fs, `push/${owner}/devices/${devId()}`), { token: t, at: Date.now(), ua: navigator.userAgent.slice(0, 120), ...(NATIVE && t === NATIVE ? { native: "android" } : {}) });
    try { localStorage.setItem("entreno-push-owner", owner); } catch (e) {}
  };
  const push = {
    configured: !!(vapidKey && pushUrl),
    // "granted" | "default" | "denied" | "ios-home" (iPhone: falta agregar a inicio) | "unsupported" | "off" (sin configurar)
    state() {
      if (!vapidKey || !pushUrl) return "off";
      if (RN) return rnStatus() === "off" ? "denied" : "granted";
      if (!("serviceWorker" in navigator) || !("PushManager" in window) || !("Notification" in window)) return isIOS && !standalone ? "ios-home" : "unsupported";
      return Notification.permission;
    },
    // v58: apagar/encender los avisos en este teléfono (sin tocar el permiso del navegador)
    isOff(owner) { try { return localStorage.getItem("entreno-push-off-" + owner) === "1"; } catch (e) { return false; } },
    async disable(owner) {
      try { localStorage.setItem("entreno-push-off-" + owner, "1"); } catch (e) {}
      try { await F.deleteDoc(F.doc(fs, `push/${owner}/devices/${devId()}`)); } catch (e) { console.warn("push off", e); }
      // no se borra el token del navegador: Reps Coach y Reps en el mismo cel comparten el mismo; solo se quita el registro de esta app
      return true;
    },
    async enable(owner) {
      if (!push.configured) throw { code: "off" };
      try { localStorage.removeItem("entreno-push-off-" + owner); } catch (e) {}
      if (RN) { if (rnStatus() === "off") { try { RN.fixNotifs(); } catch (e) {} throw { code: "dismissed" }; } const t = await token(); await saveToken(owner, t); return true; }
      const perm = await Notification.requestPermission();
      if (perm !== "granted") throw { code: perm === "denied" ? "denied" : "dismissed" };
      const t = await token(); await saveToken(owner, t); return true;
    },
    // v56: cada vez que se abre la app y el permiso ya está dado, vuelve a registrar este teléfono
    // (antes nunca se llamaba: si Firebase cambiaba el token o se borraban datos, el teléfono dejaba de recibir avisos)
    async refresh(owner) {
      try { if (!owner || push.state() !== "granted" || push.isOff(owner)) return; const t = await token(); await saveToken(owner, t); return t; } catch (e) { console.warn("push refresh", e); }
    },
    async send(msg) {
      if (!pushUrl) return { ok: false, status: 0, text: "sin pushUrl" }; const u = auth.currentUser; if (!u) return { ok: false, status: 0, text: "sin sesión" };
      try { const idToken = await u.getIdToken();
        const r = await fetch(pushUrl, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ idToken, ...msg }), keepalive: true });
        let text = ""; try { text = (await r.text()).slice(0, 300); } catch (e) {}
        return { ok: r.ok, status: r.status, text };
      } catch (e) { console.warn("push send", e); return { ok: false, status: 0, text: String(e?.message || e) }; }
    },
    // v56: diagnóstico paso a paso; target = a quién se manda la prueba del servidor ({to, cid})
    async diag(owner, target) {
      const out = [], add = (ok, t, d = "") => out.push({ ok, t, d });
      if (RN) { // App de Android Reps: todo nativo, sin Chrome ni service worker
        let v = ""; try { v = RN.version(); } catch (e) {}
        add(true, "App de Android", "Reps " + v);
        const st = rnStatus(); add(st !== "off", "Permiso de Android", st === "off" ? "desactivado: toca Activar avisos" : st === "battery" ? "concedido (el ahorro de batería puede retrasarlos)" : "concedido");
        if (st === "off") return out;
        let t = ""; try { t = await token(); add(true, "Token nativo", "…" + t.slice(-8)); } catch (e) { add(false, "Token nativo", (e?.message || e?.code || "sin token") + ". Cierra Reps por completo y ábrela otra vez"); return out; }
        try { await saveToken(owner, t); add(true, "Guardado en la base", `push/${owner}/devices/${devId()}`); } catch (e) { add(false, "Guardado en la base", (e?.code || "") + " " + (e?.message || "")); }
        try { RN.testNotif("Prueba local ✓", "Si ves esto, Android sí muestra los avisos de Reps."); add(true, "Aviso local", "enviado: debe aparecer arriba"); } catch (e) { add(false, "Aviso local", String(e?.message || e)); }
        if (target) { const r = await push.send({ ...target, title: "Prueba del servidor ✓", body: "Si ves esto, los avisos llegan aunque Reps esté cerrada.", url: "cliente/", test: true });
          const none = r.ok && /"sent":0/.test(r.text || ""); add(r.ok && !none, "Servidor", none ? "respondió pero no envió nada (sent:0)" : `HTTP ${r.status}${r.text ? " · " + r.text : ""}`); }
        return out;
      }
      const ua = navigator.userAgent, inApp = /FBAN|FBAV|Instagram|WhatsApp|Line\/|; wv\)/.test(ua);
      const br = /SamsungBrowser/.test(ua) ? "Samsung Internet" : /EdgA?\//.test(ua) ? "Edge" : /Firefox|FxiOS/.test(ua) ? "Firefox" : /CriOS|Chrome\//.test(ua) ? "Chrome" : /Safari/.test(ua) ? "Safari" : "otro";
      add(!inApp, "Navegador", `${br}${isIOS ? " · iPhone" : /Android/.test(ua) ? " · Android" : ""}${standalone ? " · app instalada" : " · pestaña del navegador"}${inApp ? " · ⚠ navegador dentro de otra app (WhatsApp/Instagram): ábrelo en Chrome" : ""}`);
      if (!vapidKey || !pushUrl) { add(false, "Configuración", "Falta vapidKey o pushUrl en firebase-config.js"); return out; }
      const st = push.state(); add(st === "granted", "Permiso", { granted: "concedido", default: "todavía no se ha pedido", denied: "bloqueado en el navegador", "ios-home": "iPhone: falta agregar a inicio", unsupported: "este navegador no permite avisos" }[st] || st);
      if (st !== "granted") return out;
      let reg = null;
      try { reg = await Promise.race([navigator.serviceWorker.ready, new Promise((_, j) => setTimeout(() => j(new Error("tiempo agotado")), 6000))]); add(!!reg?.active, "Service worker", reg?.active ? "activo · " + new URL(reg.scope).pathname : "sin activar"); }
      catch (e) { add(false, "Service worker", String(e.message || e)); return out; }
      let t = "";
      { let er = ""; try { er = localStorage.getItem("entreno-apk-err") || ""; } catch (e) {}
        if (APK && !NATIVE) add(false, "App de Android " + APK, "sin token nativo" + (er ? " · " + er : "") + ". Ajustes → Apps → Reps Coach → Forzar detención y ábrela otra vez");
        else if (APK || NATIVE) add(true, "App de Android " + APK, "avisos nativos activos");
        else add(true, "App de Android", "no: estás en Chrome o en la app instalada desde Chrome"); }
      try { t = await token(); add(!!t, NATIVE ? "Token nativo (app de Android)" : "Token de Firebase", t ? "…" + t.slice(-8) : "vacío"); } catch (e) { add(false, "Token de Firebase", (e?.code || "") + " " + (e?.message || "")); return out; }
      if (!NATIVE) try { const s = await reg.pushManager.getSubscription(); add(!!s, "Suscripción push", s ? new URL(s.endpoint).hostname : "no existe"); } catch (e) { add(false, "Suscripción push", String(e.message || e)); }
      try { await saveToken(owner, t); add(true, "Guardado en la base", `push/${owner}/devices/${devId()}`); } catch (e) { add(false, "Guardado en la base", (e?.code || "") + " " + (e?.message || "")); }
      try { await reg.showNotification("Prueba local ✓", { body: "Si ves esto, el teléfono sí muestra avisos de esta app.", tag: "diag-local", icon: new URL("icons/" + (owner === "trainer" ? "entrenador" : "cliente") + "-192.png", reg.scope).href }); add(true, "Aviso local", "enviado: debe aparecer arriba"); }
      catch (e) { add(false, "Aviso local", String(e.message || e)); }
      if (target) { const r = await push.send({ ...target, title: "Prueba del servidor ✓", body: "Si ves esto, los avisos llegan aunque la app esté cerrada.", url: owner === "trainer" ? "entrenador/" : "cliente/", test: true });
        const none = r.ok && /"sent":0/.test(r.text || "");
        add(r.ok && !none, "Servidor (Cloudflare)", none ? "respondió pero no envió nada (sent:0): el servidor no deja que el entrenador se mande avisos a sí mismo" : `HTTP ${r.status}${r.text ? " · " + r.text : ""}`); }
      return out;
    }
  };
  let current = null; const subs = new Set();
  A.onAuthStateChanged(auth, u => { current = u; subs.forEach(f => f(u)); });
  // v100: nunca esperar más de 5 s a que Firebase diga si hay sesión (en Chrome a veces no contesta)
  await Promise.race([auth.authStateReady?.(), new Promise(r => setTimeout(r, 5000))]);
  const api = {
    configured: true, db, assets, push,
    auth: {
      get user() { return current || auth.currentUser || null; },
      onUser: f => { subs.add(f); f(current || auth.currentUser || null); return () => subs.delete(f); },
      google: async () => {
        const p = new A.GoogleAuthProvider();
        try { await A.signInWithPopup(auth, p); }
        catch (e) { if (e?.code === "auth/popup-blocked" || e?.code === "auth/operation-not-supported-in-this-environment") await A.signInWithRedirect(auth, p); else throw e; }
      },
      // v94: entrar con Google en Chrome y pasarle el token a la app de Android de Reps (Google no deja entrar dentro de un WebView)
      googleToken: async () => {
        const p = new A.GoogleAuthProvider(); p.setCustomParameters({ prompt: "select_account" });
        try { const r = await A.signInWithPopup(auth, p); return A.GoogleAuthProvider.credentialFromResult(r)?.idToken || ""; }
        catch (e) { if (e?.code === "auth/popup-blocked" || e?.code === "auth/operation-not-supported-in-this-environment") { await A.signInWithRedirect(auth, p); return ""; } throw e; }
      },
      redirectToken: async () => { try { const r = await Promise.race([A.getRedirectResult(auth), new Promise(r => setTimeout(() => r(null), 5000))]); return r ? (A.GoogleAuthProvider.credentialFromResult(r)?.idToken || "") : ""; } catch (e) { return ""; } },
      withGoogleToken: async t => { const c = await A.signInWithCredential(auth, A.GoogleAuthProvider.credential(t)); if (c?.user) current = c.user; return c?.user || null; },
      // En iPhone el aviso de sesión puede llegar después: usamos el usuario que devuelve el inicio de sesión
      anon: async () => { const c = await A.signInAnonymously(auth); if (c?.user) current = c.user; return c; },
      ensure: async () => { const u = current || auth.currentUser; if (u) return u; const c = await A.signInAnonymously(auth); current = c.user; return c.user; },
      out: () => A.signOut(auth)
    }
  };
  done(api);
}
start().catch(e => { console.error(e); done({ configured: false, error: String(e?.message || e) }); });
