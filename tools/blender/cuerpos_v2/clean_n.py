import sys,numpy as np
from PIL import Image, ImageFilter
src,dst=sys.argv[1],sys.argv[2]
a=np.asarray(Image.open(src).convert('RGB')).astype(np.float32)
n=a/127.5-1
bad=(n[...,2]<0.55)|(np.linalg.norm(n,axis=2)<0.7)
# crecer un poco la mascara de pixeles malos
m=Image.fromarray((bad*255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5));bad=np.asarray(m)>0
a[bad]=[128,128,255]
Image.fromarray(a.astype(np.uint8)).save(dst,quality=90)
print('bad px',bad.sum())
