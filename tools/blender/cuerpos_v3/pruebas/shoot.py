# Arnés de pruebas (solo local): sirve public/, redirige three r128 del CDN a node_modules, inyecta un gancho de depuración.
import sys,os,json,re,asyncio
from playwright.async_api import async_playwright
ROOT=sys.argv[1]; OUT=sys.argv[2]; VIS=sys.argv[3] if len(sys.argv)>3 else 'visor-ejercicios.html'
EXS=['sentadilla-libre','press-pecho-mancuernas','elevacion-lateral-mancuernas','curl-biceps-barra-z']
PH=[0.0,0.25,0.5]   # fracción del ciclo
N3='/home/claude/node3/node_modules/three'
HOOK="window.__T={C:()=>C,set:v=>{t=v*T},stop:()=>{run=false},T:()=>T,r:renderer};"
async def main():
  os.makedirs(OUT,exist_ok=True)
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    res={}
    for mod in ['hombre','mujer']:
      for ex in EXS:
        pg=await b.new_page(viewport={'width':420,'height':640},device_scale_factor=1)
        errs=[];pg.on('console',lambda m:errs.append(m.text) if m.type in('error','warning') else None);pg.on('pageerror',lambda e:errs.append(str(e)))
        async def route(r):
          u=r.request.url
          if 'three.min.js' in u: return await r.fulfill(path=N3+'/build/three.min.js')
          m=re.search(r'three@0\.128\.0/(examples/js/.*)$',u)
          if m: return await r.fulfill(path=N3+'/'+m.group(1))
          if 'fonts.g' in u: return await r.abort()
          if u.startswith('http://127.0.0.1'):
            path=ROOT+'/'+u.split('8765/',1)[1].split('?')[0]
            if path.endswith(VIS):
              s=open(path,encoding='utf-8').read().replace('requestAnimationFrame(loop);\n})();',HOOK+'requestAnimationFrame(loop);\n})();')
              return await r.fulfill(body=s,content_type='text/html')
            return await r.fulfill(path=path) if os.path.exists(path) else await r.fulfill(status=404,body='')
          return await r.abort()
        await pg.route('**/*',route)
        await pg.goto(f'http://127.0.0.1:8765/anim/{VIS}?ej={ex}&modelo={mod}&compact=1')
        await pg.wait_for_function('window.__T&&__T.C()',timeout=120000)
        await pg.wait_for_timeout(2500)   # mapa normal
        await pg.evaluate('__T.stop()')
        info=[]
        for ph in PH:
          await pg.evaluate(f'__T.set({ph})');await pg.wait_for_timeout(700)
          mi=await pg.evaluate('(()=>{const c=__T.C(),m=c.morphMesh;if(!m)return null;const o={};for(const k in m.morphTargetDictionary)o[k]=+m.morphTargetInfluences[m.morphTargetDictionary[k]].toFixed(2);return o})()')
          info.append({'ph':ph,'morph':mi})
          await pg.screenshot(path=f'{OUT}/{mod}_{ex}_{int(ph*100):02d}.png')
        res[f'{mod}/{ex}']={'errs':errs[:5],'phases':info}
        await pg.close()
    await b.close()
    json.dump(res,open(OUT+'/res.json','w'),indent=1,ensure_ascii=False)
asyncio.run(main())
