"""Split the existing scientific-figure composite without resampling its plots.
Run after rebuild_main_title_pngs.py when refreshing source titles.
"""
from pathlib import Path
from subprocess import check_output
from io import BytesIO
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from matplotlib import font_manager

ROOT = Path(__file__).resolve().parents[1]
source = Image.open(ROOT / 'figures/planning-results.png').convert('RGB')
sx, sy = source.width / 1461, source.height / 1696

def box(coords):
    return tuple(round(v * (sx if i % 2 == 0 else sy)) for i, v in enumerate(coords))

# Remove the old panel A label by cropping the whitespace above the titles.
experimental = source.crop(box((0, 48, 1461, 950)))
experimental.save(ROOT / 'figures/navigation-experimental-results.png')
# Retain both theoretical plots and relabel B/C as A/B.
theoretical = source.crop(box((0, 980, 1461, 1696)))
draw = ImageDraw.Draw(theoretical)
font = ImageFont.truetype(font_manager.findfont('DejaVu Sans', fontext='ttf'), round(48 * sy))
# Use bold weight to match the existing panel labels.
font = ImageFont.truetype(font_manager.findfont(font_manager.FontProperties(family='DejaVu Sans', weight='bold')), round(48 * sy))
for x, label in [(8, 'A'), (788, 'B')]:
    draw.rectangle(box((x-3, 5, x+48, 62)), fill='white')
    draw.text((round(x*sx), round(8*sy)), label, font=font, fill='black', anchor='lt')
# Place the current notebook heatmap in panel A of the original composite layout.
# The PDF contains the same square heatmap, its axis labels, and a separate legend.
rendered = check_output(['pdftoppm', '-r', '300', '-singlefile',
                         str(ROOT / 'figures/rational_analysis.pdf')])
panel = Image.open(BytesIO(rendered)).convert('RGB')
pixels = np.asarray(panel).astype(int)
colored = pixels.max(axis=2) - pixels.min(axis=2) > 20
# Only the heatmap spans most of the plot in both dimensions.
xs = np.flatnonzero(colored.sum(axis=0) > colored.sum(axis=0).max() / 2)
ys = np.flatnonzero(colored.sum(axis=1) > colored.sum(axis=1).max() / 2)
grid = panel.crop((xs[0], ys[0], xs[-1] + 1, ys[-1] + 1))
# Bounds of the heatmap in the 2770 x 1357 assembled figure.
left, top, right, bottom = (round(v * scale) for v, scale in
    zip((254, 176, 1171, 1093), (theoretical.width / 2770, theoretical.height / 1357) * 2))
theoretical.paste(grid.resize((right-left, bottom-top), Image.Resampling.LANCZOS), (left, top))
theoretical.save(ROOT / 'figures/navigation-theoretical-results.png')
print('Saved experimental and theoretical figures:', experimental.size, theoretical.size)
