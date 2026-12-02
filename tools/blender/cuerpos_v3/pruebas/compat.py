import asyncio,json,re,os
from playwright.async_api import async_playwright
N3='/home/claude/node3/node_modules/three'
HOOK="window.__T={C:()=>C};"
async def probe(b,root,mod,ex='curl-biceps-barra-z',vis='visor-ejercicios.html'):
  pg=await b.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
  async def route(r):
    u=r.request.url
    if 'three.min.js' in u: return await r.fulfill(path=N3+'/build/three.min.js')
    m=re.search(r'three@0\.128\.0/(examples/js/.*)$',u)
    if m: return await r.fulfill(path=N3+'/'+m.group(1))
    if u.startswith('http://127.0.0.1'):
      path=root+'/'+u.split('8765/',1)[1].split('?')[0]
      if path.endswith('visor-ejercicios.html'):
        s=open(path,encoding='utf-8').read().replace('requestAnimationFrame(loop);\n})();',HOOK+'requestAnimationFrame(loop);\n})();');return await r.fulfill(body=s,content_type='text/html')
      return await r.fulfill(path=path) if os.path.exists(path) else await r.fulfill(status=404,body='')
    return await r.abort()
  await pg.route('**/*',route);t0=await pg.evaluate('0')
  import time;t=time.time()
  await pg.goto(f'http://127.0.0.1:8765/anim/{vis}?ej={ex}&modelo={mod}&compact=1')
  if vis=='visor-ejercicios.html':
    await pg.wait_for_function('window.__T&&__T.C()',timeout=120000);dt=time.time()-t
    r=await pg.evaluate('''(()=>{const C=__T.C(),o={};for(const k of ['Hips','LeftArm','LeftForeArm','LeftHand','LeftUpLeg','LeftLeg','LeftFoot','Head','LeftShoulderHelper','LeftArmTwist','LeftElbowHelper','LeftForeArmTwist','LeftUpLegTwist'])o[k]=C.rest[k]?C.rest[k].p.toArray().map(x=>+x.toFixed(4)):null;
      const reg={};C.colorSets.forEach(cs=>{for(const k in cs.ws)reg[k]=(reg[k]||0)+cs.ws[k].length/2});return{rest:o,met:Object.fromEntries(Object.entries(C.met).map(([k,v])=>[k,+v.toFixed(3)])),reg,morph:C.morphMesh?Object.keys(C.morphMesh.morphTargetDictionary):null,mats:C.bodyMats.map(m=>({map:!!m.map,n:!!m.normalMap,r:m.roughness}))}})()''')
    await pg.wait_for_timeout(1500)
    r['mats']=await pg.evaluate('__T.C().bodyMats.map(m=>({map:!!m.map,n:!!m.normalMap,r:m.roughness,env:m.envMapIntensity}))')
    r['load_s']=round(dt,2)
  else:
    await pg.wait_for_timeout(8000);r={'shot':True};await pg.screenshot(path=f'/home/claude/harness/visor_old_{mod}.png')
  r['errs']=errs;await pg.close();return r
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
    out={}
    for mod in ['hombre','mujer']:
      # registro original (modelo viejo + visor viejo)
      os.system('mkdir -p /tmp/orig && rm -rf /tmp/orig/public && cd /home/claude/entreno && git archive HEAD public | tar -x -C /tmp/orig')
      out[mod+'_old']=await probe(b,'/tmp/orig/public',mod)
      out[mod+'_new']=await probe(b,'/home/claude/stage/public',mod)
      out[mod+'_visorhtml']=await probe(b,'/home/claude/stage/public',mod,'elevacion-frontal-polea','visor.html')
    await b.close()
  json.dump(out,open('/home/claude/harness/compat.json','w'),indent=0)
asyncio.run(main())
