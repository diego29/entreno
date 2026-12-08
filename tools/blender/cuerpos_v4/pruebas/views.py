# vistas de comparación en el visor: frente/lado/espalda (pose de reposo de elevación lateral fase 0) + cara
import sys,os,re,asyncio
from playwright.async_api import async_playwright
ROOT=sys.argv[1];OUT=sys.argv[2];MODS=(sys.argv[3] if len(sys.argv)>3 else 'hombre,mujer').split(',')
EX=os.environ.get('EX','elevacion-lateral-mancuernas');PH=float(os.environ.get('PH','0'))
N3='/home/claude/node3/node_modules/three'
HOOK="window.__T={C:()=>C,set:v=>{t=v*T},stop:()=>{run=false},cam:(x,y,z,a,p,d)=>{target=V(x,y,z);yaw=yawGoal=a;pitch=p;dist=d},mus:o=>setMuscles(o||ex.musc||{pec:1})};"
VIEWS=[('frente','0,1.0,0,0,0.08,3.6'),('lado','0,1.0,0,1.5708,0.08,3.6'),('espalda','0,1.0,0,3.1416,0.08,3.6'),('cara','0,1.58,0,0.45,0.05,0.95'),('torso','0,1.25,0,0.3,0.1,1.7'),('cabeza','0,1.6,0,1.3,0.05,0.8'),('trapecio','0,1.38,0,3.1416,0.3,1.3'),('abdomen','0,1.1,0,0.25,0.05,1.2'),('antebrazo','0.6,1.38,0,0.0,0.5,0.75')]
async def main():
  os.makedirs(OUT,exist_ok=True)
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    for mod in MODS:
      pg=await b.new_page(viewport={'width':480,'height':640},device_scale_factor=1)
      errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
      async def route(r):
        u=r.request.url
        if 'three.min.js' in u: return await r.fulfill(path=N3+'/build/three.min.js')
        m=re.search(r'three@0\.128\.0/(examples/js/.*)$',u)
        if m: return await r.fulfill(path=N3+'/'+m.group(1))
        if u.startswith('http://127.0.0.1'):
          path=ROOT+'/'+u.split('8765/',1)[1].split('?')[0]
          if path.endswith('visor-ejercicios.html'):
            s=open(path,encoding='utf-8').read().replace('requestAnimationFrame(loop);\n})();',HOOK+'requestAnimationFrame(loop);\n})();')
            return await r.fulfill(body=s,content_type='text/html')
          return await r.fulfill(path=path) if os.path.exists(path) else await r.fulfill(status=404,body='')
        return await r.abort()
      await pg.route('**/*',route)
      await pg.goto(f'http://127.0.0.1:8765/anim/visor-ejercicios.html?ej={EX}&modelo={mod}&compact=1'+os.environ.get('QX',''))
      await pg.wait_for_function('window.__T&&__T.C()',timeout=180000);await pg.wait_for_timeout(3500)
      await pg.evaluate('__T.stop()');await pg.evaluate(f'__T.set({PH})')
      for mus in ([('normal','{}'),('activos',os.environ.get('MUS','null'))] if os.environ.get('RED') else [('','')]):
        if mus[1]: await pg.evaluate(f'__T.mus({mus[1]})');await pg.wait_for_timeout(300)
        for k,cv in VIEWS:
          await pg.evaluate(f'__T.cam({cv})');await pg.wait_for_timeout(900)
          await pg.screenshot(path=f'{OUT}/{mod}_{k}{("_"+mus[0]) if mus[0] else ""}.png')
      if errs: print(mod,errs[:3])
      await pg.close()
    await b.close()
asyncio.run(main())
