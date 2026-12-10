# Arma la página de revisión del calentamiento 3D (artefacto): CARPETA/index.html + visor.html + modelos/hombre.fbx.txt (base64) + hombre_n.jpg
# Uso: python3 tools/calentamiento.py CARPETA
import sys,os,base64,shutil
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','public','anim');O=sys.argv[1];os.makedirs(os.path.join(O,'modelos'),exist_ok=True)
v=open(os.path.join(R,'visor-ejercicios.html')).read()
dec="then(function(r){if(!r.ok)throw new Error(r.status);return r.text()}).then(function(t){var s=atob(t.trim()),a=new Uint8Array(s.length);for(var i=0;i<s.length;i++)a[i]=s.charCodeAt(i);return a.buffer})"
a='fetch("modelos/"+m+".fbx").then(function(r){if(!r.ok)throw new Error(r.status);return r.arrayBuffer()})';assert v.count(a)==1,a;v=v.replace(a,'fetch("modelos/"+m+".fbx.txt").'+dec)
a="fetch('modelos/'+MOD+'.fbx').then(r=>{if(!r.ok)throw new Error(r.status);return r.arrayBuffer()})";assert v.count(a)==1,a;v=v.replace(a,"fetch('modelos/'+MOD+'.fbx.txt')."+dec)
a='url("posters/\'+e+\'.svg")';assert v.count(a)==1;v=v.replace(a,'none')
a="'modelos/'+MOD+'_n.jpg?v=4'";assert v.count(a)==1;v=v.replace(a,"'modelos/'+MOD+'_n.jpg'")
a="function loadGLB(file,cb){if(!THREE.GLTFLoader)return;";assert v.count(a)==1;v=v.replace(a,"function loadGLB(file,cb){return;")   # sin aparatos: el calentamiento no usa ninguno
open(os.path.join(O,'visor.html'),'w').write(v)
open(os.path.join(O,'modelos','hombre.fbx.txt'),'w').write(base64.b64encode(open(os.path.join(R,'modelos','hombre.fbx'),'rb').read()).decode())
shutil.copy(os.path.join(R,'modelos','hombre_n.jpg'),os.path.join(O,'modelos','hombre_n.jpg'))
shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)),'calentamiento.html'),os.path.join(O,'index.html'))
print('ok',O)
