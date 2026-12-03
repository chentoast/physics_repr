"""Rebuild main-text composite titles from the generating notebook labels.

The source-composites directory preserves the assembled figures before the title
revision. Only title rectangles are redrawn; all other pixels remain identical.
Run with the repository's .venv/bin/python from any directory.
"""
from pathlib import Path
import ast
import json
from PIL import Image, ImageDraw, ImageFont
from matplotlib import font_manager
import numpy as np
from scipy.ndimage import label, find_objects

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / 'figures'
FONT = font_manager.findfont('DejaVu Sans')


def source(notebook, cell):
    return ''.join(json.loads((ROOT / notebook).read_text())['cells'][cell]['source'])


def plot_title(notebook, cell):
    tree = ast.parse(source(notebook, cell))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == 'title':
            return ast.literal_eval(node.args[0])
    raise ValueError('Missing plot title')


def build(name, reference_size, patches):
    original = Image.open(FIG / 'source-composites' / name).convert('RGB')
    result = original.copy()
    draw = ImageDraw.Draw(result)
    sx, sy = result.width/reference_size[0], result.height/reference_size[1]
    allowed = np.zeros((result.height, result.width), dtype=bool)
    for box, size, title in patches:
        x0,y0,x1,y1 = [round(v * (sx if i % 2 == 0 else sy)) for i,v in enumerate(box)]
        # Remove complete old glyphs, including descenders below the title band.
        bottom = min(result.height, y1 + round(12 * sy))
        ink = np.any(np.asarray(original)[y0:bottom, x0:x1+1] < 245, axis=2)
        components, _ = label(ink)
        for region in find_objects(components):
            yy, xx = region
            if yy.start < y1-y0-round(5*sy):
                box = (x0+xx.start, y0+yy.start, x0+xx.stop-1, y0+yy.stop-1)
                draw.rectangle(box, fill='white')
                allowed[box[1]:box[3]+1,box[0]:box[2]+1] = True
        draw.rectangle((x0,y0,x1,y1), fill='white')
        font = ImageFont.truetype(FONT, round(size * sy))
        assert draw.textbbox((0,0),title,font=font)[2] < x1-x0
        draw.text(((x0+x1)/2,(y0+y1)/2),title,font=font,fill='black',anchor='mm')
        allowed[y0:y1+1,x0:x1+1] = True
    changed = np.any(np.asarray(original) != np.asarray(result), axis=2)
    assert not np.any(changed & ~allowed), name
    result.save(FIG / name)
    print(name, result.size, 'verified unchanged outside title rectangles')


def main():
    tree = ast.parse(source('navigation/viz.ipynb',3))
    titles = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign)
                  and any(isinstance(t,ast.Name) and t.id=='titles' for t in n.targets))
    build('planning-results.png',(1461,1696),[
        ((100,48,610,114),42,titles[0]),
        ((610,48,1050,114),42,titles[1]),
        ((1050,48,1460,114),42,titles[2]),
    ])
    build('plinko-experiment.png',(1632,1510),[
        ((180,808,720,884),60,plot_title('data/exp1/exp1_analysis.ipynb',16)),
        ((910,823,1550,896),60,plot_title('data/exp1/exp1_analysis.ipynb',20)),
    ])
    build('physics-resultsv2.png',(1841,1344),[
        ((1360,23,1785,90),52,plot_title('data/exp_vgc2/exp_vgc2_analyses.ipynb',15)),
        ((1340,675,1795,741),52,plot_title('data/exp_vgc2/exp_vgc2_analyses.ipynb',19)),
    ])


if __name__ == '__main__':
    main()
