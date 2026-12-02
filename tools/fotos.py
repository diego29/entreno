# Genera las fotos fijas de la Biblioteca 3D con los cuerpos y máquinas actuales:
#   public/anim/fotos/<id>.jpg   (240×240, tarjetas de Tempo y biblioteca)
#   public/anim/posters/<id>.svg (la misma foto + etiqueta "3D", fondo mientras carga el visor)
# Abre visor-ejercicios.html en Chromium, congela la animación en su primer cuadro y toma la imagen.
# Uso: python3 tools/fotos.py RUTA_A_THREE_R128 [id ...]      (sin ids = todos los del catálogo)
import sys,os,io,json,base64,http.server,socketserver,functools,threading,socket
from playwright.sync_api import sync_playwright
from PIL import Image
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','public');A=os.path.join(ROOT,'anim');TH=sys.argv[1]
MAP={'three.min.js':'build/three.min.js','fflate.min.js':'examples/js/libs/fflate.min.js','NURBSUtils.js':'examples/js/curves/NURBSUtils.js','NURBSCurve.js':'examples/js/curves/NURBSCurve.js','FBXLoader.js':'examples/js/loaders/FBXLoader.js','GLTFLoader.js':'examples/js/loaders/GLTFLoader.js'}
ids=sys.argv[2:] or [e['id'] for e in json.load(open(os.path.join(A,'catalogo.json')))['ejercicios']]+['elevacion-frontal-polea']
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
_s=socket.socket();_s.bind(("127.0.0.1",0));PORT=_s.getsockname()[1];_s.close()
srv=socketserver.ThreadingTCPServer(("127.0.0.1",PORT),functools.partial(Q,directory=ROOT));threading.Thread(target=srv.serve_forever,daemon=True).start()
def route(r):
    u=r.request.url
    for k,v in MAP.items():
        if u.split('?')[0].endswith('/'+k):return r.fulfill(status=200,content_type='text/javascript',body=open(os.path.join(TH,v)).read())
    if '127.0.0.1' in u:return r.continue_()
    return r.abort()
SVG='''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 200 200" role="img" aria-label="{n}, animación 3D">
<rect width="200" height="200" fill="#1A1D24"/><image width="200" height="200" xlink:href="data:image/jpeg;base64,{b}"/>
<rect x="150" y="18" width="34" height="20" rx="6" fill="#F0533F"/><text x="167" y="33" text-anchor="middle" font-family="Arial, sans-serif" font-weight="700" font-size="13" fill="#FFFFFF">3D</text>
</svg>
'''
names={e['id']:e['nombre'] for e in json.load(open(os.path.join(A,'catalogo.json')))['ejercicios']};names['elevacion-frontal-polea']='Elevación frontal en polea con grillete'
with sync_playwright() as p:
    b=p.chromium.launch(args=['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist'])
    ctx=b.new_context(viewport={'width':960,'height':960},reduced_motion='reduce');ctx.route('**/*',route)
    for i in ids:
        pg=ctx.new_page()
        v='visor.html' if i=='elevacion-frontal-polea' else 'visor-ejercicios.html'   # la elevación frontal en polea sigue en su visor propio
        pg.goto(f'http://127.0.0.1:{PORT}/anim/{v}?ej={i}&modelo=hombre&compact=1')
        pg.wait_for_function("document.documentElement.classList.contains('ready')||(document.getElementById('status').hidden&&document.querySelector('#stage canvas'))",timeout=120000)
        pg.add_style_tag(content='.over{display:none!important}')
        pg.wait_for_timeout(2500)   # mapa normal y máquinas .glb
        im=Image.open(io.BytesIO(pg.locator('#stage canvas').screenshot())).convert('RGB').resize((240,240),Image.LANCZOS)
        out=io.BytesIO();im.save(out,'JPEG',quality=82,optimize=True,progressive=True);jpg=out.getvalue()
        open(os.path.join(A,'fotos',i+'.jpg'),'wb').write(jpg)
        open(os.path.join(A,'posters',i+'.svg'),'w').write(SVG.format(n=names.get(i,i).replace('&','&amp;').replace('"','&quot;'),b=base64.b64encode(jpg).decode()))
        print('ok',i,len(jpg),flush=True);pg.close()
    b.close()
srv.shutdown()
