# Revisión antes de entregar una pieza de la Biblioteca 3D: busca puntos del cuerpo dentro de la máquina y piezas que se
# traspasan en 8 momentos del movimiento, y da flexión del codo y posición de manos. Uso: EJ=curl-predicador-maquina MOD=mujer python3 tools/revision/check.py
# (THREE= carpeta del paquete three@0.128.0). Revisa las piezas prf_*; para otra máquina pasa CK, p. ej. el TKO:
#   CK='{"eq":"tko","pre":"tko_","mov":["tko_mango","tko_brazo"],"hand":"mango","obj":"__TKO"}'
# Revisa choques (puntos de un objeto dentro de otro) a lo largo del movimiento. Uso: EJ=... python3 check.py
import sys,os,json,http.server,socketserver,functools,threading,socket
from playwright.sync_api import sync_playwright
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','public');TH=os.environ.get('THREE','/tmp/th/package')
MAP={'three.min.js':'build/three.min.js','fflate.min.js':'examples/js/libs/fflate.min.js','NURBSUtils.js':'examples/js/curves/NURBSUtils.js','NURBSCurve.js':'examples/js/curves/NURBSCurve.js','FBXLoader.js':'examples/js/loaders/FBXLoader.js','GLTFLoader.js':'examples/js/loaders/GLTFLoader.js'}
EJ=os.environ.get('EJ','curl-predicador-maquina')
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
_s=socket.socket();_s.bind(("127.0.0.1",0));PORT=_s.getsockname()[1];_s.close()
srv=socketserver.ThreadingTCPServer(("127.0.0.1",PORT),functools.partial(Q,directory=ROOT));threading.Thread(target=srv.serve_forever,daemon=True).start()
JS=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'check.js')).read()
def route(r):
    u=r.request.url
    for k,v in MAP.items():
        if u.split('?')[0].endswith('/'+k):return r.fulfill(status=200,content_type='text/javascript',body=open(os.path.join(TH,v)).read())
    if 'visor-ejercicios.html' in u:
        h=open(ROOT+'/anim/visor-ejercicios.html').read()
        h=h.replace('pose(progress(t))','pose(window.__P!=null?window.__P:progress(t))',1)
        h=h.replace('let PFG=null;','window.__PRF=PRF;let PFG=null;',1).replace('let t=0,last=null,run=!reduce,speed=1;','let t=0,last=null,run=!reduce,speed=1;window.__X=()=>({ex,G,C,TRX,toLocalP});',1).replace('let TKG=null;','window.__TKO=TKO;let TKG=null;',1).replace('let NCG=null;','window.__NCB=NCB;let NCG=null;',1).replace('let TXG=null;','window.__TRX=TRX;let TXG=null;',1)
        a='let t=0,last=null,run=!reduce,speed=1;';h=h.replace(a,a+'window.__G=()=>({C,EQ,THREE,G,ex});',1)
        return r.fulfill(status=200,content_type='text/html',body=h)
    if '127.0.0.1' in u:return r.continue_()
    return r.abort()
with sync_playwright() as p:
    b=p.chromium.launch(args=['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist'])
    ctx=b.new_context(viewport={'width':400,'height':400},reduced_motion='reduce');ctx.route('**/*',route)
    pg=ctx.new_page();pg.on('console',lambda m:m.type in('error','log') and print('C>',m.text[:300]))
    pg.goto(f'http://127.0.0.1:{PORT}/anim/visor-ejercicios.html?ej={EJ}&modelo='+os.environ.get('MOD','hombre')+'&compact=1')
    pg.wait_for_function("document.documentElement.classList.contains('ready')",timeout=120000);pg.wait_for_timeout(3000)
    pg.add_script_tag(content=JS)
    if os.environ.get('CK'):pg.evaluate('window.__CK='+os.environ['CK'])
    for P in json.loads(os.environ.get('PS','[0,0.1,0.25,0.4,0.55,0.7,0.85,1]')):
        pg.evaluate(f'window.__P={P}');pg.wait_for_timeout(400)
        print('P',P,json.dumps(pg.evaluate('window.__check()')),flush=True)
    b.close()
srv.shutdown()
