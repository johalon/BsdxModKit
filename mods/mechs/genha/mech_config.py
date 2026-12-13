#!/usr/bin/env python3
"""ゲンハ（GENHA）の機体設定 — mods/mechs/genha/build.py が読む、機体ごとに差し替える値の置き場（docs/porting/09_porting_another_mech.md §8、2026-11-25）。

mods/mechs/tooru/mech_config.py を複製して値を差し替えたもの。計画は notes/113_genha_plan_20261125.md。
ゲンハは「透（改善版）」の出力（ビルド用の写しの out/tooru/modified/files）の上に積む。透の値は触らない。
"""

# ------------------------------------------------------------------ 入力（<P> からの相対パス）
BFE_SPR = 'work/bfe_spr/genha.json'            # BFE SPR（bfe_spr.py の出力）
BFE_PNG = 'work/bfe_png'                       # BFE の機体画像（bfe_gr2.py png --alpha0）
BFE_WAZ = 'work/bfe_waz/GENHA_named.json'      # BFE WAZ（bfe_waz.py の名前付き JSON）
BFE_EQUIP = 'work/bfe_extracted/Update/EquipmentInfo.DAT'   # 透の装備表（ゲンハの行は無い -> equip_index は常に None）
BFE_TAMA = 'work/bfe_waz/Tama_named.json'
BFE_SE = 'work/bfe_se'
BFE_EFFECT = 'work/bfe_effect'
BFE_VOICE = 'work/bfe_voice'                   # Genha*.wav と genha.dat（12 種 x 4 枠 x 32B のファイル名）
BFE_VOICE_DAT = 'genha.dat'
BASE_FILES = 'out/tooru/modified/files'   # 土台 = 透（改善版）のパックの中身。ここに無いものはバニラ

# ------------------------------------------------------------------ 出力
OUT_DIR = 'out/genha'                          # ビルドの出力（<P> から。PC では _ws/proj の中）
WORK_DIR = 'work/genha'
STATUS = 'release'                               # release = リリースパックに入る / dev = 開発パックだけ（tools/build_packs.py）
NOTES_PROVENANCE = 'notes/115_provenance_genha_table.md'    # 自動生成（手で触らない）
NOTES_TWEAKS = 'notes/115c_modified_genha_tweaks.md'        # 改善版の調整一覧（modified_genha.py の TWEAKS から自動生成、2026-11-27）

# ------------------------------------------------------------------ ID・スロット・名前
NEW_ID = 77                    # MekaGroup: Zako113a アイアンファイル（敵専用、スクリプトから呼ばれない。調査記録 12 §2）
# ボイスの関門（exe 0x608f10 / 表 0x609070）は機体 ID 0〜26（10・18 を除く）しか鳴らさない（調査記録 116 §3）。
# そこで、上の ID 77 の処理を全部すませた後で「ID 5 ↔ 77」を入れ替える（作者 2026-11-27、調査記録 120）:
#   ゲンハ = ID 5（声はオプションの「千夏のボイス」がオンのとき鳴る）、カゲロウ・凛（千夏、Chinatsu1.mek）= ID 77（無音になる）。
#   甲のカゲロウ（ID 0、Kou.mek）とは別の機体。ID 0 は触らない（build が確かめる）。カゲロウ・凛の選択ボタンはそのまま残る。
# None にすると入れ替えない（ゲンハは ID 77 のまま、声は鳴らない）。
SWAP_ID = 5
SWAP_MEKA = {'existFlag': 1, 'mekaName': 'Chinatsu1', 'mekaCodeName': 'CHINATSU1'}   # MekaGroup[5] の中身（違えば止める）
SWAP_SCRIPT_CALLS = (21, 68)   # ID 5 を直書きした LoadMek/ReleaseMek/InitDeployMek/MidDeployMek（ファイル数, 呼び出し数）
SCRIPT_BIN = 'work/extracted/ScriptBin'   # Script.pac の全 .bin に Update.pac の .bin を重ねたもの（<P> から。pac_extract.py で作る）
MEKA_NAME, MEKA_CODE = 'Genha', 'GENHA'
SPM_NAME = 'genha'
SPR_SLOT = 134
EFT_NAME, EFT_SLOT = 'genha_eft', 133   # 透の tooru_eft（135）とは別の spm（Effect.spr の部分集合を独自に持つ）
WAZ_SLOT = 110                 # 透のパックで空き（existFlag 0）にしてある枠
SE_CAT = 37                    # 透と同じカテゴリ。透が足した BFE SE はそのまま使い、足りないものだけ後ろに足す
VICTIM_ROW, VICTIM_ID = 28, 28 # アイランナーM の選択ボタン（調査記録 12 §3、敵 HP 30 で最低）
PILOT_ROW = 39                 # MekaPilot のアイランナーM の行 -> 77
COIN = 150
SURVIVAL_TEMPLATE_ID = 7       # Survival の「強い機体」の行をシルファ（ID 7）から複製（調査記録 12、統合版と同じ）
IRONFILE_SURVIVAL_REPLACEMENT = 76   # アイアンファイルのザコ行はアイアンハマーに差し替え（ゲンハがザコで湧かないように）
LABEL = 'ゲンハ移植'
WAZA_NAME = '◆ゲンハ'
THUMB_ANIM_NAME = 'ゲンハ：GENHA\r'

# ------------------------------------------------------------------ 技の対応表
# BFE WAZ index (0..23, ゲンハは 1 技 1 本で Lv 無し) -> 甲の武装（テンプレート）。下書きは 調査記録 113 §1
TEMPLATE = {
    0: 0, 1: 1, 2: 2, 3: 47, 4: 10, 5: 30, 6: 16, 7: 26, 8: 33, 9: 33, 10: 73, 11: 75, 12: 105, 13: 108, 14: 105,
    15: 18, 16: 109, 22: 107,
    17: 113, 18: 130, 19: 137, 20: 121, 21: 137, 23: 144,
}
# 22 ﾜｲﾔｰﾏｲﾝ / 23 死神の手: テンプレートは 107 マインスイーパ / 144 メガマイン（線を持たない）。BFE のワイヤー（レーザー Tama 250）は
# 変換スクリプトの標準の線（STDLINE、甲 クォウトワイヤーLv3 の線、bfe2bsdx_tama.Fx.mech_laser_proj）で出す（11/25 夜）。
# 一時は 38 クォウトワイヤー / 117 ギガンテックフィールド をテンプレートにして線を出していた（527cc02）。
SKILLS = [(bi, TEMPLATE[bi], 'GENHA%02d' % bi) for bi in list(range(17)) + [22] + [17, 18, 19, 20, 21, 23]]
HIDDEN = set()
RENAME = {}
MARKER_DESC = '『BALDR FORCE EXE』のゲンハの技を移植したもの。（MOD テスト版）'   # 説明文の無い技の共通文


def equip_index(bi):
    return None                # ゲンハの技は EquipmentInfo.DAT に無い


KOU_INIT = 151
INIT_SPR_SLOT = None           # None = 最初の武装（突き）の最初の絵を使う
LOADOUT_BFE = [0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12]
LOADOUT_FC = 17                # 神・昇天跳撃

# ------------------------------------------------------------------ mek の基本値（仮。BFE の CPU 値: ゲージ 3・装甲 300・防御 2、透は 2・200・10）
MEK_BASIC = dict(mekName='ゲンハ', mekNameEnglish='GENHA', pilotNameKanji='ゲンハ', pilotNameRoma='GENHA',
                 mekDescription='『BALDR FORCE EXE』より移植したゲンハのシュミクラム。刃と突きの格闘を主体に、地雷・ワイヤーなどの搦め手を備えます。（MOD テスト版）',
                 mekType=15, baseHealth=500, permanentArmor=0, comboImpactFactor=200,
                 fightingAbility=5, shootingAbility=3, durability=3, mobility=4, physicsWeight=0,
                 walkingSpeed=4, normalDashSpeed=8, searchDashSpeed=16, boostDashSpeed=14, autoHoverHeight=0)

# ------------------------------------------------------------------ 機体を名指しする処理（ゲンハは今は無し）
HITLOCK_KEEP = ()
HITLOCK_KEEP_TURNS = set()
HITSTOP_MOVE_F1 = ()
NOKEZORI_ZERO = None
SINK_SKILLS = set()
COMBO_V3_MODULE = None         # 透の表は技名で引くので使わない（COMBOCLS だけ）

# ------------------------------------------------------------------ ボイス（調査記録 113 §3.2）
VOICE_CHAR = 6                 # BatVoice[6] 空 の後ろに足す。mek VoiceInfo.version = 6
# BFE のボイス種別（genha.dat の行）-> DiveX の状況ボイスの行（0x6091b0 の表）。空いている行は鳴らない
VOICE_ROW_OF = {4: 0, 5: 1, 6: 2, 9: 3, 1: 4, 2: 5, 7: 6}       # BFE 種別 -> 行: ダメ小 0 / ダメ大 1 / 復帰 2 / KO 3 / 回避 4 / 迎撃 5 / 戦闘開始 6
VOICE_FC_KIND = 3              # 超技使用: 必殺技の開始（ターン 0 の F0）に 100% で鳴らす（推定）
# 状況ボイスの行 10（コンボ後）: exe がダメージ段階 0..3 でセルを直接引くので 4 セル必須（空だと大ダメージのコンボ後に落ちる、調査記録 120 §7）。
# 'silent' = 無音のファイル 4 セル（BFE にコンボ後の声は無い）。声を当てるなら BFE のファイル名 4 つのリスト（段階 0..3 の順）
VOICE_ROW10 = 'silent'
VOICE_SILENT_FILE = 'GenhaSilent'

PROV_TITLE = 'ゲンハ（GENHA）'
PROV_BASIC_KOU = '甲 / 村正 / ノイ'
PROV_BASIC_EXTRA = [('M', 'mek 基本値は仮（透と同じ。BFE の CPU 値はゲージ 3・装甲 300・防御 2）')]
PROV_HEADER = ['ビルド: mods/mechs/genha/build.py（透（改善版）のパックの上に積む）。']
