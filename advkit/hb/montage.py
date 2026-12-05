import sys,glob
from PIL import Image
d=sys.argv[1]; fs=sorted(glob.glob(f'{d}/p_*.png')); ims=[Image.open(f) for f in fs]
W,H=ims[0].size;cols=4
O=Image.new('RGB',(W*cols,H*((len(ims)+cols-1)//cols)),'white')
for i,im in enumerate(ims):O.paste(im,((i%cols)*W,(i//cols)*H))
O.thumbnail((2400,2400));O.save(sys.argv[2],quality=82)
