// Cambiar la URL o la versión del grupo al sustituir un modelo.
const CACHE='entreno-v197',BODY='reps-body-v1',GEAR='reps-gear-v1',LIB='reps-static-v1';
const SHELL=['./shared/session.css?v=196','./cliente/coach-v179.js?v=196','./cliente/','./cliente/preguntas-v179.js?v=190fotos','./shared/perfil.js?v=184','./shared/fb.js?v=196',
 './shared/kinetic-glass.css?v=193','./shared/firebase-config.js','./shared/liquid.js','./shared/liquid.css?v=93',
 './cliente/manifest.webmanifest','./icons/cliente-192.png'];
self.addEventListener('install',e=>e.waitUntil((async()=>{
  const cache=await caches.open(CACHE);
  await cache.addAll(SHELL.map(p=>new Request(new URL(p,self.registration.scope),{cache:'reload'})));
  await self.skipWaiting()
})()));
function group(path){
  if(path.endsWith('.glb'))return GEAR;
  if(path.startsWith('/anim/modelos/')||path.startsWith('/atlas/')&&path.endsWith('.bin'))return BODY;
  if(/\.(?:html|js|json|css|webmanifest)$/.test(path)||path.endsWith('/'))return CACHE;
  return LIB
}
self.addEventListener('activate',e=>e.waitUntil((async()=>{
  await self.clients.claim();
  for(const name of await caches.keys()){
    if(!/^entreno-v\d+$/.test(name)||name===CACHE)continue;
    const old=await caches.open(name);
    for(const key of await old.keys()){
      const u=new URL(key.url);
      const bucket=u.origin===location.origin?group(u.pathname):LIB;
      if(bucket===CACHE)continue;
      const dst=await caches.open(bucket);
      if(!await dst.match(key)){const prev=await old.match(key);if(prev)await dst.put(key,prev)}
    }
    await caches.delete(name)
  }
})()));
const inflight=new Map();
self.addEventListener('fetch',e=>{
  const req=e.request;
  if(req.method!=='GET'||req.headers.has('range'))return;
  const url=new URL(req.url),own=url.origin===location.origin;
  if(!own&&!(/^(fonts\.googleapis\.com|fonts\.gstatic\.com)$/.test(url.hostname)||
     url.hostname==='www.gstatic.com'&&url.pathname.startsWith('/firebasejs/')||
     url.hostname==='cdnjs.cloudflare.com'&&url.pathname.includes('/three.js/')||
     url.hostname==='cdn.jsdelivr.net'&&url.pathname.startsWith('/npm/three@')))return;
  const path=url.pathname,bucket=own?group(path):LIB;
  // Let the WebView handle the viewer HTML navigation directly. Do not reuse
  // a response fetched for another iframe URL or change its navigation mode.
  // Rig, atlas, scripts and GLB assets still use persistent caches.
  if(own&&['/anim/visor-ejercicios','/anim/visor','/anim/visor-ejercicios.html','/anim/visor.html'].includes(path))return;
  // Cloudflare redirige .html a la ruta limpia. También actualiza sesiones con el enlace anterior.
  if(own&&['/cliente/metodologia-v1','/cliente/metodologia-v1.html'].includes(path)){
    const target=new URL('/cliente/metodologia-v1?v=194',url.origin);
    e.respondWith((async()=>{
      const cache=await caches.open(CACHE).catch(()=>null);
      const controller=new AbortController();
      const timer=setTimeout(()=>controller.abort(),8000);
      let live;
      try{
        live=await fetch(target.href,{cache:'no-store',signal:controller.signal});
        if(live.ok){
          if(cache)await cache.put(target.href,live.clone()).catch(()=>{});
          return live
        }
      }catch{}finally{clearTimeout(timer)}
      return (await cache?.match(target.href))||live||Response.error()
    })());
    return
  }
  const clientPage=own&&['/cliente/','/cliente/index.html'].includes(path);
  const quiz=own&&path==='/cliente/preguntas-v179.js';
  const fresh=clientPage||quiz||own&&path==='/cliente/coach-v179.js'||own&&['/entrenador/','/entrenador/index.html'].includes(path);
  const common=own&&['/cliente/','/atlas/index.html'].includes(path);
  // Los documentos estáticos leen los parámetros desde location.search.
  const key=clientPage?url.origin+'/cliente/':common?url.origin+path:req;
  const id=bucket+' '+(common?path:req.url)+' '+req.mode;
  let finish;
  e.waitUntil(new Promise(resolve=>{finish=resolve}));
  e.respondWith((async()=>{
    const c=await caches.open(bucket).catch(()=>null);
    const hit=await c?.match(key).catch(()=>null);
    const refresh=bucket===CACHE&&(common||req.mode==='navigate'||!url.search);
    if(hit&&!refresh&&!fresh){finish();return hit}
    let work=inflight.get(id);
    if(!work){
      const response=fresh?fetch(req,{cache:'no-cache'}):fetch(req);
      const stored=response.then(r=>{
        if(c&&(r.ok||r.type==='opaque')&&!r.redirected)return c.put(key,r.clone())
      }).catch(()=>{}).finally(()=>inflight.delete(id));
      work={response,stored};inflight.set(id,work)
    }
    work.stored.then(finish);
    if(fresh&&hit){
      const live=await Promise.race([
        work.response.catch(()=>null),
        new Promise(resolve=>setTimeout(()=>resolve(null),400))
      ]);
      return live?.ok?live.clone():hit
    }
    if(hit)return hit;
    const r=await work.response;return r.clone()
  })().catch(err=>{finish();throw err}))
});

// Notificaciones push (llegan aunque la app esté cerrada)
self.addEventListener("push", e => {
  let d = {};
  try { const j = e.data ? e.data.json() : {}; d = { ...j, ...(j.notification || {}), ...(j.data || {}) }; if (j.data && j.notification) { d.title = j.data.title || j.notification.title; d.body = j.data.body || j.notification.body; } } catch (x) { d = { title: "Entreno", body: e.data ? e.data.text() : "" }; }
  const url = d.url || "./", trainer = url.includes("entrenador");
  const icon = new URL(trainer ? "icons/tempo-192.png" : "icons/cliente-192.png", self.registration.scope).href;
  e.waitUntil(self.registration.showNotification(d.title || "Entreno", { body: d.body || "", icon, badge: icon, tag: d.tag || undefined, renotify: !!d.tag, vibrate: [200, 100, 200], data: { url } }));
});
self.addEventListener("notificationclick", e => {
  e.notification.close();
  const url = new URL(e.notification.data?.url || "./", self.registration.scope).href, path = new URL(url).pathname;
  e.waitUntil((async () => {
    const ws = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
    const w = ws.find(w => new URL(w.url).pathname === path);
    if (w) { await w.focus(); w.postMessage({ type: "open", url }); return; }
    return self.clients.openWindow(url);
  })());
});
