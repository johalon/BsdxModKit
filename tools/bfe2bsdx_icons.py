"""bfe2bsdx_icons.py - small pictures of a ported mech outside the battle sprite (2026-12-12, 作者, 調査記録 141).

* select-screen thumbnail (SelectMekaMenuMeka.spm, ~80x95): a standing page with the white edge vanilla thumbnails have
  (about 1.5 px of solid white, then the anti-aliased rim).
* HUD / enemy-select icon C_<spm name>.spm (+ C_<spm name>_0001.png): the exe builds the name as "C_" + the mech's sprite
  name (CMainGauge 0x4ab25a, push "C_" 0x7e038c). Vanilla C_kou.spm: anim 0 = page 0, 30x34 (main gauge), anim 1 =
  page 1, 24x27 (smaller list icon), both chips of one sheet (big at x 0, small at x 32), each with a 1 px white rim at
  alpha 0x80. Without the file the box is blank.
"""
import copy
from PIL import Image, ImageChops, ImageFilter


def page_image(spm, png_dir, pg):
    """one spm page composed into an RGBA image of its pageRect"""
    l, t, r, b = (pg['pageRect'][k] for k in ('left', 'top', 'right', 'bottom'))
    im = Image.new('RGBA', (r - l, b - t), (0, 0, 0, 0))
    for ch in pg['chipData']:
        s = ch['srcRect']; d = ch['dstRect']
        sheet = Image.open(png_dir + '/' + spm['imageData'][ch['imageNo']]['imageName']).convert('RGBA')
        part = sheet.crop((s['left'], s['top'], s['right'], s['bottom']))
        if (d['right'] - d['left'], d['bottom'] - d['top']) != part.size:
            part = part.resize((d['right'] - d['left'], d['bottom'] - d['top']), Image.LANCZOS)
        im.alpha_composite(part, (d['left'] - l, d['top'] - t))
    return im


def white_edge(im, radius, alpha=255, soft=0.0, pad=None, color=(255, 255, 255)):
    """rim (white unless `color`) of `radius` px around the opaque part (alpha >= 64), drawn under the picture"""
    pad = radius + 1 if pad is None else pad
    src = Image.new('RGBA', (im.size[0] + 2 * pad, im.size[1] + 2 * pad), (0, 0, 0, 0))
    src.alpha_composite(im, (pad, pad))
    a = src.getchannel('A').point(lambda v: 255 if v >= 64 else 0)
    for _ in range(radius):
        a = a.filter(ImageFilter.MaxFilter(3))
    if soft:
        a = a.filter(ImageFilter.GaussianBlur(soft))
    a = a.point(lambda v: v * alpha // 255)
    out = Image.new('RGBA', src.size, tuple(color) + (0,))
    out.putalpha(a)
    out.alpha_composite(src)
    bb = out.getbbox()
    return out.crop(bb) if bb else out


def fit(im, w, h):
    """scale down (keep aspect) so it fits in w x h"""
    bb = im.getbbox()
    if bb:
        im = im.crop(bb)
    k = min(w / im.size[0], h / im.size[1], 1.0)
    return im.resize((max(1, round(im.size[0] * k)), max(1, round(im.size[1] * k))), Image.LANCZOS)


def thumbnail(spm, png_dir, page_no, fn):
    """select-screen thumbnail with the vanilla white edge; returns (w, h)"""
    im = page_image(spm, png_dir, spm['pageData'][page_no])
    bb = im.getbbox()
    if bb:
        im = im.crop(bb)
    im = white_edge(im, 2, soft=0.5)
    im.save(fn)
    return im.size


BIG, SMALL, SMALL_X = (30, 34), (24, 27), 32     # vanilla C_kou.spm


def hud_icon(spm, png_dir, page_no, tpl, name, out_png):
    """C_<name>.spm json (from the vanilla template `tpl` = C_kou.spm json) + its sheet png written to out_png"""
    src = page_image(spm, png_dir, spm['pageData'][page_no])

    def icon(w, h):   # shrink, make thin parts solid again, sharpen; dark rim then the white rim (as vanilla)
        im = fit(src, w - 4, h - 4)
        im.putalpha(im.getchannel('A').point(lambda v: min(255, v * 2)))
        im = im.filter(ImageFilter.UnsharpMask(radius=1, percent=80, threshold=2))
        im = white_edge(im, 1, alpha=0xb0, pad=1, color=(0, 0, 0))
        return white_edge(im, 1, alpha=0x80, pad=1)
    big, small = icon(*BIG), icon(*SMALL)
    sheet = Image.new('RGBA', (SMALL_X + small.size[0] + 2, max(big.size[1], small.size[1])), (0, 0, 0, 0))
    sheet.alpha_composite(big, (0, 0)); sheet.alpha_composite(small, (SMALL_X, 0))
    sheet.save(out_png)
    j = copy.deepcopy(tpl)
    j['imageData'] = [{'imageName': out_png.replace('\\', '/').rsplit('/', 1)[-1]}]
    for pg, im, x in ((j['pageData'][0], big, 0), (j['pageData'][1], small, SMALL_X)):
        w, h = im.size
        rect = {'left': -(w // 2), 'top': -(h // 2), 'right': w - w // 2, 'bottom': h - h // 2}
        pg.update(pageWidth=w, pageHeight=h, pageRect=dict(rect))
        assert len(pg['chipData']) == 1
        pg['chipData'][0].update(imageNo=0, dstRect=dict(rect), chipWidth=w, chipHeight=h,
                                 srcRect={'left': x, 'top': 0, 'right': x + w, 'bottom': h})
    j['numImageData'] = 1
    return j
