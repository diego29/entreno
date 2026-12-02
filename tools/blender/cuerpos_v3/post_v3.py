# Limpia el mapa normal (solo píxeles inválidos del horneado) y convierte la oclusión en mapa de cavidad suave.
import sys,numpy as np,os
os.environ.setdefault('OPENCV_IO_ENABLE_OPENEXR','1')
from PIL import Image, ImageFilter
out,who=sys.argv[1],sys.argv[2]
a=np.asarray(Image.open(f'{out}/{who}_n.png').convert('RGB')).astype(np.float32);n=a/127.5-1
bad=(n[...,2]<0.25)|(np.linalg.norm(n,axis=2)<0.7)
bad=np.asarray(Image.fromarray((bad*255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3)))>0
a[bad]=[128,128,255];Image.fromarray(a.astype(np.uint8)).save(f'{out}/{who}_n.jpg',quality=95)
import bpy
img=bpy.data.images.load(f'{out}/{who}_ao.exr');w,h=img.size;px=np.array(img.pixels[:]).reshape(h,w,4)[::-1,:,0]
lo=float(os.environ.get('AOLO','0.62'))
c=lo+(1-lo)*np.clip(px,0,1)**0.8          # cavidad sutil: nunca más oscuro que AOLO
c=np.asarray(Image.fromarray((c*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8)))
Image.fromarray(c).save(f'{out}/{who}_ao.jpg',quality=92)
print(who,'bad px',int(bad.sum()),'ao mean',c.mean()/255)
