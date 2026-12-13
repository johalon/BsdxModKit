#!/usr/bin/env python3
"""ゲンハ (GENHA, BALDR FORCE EXE) -> BALDR SKY DiveX player mech ID 77, stacked on the 透（改善版） pack (2026-11-25).

Copy of mods/mechs/tooru/build.py (its docstring below is kept for the shared parts). Differences
(notes/113_genha_plan_20261125.md):
  * inputs: every file the 透（改善版） pack has (out/tooru/modified/files in the build tree) instead of the vanilla one; the
    output pack = all of those files + ゲンハ's. 透's build is not touched (its 4 packs stay byte-identical).
  * slots: MekaGroup 77 (アイアンファイル, dat edits as in the archived merged pack), WazaGroup 110 (透's placeholder),
    SpriteGroup 134 (body) + 133 (genha_eft), SE category 37 after 透's items (透's BFE SE are reused by name).
  * voices: BatVoice[6] 空 + 20 ゲンハ voices; mek VoiceInfo version 6 (状況ボイス rows 0-6); in-skill voices from the
    BFE sprite events (CEventVoice type 0, slot 53); template (甲) voices removed.
  * no 透-only passes (G1 hitstop). 改善版 I2 is ゲンハ's own (mods/mechs/genha/modified_genha.py, 2026-11-27, 調査記録 118):
    out/genha/Update3.pac = 移植版 (原作再現 ゲンハ on 透改善版), out/genha/modified/Update3.pac = 改善版.
Usage: python mods/mechs/genha/build.py   (run in _ws/proj after the 透 build; tools/build_packs.py --from genha)

---- (mods/mechs/tooru/build.py) Phase 3B: BALDR FORCE EXE 透 (TOORU) -> BALDR SKY DiveX player mech, registered as mech ID 10 (Update3.pac).
ALL weapons (user decision 2026-10-23): the 63 normal weapons at Lv3, the 21 super moves (必殺) and the 3 hidden
■マーカーミサイル skills, with REAL BFE visuals: Bmp/Effect (Effect.spr) -> tooru_eft.spm (SpriteGroup 135), Tama.dat
bullets/explosions -> converted bullet skills (shared Tama04), BFE effects -> effect skills (shared Tama02), all
needed BFE SE -> ogg (SeGroup category 37 after the vanilla items).

Usage: python tools/build_packs.py   (開発パックをビルド・配置。単発なら python mods/mechs/tooru/build.py)
Output: <OUT_DIR>/files/ + Update3.pac (原作再現 = 移植版) and <OUT_DIR>/modified/files/ + modified/Update3.pac (改善版) ;
  intermediate + report: <WORK_DIR>/  (OUT_DIR / WORK_DIR は mech_config.py。透 = out/tooru・work/tooru)
Built on VANILLA data only (work/extracted, Update wins) - independent of the Tsukuyomi pack (phase 3A). Registry
slots chosen so both packs merge (mods/phase3c_merged): SpriteGroup 135 (effects) + 136 (mech), WazaGroup 111
(110 = placeholder for Tsukuyomi), SE appended to SeGroup category 37 (Tsukuyomi uses category 11), shared waz
appends only to Tama02 / Tama04 / Laser (Tsukuyomi: Effect / Tama03 / Tama05 / Bomb).
Tools: tools/bfe2bsdx_spm.py (SPR->spm), bfe2bsdx_waz.py (WAZ/Tama->waz), bfe2bsdx_tama.py (bullet/effect registry),
bfe2bsdx_eft.py + bfe2bsdx_effspr.py + bfe2bsdx_effmap.py (Effect.spr -> spm, effect type -> anim), bfe2bsdx_common.py.
Decisions / approximations: notes/09_tooru_port.md
"""
import os, sys, copy, json, shutil, subprocess, unicodedata, collections, filecmp
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), 'tools'))
import bsdx_dat
from bfe2bsdx_common import P, T, EXT, VAN, porttool, jload, jsave, walk, glist, norm, Report
from bfe2bsdx_common import SHARED_WAZ, BULLET_FILE, EFFECT_FILE, LASER_FILE, BASIC_ANIM_SLOT   # BFE-wide conventions
import bfe2bsdx_spm, bfe2bsdx_waz, bfe2bsdx_eft, bfe2bsdx_effspr, bfe2bsdx_tama
from bfe2bsdx_waz import Lib, Converter, SeMap, remap_template_sprites, i32list, SKILL_BASE, effect_target

import mech_config as C       # 機体ごとの値は mods/mechs/genha/mech_config.py

EX = P + '/work/extracted'
W = P + '/' + C.WORK_DIR
MOD = P + '/' + C.OUT_DIR       # ビルドの出力（files/ と Update3.pac。改善版は modified/）
OUT = MOD
DIAG = ''
BASE = P + '/' + C.BASE_FILES   # 透（改善版）のパックの中身
assert os.path.isfile(BASE + '/Tooru.mek'), '透（改善版）を先にビルドする: ' + BASE
FILES = OUT + '/files'
DXSPM = EXT + '/NeXAS_DX/src/main/resources/game/bsdx/spm'
BFE_SPR = P + '/' + C.BFE_SPR
BFE_PNG = P + '/' + C.BFE_PNG
BFE_WAZ = P + '/' + C.BFE_WAZ
BFE_TAMA = P + '/' + C.BFE_TAMA
BFE_SE = P + '/' + C.BFE_SE
BFE_EQUIP = P + '/' + C.BFE_EQUIP
BFE_EFFECT = P + '/' + C.BFE_EFFECT

NEW_ID = C.NEW_ID
MEKA_NAME, MEKA_CODE = C.MEKA_NAME, C.MEKA_CODE
SPM_NAME = C.SPM_NAME
SPR_SLOT = C.SPR_SLOT
EFT_NAME, EFT_SLOT = C.EFT_NAME, C.EFT_SLOT
WAZ_SLOT = C.WAZ_SLOT
VARIANT110 = False
SE_CAT = C.SE_CAT
VICTIM_ROW, VICTIM_ID = C.VICTIM_ROW, C.VICTIM_ID
COIN = C.COIN
SKILLS, HIDDEN, MARKER_DESC = C.SKILLS, C.HIDDEN, C.MARKER_DESC
KOU_INIT = C.KOU_INIT
LOADOUT_BFE, LOADOUT_FC = C.LOADOUT_BFE, C.LOADOUT_FC
BASIC_ANIM_MAP = {k: SKILL_BASE + v for k, v in BASIC_ANIM_SLOT.items()}

rep = Report()
shutil.rmtree(W + '/check', ignore_errors=True)
for d in (W + '/json', W + '/check/mek', W + '/check/waz', W + '/check/grp', W + '/check/spm', W + '/se'):
    os.makedirs(d, exist_ok=True)
shutil.rmtree(FILES, ignore_errors=True)
shutil.copytree(BASE, FILES)          # the pack = 透（改善版） + what this build writes over / adds
BASE_LIST = sorted(os.listdir(BASE))


def src(name):
    if os.path.exists(BASE + '/' + name):
        return BASE + '/' + name
    for d in ('Update2', 'Update', 'Dat'):
        if os.path.exists('%s/%s/%s' % (EX, d, name)):
            return '%s/%s/%s' % (EX, d, name)
    raise FileNotFoundError(name)


# ============================================================================== A. vanilla inputs -> JSON
print('A. vanilla JSON ...')
SHARED = list(SHARED_WAZ)
jobs = [['b2j', 'bsdx', src(g + '.grp'), W + '/json/%s.grp.json' % g] for g in ('WazaGroup', 'SpriteGroup', 'SeGroup', 'BatVoice', 'MekaGroup', 'Term')]
jobs += [['b2j', 'bsdx', src(n + '.waz'), W + '/json/%s.waz.json' % n] for n in SHARED + ['Kou']]
jobs += [['b2j', 'bsdx', src('Kou.mek'), W + '/json/Kou.mek.json'], ['b2j', 'bsdx', src('SelectMekaMenuMeka.spm'), W + '/json/SelectMekaMenuMeka.spm.json'], ['b2j', 'bsdx', DXSPM + '/C_kou.spm', W + '/json/C_kou.spm.json']]
porttool(*jobs)
J = lambda n: jload(W + '/json/' + n)
WGj, SGj, SEj, MGj = J('WazaGroup.grp.json'), J('SpriteGroup.grp.json'), J('SeGroup.grp.json'), J('MekaGroup.grp.json')
WG, SG, SE, MG = glist(WGj), glist(SGj), glist(SEj), glist(MGj)
BVj = J('BatVoice.grp.json'); BV = BVj['voiceList']
TERM = J('Term.grp.json')['termList']
# 透（改善版）: WazaGroup 112 entries ([110] placeholder, [111] TOORU), SpriteGroup 135/136 = 透, MekaGroup 10 = 透
assert len(WG) == 112 and not WG[WAZ_SLOT].get('existFlag') and WG[111].get('wazaCodeName') == 'TOORU', WG[WAZ_SLOT]
assert len(SG) == 138 and len(SE) == 38 and len(BV) == 30 and len(MG) == 103
assert not SG[SPR_SLOT].get('existFlag') and not SG[EFT_SLOT].get('existFlag') and SE[SE_CAT].get('existFlag')
assert 'BatVoice.grp' not in BASE_LIST    # 透 has no voices -> BatVoice is vanilla here
KW, KM = J('Kou.waz.json'), J('Kou.mek.json')
SHW = {i: J('%s.waz.json' % n) for i, n in enumerate(SHARED)}
for i, n in enumerate(SHARED):
    assert WG[i]['wazaDisplayName'] == n and WG[i]['param'] == len(SHW[i]['skillList']), (n, WG[i]['param'])
KSPR = [i for i, x in enumerate(SG) if (x.get('spriteFileName') or '').lower() == 'kou.spm'][0]   # 9

# ============================================================================== B. sprite (SPR -> spm, PNG)
print('B. spm ...')
spr = jload(BFE_SPR); bw = jload(BFE_WAZ)
spm, srep = bfe2bsdx_spm.convert(spr, BFE_PNG, bw, W + '/spm', SPM_NAME)
for k, v in srep.items():
    rep.add('SPM', k, v)
NUMPAT = [a['numPat'] for a in spm['animData']]
anim_imgs = [sorted({c['imageNo'] for p in a['patData'] for d in range(8) for c in spm['pageData'][p['pageNo'][0] + d]['chipData']})
             for a in spm['animData']]

# thumbnail for the select screen: two 1-chip pages (stand dir 1 / dir 0), same layout as vanilla thumbnails (~80x95)
from PIL import Image
def page_png(pg, fn):
    l, t, r, b = (pg['pageRect'][k] for k in ('left', 'top', 'right', 'bottom'))
    im = Image.new('RGBA', (r - l, b - t), (0, 0, 0, 0))
    for ch in pg['chipData']:
        s = ch['srcRect']; d = ch['dstRect']
        sheet = Image.open(W + '/spm/png/' + spm['imageData'][ch['imageNo']]['imageName']).convert('RGBA')
        im.alpha_composite(sheet.crop((s['left'], s['top'], s['right'], s['bottom'])), (d['left'] - l, d['top'] - t))
    im.save(fn); return im.size
smm = J('SelectMekaMenuMeka.spm.json')
assert len(smm['animData']) == 99            # vanilla 98 + 透
tpl_anim = smm['animData'][41]
thumb_pages = []
import bfe2bsdx_icons as ICONS   # 12/12 作者, 調査記録 141: page 0 (front) = pattern 0, with the vanilla white edge
for k, d in enumerate((0, 1)):
    fn = 's_%s_%d.png' % (SPM_NAME, k + 1)
    w_, h_ = ICONS.thumbnail(spm, W + '/spm/png', d, W + '/spm/png/' + fn)
    img = len(smm['imageData']); smm['imageData'].append({'imageName': fn})
    p = copy.deepcopy(smm['pageData'][tpl_anim['patData'][0]['pageNo'][0]])
    rect = {'left': -(w_ // 2), 'top': -(h_ // 2), 'right': w_ - w_ // 2, 'bottom': h_ - h_ // 2}
    p.update(pageWidth=w_, pageHeight=h_, pageRect=dict(rect))
    p['chipData'][0].update(imageNo=img, dstRect=dict(rect), chipWidth=w_, chipHeight=h_, srcRect={'left': 0, 'top': 0, 'right': w_, 'bottom': h_})
    thumb_pages.append(len(smm['pageData'])); smm['pageData'].append(p)
na = copy.deepcopy(tpl_anim); na['animName'] = C.THUMB_ANIM_NAME
for k, pt in enumerate(na['patData']):
    pt['pageNo'] = [thumb_pages[k]]
smm['animData'].append(na); THUMB = len(smm['animData']) - 1
smm['numPageData'], smm['numImageData'], smm['numAnimData'] = len(smm['pageData']), len(smm['imageData']), len(smm['animData'])
# HUD / enemy-select icon C_<spm name>.spm (the exe builds the name, 0x4ab25a; 12/12 作者, 調査記録 141): front page shrunk, white rim
HUD_NAME = 'C_%s' % SPM_NAME
hud = ICONS.hud_icon(spm, W + '/spm/png', 0, J('C_kou.spm.json'), HUD_NAME, W + '/spm/png/%s_0001.png' % HUD_NAME)

# ============================================================================== C. waz
print('C. waz ...')
lib = Lib(KW, TERM, extra=[SHW[i] for i in range(len(SHARED))])   # Kou first (same samples as before), then shared waz
bse_names = jload(T + '/bfe_waz_fields.json')['enums']['se']['names']
# 透's BFE SE (already in category 37 of the base pack) are reused by name; only missing ones are appended after them
_se0 = [k for k, x in enumerate(SE[SE_CAT]['seItems']) if (x.get('seItemName') or '').startswith('BFE:')]
assert _se0 and _se0 == list(range(_se0[0], len(SE[SE_CAT]['seItems']))), 'BFE SE of 透 not at the end of category %d' % SE_CAT
semap = SeMap(bse_names, SE_CAT, _se0[0])
for k in _se0:
    semap.items[SE[SE_CAT]['seItems'][k]['seItemName'][4:]] = k
SE_REUSED = set(semap.items)
tama = jload(BFE_TAMA)
effspr = bfe2bsdx_effspr.parse(BFE_EFFECT + '/Effect.spr')
import importlib
CV3 = importlib.import_module(C.COMBO_V3_MODULE) if C.COMBO_V3_MODULE else None   # the mech's COMBOV3 tables (mech_config)
fx = bfe2bsdx_tama.Fx(lib, effspr, tama, semap, rep, SHW, SHARED, EFT_SLOT, BULLET_FILE, EFFECT_FILE, LASER_FILE, KW, label=C.LABEL, combo_v3=CV3)
conv = Converter(lib, spr['anims'], semap, rep, NUMPAT, fx=fx, mode='mech', sink_skills=C.SINK_SKILLS, combo_v3=CV3)
conv.default_hit = [o for ph in KW['skillList'][14]['phasesInfo'] for u in ph['skillUnitCollection'] if u['unitQuantity'] == 41
                    for o in u['skillInfoObjectList']][0]     # Kou ボディブローLv3
KWEP = KM['mekWeaponInfoMap']
def kou_skill_of(k):
    w = KWEP[str(k)]
    return w['wazSequence'] + (2 if w['upgradeExp'] > 0 else 0)
waz_skills = []
# -- 0..10 basic motions = Kou's, sprites remapped (anims 0..47 have the same meaning in tooru.spm), voices removed
for i in range(11):
    s = copy.deepcopy(KW['skillList'][i])
    remap_template_sprites(s, BASIC_ANIM_MAP, (-1, KSPR), rep, NUMPAT)
    for ph in s['phasesInfo']:
        ph['skillUnitCollection'] = [u for u in ph['skillUnitCollection'] if u['unitQuantity'] != 53]
    waz_skills.append(s)
# -- dash basics: skills 3-5 = Muramasa SD, 6-8 = Noi BD (user request 2026-10-26; tools/bfe2bsdx_basic.py, 調査記録 14 §B)
import bfe2bsdx_basic
porttool(*bfe2bsdx_basic.jobs(src, W + '/json'))
basic_new = bfe2bsdx_basic.apply_waz(waz_skills, KW, {n: (J(n + '.waz.json'), J(n + '.mek.json')) for n in bfe2bsdx_basic.SOURCES},
                                     rep, NUMPAT, remap_template_sprites)
bfe2bsdx_basic.add_sd_extras(waz_skills, KW, conv.se_obj, semap.get, rep, bfe2bsdx_basic.SPEEDS['searchDashSpeed'])   # SD 残像 + 原作 SE (user 2026-11-06)
waz_skills.append(copy.deepcopy(KW['skillList'][11]))   # separator (same as Kou)
assert waz_skills[-1]['phaseQuantity'] == 0
equip = open(BFE_EQUIP, 'rb').read()
def bfe_desc(eq):
    r = equip[eq * 240:(eq + 1) * 240]
    return r.split(b'\0')[0].decode('cp932')
# fallback projectile spawn (template move without one, e.g. キャノンブレイカー's barrage): Kou ハンドガン's bullet spawn
FALLBACK_PROJ = [o for o in walk(KW['skillList'][kou_skill_of(60)]) if 'ceventEffectUnitList' in o and (effect_target(o) or (0,))[0] != 0][0]
weapons = []
for n, (bi, kw, code) in enumerate(SKILLS):
    bs = bw[bi]; assert bs['index'] == bi
    nm = unicodedata.normalize('NFKC', bs['header']['name']).replace('(Lv3)', '').replace(' Lv3', '').replace('Lv3', '').strip()
    nm = nm.replace('･', '・').replace('■', '')
    nm = C.RENAME.get(bi, nm)
    tpl = KW['skillList'][kou_skill_of(kw)]
    fc = bs['header']['group'] == 1
    before = {k: collections.Counter(v) for k, v in rep.items.items()}
    m0 = rep.mark()
    sk = conv.convert(bs, tpl, nm, code, fc=fc, fallback_proj=FALLBACK_PROJ)
    own_log = rep.since(m0)            # provenance (調査記録 15)
    notes_ = sorted({'%s: %s' % (k, m) for k, v in rep.items.items() for m in v if v[m] > before.get(k, {}).get(m, 0)
                     and k in ('APPROX', 'DROPPED', 'LASER', 'IGNORED', 'AIR', 'LOOP', 'LINE')} | fx.notes_for(bs))
    rep.add('SKILL', '%2d %s <- BFE %d / template Kou「%s」' % (len(waz_skills), nm, bi, tpl['skillNameJapanese']))
    eq = C.equip_index(bi)
    weapons.append(dict(name=nm, code=code, waz=len(waz_skills), kou=kw, heat=bs['header']['heat'], fc=fc, bfe=bi,
                        desc=bfe_desc(eq) if eq is not None else MARKER_DESC, hidden=bi in HIDDEN, notes=notes_,
                        prov_own=own_log, prov_bul=fx.log_for(bs), tpl_name=tpl['skillNameJapanese']))
    waz_skills.append(sk)
# -- initializer
ini = copy.deepcopy(KW['skillList'][kou_skill_of(KOU_INIT)])
if C.INIT_SPR_SLOT is None:          # ゲンハ: the first picture of the first weapon (突き)
    _ia = [o['actionGroupNumber'] for o in walk(waz_skills[weapons[0]['waz']]) if 'actionGroupNumber' in o and o['spmFileSequence'] in (-1, SPR_SLOT)][0]
else:
    _ia = SKILL_BASE + C.INIT_SPR_SLOT
remap_template_sprites(ini, {107: _ia}, (-1, KSPR), rep, NUMPAT)
for ph in ini['phasesInfo']:
    ph['skillUnitCollection'] = [u for u in ph['skillUnitCollection'] if u['unitQuantity'] != 53]
weapons.append(dict(name=KWEP[str(KOU_INIT)]['weaponName'], code=None, waz=len(waz_skills), kou=KOU_INIT, heat=None, fc=False, desc=None,
                    bfe=None, hidden=False, notes=['甲のイニシャライザを複製']))
waz_skills.append(ini)
tooru_waz = {'fileName': MEKA_NAME, 'skillList': waz_skills, 'extensionName': 'waz'}
appended = {f: L_ for f, L_ in fx.appended.items() if L_}
assert all(x is not None for L_ in appended.values() for x in L_)

# -- V. voices (調査記録 113 §3.2; BaldrSky.exe: CEventVoice type 0 = {キャラ, 番号, 確率%} entries rolled cumulatively, 0x64bba0)
print('V. voices ...')
BFE_VOICE = P + '/' + C.BFE_VOICE
_vd = open(BFE_VOICE + '/' + C.BFE_VOICE_DAT, 'rb').read()
assert len(_vd) == 12 * 4 * 32, len(_vd)
VSLOTS = [[x for x in (_vd[(k * 4 + j) * 32:(k * 4 + j + 1) * 32].split(b'\0')[0].decode('cp932') for j in range(4)) if x] for k in range(12)]
VFILES = sorted({os.path.splitext(f)[0] for L_ in VSLOTS for f in L_})
VCASE = {os.path.splitext(f)[0].lower(): os.path.splitext(f)[0] for f in os.listdir(BFE_VOICE) if f.lower().endswith('.wav')}
VFILES = [VCASE[f.lower()] for f in VFILES]
VSLOTS = [[VCASE[os.path.splitext(f)[0].lower()] for f in L_] for L_ in VSLOTS]
VCH = C.VOICE_CHAR
assert BV[VCH]['characterCodeName'] == 'SORA'
VOFF = len(BV[VCH]['voices'])
VIDX = {}
for f in VFILES:
    VIDX[f] = len(BV[VCH]['voices'])
    # voice: the subtitle text field; left empty on purpose (no transcription of the original lines)
    BV[VCH]['voices'].append({'existFlag': 1, 'voice': '', 'voiceCodeName': 'GENHA_' + f[-4:], 'voiceFileName': f})
    og = (os.environ.get('OGG_CACHE') or '') + '/%s.ogg' % f
    if os.environ.get('OGG_CACHE') and os.path.exists(og):
        shutil.copyfile(og, FILES + '/%s.ogg' % f)
    else:
        r = subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-fflags', '+bitexact', '-i', BFE_VOICE + '/%s.wav' % f, '-map_metadata', '-1',
                            '-c:a', 'libvorbis', '-q:a', '5', '-fflags', '+bitexact', '-flags:a', '+bitexact', FILES + '/%s.ogg' % f], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
rep.add('VOICE', 'BatVoice[%d] %s: +%d voices at %d.. (%s)' % (VCH, BV[VCH]['characterName'], len(VFILES), VOFF, ', '.join(VFILES)))
# 無音の 1 本（調査記録 120 §7）: 状況ボイスの行 10（コンボ後）は 0x617842 が「ダメージ段階 0..3」をセルの番号として直接引き
# （0x658230 -> 0x657b30。セルが無いと NULL を返し、0x65824e で落ちる）。バニラの声あり機は全部この行に 4 セルある。
# BFE のゲンハにコンボ後の声は無いので、原作どおり黙るように無音のファイルを 4 セルに置く。
if C.VOICE_ROW10 == 'silent':
    VIDX['_silent'] = len(BV[VCH]['voices'])
    BV[VCH]['voices'].append({'existFlag': 1, 'voice': '', 'voiceCodeName': 'GENHA_SILENT', 'voiceFileName': C.VOICE_SILENT_FILE})
    og = (os.environ.get('OGG_CACHE') or '') + '/%s.ogg' % C.VOICE_SILENT_FILE    # 0.1 s・22050 Hz・mono の無音（ほかのボイスと同じ形式）
    if os.environ.get('OGG_CACHE') and os.path.exists(og):
        shutil.copyfile(og, FILES + '/%s.ogg' % C.VOICE_SILENT_FILE)
    else:
        r = subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'lavfi', '-i', 'anullsrc=r=22050:cl=mono', '-t', '0.1', '-map_metadata', '-1',
                            '-c:a', 'libvorbis', '-q:a', '5', '-fflags', '+bitexact', '-flags:a', '+bitexact', FILES + '/%s.ogg' % C.VOICE_SILENT_FILE],
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
    rep.add('VOICE', 'BatVoice[%d]: +1 silent voice %s at %d (row 10 コンボ後)' % (VCH, C.VOICE_SILENT_FILE, VIDX['_silent']))
for k, L_ in enumerate(VSLOTS):
    rep.add('VOICE', 'BFE voice kind %d: %s' % (k, ', '.join(L_) or '-'))
def split_rate(total, n):
    return [total // n + (1 if i < total % n else 0) for i in range(n)]
VTPL = [o for o in walk(KW) if o.get('slotNum') == 53 and o['int1'] == 0 and o['int3'] == 8 and len(o['byteDataList']) == 1][0]
def voice_obj(files, rate, frame):
    o = copy.deepcopy(VTPL)
    o.update(offset=0, startFrame=frame, endFrame=frame)
    o['byteDataList'] = [[x - 256 if x > 127 else x for x in VCH.to_bytes(4, 'little') + VIDX[f].to_bytes(4, 'little') + r_.to_bytes(4, 'little')]
                         for f, r_ in zip(files, split_rate(rate, len(files)))]     # JSON bytes are signed (-128..127)
    o['result'] = len(o['byteDataList'])      # = the entry count (vanilla: result 2 with 2 entries; writer needs it)
    return o
VUNIT = [u for s_ in KW['skillList'] if s_ for ph in s_['phasesInfo'] for u in ph['skillUnitCollection'] if u['unitQuantity'] == 53][0]
def add_voice(sk, turn, o):
    if os.environ.get('GENHA_NOVOICE'):    # diagnostic
        return
    ph = sk['phasesInfo'][turn]
    us = [u for u in ph['skillUnitCollection'] if u['unitQuantity'] == 53]
    if not us:
        u = dict(copy.deepcopy(VUNIT), skillInfoObjectList=[])
        L_ = ph['skillUnitCollection']
        at = [i for i, u_ in enumerate(L_) if u_['unitQuantity'] > 53]
        L_.insert(at[0] if at else len(L_), u)
        us = [u]
    us[0]['skillInfoObjectList'].append(o)
# template (甲) voices out of everything this build writes (甲's char 0 would play 甲's voice)
_nv = 0
for s_ in waz_skills + [x for L_ in appended.values() for x in L_]:
    for ph in (s_ or {}).get('phasesInfo', []):
        n0 = len(ph['skillUnitCollection'])
        ph['skillUnitCollection'] = [u for u in ph['skillUnitCollection'] if u['unitQuantity'] != 53]
        _nv += n0 - len(ph['skillUnitCollection'])
rep.add('VOICE', 'template voice units removed: %d' % _nv)
_vlog = []
for w in weapons:
    if w['bfe'] is None:
        continue
    sk, bs = waz_skills[w['waz']], bw[w['bfe']]
    had_fc_voice = False
    for p_, ph_ in enumerate(bs['phases']):
        fr = 0
        for e_ in ph_['events']:
            kd, no, rt = e_.get('voice_kind', -1), e_.get('voice_no', -1), e_.get('voice_rate', 0)
            if kd is not None and kd >= 0 and rt > 0 and VSLOTS[kd]:
                files = VSLOTS[kd] if no < 0 else [VSLOTS[kd][no]]
                assert p_ < len(sk['phasesInfo'])
                add_voice(sk, p_, voice_obj(files, rt, fr))
                had_fc_voice |= kd == C.VOICE_FC_KIND
                m_ = 'BFE phase %d F%d kind %d no %d %d%% -> turn %d F%d %s' % (p_, fr, kd, no, rt, p_, fr, '/'.join(files))
                _vlog.append('%s: %s' % (w['name'], m_)); w.setdefault('prov_own', []).append(('VOICE', m_))
            fr += max(0, e_['wait'][0])
    if w['fc'] and not had_fc_voice and VSLOTS[C.VOICE_FC_KIND]:
        add_voice(sk, 0, voice_obj(VSLOTS[C.VOICE_FC_KIND], 100, 0))
        m_ = '超技使用 turn 0 F0 100%% %s（推定: BFE はエンジン側で鳴らす）' % '/'.join(VSLOTS[C.VOICE_FC_KIND])
        _vlog.append('%s: %s' % (w['name'], m_)); w.setdefault('prov_own', []).append(('VOICE', m_))
# イニシャライザ（BFE に該当なし、甲のを複製）: 各 FC と同じ 超技使用の声（turn 0 F0 100%、ファイルは半々）（作者 2026-11-27）
for w in weapons:
    if w['bfe'] is None and VSLOTS[C.VOICE_FC_KIND]:
        add_voice(waz_skills[w['waz']], 0, voice_obj(VSLOTS[C.VOICE_FC_KIND], 100, 0))
        m_ = 'イニシャライザ turn 0 F0 100%% %s（各 FC と同じ、作者 11/27）' % '/'.join(VSLOTS[C.VOICE_FC_KIND])
        _vlog.append('%s: %s' % (w['name'], m_)); w.setdefault('prov_own', []).append(('VOICE', m_))
assert sum(1 for w in weapons if w['bfe'] is None) == 1, 'voice: BFE に該当の無い武装はイニシャライザ 1 つのはず'
for l_ in _vlog:
    rep.add('VOICE', l_)
# 状況ボイス (mek VoiceInfo table rows, 0x6091b0 -> 0x658230): equal weights, voiceType -1 = the mek's version (= VCH)
VTABLE = [[[]] for _ in range(13)]
for kd, row in C.VOICE_ROW_OF.items():
    L_ = VSLOTS[kd]
    if L_:
        VTABLE[row] = [[{'voiceType': -1, 'groupId': VIDX[f], 'weight': r_} for f, r_ in zip(L_, split_rate(100, len(L_)))]]
        rep.add('VOICE', 'VoiceInfo row %d <- BFE kind %d: %s' % (row, kd, ', '.join(L_)))
# 行 10（コンボ後）はダメージ段階 0..3 でセルを直接引くので、必ず 4 セル（バニラの声あり機は全部 4 セル・各 25）
if C.VOICE_ROW10 == 'silent':
    VTABLE[10] = [[{'voiceType': -1, 'groupId': VIDX['_silent'], 'weight': 25} for _ in range(4)]]
else:
    VTABLE[10] = [[{'voiceType': -1, 'groupId': VIDX[f], 'weight': 25} for f in C.VOICE_ROW10]]
assert len(VTABLE[10][0]) == 4
rep.add('VOICE', 'VoiceInfo row 10 (コンボ後, 4 cells by damage tier): %s' % (C.VOICE_ROW10,))
# HITLOCK (調査記録 36): bullets / lines do not switch the lock-on, except those of the weapons in C.HITLOCK_KEEP (mech_config)
HITLOCK_KEEP = C.HITLOCK_KEEP
_hk = [s_ for s_ in waz_skills if s_ and s_.get('skillNameJapanese') in HITLOCK_KEEP]
assert sorted(s_['skillNameJapanese'] for s_ in _hk) == sorted(HITLOCK_KEEP), [s_['skillNameJapanese'] for s_ in _hk]
HITLOCK_KEEP_TURNS = C.HITLOCK_KEEP_TURNS   # (bullet name, turn) that still lock (mech_config)
fx.hitlock_exempt(_hk, HITLOCK_KEEP_TURNS)
# -- effect spm: only the Effect.spr anims the converted bullets / effects use
print('C2. effect spm ...')
eft_anims = fx.eft_anims_used()
eft, erep = bfe2bsdx_eft.build_effect_spm(effspr, bfe2bsdx_eft.decode_sheets(BFE_EFFECT, W + '/eft_sheets'), eft_anims, W + '/eft', EFT_NAME)
for k, v in erep.items():
    rep.add('EFT_SPM', k, v)
EFT_NUMPAT = [a['numPat'] for a in eft['animData']]
# every sprite ref must resolve
for o in walk(tooru_waz):
    if 'actionGroupNumber' in o and o['spmFileSequence'] in (-1, SPR_SLOT):
        assert 0 <= o['actionGroupNumber'] < len(NUMPAT) and 0 <= o['actionNumber'] < NUMPAT[o['actionGroupNumber']], o
    if 'actionGroupNumber' in o and o['spmFileSequence'] == KSPR:
        raise SystemExit('kou.spm ref left: %s' % o)
for o in walk(list(appended.values())):
    if 'actionGroupNumber' in o and o['spmFileSequence'] == EFT_SLOT:
        assert 0 <= o['actionGroupNumber'] < len(EFT_NUMPAT) and 0 <= o['actionNumber'] < EFT_NUMPAT[o['actionGroupNumber']], o
for o in walk([tooru_waz] + list(appended.values())):      # every WazaSelect into a shared file must exist
    if 'wazFileNo' in o and 0 <= o['wazFileNo'] < len(SHARED):
        f = o['wazFileNo']
        assert o['wazSequenceNo'] < len(SHW[f]['skillList']) + len(appended.get(f, [])), o
for f, L_ in appended.items():
    SHW[f]['skillList'] += L_
rep.add('SUMMARY', 'shared waz appends: %s ; effect spm anims %d' % (', '.join('%s +%d' % (SHARED[f], len(L_)) for f, L_ in sorted(appended.items())), len(eft_anims)))
# -- armor-related values x2 (user 2026-10-27; tools/bfe2bsdx_basic.double_armor, 調査記録 16 §N): every skill this build writes
w_of = {w['waz']: w for w in weapons}
n_arm = 0
for i, s in enumerate(waz_skills):
    w = w_of.get(i)
    n_arm += bfe2bsdx_basic.double_armor([(i, s)], rep, MEKA_NAME + ' skill ', log=w.setdefault('prov_own', []) if w else None)
src_ti = {v: t for t, v in fx.tcache.items() if v} ; src_ti.update({v: k[0] for k, v in fx.pcache.items() if v}); src_ti.update({v: k[1] for k, v in fx.lcache.items() if v})
for f, L_ in sorted(appended.items()):
    v0 = len(SHW[f]['skillList']) - len(L_)
    for j, s in enumerate(L_):
        ti = src_ti.get((f, v0 + j))
        n_arm += bfe2bsdx_basic.double_armor([(v0 + j, s)], rep, '%s skill ' % SHARED[f], log=fx.tama_log.setdefault(ti, []) if ti is not None else None)
rep.add('SUMMARY', 'armor-related values x2: %d values' % n_arm)

# ============================================================================== D. SE (BFE wav -> ogg, new items in SE_CAT)
print('D. SE (%d, %d of them 透\'s) ...' % (len(semap.items), len(SE_REUSED)))
for nm, idx in semap.items.items():
    if nm in SE_REUSED:
        rep.add('SE_REUSED', 'SeGroup[%d][%d] BFE_%s.ogg (透)' % (SE_CAT, idx, nm))
        continue
    wav = BFE_SE + '/%s.wav' % nm
    if not os.path.exists(wav):
        cand = [x for x in os.listdir(BFE_SE) if x.lower() == (nm + '.wav').lower()]
        assert cand, 'missing wav ' + nm
        wav = BFE_SE + '/' + cand[0]
    out = FILES + '/BFE_%s.ogg' % nm
    if os.environ.get('OGG_CACHE'):      # ffmpeg の無い環境（PC）: 以前に作った ogg をそのまま使う（tools/build_packs.py が設定）
        shutil.copyfile(os.environ['OGG_CACHE'] + '/BFE_%s.ogg' % nm, out)
    else:
        r = subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-fflags', '+bitexact', '-i', wav, '-map_metadata', '-1', '-c:a', 'libvorbis',
                            '-q:a', '5', '-fflags', '+bitexact', '-flags:a', '+bitexact', out], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
    SE[SE_CAT]['seItems'].append({'existFlag': 1, 'seItemName': 'BFE:' + nm, 'seItemCodeName': 'BFE_%s' % nm.upper(), 'seFileName': 'BFE_' + nm})
    rep.add('SE_NEW', 'SeGroup[%d][%d] BFE_%s.ogg' % (SE_CAT, idx, nm))
assert len(SE[SE_CAT]['seItems']) == semap.base + len(semap.items)

# ============================================================================== E. mek
print('E. mek ...')
mek = copy.deepcopy(KM)
mek['fileName'] = MEKA_NAME
bi_ = mek['mekBasicInfo']
bi_.update(C.MEK_BASIC)
bi_.update(wazFileSequence=WAZ_SLOT, spmFileSequence=SPR_SLOT)
bfe2bsdx_basic.apply_mek(bi_, rep)     # ND 8 / SD 26 / BD 18 (user requests 2026-10-26 / 10-27 / 11-12, 調査記録 14 §B, 調査記録 16 §N)
wmap = {}
for n, w in enumerate(weapons):
    kwp = copy.deepcopy(KWEP[str(w['kou'])])
    kwp['offset'] = 0
    if w['code']:
        kwp.update(weaponName=w['name'], weaponSequence=w['code'], weaponDescription=w['desc'], switchToMekNo=-1)
        kwp['heatMinConsumption'] = 0
        if not w['fc']:
            # HEAT (2026-10-31, 調査記録 22): match "fully grown cost / gauge" of BFE and DiveX.
            # BFE 0x41ad50: cost = max(OH - 使い込み軽減, OH//3), heat max 130 (0x41af2f) -> fully grown = OH//3 per 130.
            # DiveX 0x61cd95 -> 0x65bdb0 (player, MekaGroup != 0): normal weapon cost = heatMin if != 0, else heatMax/2
            # (heatMax if HC flag); no growth for non-Kou mechs. 1 gauge = 8000/100 = 80 (0x617bb4), overheat at >= 1 gauge.
            # -> heatMin = round(OH//3 * 80/130), >= 1 (0 would fall back to heatMax/2). heatMax = BFE OH (ungrown)
            # * 80/130, used only when TOORU is a CPU mech (0x61cdbc).
            kwp['heatMaxConsumption'] = max(2, round(w['heat'] * 80 / 130))
            kwp['heatMinConsumption'] = max(1, round(w['heat'] // 3 * 80 / 130))
            m_ = 'heatMin %d = round(BFE 消費OH %d//3=%d x80/130) [自機の実効消費]; heatMax %d = round(%d x80/130) [CPU 時]; old 実効 %d (=heatMax/2)' % (
                kwp['heatMinConsumption'], w['heat'], w['heat'] // 3, kwp['heatMaxConsumption'], w['heat'], kwp['heatMaxConsumption'] // 2)
            rep.add('HEAT', m_); w.setdefault('prov_own', []).append(('HEAT', m_))
    kwp['wazSequence'] = w['waz']; kwp['upgradeExp'] = 0
    kwp['weaponIdentifier'] = 2 if w['hidden'] else 0     # Kou's entries carry 1 (HC) on some weapons; 2 = not listed
    wmap[str(n)] = kwp
mek['mekWeaponInfoMap'] = wmap
NW = len(wmap)
# PairBlock (basic motions -> skills 0..10) is Kou's as is (same skill numbers)
# AI: Kou's tables, weapon refs remapped (template weapon -> our weapon; otherwise by category / attack type)
inv = {}
for n, w in enumerate(weapons):
    if not w['hidden']:
        inv.setdefault(w['kou'], n)
pools = {('n', 0): [n for n, w in enumerate(weapons) if w['code'] and not w['fc'] and not w['hidden'] and wmap[str(n)]['weaponType'] == 0],
         ('n', 1): [n for n, w in enumerate(weapons) if w['code'] and not w['fc'] and not w['hidden'] and wmap[str(n)]['weaponType'] != 0],
         ('fc', 0): [n for n, w in enumerate(weapons) if w['fc']], ('init', 0): [NW - 1]}
rr = collections.Counter()
def ai_weapon(k):
    if k in inv:
        return inv[k]
    kw_ = KWEP[str(k)]
    key = ('fc', 0) if kw_['weaponCategory'] == 1 else ('init', 0) if kw_['weaponCategory'] == 2 else ('n', 0 if kw_['weaponType'] == 0 else 1)
    pool = pools[key]; v = pool[rr[key] % len(pool)]; rr[key] += 1
    return v
for a in mek['mekAiInfoList']:
    for e in a['cpuEventList']:
        if e['type'] == 2:
            e['mekWeaponInfoMapNo'] = ai_weapon(e['mekWeaponInfoMapNo'])
            assert 0 <= e['mekWeaponInfoMapNo'] < NW
# VoiceInfo: none (user request 2026-10-23: 透 is silent like the original). Same form as voiceless vanilla mechs (e.g. Zako029a, verified as player)
mek['mekVoiceInfo'] = {'version': -1, 'emotions': [], 'voiceSlots': [], 'table': [], 'builtinEmotionCount': 0}
# ゲンハ: voices (V. above). version = BatVoice character (0x608f10: no voice at all while version < 0), one slot like 正宗's DEFAULT
mek['mekVoiceInfo'] = {'version': VCH, 'emotions': [], 'voiceSlots': [{'name': 'DEFAULT', 'token': '通常'}], 'table': VTABLE,
                       'builtinEmotionCount': 13}
GENHA_DIAG = os.environ.get('GENHA_DIAG', '')   # 切り分け用（調査記録 120 §6）: novoice = ゲンハの声を全部止める / noswap = ID 入れ替えをしない
if GENHA_DIAG == 'novoice':
    mek['mekVoiceInfo']['version'] = -1
# MaterialBlock: Kou's 10 regular entries (sprite group 9 -> 136 = images of anims 0..47) + 1 entry per weapon (closure)
SPMCACHE = {}
def spm_json(g):
    if g == SPR_SLOT:
        return spm
    if g == EFT_SLOT:
        return eft
    if g not in SPMCACHE:
        fn = SG[g]['spriteFileName'][:-4]
        p = [x for x in os.listdir(VAN + '/spm') if x.lower() == (fn + '.spm.json').lower()]
        SPMCACHE[g] = jload(VAN + '/spm/' + p[0]) if p else None
    return SPMCACHE[g]
def material_for(skill_objs, self_group):
    spr_ = collections.defaultdict(set); se_ = collections.defaultdict(set); vo_ = collections.defaultdict(set)
    seen = set(); stack = [(o, self_group) for o in skill_objs]
    while stack:
        o, sg = stack.pop()
        for d in walk(o):
            if 'actionGroupNumber' in d:
                g = sg if d['spmFileSequence'] == -1 else d['spmFileSequence']
                if g is None or g < 0:
                    continue
                s = spm_json(g)
                if s and 0 <= d['actionGroupNumber'] < len(s['animData']):
                    for p in s['animData'][d['actionGroupNumber']]['patData']:
                        for dd in range(8 if g == SPR_SLOT else 1):
                            pg = p['pageNo'][0] + dd
                            if pg < len(s['pageData']):
                                for c in s['pageData'][pg]['chipData']:
                                    spr_[g].add(c['imageNo'])
            if d.get('typeId') == 23 and 'byteDataList' in d:
                for raw in d['byteDataList']:
                    b = bytes((x + 256) % 256 for x in raw)
                    c, i = int.from_bytes(b[0:4], 'little', signed=True), int.from_bytes(b[4:8], 'little', signed=True)
                    if 0 <= c < len(SE):
                        se_[c].add(i)
            if d.get('typeId') == 24 and d.get('int1') == 0 and 'byteDataList' in d:     # CEventVoice type 0 {キャラ, 番号, 確率}
                for raw in d['byteDataList']:
                    b = bytes((x + 256) % 256 for x in raw)
                    c, i = int.from_bytes(b[0:4], 'little', signed=True), int.from_bytes(b[4:8], 'little', signed=True)
                    if 0 <= c < len(BV):
                        vo_[c].add(i)
            if 'wazFileNo' in d and 0 <= d['wazFileNo'] < 8:
                key = (d['wazFileNo'], d['wazSequenceNo'])
                if key not in seen and d['wazSequenceNo'] < len(SHW[d['wazFileNo']]['skillList']):
                    seen.add(key); sk = SHW[d['wazFileNo']]['skillList'][d['wazSequenceNo']]
                    if sk:
                        stack.append((sk, None))
    return ({'offset': 0, 'length': 0,
             'spriteGroups': [sorted(spr_[g]) for g in range(len(SG))],
             'seGroups': [sorted(se_[c]) for c in range(len(SE))],
             'voiceGroups': [sorted(vo_[c]) for c in range(len(BV))]})
mb = KM['mekMaterialBlock']
reg = copy.deepcopy(mb['entries'][:mb['regularCount']])
basic_imgs = sorted({i for a in range(48) for i in anim_imgs[a]})
for e in reg:
    e['offset'] = e['length'] = 0
    if e['spriteGroups'][KSPR]:
        e['spriteGroups'][KSPR] = []
        e['spriteGroups'][SPR_SLOT] = list(basic_imgs)
bfe2bsdx_basic.merge_material(reg, material_for(basic_new, SPR_SLOT), SPR_SLOT)   # SE / effect images of the copied SD/BD
# voices: 甲's (character 0) out of the regular entries; ゲンハ's 状況ボイス into entry 7 (vanilla 空/正宗 keep theirs in 7-8)
for e in reg:
    e['voiceGroups'] = [[] for _ in range(len(BV))]
reg[7]['voiceGroups'][VCH] = sorted({c['groupId'] for row in VTABLE for sl in row for c in sl})
trail = [material_for([waz_skills[w['waz']]], SPR_SLOT) for w in weapons]
mek['mekMaterialBlock'] = {'extraRegularCount': mb['regularCount'] - 7, 'regularCount': mb['regularCount'], 'entries': reg + trail,
                           'regularEntries': reg, 'trailingEntries': trail}

# self-test of the material rule on a vanilla non-Kou player mech (Rain: 1 entry per weapon)
rain_m = jload(VAN + '/mek/Rain.mek.json'); rain_w = jload(VAN + '/waz/Rain.waz.json')
rg = rain_m['mekBasicInfo']['spmFileSequence']; ok = tot = 0
for k, wp in rain_m['mekWeaponInfoMap'].items():
    e = rain_m['mekMaterialBlock']['trailingEntries'][int(k)]
    got = material_for([rain_w['skillList'][wp['wazSequence']]], rg)
    tot += 1; ok += (got['spriteGroups'][rg] == sorted(e['spriteGroups'][rg]))
rep.add('MATERIAL_SELFTEST', 'Rain weapon entries: self-sprite image lists reproduced %d/%d' % (ok, tot))

# ============================================================================== F. registries
print('F. grp ...')
for f in appended:
    WG[f]['param'] = len(SHW[f]['skillList'])
WG[WAZ_SLOT] = {'existFlag': 1, 'wazaName': C.WAZA_NAME, 'wazaCodeName': MEKA_CODE, 'wazaDisplayName': MEKA_NAME, 'param': len(waz_skills)}
assert len(WG) == 112
SG[SPR_SLOT] = {'existFlag': 1, 'spriteFileName': SPM_NAME + '.spm', 'spriteCodeName': MEKA_CODE, 'param': 0}
SG[EFT_SLOT] = {'existFlag': 1, 'spriteFileName': EFT_NAME + '.spm', 'spriteCodeName': MEKA_CODE + '_EFT', 'param': 0}
assert MG[NEW_ID] == {'existFlag': 1, 'mekaName': 'Zako113a', 'mekaCodeName': 'ZAKO113A'}, MG[NEW_ID]
MG[NEW_ID] = {'existFlag': 1, 'mekaName': MEKA_NAME, 'mekaCodeName': MEKA_CODE}
SWAP_ID = C.SWAP_ID           # ボイスの関門を通すための ID 入れ替え（mech_config.py、調査記録 120）
if GENHA_DIAG == 'noswap':
    SWAP_ID = None
assert MG[0] == {'existFlag': 1, 'mekaName': 'Kou', 'mekaCodeName': 'KOU'}, MG[0]   # 甲のカゲロウ（ID 0）は触らない
if SWAP_ID is not None:
    assert SWAP_ID not in (0, 10, 18) and 0 < SWAP_ID <= 26 and MG[SWAP_ID] == C.SWAP_MEKA, (SWAP_ID, MG[SWAP_ID])
    MG[SWAP_ID], MG[NEW_ID] = MG[NEW_ID], MG[SWAP_ID]
    rep.add('ID_SWAP', 'MekaGroup [%d] = %s, [%d] = %s' % (SWAP_ID, MG[SWAP_ID]['mekaName'], NEW_ID, MG[NEW_ID]['mekaName']))

# ============================================================================== G0. diagnostic tweaks (TOORU_DIAG only)
if DIAG == 'mbu':
    # 2026-11-04 メガBU 3 HIT 診断: (1) ph3 の透の上昇を 1F 遅らせる（ヒット F0 のヒットストップ中に上昇しないか）
    # (2) ph2 ヒットの のけぞり 停止時間 (int2, 甲テンプレ 5) -> 0（敵だけ長く止まらないか）
    sk_ = [s_ for s_ in tooru_waz['skillList'] if s_ and s_.get('skillNameJapanese') == 'メガ・ブーストアッパー'][0]
    for pi_, ph_ in enumerate(sk_['phasesInfo']):
        for u_ in ph_['skillUnitCollection']:
            if pi_ == 3 and u_['unitQuantity'] == 19:
                for o_ in u_['skillInfoObjectList']:
                    if o_['startFrame'] == 0 and o_.get('int2', 0) > 0:
                        o_['startFrame'] = 1; o_['endFrame'] = max(1, o_['endFrame'])
                        print('DIAG mbu: ph3 jump start F0 -> F1')
            if pi_ == 2 and u_['unitQuantity'] == 41:
                for o_ in u_['skillInfoObjectList']:
                    for c_ in o_['ceventHitUnitList']:
                        if c_['unitSlotNum'] in (17, 18, 19, 20) and c_.get('data'):
                            c_['data']['int2'] = 0
                print('DIAG mbu: ph2 のけぞり 停止時間 -> 0')

# ============================================================================== G1. engine-difference patches (both packs)
# 2026-11-10 (user, BU hitstop patch): BaldrSky runs F0 of a turn entered on a hit inside the hitstop, BFE starts the whole
# phase after it. HITDELAY moved only the hit window to F1, so 透 already moved 1F (TOUCHCARRY ~12px up) before the 2nd hit
# could check -> short enemies were missed. Patch (user's hand fix, verified in game): the turn's first slot 18 (speed),
# slot 19 (vertical) and slot 21 objects at F0 start at F1. Named per skill on purpose (not a general converter rule).
# MBU (provisional, user OK 11/10): turn 3 (BFE ph3, rise 12 + hit at F0 right after the ph2 hit) gets the same shift, and
# the ph2 hit's のけぞり 停止時間 (int2 of slots 17-20, 甲 template 5, no BFE counterpart) -> 0 (11/04 diag_mbu candidates).
def _hitstop_move_f1(name, turn):
    sk_ = [s_ for s_ in tooru_waz['skillList'] if s_ and s_.get('skillNameJapanese') == name][0]
    n_ = 0
    for u_ in sk_['phasesInfo'][turn]['skillUnitCollection']:
        if u_['unitQuantity'] in (18, 19, 21):
            for o_ in u_['skillInfoObjectList']:
                if o_['startFrame'] == 0:
                    o_['startFrame'] = 1; o_['endFrame'] = max(1, o_['endFrame']); n_ += 1
    assert n_, (name, turn)
    rep.add('HITSTOPMOVE', '%s turn %d: slot 18/19/21 F0 objects -> F1 (%d; BaldrSky runs F0 inside the hitstop)' % (name, turn, n_))
    return sk_
_g1 = {nm_: _hitstop_move_f1(nm_, t_) for nm_, t_ in C.HITSTOP_MOVE_F1}   # mech_config (透: ブーストアッパー 2, メガ・ブーストアッパー 3)
if C.NOKEZORI_ZERO:                  # ゲンハ: none (mech_config)
    _mbu = _g1[C.NOKEZORI_ZERO[0]]
    _n = 0
    for o_ in [o_ for u_ in _mbu['phasesInfo'][C.NOKEZORI_ZERO[1]]['skillUnitCollection'] if u_['unitQuantity'] == 41 for o_ in u_['skillInfoObjectList']]:
        for c_ in o_['ceventHitUnitList']:
            if c_['unitSlotNum'] in (17, 18, 19, 20) and c_.get('data') and c_['data'].get('int2'):
                c_['data']['int2'] = 0; _n += 1
    assert _n
    rep.add('HITSTOPMOVE', '%s turn %d: のけぞり 停止時間 -> 0 (%d columns; provisional)' % (C.NOKEZORI_ZERO + (_n,)))

# ============================================================================== G1b. FIRELOCK (both packs, 調査記録 57)
# R/E 2026-11-15 (FIRELOCK, user 「グラビティフィールド・エネルギーフィールド・ギガンテックフィールドが、スプライトの発射点が変更
# されても自機に追従しているせいで、弾が一瞬で飛んで見える」): BFE fires these from a sprite event with 「弾発射位置ﾛｯｸ」
# (BaldrForce.exe 0x4437a8: the fire position is taken once at the event start) and the bullet then stays at its target
# (移動方向 5). The port's follow bullet (slot 11 前指定を維持) re-read spawn sub 25 「オブジェクト位置指定 自分 FIRERECT n」
# every frame (BaldrSky.exe 0x60bd70 -> anchor +0x16dc, 0x610e70 position = anchor + offset + this frame's move), so it
# jumped with 透's fire point whenever the sprite pattern changed. -> sub 25 = 自分 NONE (the body, Term OBJECTPOS2 0) and
# the fire point's horizontal offset at the spawn frame as the follow offset: slot 15 スプライト方向 + slot 18 (with slot 11
# the slot 18 vector is the offset itself, STICKALPHAPOS; raw = px x 100 / ﾍﾞｸﾄﾙ補正率). Sprites face -x (attack rects:
# 透 533 / 甲 4620 of 609 / 5402 at x <= 0) -> forward = -centre x. FIRERECT n = hitFlag bit 17 + n (SPR 14/15 -> 18/19,
# bfe2bsdx_spm). The vertical part of the fire point (a few px) is not carried (E: no exe-checked height convention).
# 2026-11-15 night: the pass is gone (user: エネルギーフィールドも甲と同じ組み方で、構えの間だけ透に付ける). The follow bullets keep
# slot 11 in their follow turn (bfe2bsdx_waz STICK / STICKALPHA / STICKTARGET); only the converter's marker is removed here.
for o_ in walk(tooru_waz):
    if isinstance(o_, dict):
        o_.pop('_firelock', None)

# E 2026-11-15 night (FOLLOWCUT, user 「エネルギーフィールド: 手を引き戻す途中の絵（ほんの一瞬）でもまだ追従しているので、そこで弾が
# ずれて見える」): BFE ends the follow phase when the shooter's sprite (anim) changes (go_mech_spr). The DiveX bullet has
# that as 親状態：グループ, but in game it still follows through the next anim of the same turn (ｴﾈﾙｷﾞｰﾌｨｰﾙﾄﾞ: anim 250 -> 251,
# the arm coming back). The frame of that change is known from the shooter's turn, so the bullet's follow (slot 11) and
# what rides on it (slot 15 / 18 offset, slot 19 held height) stop at that frame; the bullet then stays where it is until
# its own turn change. Only when the anim changes inside the firing turn (ｸﾞﾗﾋﾞﾃｨﾌｨｰﾙﾄﾞ: the change is the turn end -> untouched).
def _followcut():
    out = []; done = {}
    for sk_ in tooru_waz['skillList']:
        if not sk_:
            continue
        for ti_, ph_ in enumerate(sk_['phasesInfo']):
            us_ = {u_['unitQuantity']: u_['skillInfoObjectList'] for u_ in ph_['skillUnitCollection']}
            for o_ in us_.get(48, []):
                subs_ = {x['unitSlotNum']: x['data'] for x in o_['ceventEffectUnitList']}
                f_, q_ = subs_[3].get('wazFileNo'), subs_[3].get('wazSequenceNo')
                if f_ not in appended or (f_, q_) in done:
                    continue
                bsk_ = SHW[f_]['skillList'][q_]
                if not bsk_ or fx.label + '弾' not in bsk_.get('skillNameJapanese', ''):   # this mech's converted bullets
                    continue
                t0_ = {u_['unitQuantity']: u_ for u_ in bsk_['phasesInfo'][0]['skillUnitCollection']}
                if not (11 in t0_ and t0_[11]['skillInfoObjectList'][0]['bsdxInfoCollectionList'][0]['typeList'] == [0]):
                    continue
                if not any(c_['bsdxInfoCollectionList1'][0]['typeList'] == [2, 8, 5] and c_['bsdxInfoCollectionList2'][0]['typeList'] == [0, 1]
                           for c_ in (t0_[71]['skillInfoObjectList'] if 71 in t0_ else [])):
                    continue           # only a 親状態：グループ change that leads to another turn (BFE go_mech_spr -> next phase); a
                                       # bullet that simply ends there (ｽﾌﾟﾚｯﾄﾞﾊﾟﾝﾁ用, go_mech_spr 99) is left alone
                at_ = o_['startFrame']
                spr_ = sorted(us_.get(0, []), key=lambda s_: s_['startFrame'])
                cur_ = [s_ for s_ in spr_ if s_['startFrame'] <= at_ <= s_['endFrame']]
                if not cur_:
                    continue
                nxt_ = [s_['startFrame'] for s_ in spr_ if s_['startFrame'] > at_ and s_['actionGroupNumber'] != cur_[0]['actionGroupNumber']]
                if not nxt_:
                    continue
                cut_ = min(nxt_) - at_          # bullet frame at which the shooter shows the next anim
                done[(f_, q_)] = cut_
                if cut_ < 1:
                    continue
                o11_ = t0_[11]['skillInfoObjectList'][0]
                if o11_['endFrame'] < cut_:
                    continue
                o11_['endFrame'] = cut_ - 1
                how_ = ['slot 11 F0-%d' % (cut_ - 1)]
                for sl_ in (15, 18, 19):
                    if sl_ not in t0_:
                        continue
                    lst_ = [e_ for e_ in t0_[sl_]['skillInfoObjectList'] if e_['startFrame'] < cut_]
                    if len(lst_) == len(t0_[sl_]['skillInfoObjectList']) and all(e_['endFrame'] < cut_ for e_ in lst_) and sl_ == 15:
                        continue
                    moved_ = any((e_.get('int2') or 0) or (e_.get('int5') or 0) for e_ in lst_) if sl_ != 15 else False
                    for e_ in lst_:
                        e_['endFrame'] = min(e_['endFrame'], cut_ - 1)
                    if sl_ != 15 and moved_:
                        lst_.append(dict(copy.deepcopy(lst_[-1]), int1=0, int2=0, int3=0, int4=0, int5=0, int6=0, startFrame=cut_, endFrame=cut_, offset=0))
                    t0_[sl_]['skillInfoObjectList'] = lst_
                    how_.append('slot %d cut' % sl_)
                out.append('%s T%d F%d -> %s: shooter anim changes %dF after the shot -> %s' % (
                    sk_['skillNameJapanese'], ti_, at_, bsk_['skillNameJapanese'], cut_, ', '.join(how_)))
    return out
for l_ in _followcut():
    rep.add('FOLLOWCUT', l_)


# ============================================================================== G. generate + re-parse
# B 2026-11-04 (ROLEMIN): the converter leaves the balanced 最低値 on each converted vs-mech hit as '_bal'; take it off
# before writing the faithful files (applied to copies in I2).
import bfe2bsdx_balance
BAL_SRC = {MEKA_NAME + '.waz': tooru_waz}
BAL_SRC.update({SHARED[f] + '.waz': SHW[f] for f in appended})
BAL_RECS = bfe2bsdx_balance.pop_bal(BAL_SRC)
print('G. generate ... (%d balanced hit records taken aside)' % len(BAL_RECS))
CK = W + '/check'
gen = {MEKA_NAME + '.mek': (mek, 'mek'), MEKA_NAME + '.waz': (tooru_waz, 'waz'), 'WazaGroup.grp': (WGj, 'grp'),
       'SpriteGroup.grp': (SGj, 'grp'), 'SeGroup.grp': (SEj, 'grp'), 'MekaGroup.grp': (MGj, 'grp'),
       SPM_NAME + '.spm': (spm, 'spm'), EFT_NAME + '.spm': (eft, 'spm'), 'SelectMekaMenuMeka.spm': (smm, 'spm'), HUD_NAME + '.spm': (hud, 'spm'),
       'BatVoice.grp': (BVj, 'grp')}
for f in appended:
    gen[SHARED[f] + '.waz'] = (SHW[f], 'waz')
jobs = []
for n, (o, sub) in gen.items():
    jp = CK + '/%s/%s.json' % (sub, n); jsave(o, jp)
    jobs.append(['j2b', jp, FILES + '/' + n]); jobs.append(['b2j', 'bsdx', FILES + '/' + n, W + '/json/back_%s.json' % n])
print(porttool(*jobs).count('identical'), 'files regenerated identically')
for n, (o, sub) in gen.items():
    back = jload(W + '/json/back_%s.json' % n); mine = jload(CK + '/%s/%s.json' % (sub, n))
    if n.endswith('.mek'):
        for x in (back, mine):
            x['mekMaterialBlock'] = norm(x['mekMaterialBlock']['entries'])
        for x in (back, mine):
            for wv in x['mekWeaponInfoMap'].values():
                wv.pop('offset', None)
            x.pop('mekBlocks', None); x.pop('mekHead', None)   # sizes/offsets recomputed by the generator
    if norm(back) != norm(mine):
        for k in mine:
            if k != 'fileName' and norm(mine[k]) != norm(back.get(k)):
                print('  mismatch key', k)
        raise SystemExit('re-parse mismatch: ' + n)
    jsave(jload(W + '/json/back_%s.json' % n), CK + '/%s/%s.json' % (sub, n))   # parser's view for mek_check
print('   %d generated files re-parse identically' % len(gen))
for f in appended:   # the base pack's (透改善版 or vanilla) shared waz must be an exact byte prefix
    a_ = open(src(SHARED[f] + '.waz'), 'rb').read(); b_ = open(FILES + '/%s.waz' % SHARED[f], 'rb').read()
    assert b_[:len(a_)] == a_ and len(b_) > len(a_), SHARED[f]
# 透's own files are untouched (Tooru.mek / Tooru.waz / tooru*.spm / its png / ogg)
for f in BASE_LIST:
    if f not in gen and not f.endswith('.dat'):
        assert filecmp.cmp(BASE + '/' + f, FILES + '/' + f, shallow=False), f
# png
for d_ in (W + '/spm/png', W + '/eft/png'):
    for fn in os.listdir(d_):
        if fn in {x['imageName'] for x in spm['imageData'] + eft['imageData'] + smm['imageData'][-2:] + hud['imageData']}:
            assert fn not in BASE_LIST, 'png name taken by 透: ' + fn
            shutil.copyfile(d_ + '/' + fn, FILES + '/' + fn)
need = {x['imageName'] for x in spm['imageData']} | {x['imageName'] for x in eft['imageData']} | {x['imageName'] for x in smm['imageData'][-2:] + hud['imageData']}
assert need <= set(os.listdir(FILES)), need - set(os.listdir(FILES))

# dat tables
def dat_rw(srcf, fn, dst):
    t, r = bsdx_dat.read(open(srcf, 'rb').read()); fn(t, r)
    out = bsdx_dat.write(t, r); open(dst, 'wb').write(out)
    assert bsdx_dat.write(*bsdx_dat.read(out)) == out
def we(t, r):
    assert len(r) == 103 and all(x == -1 for x in r[NEW_ID]); assert len(LOADOUT) == 14 and all(0 <= x < NW for x in LOADOUT)
    assert not any(weapons[x]['hidden'] for x in LOADOUT)
    r[NEW_ID] = list(LOADOUT)
bfe_pos = {w['bfe']: n for n, w in enumerate(weapons) if w['bfe'] is not None}
LOADOUT = [bfe_pos[b] for b in LOADOUT_BFE] + [bfe_pos[LOADOUT_FC], NW - 1]
def cfgsrc(n):                       # 透（改善版） first, then Update, then Config
    for d_ in (BASE, EX + '/Update', EX + '/Config'):
        if os.path.exists(d_ + '/' + n):
            return d_ + '/' + n
    raise FileNotFoundError(n)
dat_rw(cfgsrc('WeaponEquip.dat'), we, FILES + '/WeaponEquip.dat')
# ID 77 (アイアンファイル) edits = the archived merged pack's (mods/archive/phase3c_merged/build_merged.py, 調査記録 12)
def smmd(t, r):
    victim = list(r[VICTIM_ROW]); assert victim[0] == VICTIM_ID and len(r) == 100, (victim, len(r))   # 99 + 透's 晴嵐 row
    r[VICTIM_ROW] = [NEW_ID, THUMB, -1]
    ar = [k for k in range(70, len(r)) if r[k][0] == NEW_ID]     # アイアンファイル's arena row -> displaced アイランナーM row
    assert len(ar) == 1
    rep.add('DAT', 'SelectMekaMenu row %d (ID %d arena row %s) -> displaced %s' % (ar[0], NEW_ID, r[ar[0]], victim)); r[ar[0]] = victim
    ids = [x[0] for x in r]; assert len(ids) == len(set(ids)), 'duplicate mech ID in SelectMekaMenu'
dat_rw(cfgsrc('SelectMekaMenu.dat'), smmd, FILES + '/SelectMekaMenu.dat')
def mp(t, r):
    assert len(r) == 70 and r[C.PILOT_ROW] == [VICTIM_ID], r[C.PILOT_ROW]; r[C.PILOT_ROW] = [NEW_ID]
dat_rw(cfgsrc('MekaPilot.dat'), mp, FILES + '/MekaPilot.dat')
def mk(t, r):
    k = [i for i, x in enumerate(r) if x[0] == NEW_ID]; assert len(r) == 100 and len(k) == 1
    rep.add('DAT', 'Meka.dat row %d (%d): c1 %d -> %d' % (k[0], NEW_ID, r[k[0]][1], COIN)); r[k[0]][1] = COIN
dat_rw(cfgsrc('Meka.dat'), mk, FILES + '/Meka.dat')
def tmd(t, r):
    k = [i for i, x in enumerate(r) if x[0] == NEW_ID]; assert len(k) == 1
    tpl = [x for x in r if x[0] == C.SURVIVAL_TEMPLATE_ID][0]
    rep.add('DAT', 'TournamentMekaData row %d (%d): %s -> %s (values of ID %d)' % (k[0], NEW_ID, r[k[0]][1:], tpl[1:], C.SURVIVAL_TEMPLATE_ID))
    r[k[0]] = [NEW_ID] + list(tpl[1:])
dat_rw(cfgsrc('TournamentMekaData.dat'), tmd, FILES + '/TournamentMekaData.dat')
for tab in ('SurvivalMekaMain', 'SurvivalMekaZako', 'SurvivalMekaRare'):
    def sv(t, r, tab=tab):
        n0 = len(r)
        for k, x in enumerate(r[:n0]):
            if x[0] == NEW_ID:
                rep.add('DAT', '%s row %d: %s -> c0 %d' % (tab, k, x, C.IRONFILE_SURVIVAL_REPLACEMENT)); x[0] = C.IRONFILE_SURVIVAL_REPLACEMENT
        for k, x in enumerate(r[:n0]):
            if x[0] == C.SURVIVAL_TEMPLATE_ID:
                r.append([NEW_ID] + list(x[1:]))
                rep.add('DAT', '%s: template row %d %s -> new row %d %s' % (tab, k, x, len(r) - 1, r[-1]))
    dat_rw(cfgsrc(tab + '.dat'), sv, FILES + '/%s.dat' % tab)
# BQMekaMemory row 77 (loader memory estimate, Baldr Quest): RGBA bytes of ゲンハ's png (never lower than アイアンファイル's)
_bq = 0
for x in spm['imageData'] + eft['imageData']:
    for d_ in (W + '/spm/png', W + '/eft/png'):
        if os.path.exists(d_ + '/' + x['imageName']):
            _im = Image.open(d_ + '/' + x['imageName']); _bq += _im.size[0] * _im.size[1] * 4; break
def bq(t, r):
    assert len(r) == 103
    rep.add('DAT', 'BQMekaMemory row %d: %d -> %d' % (NEW_ID, r[NEW_ID][0], max(r[NEW_ID][0], _bq)))
    r[NEW_ID][0] = max(r[NEW_ID][0], _bq)
dat_rw(cfgsrc('BQMekaMemory.dat'), bq, FILES + '/BQMekaMemory.dat')

# ID swap (調査記録 120): everything written above for ID 77 (= ゲンハ) moves to SWAP_ID, and what referred to SWAP_ID
# (= カゲロウ・凛) moves to 77. Its select button stays (SelectMekaMenu row 5 now points to 77). ID 0 (甲) is checked unchanged.
if SWAP_ID is not None:
    def sw(v):
        return NEW_ID if v == SWAP_ID else SWAP_ID if v == NEW_ID else v
    def fsrc(n):                     # this build's output first (already edited above), then the base/vanilla
        return FILES + '/' + n if os.path.exists(FILES + '/' + n) else cfgsrc(n)
    ID_COLS = {'SelectMekaMenu': [0], 'MekaPilot': [0], 'Meka': [0], 'TournamentMekaData': [0],
               'SurvivalMekaMain': [0], 'SurvivalMekaZako': [0], 'SurvivalMekaRare': [0],
               'BQUnit': [0, 19],                       # c19 = c0 in 97/99 rows (the unit's mech)
               'HellConfig': list(range(2, 11))}        # c2..c10 = the stage's mechs (-999 = none); c1 is the stage number
    ROW_IS_ID = ('WeaponEquip', 'BQMekaMemory')         # row number = mech ID
    for tab in list(ID_COLS) + list(ROW_IS_ID):
        f0 = fsrc(tab + '.dat')
        t_, r_ = bsdx_dat.read(open(f0, 'rb').read())
        kou0 = [list(x) for x in r_ if (tab in ROW_IS_ID and x is r_[0]) or (tab not in ROW_IS_ID and any(x[c] == 0 for c in ID_COLS[tab][:1]))]
        if tab in ROW_IS_ID:
            assert len(r_) == 103
            r_[SWAP_ID], r_[NEW_ID] = r_[NEW_ID], r_[SWAP_ID]
            n_ = 2
        else:
            n_ = 0
            for x in r_:
                for c in ID_COLS[tab]:
                    if x[c] in (SWAP_ID, NEW_ID):
                        x[c] = sw(x[c]); n_ += 1
        if tab not in ROW_IS_ID:
            ids_ = [x[0] for x in r_]
            if tab == 'SelectMekaMenu':
                assert len(ids_) == len(set(ids_)) and SWAP_ID in ids_ and NEW_ID in ids_, 'SelectMekaMenu: ゲンハとカゲロウ・凛の両方のボタンが要る'
        kou1 = [list(x) for x in r_ if (tab in ROW_IS_ID and x is r_[0]) or (tab not in ROW_IS_ID and any(x[c] == 0 for c in ID_COLS[tab][:1]))]
        assert kou0 == kou1, '甲（ID 0）の行が変わった: ' + tab
        out_ = bsdx_dat.write(t_, r_); open(FILES + '/%s.dat' % tab, 'wb').write(out_)
        assert bsdx_dat.write(*bsdx_dat.read(out_)) == out_
        rep.add('ID_SWAP', '%s.dat: %d values %d <-> %d' % (tab, n_, SWAP_ID, NEW_ID))
    # scripts: the mech ID written as a literal in LoadMek / ReleaseMek / InitDeployMek / MidDeployMek, SWAP_ID -> NEW_ID
    # (no script names ID 77, checked). Other arguments and computed IDs are not touched.
    import bsdx_bin_mekid
    SB = P + '/' + C.SCRIPT_BIN
    assert os.path.isdir(SB), 'スクリプトの入力が無い（pac_extract.py で Script.pac と Update.pac の *.bin を %s へ）' % SB
    nf_ = nc_ = 0
    for n in sorted(os.listdir(SB)):
        if not n.endswith('.bin') or n == '__GLOBAL.bin':
            continue
        b0 = open(SB + '/' + n, 'rb').read()
        f0 = bsdx_bin_mekid.find(b0)
        assert not any(v == NEW_ID for _, _, v in f0), 'script already names ID %d: %s' % (NEW_ID, n)
        b1, k = bsdx_bin_mekid.patch(b0, SWAP_ID, NEW_ID)
        if not k:
            continue
        assert len(b1) == len(b0) and sum(x != y for x, y in zip(b0, b1)) <= 4 * k
        f1 = bsdx_bin_mekid.find(b1)
        assert [(i, fid, sw(v) if v == SWAP_ID else v) for i, fid, v in f0] == f1, n
        assert [v for _, _, v in f0].count(0) == [v for _, _, v in f1].count(0)    # 甲 (ID 0) calls unchanged
        assert not os.path.exists(FILES + '/' + n), n
        open(FILES + '/' + n, 'wb').write(b1)
        nf_ += 1; nc_ += k
        rep.add('ID_SWAP', 'script %s: %d calls ID %d -> %d' % (n, k, SWAP_ID, NEW_ID))
    assert (nf_, nc_) == C.SWAP_SCRIPT_CALLS, (nf_, nc_)
    print('   ID swap %d <-> %d: %d scripts, %d calls' % (SWAP_ID, NEW_ID, nf_, nc_))
# 2026-11-06 (user): Phase 0 test leftovers removed — AkisRoomItem.dat (69 mechs at 1 coin) and SelectGameMode.dat
# (【MODテストTOORU】 marker) are no longer written; the game uses its vanilla files.

# ============================================================================== H. checks
print('H. checks ...')
shutil.copyfile(W + '/spm/%s.spm.json' % SPM_NAME, CK + '/spm/%s.spm.json' % SPM_NAME)
# 透's spm (SpriteGroup 135/136) for the full check of the shared waz (透's appended skills refer to them)
porttool(*[['b2j', 'bsdx', BASE + '/' + n, CK + '/spm/%s.json' % n] for n in ('tooru.spm', 'tooru_eft.spm')])
r = subprocess.run([sys.executable, T + '/mek_check.py', CK + '/mek/%s.mek.json' % MEKA_NAME, '--json-dir', CK, VAN], capture_output=True, text=True)
open(W + '/mek_check.txt', 'w').write(r.stdout + r.stderr)
print('   ' + '\n   '.join(r.stdout.strip().splitlines()[-6:]))
assert 'OK (no violations)' in r.stdout, 'mek_check failed (see %s/mek_check.txt)' % C.WORK_DIR
also = ','.join(SHARED[f] for f in appended)
if also:
    def full(mekjson, roots):
        o = subprocess.run([sys.executable, T + '/mek_check.py', mekjson, '--spm', '--full', '--also-waz', also, '--json-dir'] + roots, capture_output=True, text=True).stdout
        return o, {l.strip() for l in o.splitlines() if l.strip().startswith('FULL ') and any((' %s ' % w_) in l for w_ in also.split(',') + ['skill'])}
    o1, v1 = full(CK + '/mek/%s.mek.json' % MEKA_NAME, [CK, VAN])
    o2, v2 = full(VAN + '/mek/Sora.mek.json', [VAN])
    extra = sorted(v1 - v2)
    open(W + '/mek_check_full.txt', 'w').write(o1 + '\n--- not in vanilla baseline:\n' + '\n'.join(extra))
    print('   full check (%s, --spm): %d violations, %d not in vanilla baseline' % (also, len(v1), len(extra)))
    assert not extra, extra[:10]

# waz_summary view: vanilla JSON (symlinks) overridden by this build's files -> python3 tools/waz_summary.py <機体> --json-dir <WORK_DIR>/view
_link = shutil.copyfile if os.name == 'nt' else os.symlink    # Windows の symlink は権限が要るのでコピーで代用
VIEW = W + '/view'; shutil.rmtree(VIEW, ignore_errors=True)
for sub in ('bin', 'dat', 'grp', 'mek', 'spm', 'waz'):
    os.makedirs(VIEW + '/' + sub)
    for f in os.listdir(VAN + '/' + sub) if os.path.isdir(VAN + '/' + sub) else []:
        _link(VAN + '/%s/%s' % (sub, f), VIEW + '/%s/%s' % (sub, f))
    if os.path.isdir(CK + '/' + sub):
        for f in os.listdir(CK + '/' + sub):
            if os.path.lexists(VIEW + '/%s/%s' % (sub, f)):
                os.remove(VIEW + '/%s/%s' % (sub, f))
            _link(CK + '/%s/%s' % (sub, f), VIEW + '/%s/%s' % (sub, f))

# ============================================================================== H2. select-screen art (調査記録 123)
# art/select/genha/pilot.png・meka.png があれば MekaPilot.spm の anim 39（MekaPilot.dat の行）に付ける。絵は git に入れない。
import select_art
select_art.apply(P, 'genha', SPM_NAME, C.PILOT_ROW, FILES, DXSPM + '/MekaPilot.spm', W + '/select_art', porttool, jload, jsave, norm, rep)

# ============================================================================== I. pac
print('I. pac ...')
pac = OUT + '/Update3.pac'
subprocess.run([sys.executable, T + '/nexaspac.py', 'create', FILES, pac], check=True, capture_output=True)
tmp = W + '/pac_verify'; shutil.rmtree(tmp, ignore_errors=True)
subprocess.run([sys.executable, T + '/nexaspac.py', 'extract', pac, tmp], check=True, capture_output=True)
for f in os.listdir(FILES):
    assert filecmp.cmp(FILES + '/' + f, tmp + '/' + f, shallow=False), f
print('   %s: %d files, %d bytes (extract-verified)' % (pac, len(os.listdir(FILES)), os.path.getsize(pac)))

# ============================================================================== I2. 改善版 (modified/)
# 2026-11-27 (作者, 調査記録 118): ゲンハの改善版。調整の一覧・実装は mods/mechs/genha/modified_genha.py（透の modified_tweaks は透の技名なので当たらない）。
# 原作再現版（上の FILES）は触らない。Genha.waz と弾の waz（Tama04）の写しに当て、変えた技以外は原作再現版と同じであることを確かめる。
print('I2. modified variant (modified/) ...')
def MB_zero(o):                       # 前の技の長さが変わると後ろの offset がずれるので比べない
    if isinstance(o, dict):
        o.pop('offset', None)
        for v in o.values():
            MB_zero(v)
    elif isinstance(o, list):
        for v in o:
            MB_zero(v)
import modified_genha
BOUT = OUT + '/modified'; BFILES = BOUT + '/files'; BCK = W + '/check_modified'
for d_ in (BOUT, BCK):
    shutil.rmtree(d_, ignore_errors=True)
shutil.copytree(FILES, BFILES); os.makedirs(BCK)
B_SELF, B_BUL, B_MEK = MEKA_NAME + '.waz', SHARED[BULLET_FILE] + '.waz', MEKA_NAME + '.mek'   # mek: 解説文（G_DESC、11/27）
B_SPM = SPM_NAME + '.spm'                                                                         # spm: 攻撃判定の矩形（G_ZANSHU_RECT、12/02）
B_LAS = SHARED[LASER_FILE] + '.waz'                                                               # Laser: ワイヤーマインのワイヤー（G_WIRE_EARLYHEAT、12/11）
bgen = {n: jload(W + '/json/back_%s.json' % n) for n in (B_SELF, B_BUL, B_MEK, B_SPM, B_LAS)}
b_own = len(SHW[BULLET_FILE]['skillList']) - len(appended.get(BULLET_FILE, []))   # これより前は透（改善版）の弾
l_own = len(SHW[LASER_FILE]['skillList']) - len(appended.get(LASER_FILE, []))      # Laser も同じ（これより前は透（改善版）・バニラ）
b_blog, b_touched = modified_genha.apply(bgen, self_waz=B_SELF, bullet_waz=B_BUL, own_from=b_own, mek=B_MEK, spm=B_SPM, laser_waz=B_LAS, laser_own=l_own)
for l_ in b_blog:
    rep.add('BEHAVIOR', 'modified/: ' + l_)
    print('   ' + l_)
jobs = []
for n, o in bgen.items():
    jp = BCK + '/%s.json' % n; jsave(o, jp)
    jobs += [['j2b', jp, BFILES + '/' + n], ['b2j', 'bsdx', BFILES + '/' + n, BCK + '/back_%s.json' % n]]
porttool(*jobs)
def mek_norm(x):                     # 上の G と同じ: 大きさ・位置は生成し直されるので比べない
    x['mekMaterialBlock'] = norm(x['mekMaterialBlock']['entries']) if isinstance(x['mekMaterialBlock'], dict) else x['mekMaterialBlock']
    for wv in x['mekWeaponInfoMap'].values():
        wv.pop('offset', None)
    x.pop('mekBlocks', None); x.pop('mekHead', None)
    return x
for n in bgen:
    back = jload(BCK + '/back_%s.json' % n)
    mine_ = jload(BCK + '/%s.json' % n)
    if n == B_MEK:
        back, mine_ = mek_norm(back), mek_norm(mine_)
    if norm(back) != norm(mine_):
        raise SystemExit('modified: re-parse mismatch: ' + n)
    fa_ = jload(W + '/json/back_%s.json' % n)
    if n == B_MEK:                    # mek は解説文（武装・機体）とダッシュの速さ（G_GIL_DASH、11/28）と攻撃Ｌｖ（G_WAZ_LV、11/30）だけが違う
        fa_ = mek_norm(fa_)
        fa_['mekBasicInfo']['mekDescription'] = back['mekBasicInfo']['mekDescription']
        for k_ in ('normalDashSpeed', 'searchDashSpeed', 'boostDashSpeed'):
            fa_['mekBasicInfo'][k_] = back['mekBasicInfo'][k_]
        for k_w, w_ in back['mekWeaponInfoMap'].items():
            fa_['mekWeaponInfoMap'][k_w]['weaponDescription'] = w_['weaponDescription']
            fa_['mekWeaponInfoMap'][k_w]['forceCrashAmount'] = w_['forceCrashAmount']   # 攻撃Ｌｖ（G_WAZ_LV、11/30）
            fa_['mekWeaponInfoMap'][k_w]['weaponIdentifier'] = w_['weaponIdentifier']   # 技のフラグ 1 = HC（G_URAKAZA_HEAT、11/30）
            fa_['mekWeaponInfoMap'][k_w]['startPointWhenDemonstrate'] = w_['startPointWhenDemonstrate']   # デモの距離（G_DEMO_DIST、12/12）
        assert norm(fa_) == norm(back), 'modified: %s differs outside the descriptions' % n
        continue
    if n == B_SPM:                    # spm は 触ったページ（('p', ページ番号)）の判定矩形だけが違う
        pt = {k_ for t_, k_ in b_touched.get(n, ()) if t_ == 'p'}
        assert all(t_ == 'p' for t_, _ in b_touched.get(n, ())), 'modified: spm touched %s' % b_touched.get(n)
        for k_ in pt:
            assert {x: v for x, v in fa_['pageData'][k_].items() if x != 'hitRects'} == {x: v for x, v in back['pageData'][k_].items() if x != 'hitRects'}, 'modified: spm page %d changed outside hitRects' % k_
            fa_['pageData'][k_]['hitRects'] = back['pageData'][k_]['hitRects']
        assert norm(fa_) == norm(back), 'modified: %s differs outside the touched pages' % n
        continue
    assert len(fa_['skillList']) == len(back['skillList']), 'modified: %s skill count changed' % n
    for si_, (x_, y_) in enumerate(zip(fa_['skillList'], back['skillList'])):
        if si_ in b_touched.get(n, ()):
            continue
        for z_ in (x_, y_):
            MB_zero(z_)
        assert norm(x_) == norm(y_), 'modified: %s[%d] changed but not touched' % (n, si_)
a_ = open(src(B_BUL), 'rb').read(); b_ = open(BFILES + '/' + B_BUL, 'rb').read()   # 透（改善版）の弾は先頭からバイト単位で同じ
assert b_[:len(a_)] == a_, B_BUL
a_ = open(src(B_LAS), 'rb').read(); b_ = open(BFILES + '/' + B_LAS, 'rb').read()   # Laser も（透・バニラのラインは先頭からバイト単位で同じ）
assert b_[:len(a_)] == a_, B_LAS
for f in os.listdir(FILES):   # every other file is the faithful one
    if f not in bgen:
        assert filecmp.cmp(FILES + '/' + f, BFILES + '/' + f, shallow=False), f
bpac = BOUT + '/Update3.pac'
subprocess.run([sys.executable, T + '/nexaspac.py', 'create', BFILES, bpac], check=True, capture_output=True)
tmp = W + '/pac_verify_modified'; shutil.rmtree(tmp, ignore_errors=True)
subprocess.run([sys.executable, T + '/nexaspac.py', 'extract', bpac, tmp], check=True, capture_output=True)
for f in os.listdir(BFILES):
    assert filecmp.cmp(BFILES + '/' + f, tmp + '/' + f, shallow=False), f
open(P + '/' + C.NOTES_TWEAKS, 'w', encoding='utf-8').write(
    modified_genha.table(md=True) + '\n## このビルドで当てた調整\n\n' + '\n'.join('* ' + l_ for l_ in b_blog) + '\n')
print('   %s: %d files, %d bytes (extract-verified; touched %s)' % (
    bpac, len(os.listdir(BFILES)), os.path.getsize(bpac), ', '.join('%s %s' % (n, sorted(v)) for n, v in sorted(b_touched.items()))))
json.dump(weapons, open(W + '/weapons.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# ---- weapon status table (調査記録 09 §9, README)
MAJOR = ('laser/wire', 'LASER', 'DROPPED')                                   # -> 近似 (BSDX laser chain / Kou visuals, or dropped)
GUESS = ('no direct hit', 'fallback projectile', 'go_counter', 'has no anim', 'BSDX line chain')   # -> 変換（推定あり）
def powers(sk):
    return [str(u['data']['bsdxInfoCollectionList'][0]['paramList'][0]) for o in walk(sk) if o.get('slotNum') == 41 and 'ceventHitUnitList' in o
            for u in o['ceventHitUnitList'] if u['unitSlotNum'] == 6]
def first_power(f, i):
    pw = powers(SHW[f]['skillList'][i]); return pw[0] if pw else '-'
lines = ['| # | 武装 | BFE | 種別 | 熱（実効/最大） | 直接ヒット威力 | 弾（共通 waz） | 甲テンプレ | 状態 | 近似・推定・未対応 |', '|---|---|---|---|---|---|---|---|---|---|']
for n, w in enumerate(weapons):
    sk = waz_skills[w['waz']]; kw_ = wmap[str(n)]
    shots = collections.OrderedDict()
    for o in walk(sk):
        if o.get('slotNum') == 48:
            tg = effect_target(o)
            if tg and tg[0] in (BULLET_FILE, LASER_FILE):
                shots['%s[%d] %s' % (SHARED[tg[0]], tg[1], first_power(*tg))] = 1
    major = [x for x in w['notes'] if any(k in x for k in MAJOR)]
    guess = [x for x in w['notes'] if any(k in x for k in GUESS)]
    st = '—' if w['bfe'] is None else ('近似' if major else '変換（推定あり）' if guess else '変換')
    kind = {0: '通常', 1: 'FC', 2: 'INIT'}[kw_['weaponCategory']] + ('格' if kw_['weaponType'] == 0 else '射') + ('（非表示）' if w['hidden'] else '')
    pw = powers(sk)
    lines.append('| %d | %s | %s | %s | %s | %s | %s | %s | %s | %s |' % (
        n, w['name'], w['bfe'] if w['bfe'] is not None else '-', kind,
        '%d/%d' % (kw_['heatMinConsumption'] or kw_['heatMaxConsumption'], kw_['heatMaxConsumption']), '+'.join(pw) if pw else '-',
        ', '.join(list(shots)[:3]) + (' …' if len(shots) > 3 else '') if shots else '-', KWEP[str(w['kou'])]['weaponName'], st,
        '<br>'.join(x.replace('|', '/') for x in w['notes'])[:600] or '-'))
open(W + '/weapons_table.md', 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
print('   weapons: %d (%d visible, %d hidden) ; status 変換 %d / 近似 %d' % (len(weapons), sum(1 for w in weapons if not w['hidden']),
      sum(1 for w in weapons if w['hidden']), sum(1 for l in lines[2:] if '| 変換 |' in l) + sum(1 for l in lines[2:] if '| 変換（推定あり） |' in l),
    sum(1 for l in lines[2:] if '| 近似 |' in l)))
print('   approximated:', ', '.join(l.split(' | ')[1] for l in lines[2:] if '| 近似 |' in l))
# -- provenance (調査記録 15): how each value was obtained, per weapon
import provenance
if not VARIANT110:
    prov_rows = [dict(no=i, name=w['name'], bfe=w['bfe'], kou=w.get('tpl_name', KWEP[str(w['kou'])]['weaponName']),
                      own=w.get('prov_own', []), bullets=w.get('prov_bul', {}),
                      extra=[] if w['bfe'] is not None else [('M', '甲のイニシャライザを複製（BFE に該当なし）')]) for i, w in enumerate(weapons)]
    prov_rows.insert(0, dict(no='-', name='基本性能・基本技', bfe=None, kou=C.PROV_BASIC_KOU, own=[e for e in rep.log if e[0] in ('BASIC', 'BASIC_ANIM')],
                             extra=list(C.PROV_BASIC_EXTRA)))
    provenance.write(P + '/' + C.NOTES_PROVENANCE, C.PROV_TITLE, prov_rows, list(C.PROV_HEADER))
    print('provenance:', P + '/' + C.NOTES_PROVENANCE)
rep.dump(W + '/report%s.txt' % ('_waz110' if VARIANT110 else '')); print('report:', W + '/report.txt')
