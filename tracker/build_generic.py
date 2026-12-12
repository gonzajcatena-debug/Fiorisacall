"""Genera una copia vacía de la app (sin rutina, sin sedes propias) para otra persona.
Uso: python3 tracker/build_generic.py tracker/index.html tracker-celeste/index.html"""
import re,sys
src,dst=sys.argv[1],sys.argv[2]
t=open(src,encoding='utf-8').read()
def R(pat,rep,flags=0):
    global t;n=len(re.findall(pat,t,flags));assert n==1,(pat,n);t=re.sub(pat,lambda m:rep,t,flags=flags)
R(r"var PROG=\[.*?\];\n","var PROG=[];\n",re.S)
R(r"var DIA_T=\[.*?\];","var DIA_T=[];")
R(r"var SUBST=\{.*?\};","var SUBST={};")
R(r"var ADD=\{.*?\};","var ADD={};")
R(r"var PRE=\{.*?\};","var PRE={};")
t=t.replace("['Unicenter','Center Norte']","['Mi gym']").replace("settings.sedes.indexOf('Center Norte')>=0?'Center Norte':settings.sedes[0]","settings.sedes[0]")
t=t.replace('img/mi-patada-burro.jpg','img/glute-kickback.jpg').replace('img/mi-abductor-aductor.jpg','img/thigh-abductor.jpg').replace('img/mi-belt-squat.jpg','img/hack-squat.jpg').replace('img/mi-curl-femoral.jpg','img/lying-leg-curls.jpg').replace('img/mi-abductor.jpg','img/thigh-abductor.jpg')
assert '.jpg"' not in t.split('img/mi-')[1] if 'img/mi-' in t else True
assert '"img/mi-' not in t
open(dst,'w',encoding='utf-8').write(t)
print('ok',len(t))
