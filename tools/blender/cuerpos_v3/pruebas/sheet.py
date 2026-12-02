import sys,glob
from PIL import Image
d=sys.argv[1];mod=sys.argv[2];fs=sorted(glob.glob(f'{d}/{mod}_*.png'))
ims=[Image.open(f).crop((40,40,380,600)) for f in fs];w,h=ims[0].size;cols=6
S=Image.new('RGB',(w*cols,h*((len(ims)+cols-1)//cols)))
for i,im in enumerate(ims):S.paste(im,((i%cols)*w,(i//cols)*h))
S=S.resize((S.width*2//3,S.height*2//3));S.save(f'{d}/sheet_{mod}.png');print(len(fs),[f.split('/')[-1] for f in fs])
