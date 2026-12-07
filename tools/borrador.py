# Artefacto: "Biblioteca 3D – borrador" (slug b8c72ae5-5bda-419d-a51c-47794466a3d8). Flujo desde dic 2026: las piezas nuevas se guardan en la rama
# biblioteca-blender y se revisan en este artefacto; cuando estén todas, se junta la rama con main (una sola publicación a Reps).
# Uso para el artefacto (v144): python3 tools/borrador.py CARPETA  -> publica CARPETA/index.html y CARPETA/modelos/*.glb.txt (base64)
# v126: borrador de la Biblioteca 3D como artefacto: igual que artefacto.py pero también mete las máquinas .glb y los mapas normales,
# para revisar las piezas nuevas de Blender antes de subirlas a Reps. Uso: python3 tools/borrador.py SALIDA.html
# (basado en artefacto.py) Arma la versión "artefacto" de anim/biblioteca.html: un solo archivo con el catálogo, las fotos, los dos personajes (.fbx)
# y el visor 3D adentro, para verla fuera del sitio. Uso: python3 tools/artefacto.py SALIDA.html
import sys,os,json,base64
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','public','anim')
cat=json.load(open(os.path.join(R,'catalogo.json')))
_lead={}
for e in cat['ejercicios']:_lead.setdefault(e['lib'].get('pattern') or e['id'],e['id'])   # v128: solo una foto por patrón (menos memoria)
imgs={e['id']:'data:image/jpeg;base64,'+base64.b64encode(open(os.path.join(R,'fotos',e['id']+'.jpg'),'rb').read()).decode() for e in cat['ejercicios'] if e['id'] in _lead.values()}
fbx={m:base64.b64encode(open(os.path.join(R,'modelos',m+'.fbx'),'rb').read()).decode() for m in ('hombre','mujer')}
visor=open(os.path.join(R,'visor-ejercicios.html')).read()
n=visor.count('new URLSearchParams(location.search)');assert n>=2,n
visor=visor.replace('new URLSearchParams(location.search)','new URLSearchParams(window.__Q||location.search)')
visor=visor.replace('url("posters/\'+e+\'.svg")','none')
a="new THREE.GLTFLoader().load('modelos/'+file,";assert visor.count(a)==1
visor=visor.replace(a,"(function(L,u,f,p,e){var B=parent.__glbBuf&&parent.__glbBuf(u.slice(8));if(B)return L.parse(B,'',f,e);"
  # v144: el artefacto no sirve .glb: cada modelo va aparte como modelos/<nombre>.glb.txt (base64) y se baja al abrirlo
  "parent.fetch(u+'.txt').then(function(r){return r.text()}).then(function(t){var s=atob(t.trim()),a=new Uint8Array(s.length);for(var i=0;i<s.length;i++)a[i]=s.charCodeAt(i);L.parse(a.buffer,'',f,e)}).catch(e)})(new THREE.GLTFLoader(),'modelos/'+file,")
a="'modelos/'+MOD+'_n.jpg?v=3'";assert visor.count(a)==1
visor=visor.replace(a,"(parent.__nrm?parent.__nrm(MOD):"+a+")")
SPLIT=os.path.isdir(sys.argv[1])   # v144: SALIDA = carpeta -> index.html + modelos/*.glb aparte (el visor los carga por ruta relativa; un solo archivo ya no cabe en 16 MB)
glb={} if SPLIT else {f:base64.b64encode(open(os.path.join(R,'modelos',f),'rb').read()).decode() for f in sorted(os.listdir(os.path.join(R,'modelos'))) if f.endswith('.glb')}
nrm={m:'data:image/jpeg;base64,'+base64.b64encode(open(os.path.join(R,'modelos',m+'_n.jpg'),'rb').read()).decode() for m in ('hombre','mujer')}   # sin póster de fondo (no hay archivos sueltos)
page=open(os.path.join(R,'..','biblioteca','index.html')).read()
body=page[page.index('<title>'):page.index('</head>')]+page[page.index('<body>')+6:page.index('</body>')]
body=body.replace('<script type="module">if(!window.__ART)import("../shared/fb.js")</script>','')
import re;body=re.sub(r'<link rel="(manifest|icon|apple-touch-icon)"[^>]*>\n?|<meta name="(theme-color|apple-mobile-web-app-[a-z]+)"[^>]*>\n?','',body)
data='<script>window.__ART='+json.dumps({'cat':cat,'imgs':imgs,'fbx':fbx,'visor':visor,'glb':glb,'nrm':nrm},ensure_ascii=False).replace('</','<\\/')+'</script>\n<script>(function(){var A=window.__ART,c={};window.__glbBuf=function(f){var b=A.glb[f];if(!b)return null;if(!c[f]){var s=atob(b),u=new Uint8Array(s.length);for(var i=0;i<s.length;i++)u[i]=s.charCodeAt(i);c[f]=u.buffer}return c[f].slice(0)};window.__nrm=function(m){return A.nrm[m]}})()</script>\n'
i=body.index('<script>\n/* Funciona en dos lugares')
out='<!DOCTYPE html>\n<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n'+body[:i]+data+body[i:]+'</html>\n'
if SPLIT:
    import shutil;os.makedirs(os.path.join(sys.argv[1],'modelos'),exist_ok=True)
    for f in sorted(os.listdir(os.path.join(R,'modelos'))):
        if f.endswith('.glb'):open(os.path.join(sys.argv[1],'modelos',f+'.txt'),'w').write(base64.b64encode(open(os.path.join(R,'modelos',f),'rb').read()).decode())
    open(os.path.join(sys.argv[1],'index.html'),'w').write(out);print(round(len(out.encode())/1e6,2),'MB + modelos/*.glb.txt')
else:open(sys.argv[1],'w').write(out);print(round(len(out.encode())/1e6,2),'MB')
