# Arnés para todos los ejercicios: carga cada ejercicio con hombre y mujer, 3 fases, guarda capturas, errores y correctivos.
import sys,os,re,json,asyncio
from playwright.async_api import async_playwright
ROOT=sys.argv[1];OUT=sys.argv[2];EXS=open(sys.argv[3]).read().strip().split(',');CONC=int(os.environ.get('CONC','6'))
PH=[0.0,0.3,0.6];N3='/home/claude/node3/node_modules/three'
HOOK="window.__T={C:()=>C,set:v=>{t=v*T},stop:()=>{run=false}};"
async def job(b,mod,ex,res):
  pg=await b.new_page(viewport={'width':360,'height':480},device_scale_factor=1)
  errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:errs.append(m.text) if m.type=='error' and 'ERR_FAILED' not in m.text and 'Failed to load' not in m.text else None)
  async def route(r):
    u=r.request.url
    if 'three.min.js' in u: return await r.fulfill(path=N3+'/build/three.min.js')
    m=re.search(r'three@0\.128\.0/(examples/js/.*)$',u)
    if m: return await r.fulfill(path=N3+'/'+m.group(1))
    if u.startswith('http://127.0.0.1'):
      path=ROOT+'/'+u.split('8765/',1)[1].split('?')[0]
      if path.endswith('visor-ejercicios.html'):
        s=open(path,encoding='utf-8').read().replace('requestAnimationFrame(loop);\n})();',HOOK+'requestAnimationFrame(loop);\n})();');return await r.fulfill(body=s,content_type='text/html')
      return await r.fulfill(path=path) if os.path.exists(path) else await r.fulfill(status=404,body='')
    return await r.abort()
  await pg.route('**/*',route)
  try:
    await pg.goto(timeout=240000,url=f'http://127.0.0.1:8765/anim/visor-ejercicios.html?ej={ex}&modelo={mod}&compact=1')
    await pg.wait_for_function('window.__T&&__T.C()',timeout=240000);await pg.wait_for_timeout(2500);await pg.evaluate('__T.stop()')
    info=[]
    for ph in PH:
      await pg.evaluate(f'__T.set({ph})');await pg.wait_for_timeout(900)
      mi=await pg.evaluate('(()=>{const c=__T.C(),m=c.morphMesh;if(!m)return null;const o={};for(const k in m.morphTargetDictionary){const v=m.morphTargetInfluences[m.morphTargetDictionary[k]];if(v>0.01)o[k]=+v.toFixed(2)}return o})()')
      info.append(mi);await pg.screenshot(path=f'{OUT}/{mod}_{ex}_{int(ph*100):02d}.png')
    res[f'{mod}/{ex}']={'errs':errs[:5],'morph':info}
  except Exception as e: res[f'{mod}/{ex}']={'errs':[str(e)[:200]]+errs[:3]}
  await pg.close()
async def main():
  os.makedirs(OUT,exist_ok=True);res={}
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    sem=asyncio.Semaphore(CONC)
    async def run(m,e):
      async with sem: await job(b,m,e,res)
    todo=[(m,e) for m in os.environ.get('MODS','hombre,mujer').split(',') for e in EXS if not os.path.exists(f'{OUT}/{m}_{e}_60.png')]
    print('pendientes',len(todo),flush=True)
    await asyncio.gather(*[run(m,e) for m,e in todo])
    await b.close()
  old=json.load(open(OUT+'/res.json')) if os.path.exists(OUT+'/res.json') else {};old.update(res);res=old
  json.dump(res,open(OUT+'/res.json','w'),indent=0,ensure_ascii=False)
  bad={k:v['errs'] for k,v in res.items() if v.get('errs')};print('jobs',len(res),'con errores',len(bad));[print(k,v) for k,v in list(bad.items())[:10]]
asyncio.run(main())
