# v162: capturas de varios ejercicios/modelos/momentos; con COLL=1 corre tools/revision/choques.js (piel dentro de objetos y bajo el piso)
# Capturas de varios ejercicios / modelos / momentos. Uso: EJS="a b" MODS="hombre mujer" PS="0,0.5,1" [VIEW="yaw,pitch,dist,tx,ty,tz"] python3 run.py OUTDIR
import sys,os,json,http.server,socketserver,functools,threading,socket
from playwright.sync_api import sync_playwright
from PIL import Image
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','public');TH='/tmp/th/package'
MAP={'three.min.js':'build/three.min.js','fflate.min.js':'examples/js/libs/fflate.min.js','NURBSUtils.js':'examples/js/curves/NURBSUtils.js','NURBSCurve.js':'examples/js/curves/NURBSCurve.js','FBXLoader.js':'examples/js/loaders/FBXLoader.js','GLTFLoader.js':'examples/js/loaders/GLTFLoader.js'}
OUT=sys.argv[1];os.makedirs(OUT,exist_ok=True)
EJS=os.environ['EJS'].split();MODS=os.environ.get('MODS','hombre mujer').split();PS=[float(x) for x in os.environ.get('PS','0,0.5,1').split(',')]
VIEWS=[list(map(float,v.split(','))) for v in os.environ['VIEW'].split(';')] if os.environ.get('VIEW') else [None]
W=int(os.environ.get('W','420'))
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
        a='let t=0,last=null,run=!reduce,speed=1;';h=h.replace(a,a+'window.__t=v=>{t=v;run=false};window.__G=()=>({C,EQ,THREE,G,ex,V,toLocalP});',1)
        h=h.replace('pose(progress(t))','pose(window.__P!=null?window.__P:progress(t))',1)
        return r.fulfill(status=200,content_type='text/html',body=h)
    if '127.0.0.1' in u:return r.continue_()
    return r.abort()
with sync_playwright() as p:
    b=p.chromium.launch(args=['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist'])
    ctx=b.new_context(viewport={'width':W,'height':W},reduced_motion='reduce');ctx.route('**/*',route)
    for ej in EJS:
        rows=[]
        for mod in MODS:
            pg=ctx.new_page();errs=[]
            pg.on('console',lambda m:m.type=='error' and 'Failed to load' not in m.text and errs.append(m.text[:300]))
            pg.on('pageerror',lambda e:errs.append('PAGEERR '+str(e)[:300]))
            pg.goto(f'http://127.0.0.1:{PORT}/anim/visor-ejercicios.html?ej={ej}&modelo={mod}&compact=1')
            pg.wait_for_function("document.documentElement.classList.contains('ready')",timeout=120000)
            pg.add_style_tag(content='.over{display:none!important}');pg.wait_for_timeout(2500)
            if os.environ.get('COLL'):pg.add_script_tag(content=open(''+os.path.join(os.path.dirname(os.path.abspath(__file__)),'choques.js')+'').read())
            if os.environ.get('EVAL'):print(ej,mod,pg.evaluate(os.environ['EVAL']))
            ims=[]
            for v in VIEWS:
                if v:pg.evaluate(f'window.__cam({",".join(map(str,v))})')
                for P in PS:
                    pg.evaluate(f'window.__t(0);window.__P={P}');pg.wait_for_timeout(450)
                    f=f'{OUT}/{ej}_{mod}_{P}.png';
                    if os.environ.get('EVALP'):print(ej,mod,P,pg.evaluate(os.environ['EVALP']))
                    if os.environ.get('COLL') and v is VIEWS[0]:print('COLL',ej,mod,P,pg.evaluate('window.__coll()'),flush=True)
                    pg.locator('#stage canvas').screenshot(path=f);ims.append(Image.open(f).convert('RGB'))
            for e in errs[:4]:print('ERR',ej,mod,e)
            rows.append(ims);pg.close()
        w,h=rows[0][0].size;g=Image.new('RGB',(w*len(rows[0]),h*len(rows)))
        for i,r in enumerate(rows):
            for j,im in enumerate(r):g.paste(im,(j*w,i*h))
        g.save(f'{OUT}/G_{ej}.png');print('grid',f'{OUT}/G_{ej}.png')
    b.close()
srv.shutdown()
