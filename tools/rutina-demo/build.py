# Arma el artefacto "Así se ve una rutina en Reps": la app real (cliente) con datos de ejemplo en memoria.
# Uso: python3 tools/rutina-demo/build.py CARPETA  (luego se publica la carpeta como artefacto)
import sys,os,base64,shutil,re
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','public');O=sys.argv[1];SRC=os.path.dirname(os.path.abspath(__file__))
if os.path.exists(O):shutil.rmtree(O)
for d in ('cliente','shared','anim/modelos','anim/posters','icons'):os.makedirs(os.path.join(O,d),exist_ok=True)
c=open(R+'/cliente/index.html').read()
a='<meta charset="utf-8">';assert c.count(a)==1;c=c.replace(a,a+'\n<script src="demo.js"></script>',1)
a='<script type="module" src="../shared/fb.js"></script>';assert c.count(a)==1;c=c.replace(a,'')
c=re.sub(r'<script>if\("serviceWorker" in navigator\).*?</script>','',c);assert 'serviceWorker" in navigator)addEventListener' not in c
c=re.sub(r'<link rel="manifest"[^>]*>','',c)
open(O+'/cliente/index.html','w').write(c);shutil.copy(SRC+'/demo.js',O+'/cliente/demo.js')
for f in ('liquid.css','liquid.js','perfil.js','armar.js','cuerpo.js'):shutil.copy(R+'/shared/'+f,O+'/shared/'+f)
shutil.copy(R+'/anim/catalogo.json',O+'/anim/catalogo.json')
KEEP=re.findall(r'E\("[^"]+","([a-z0-9-]+)"',open(SRC+'/demo.js').read())
for f in os.listdir(R+'/anim/posters'):
  if f.startswith('mov-') or f[:-4] in KEEP:shutil.copy(R+'/anim/posters/'+f,O+'/anim/posters/'+f)
for f in os.listdir(R+'/icons'):
  if f.startswith('cliente'):shutil.copy(R+'/icons/'+f,O+'/icons/'+f)
v=open(R+'/anim/visor-ejercicios.html').read()
dec="then(function(r){if(!r.ok)throw new Error(r.status);return r.text()}).then(function(t){var s=atob(t.trim()),a=new Uint8Array(s.length);for(var i=0;i<s.length;i++)a[i]=s.charCodeAt(i);return a.buffer})"
a='fetch("modelos/"+m+".fbx").then(function(r){if(!r.ok)throw new Error(r.status);return r.arrayBuffer()})';assert v.count(a)==1;v=v.replace(a,'fetch("modelos/"+m+".fbx.txt").'+dec)
a="fetch('modelos/'+MOD+'.fbx').then(r=>{if(!r.ok)throw new Error(r.status);return r.arrayBuffer()})";assert v.count(a)==1;v=v.replace(a,"fetch('modelos/'+MOD+'.fbx.txt')."+dec)
v=v.replace("_n.jpg?v=4'","_n.jpg'").replace("_ao.jpg?v=4'","_ao.jpg'")
a="function loadGLB(file,cb){if(!THREE.GLTFLoader)return;new THREE.GLTFLoader().load('modelos/'+file,gl=>{";assert v.count(a)==1
v=v.replace(a,"function loadGLB(file,cb){if(!THREE.GLTFLoader)return;fetch('modelos/'+file+'.txt').then(r=>{if(!r.ok)throw new Error(r.status);return r.text()}).then(t=>{const s=atob(t.trim()),b=new Uint8Array(s.length);for(let i=0;i<s.length;i++)b[i]=s.charCodeAt(i);new THREE.GLTFLoader().parse(b.buffer,'',gl=>{")
a=",undefined,e=>console.warn('glb',file,e))}";assert v.count(a)==1;v=v.replace(a,",e=>console.warn('glb',file,e))}).catch(e=>console.warn('glb',file,e))}")
open(O+'/anim/visor-ejercicios.html','w').write(v)
M=R+'/anim/modelos'
for f in os.listdir(M):
  p=M+'/'+f
  if f.endswith(('.glb','.fbx')):open(O+'/anim/modelos/'+f+'.txt','w').write(base64.b64encode(open(p,'rb').read()).decode())
  elif f.endswith('.jpg'):shutil.copy(p,O+'/anim/modelos/'+f)
shutil.copy(SRC+'/index.html',O+'/index.html')
print('ok')
