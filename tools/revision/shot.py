# Uso: python3 shot.py SALIDA_PREFIJO "yaw,pitch,dist,tx,ty,tz;..." [p] [glb_override]   (p: avance del movimiento 0..1)
import sys,os,http.server,socketserver,functools,threading,socket
from playwright.sync_api import sync_playwright
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','public');TH=os.environ.get('THREE','/tmp/th/package')
MAP={'three.min.js':'build/three.min.js','fflate.min.js':'examples/js/libs/fflate.min.js','NURBSUtils.js':'examples/js/curves/NURBSUtils.js','NURBSCurve.js':'examples/js/curves/NURBSCurve.js','FBXLoader.js':'examples/js/loaders/FBXLoader.js','GLTFLoader.js':'examples/js/loaders/GLTFLoader.js'}
pref=sys.argv[1];views=[list(map(float,v.split(','))) for v in sys.argv[2].split(';')];T=float(sys.argv[3]) if len(sys.argv)>3 else 0
EJ=os.environ.get('EJ','curl-predicador-maquina');HIDE=os.environ.get('HIDE')
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
_s=socket.socket();_s.bind(("127.0.0.1",0));PORT=_s.getsockname()[1];_s.close()
srv=socketserver.ThreadingTCPServer(("127.0.0.1",PORT),functools.partial(Q,directory=ROOT));threading.Thread(target=srv.serve_forever,daemon=True).start()
def route(r):
    u=r.request.url
    for k,v in MAP.items():
        if u.split('?')[0].endswith('/'+k):return r.fulfill(status=200,content_type='text/javascript',body=open(os.path.join(TH,v)).read())
    if 'visor-ejercicios.html' in u:
        h=open(ROOT+'/anim/visor-ejercicios.html').read()
        a='function setCam(){';h=h.replace(a,'window.__cam=function(y,p,d,x,yy,z){yaw=yawGoal=y;pitch=p;dist=d;target=V(x,yy,z)};'+a,1)
        a='let t=0,last=null,run=!reduce,speed=1;';h=h.replace(a,a+'window.__t=v=>{t=v;run=false};window.__hide=()=>{if(C)C.root.visible=false};window.__bw=()=>{const o={};for(const k in C.bones){o[k]=C.bones[k].getWorldPosition(V()).toArray().map(x=>+x.toFixed(3))}return o};',1)
        h=h.replace('let PFG=null;','window.__PRF=PRF;let PFG=null;',1);h=h.replace('pose(progress(t))','pose(window.__P!=null?window.__P:progress(t))',1)
        return r.fulfill(status=200,content_type='text/html',body=h)
    if '127.0.0.1' in u:return r.continue_()
    return r.abort()
with sync_playwright() as p:
    b=p.chromium.launch(args=['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist'])
    ctx=b.new_context(viewport={'width':900,'height':900},reduced_motion='reduce');ctx.route('**/*',route)
    pg=ctx.new_page();pg.on('console',lambda m:m.type=='error' and print('CONSOLE',m.text))
    pg.goto(f'http://127.0.0.1:{PORT}/anim/visor-ejercicios.html?ej={EJ}&modelo='+os.environ.get('MOD','hombre')+'&compact=1')
    pg.wait_for_function("document.documentElement.classList.contains('ready')",timeout=120000)
    pg.add_style_tag(content='.over{display:none!important}');pg.wait_for_timeout(3000)
    pg.evaluate(f'window.__t(0);window.__P={T}');pg.wait_for_timeout(500)
    if os.environ.get('BONES'):
        import json;print(json.dumps(pg.evaluate('window.__bw()')))
    if HIDE:pg.evaluate('window.__hide()')
    if os.environ.get('NOYU'):pg.evaluate('window.__PRF.yu.visible=false;window.__PRF.mn.visible=false')
    for i,v in enumerate(views):
        pg.evaluate(f'window.__cam({",".join(map(str,v))})');pg.wait_for_timeout(700)
        pg.locator('#stage canvas').screenshot(path=f'{pref}_{i}.png');print('ok',f'{pref}_{i}.png')
    b.close()
srv.shutdown()
