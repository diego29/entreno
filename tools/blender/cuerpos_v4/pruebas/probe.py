import asyncio,json,re,os,sys
from playwright.async_api import async_playwright
N3='/home/claude/node3/node_modules/three'
HOOK="window.__T={C:()=>C};"
EXS=sys.argv[2].split(',') if len(sys.argv)>2 else ['curl-biceps-barra-z']
async def probe(b,root,mod,ex):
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
  await pg.route('**/*',route)
  await pg.goto(f'http://127.0.0.1:8765/anim/visor-ejercicios.html?ej={ex}&modelo={mod}&compact=1')
  await pg.wait_for_function('window.__T&&__T.C()',timeout=180000)
  r=await pg.evaluate('''(()=>{const C=__T.C(),o={};for(const k in C.rest)o[k]=C.rest[k].p.toArray().map(x=>+x.toFixed(4));
    const reg={};C.colorSets.forEach(cs=>{for(const k in cs.ws)reg[k]=(reg[k]||0)+cs.ws[k].length/2});return{rest:o,met:Object.fromEntries(Object.entries(C.met).map(([k,v])=>[k,+v.toFixed(3)])),reg,morph:C.morphMesh?Object.keys(C.morphMesh.morphTargetDictionary):null,L:C.L}})()''')
  r['errs']=errs;await pg.close();return r
async def main():
  roots=sys.argv[1].split(',');out={}
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
    for mod in ['hombre','mujer']:
      for ex in EXS:
        for rt in roots: out[f'{os.path.basename(os.path.dirname(rt))}|{mod}|{ex}']=await probe(b,rt,mod,ex)
    await b.close()
  print(json.dumps(out))
asyncio.run(main())
