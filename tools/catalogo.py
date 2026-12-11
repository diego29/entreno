# Genera public/anim/catalogo.json (la lista de ejercicios 3D que usa anim/biblioteca.html).
# Lee los ejercicios del visor (EX) abriéndolo en Chromium y toma los valores sugeridos (series, reps, nota…)
# de las bibliotecas *_LIB de Tempo. v151: los músculos (principales p:1, secundarios p:0, estabilizadores est) salen de MUSC_EJ del visor.  Uso: python3 tools/catalogo.py RUTA_A_THREE_R128
import sys,os,re,json,http.server,socketserver,functools,threading,time
from playwright.sync_api import sync_playwright
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','public');TH=sys.argv[1]
MAP={'three.min.js':'build/three.min.js','fflate.min.js':'examples/js/libs/fflate.min.js','NURBSUtils.js':'examples/js/curves/NURBSUtils.js','NURBSCurve.js':'examples/js/curves/NURBSCurve.js','FBXLoader.js':'examples/js/loaders/FBXLoader.js'}
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
import socket;_s=socket.socket();_s.bind(("127.0.0.1",0));PORT=_s.getsockname()[1];_s.close()
srv=socketserver.TCPServer(("127.0.0.1",PORT),functools.partial(Q,directory=ROOT));threading.Thread(target=srv.serve_forever,daemon=True).start()
def route(r):
    u=r.request.url
    for k,v in MAP.items():
        if u.endswith('/'+k):return r.fulfill(status=200,content_type='text/javascript',body=open(os.path.join(TH,v)).read())
    if 'visor-ejercicios.html' in u:
        b=r.fetch().text().replace("let exId='press-pecho-maquina',ex=EX[exId];","let exId='press-pecho-maquina',ex=EX[exId];window.__EX=EX;window.__MN=MUSC_NAME;applyMuscEJ();")
        return r.fulfill(status=200,content_type='text/html',body=b)
    if '127.0.0.1' in u:return r.continue_()
    return r.abort()
with sync_playwright() as p:
    b=p.chromium.launch(args=['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist']);pg=b.new_page();pg.route('**/*',route)
    pg.goto(f'http://127.0.0.1:{PORT}/anim/visor-ejercicios.html?ej=press-pecho-maquina&compact=1')
    pg.wait_for_function("document.documentElement.classList.contains('ready')",timeout=90000)
    ex=pg.evaluate("Object.entries(__EX).filter(([k,e])=>!e.soloEquipo&&!e.oculto&&!k.startsWith('mov-')).map(([k,e])=>({id:k,nombre:e.nombre,grupo:e.grupo,musc:Object.entries(e.musc||{}).sort((a,b)=>b[1]-a[1]).map(([m,v])=>({m:__MN[m]||m,p:v>=1?1:0,k:m})),est:e.est||[]}))")
    b.close()
srv.shutdown()
t=open(os.path.join(ROOT,'entrenador/index.html')).read();lib={}
for line in t.split('\n'):
    m=re.match(r'const ([A-Z0-9]+)_LIB=(\{.*\});',line)
    if not m:continue
    raw=m.group(2)
    if not raw.startswith('{"'):raw=re.sub(r'([{,])([a-zA-Z_]+):',r'\1"\2":',raw)   # ANIM_LIB está en formato JS
    try:d=json.loads(raw)
    except Exception as e:print('no pude leer',m.group(1),e);continue
    if 'img' in d:d={'l_elevfrontpolea':d}
    for k,v in d.items():
        if str(v.get('img','')).startswith('anim:'):lib.setdefault(v['img'][5:],{'libId':k,**{x:v.get(x,'') for x in ('name','group','sets','reps','rest','notes','pattern')}})
PAT_DEF={'face-pull-polea':'hombro_post','elevacion-lateral-mancuernas':'hombro_lat','sentadilla-smith':'sentadilla','sentadilla-hack':'sentadilla','prensa-inclinada':'sentadilla',
  'extension-cuadriceps':'ext_rodilla','abductores-maquina':'abd_cadera','curl-femoral-acostado':'curl_fem','peso-muerto-mancuernas':'bisagra','hip-thrust':'ext_cadera',
  'bulgara-mancuernas':'zancada','plancha-lateral-derecha':'core_estab','elevacion-piernas-acostado':'core_flex',
  # v128: variantes por agarre
  'press-pecho-nautilus':'empuje_h','press-pecho-nautilus-cerrado':'empuje_h',
  **{k:'jalon_v' for k in ('jalon-pecho-w-ancha','jalon-pecho-w-media','jalon-pecho-w-cerrada','jalon-pecho-cerrado-neutro','jalon-pecho-cerrado-prono','jalon-pecho-doble-d')},
  'remo-t-cerrado':'remo','jalon-nautilus-dos':'jalon_v',
  'curl-predicador-tko':'flex_codo',   # v144: predicador TKO Achieve
  'curl-biceps-nautilus':'flex_codo',  # v145: curl Nautilus Nitro (codos arriba)
  'extension-triceps-hammer':'ext_codo',  # v146: tríceps Hammer Strength Select
  'extension-triceps-tko':'ext_codo','extension-triceps-nautilus':'ext_codo',  # v153: tríceps TKO Achieve y Nautilus Nitro
  # v133: remo sentado en la estación del crossover con todos los agarres
  **{k:'remo' for k in ('remo-polea-barra','remo-polea-w-ancha','remo-polea-w-media','remo-polea-w-cerrada','remo-polea-cerrado-neutro','remo-polea-cerrado-prono','remo-polea-doble-d','remo-polea-soga')},
  **{k:'ext_codo' for k in ('extension-triceps-polea-neutro','extension-triceps-polea-prono','extension-triceps-polea-doble-d')},
  # v162: ejercicios en casa (mancuernas, peso corporal y mochila), una variante "Casa" dentro de cada patrón
  'press-pecho-piso-mancuernas':'empuje_h',
  'press-cerrado-piso-mancuernas':'fondos',
  'aperturas-piso-mancuernas':'apertura',
  'pullover-piso-mancuernas':'jalon_v',
  'press-frances-piso-mancuernas':'ext_codo',
  'press-hombro-mancuernas-de-pie':'empuje_v',
  'curl-biceps-mancuernas':'flex_codo',
  'pajaros-mancuernas':'hombro_post',
  'crunch-mancuerna':'core_flex',
  'curl-femoral-mancuerna':'curl_fem',
  'pantorrilla-escalon-mancuernas':'pantorrilla',
  'marcha-maleta-mancuerna':'core_estab',
  'abduccion-lado-mancuerna':'abd_cadera',
  'hip-thrust-sillon-mancuerna':'ext_cadera',
  'press-inclinado-sillon-mancuernas':'empuje_inc',
  'remo-mancuerna-cama':'remo',
  'sissy-squat-silla-mancuerna':'ext_rodilla',
  'plancha-mochila':'core_estab',
  'lagartijas-mochila':'empuje_h',
  'sentadilla-mochila':'sentadilla',
  'elevacion-lateral-garrafones':'hombro_lat',
  'curl-mochila':'flex_codo',
  'elevacion-frontal-mochila':'hombro_ant',
  'peso-muerto-una-pierna-mochila':'bisagra',
  'bulgara-sillon-mochila':'zancada',
  'extension-rodilla-mesa-mochila':'ext_rodilla',
  'curl-femoral-toalla':'curl_fem',
  'hip-thrust-sillon-mochila':'ext_cadera',
  'caminata-lateral-mochila':'abd_cadera',
  'pantorrilla-escalon-mochila':'pantorrilla',
  'lagartijas-pies-sillon':'empuje_inc',
  'aperturas-toallas':'apertura',
  'fondos-silla':'fondos',
  'lagartija-pike':'empuje_v',
  'elevacion-t-boca-abajo':'hombro_post',
  'jalon-toalla-boca-abajo':'jalon_v',
  'remo-invertido-mesa':'remo',
  'extension-triceps-mesa':'ext_codo',
  'crunch-inverso':'core_flex',
  # v163: progresión de lagartijas, mochila en la espalda, búlgara sin peso, peso muerto con el pie atrás y ligas
  'lagartija-pared':'empuje_h','lagartija-sillon-manos':'empuje_h','lagartija-rodillas':'empuje_h','lagartijas':'empuje_h',
  'sentadilla-mochila-espalda':'sentadilla','bulgara-sillon':'zancada',
  'peso-muerto-pie-atras-mancuernas':'bisagra','peso-muerto-pie-atras-mochila':'bisagra',
  'curl-liga-larga':'flex_codo','elevacion-lateral-liga':'hombro_lat','press-hombro-liga':'empuje_v','pull-apart-liga':'hombro_post','remo-liga-sentado':'remo',
  'caminata-lateral-liga':'abd_cadera','patada-gluteo-liga':'patada',
  # v177: patrón nuevo de patada de glúteo
  'patada-polea-grillete':'patada','patada-maquina':'patada','puente-liga':'ext_cadera','almeja-liga':'abd_cadera'}
# v128: nombre corto de cada variante dentro de su patrón (lo que sale en los botones del ejercicio)
VAR={'press-pecho-maquina':'Máquina Life Fitness','press-pecho-nautilus':'Nautilus agarre abierto','press-pecho-nautilus-cerrado':'Nautilus agarre cerrado','press-pecho-mancuernas':'Mancuernas','press-pecho-barra':'Barra','pec-fly-maquina':'Pec fly en máquina','cruce-poleas-abajo':'Poleas desde abajo',
  'fondos-maquina-hammer':'Máquina Hammer','elevacion-frontal-mancuernas':'Mancuernas','elevacion-frontal-barra-fija':'Barra fija','press-hombro-maquina-hammer':'Máquina Hammer',
  'press-hombro-mancuernas-banco':'Mancuernas','face-pull-polea':'Face pull de pie','face-pull-sentado':'Face pull sentado','apertura-posterior-maquina':'Pec fly invertido',
  'apertura-unilateral-pec-fly':'Pec fly a una mano','deltoides-posterior-polea':'Polea a una mano','elevacion-lateral-mancuernas':'Mancuernas de pie',
  'elevacion-lateral-mancuernas-sentado':'Mancuernas sentado','elevacion-lateral-polea-grillete':'Polea con grillete','elevacion-lateral-maquina':'Máquina Hammer Strength',
  'extension-triceps-polea-soga':'Soga','extension-triceps-polea-barra':'Barra recta','extension-triceps-maquina':'Life Fitness','extension-triceps-tko':'TKO','extension-triceps-nautilus':'Nautilus Nitro',
  'extension-triceps-polea-neutro':'Agarre neutro','extension-triceps-polea-prono':'Agarre prono','extension-triceps-polea-doble-d':'Doble D',
  'jalon-pecho-abierto-barra':'Barra abierta','jalon-pecho-w-ancha':'W ancha','jalon-pecho-w-media':'W media','jalon-pecho-w-cerrada':'W cerrada',
  'jalon-pecho-cerrado-neutro':'Cerrado neutro','jalon-pecho-cerrado-prono':'Cerrado prono','jalon-pecho-doble-d':'Doble D',
  'jalon-nautilus':'Nautilus a una mano','jalon-nautilus-dos':'Nautilus a dos manos','remo-t':'Remo T abierto','remo-t-cerrado':'Remo T cerrado','remo-abierto-polea-sentado':'Polea con agarres D largos','remo-polea-barra':'Polea con barra larga','remo-polea-w-ancha':'Polea W ancha','remo-polea-w-media':'Polea W media',
  'remo-polea-w-cerrada':'Polea W cerrada','remo-polea-cerrado-neutro':'Polea cerrado neutro','remo-polea-cerrado-prono':'Polea cerrado prono','remo-polea-doble-d':'Polea doble D','remo-polea-soga':'Polea con soga',
  'sentadilla-smith':'Smith','sentadilla-libre':'Barra libre','sentadilla-hack':'Hack','prensa-inclinada':'Prensa 45°','prensa-horizontal':'Prensa horizontal','sentadilla-goblet':'Goblet',
  'extension-cuadriceps':'Máquina','aductores-maquina':'Aductores','abductores-maquina':'Abductores','pantorrilla-de-pie':'De pie','pantorrilla-sentado':'Sentado',
  'pantorrilla-prensa':'En prensa','curl-femoral-acostado':'Acostado','curl-femoral-sentado':'Sentado','peso-muerto-mancuernas':'Mancuernas','peso-muerto-barra':'Barra',
  'hip-thrust':'Con barra','bulgara-mancuernas':'Búlgara','prensa-una-pierna':'Prensa a una pierna','curl-biceps-barra-z':'Barra Z','curl-martillo-alterno':'Martillo alternado',
  'curl-martillo':'Martillo','curl-predicador-maquina':'Predicador Life Fitness','curl-predicador-tko':'Predicador TKO','curl-biceps-nautilus':'Nautilus Nitro','extension-triceps-hammer':'Hammer Strength','curl-martillo-polea-soga':'Martillo en polea','curl-martillo-scott-invertido':'Martillo en Scott',
  'plancha':'Plancha','plancha-lateral-derecha':'Lateral derecha','plancha-lateral-izquierda':'Lateral izquierda','elevacion-piernas-acostado':'Acostado',
  'elevacion-piernas-maquina':'Silla de capitán','elevacion-piernas-colgado':'Colgado','ab-coaster':'Ab Coaster',
  'press-pecho-piso-mancuernas':'Casa · Mancuernas en el piso',
  'press-cerrado-piso-mancuernas':'Casa · Press cerrado en el piso',
  'aperturas-piso-mancuernas':'Casa · Mancuernas en el piso',
  'pullover-piso-mancuernas':'Casa · Pullover en el piso',
  'press-frances-piso-mancuernas':'Casa · Press francés en el piso',
  'press-hombro-mancuernas-de-pie':'Casa · Mancuernas de pie',
  'curl-biceps-mancuernas':'Casa · Curl alternado',
  'pajaros-mancuernas':'Casa · Pájaros con mancuernas',
  'crunch-mancuerna':'Casa · Crunch con mancuerna',
  'curl-femoral-mancuerna':'Casa · Boca abajo con mancuerna',
  'pantorrilla-escalon-mancuernas':'Casa · Escalón con mancuernas',
  'marcha-maleta-mancuerna':'Casa · Marcha con mancuerna',
  'abduccion-lado-mancuerna':'Casa · De lado con mancuerna',
  'hip-thrust-sillon-mancuerna':'Casa · Sillón con mancuerna',
  'press-inclinado-sillon-mancuernas':'Casa · Sillón con mancuernas',
  'remo-mancuerna-cama':'Casa · Mancuerna en la cama',
  'sissy-squat-silla-mancuerna':'Casa · Sissy squat en silla',
  'plancha-mochila':'Casa · Plancha con mochila',
  'lagartijas-mochila':'Casa · 5 · Con mochila',
  'sentadilla-mochila':'Casa · Mochila al pecho',
  'elevacion-lateral-garrafones':'Casa · Garrafones',
  'lagartija-pared':'Casa · 1 · En la pared','lagartija-sillon-manos':'Casa · 2 · Manos en el sillón','lagartija-rodillas':'Casa · 3 · Rodillas apoyadas',
  'lagartijas':'Casa · 4 · Completa','sentadilla-mochila-espalda':'Casa · Mochila en la espalda','bulgara-sillon':'Casa · Sillón sin peso',
  'peso-muerto-pie-atras-mancuernas':'Casa · Pie atrás con mancuernas','peso-muerto-pie-atras-mochila':'Casa · Pie atrás con mochila',
  'curl-liga-larga':'Casa · Liga larga','elevacion-lateral-liga':'Casa · Liga larga','press-hombro-liga':'Casa · Liga larga','pull-apart-liga':'Casa · Liga larga',
  'remo-liga-sentado':'Casa · Liga larga','caminata-lateral-liga':'Casa · Liga corta','patada-gluteo-liga':'Casa · Liga corta','puente-liga':'Casa · Liga corta','almeja-liga':'Casa · Liga corta',
  'curl-mochila':'Casa · Curl con mochila',
  'patada-polea-grillete':'Polea con grillete','patada-maquina':'Máquina Cybex',
  'elevacion-frontal-mochila':'Casa · Mochila',
  'peso-muerto-una-pierna-mochila':'Casa · A una pierna con mochila',
  'bulgara-sillon-mochila':'Casa · Sillón con mochila',
  'extension-rodilla-mesa-mochila':'Casa · Mesa con mochila',
  'curl-femoral-toalla':'Casa · Toalla en el piso',
  'hip-thrust-sillon-mochila':'Casa · Sillón con mochila',
  'caminata-lateral-mochila':'Casa · Caminata lateral',
  'pantorrilla-escalon-mochila':'Casa · Una pierna con mochila',
  'lagartijas-pies-sillon':'Casa · Lagartijas pies en el sillón',
  'aperturas-toallas':'Casa · Toallas en rodillas',
  'fondos-silla':'Casa · Fondos en silla',
  'lagartija-pike':'Casa · Lagartija pike',
  'elevacion-t-boca-abajo':'Casa · T boca abajo',
  'jalon-toalla-boca-abajo':'Casa · Jalón con toalla',
  'remo-invertido-mesa':'Casa · Remo invertido en la mesa',
  'extension-triceps-mesa':'Casa · Tríceps en la mesa',
  'crunch-inverso':'Casa · Crunch inverso'}
PATS=json.dumps(re.findall(r'\["([a-z_]+)","([^"]+)","([^"]+)"\]',t[t.index('const PATTERNS=['):t.index('];',t.index('const PATTERNS=['))]))
out=[]
for e in ex:
    if not os.path.exists(os.path.join(ROOT,'anim/fotos',e['id']+'.jpg')):print('sin foto:',e['id'])
    out.append({**e,'var':VAR.get(e['id'],e['nombre']),'lib':lib.get(e['id']) or {'libId':'','name':e['nombre'],'group':e['grupo'],'sets':'3','reps':'10-12','rest':'90','notes':'','pattern':PAT_DEF.get(e['id'],'')}})
# v177: en el patrón de patada van primero la polea y la máquina; la de liga (casa) al final
_i=[o['id'] for o in out]
if 'patada-gluteo-liga' in _i and 'patada-maquina' in _i:
    _l=out.pop(_i.index('patada-gluteo-liga'));out.insert([o['id'] for o in out].index('patada-maquina')+1,_l)
open(os.path.join(ROOT,'anim/catalogo.json'),'w').write(json.dumps({'patrones':json.loads(PATS),'ejercicios':out},ensure_ascii=False,separators=(',',':')))
print(len(out),'ejercicios ·',sum(1 for o in out if o['lib']),'con valores sugeridos')
