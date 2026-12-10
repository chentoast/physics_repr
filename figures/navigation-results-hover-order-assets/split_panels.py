"""Crop existing plot rasters without resampling or changing plotted values."""
from pathlib import Path
from PIL import Image
ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
source = Image.open(ROOT / 'figures/navigation-experimental-results.png')
# Coordinates in a 2016 x 1244 reference view; source is 2770 x 1710.
xs = [(110, 725), (755, 1345), (1373, 1968)]
ys = [(86, 610), (686, 1212)]
for row, model in enumerate(['jit', 'vgc']):
    for col, exp in enumerate(['1a', '1b', '1c']):
        x0, x1 = xs[col]; y0, y1 = ys[row]
        box = tuple(round(v * s) for v, s in zip((x0,y0,x1,y1),
                    (source.width/2016,source.height/1244)*2))
        panel = source.crop(box)
        panel.save(OUT / f'{model}-{exp}.png')
        print(f'{model}-{exp}', panel.size)
source = Image.open(ROOT / 'figures/review/hover_order_prototype.png')
for exp, box in [('1b',(0,86,740,785)), ('1c',(925,86,1625,785))]:
    panel=source.crop(box)
    panel.save(OUT / f'hover-order-{exp}.png')
    print(f'hover-order-{exp}', panel.size)
