"""Visual inspection only: crop/scale original pixels, no text replacement."""
from PIL import Image
from pathlib import Path
p=Path(__file__).resolve().parent;root=p.parents[1]
for name,box in [('preview',(90,1695,1340,1745)),('confirmed',(90,1690,1300,1755))]:
 image=Image.open(root/f'var/t1422-learning01/learning-7-{name}.png')
 image.crop(box).resize(((box[2]-box[0])*3,(box[3]-box[1])*3)).save(p/f'{name}-text-inspection.png')
