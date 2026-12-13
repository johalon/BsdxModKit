#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_packs.py — 機体を順に積んでビルドし、開発パック（普段）かリリースパック（リリース時）を配置する（2026-11-27 から）。

  python tools/build_packs.py              … 普段: 同期 → 全機体を 1 回ビルド → 開発パックを out/dev/ に配置
  python tools/build_packs.py --release    … リリース: release の機体だけを 2 回ビルドして照合 → out/release/ に配置
  python tools/build_packs.py --verify     … 普段のビルドを 2 回して sha256 の一致を確かめる（区切りのとき）
  python tools/build_packs.py --port       … 移植版（原作再現）の pac も out/port/<機体>/ に置く（バグの切り分け用）
  python tools/build_packs.py --from genha … その機体から後だけビルドする（前の機体の出力がビルド用の写しにある前提）
  python tools/build_packs.py --no-copy    … 配置しない（ビルド用の写しの中だけ）
  python tools/build_packs.py --sync-only  … 同期だけ
  python tools/build_packs.py --status     … 記録（out/SHA256SUMS.txt）と、いま置いてある pac の sha256 を比べるだけ
  （--once は以前の名残。今は普段のビルドが 1 回なので何もしない）

機体: mods/mechs/<機体>/（build.py と mech_config.py）。STACK の順に積む（後の機体は、前の機体の改善版の出力の上に作る）。
  mech_config.STATUS = 'release'（リリースパックに入る）/ 'dev'（開発パックだけ）。release の機体は STACK の先頭に並べる。
  各機体の出力（ビルド用の写しの <OUT_DIR>）: 移植版 = Update3.pac、改善版 = modified/Update3.pac（ある機体だけ）。
  機体の最終パック = 改善版があれば改善版、無ければ移植版。開発パック = 最後の機体の最終パック、リリースパック = 最後の release 機体の最終パック。
移植版の pac は普段は配置しないが、sha256 は毎回出して記録と比べる（改善版だけ変えたのに移植版が CHANGED なら原作再現層に影響が出ている）。

表示は英数字だけ（PowerShell 越しでも文字化けしないように）。same = 前回の記録と同じ / CHANGED (was XXXXXXXX) = 変わった。
制作記録 などに貼る日本語の 1 行は _ws/build_logs/summary.txt（UTF-8）に書く。

PC（Windows）: <PROJECT> は git の作業ツリーで、ゲーム由来のデータを持たない。ビルドは <PROJECT>/_ws/proj（データを持つ写し）で行う。
  「同期」= git から見えるファイル（追跡中 + 未追跡で .gitignore 対象外）を _ws/proj に重ねること。
  Pillow などは <PROJECT>/_ws/s_tmp/py、SE の ogg は <PROJECT>/_ws/s_tmp/ogg（環境変数 S_TMP で場所を変えられる）。
クラウド: 作業ツリー自体がデータを持つ（_ws/proj が無い）ので、同期も配置もせず、その場でビルドして照合だけ行う。

終了コード 0 = 成功。ビルドの失敗、2 回の sha256 の不一致、置いてある pac が記録と違う（他の作業が書き換えた）ときは 0 以外。
"""
import os, sys, subprocess, hashlib, shutil, zipfile, time, functools, importlib.util

print = functools.partial(print, flush=True)     # 途中経過をすぐ出す（パイプ越しでも見えるように）

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace('\\', '/')
WS = R + '/_ws/proj'
PC = os.path.isdir(WS)                   # True: PC（写しでビルド） / False: 作業ツリーでそのままビルド
B = WS if PC else R                      # ビルドする場所
S_TMP = (os.environ.get('S_TMP') or R + '/_ws/s_tmp').replace('\\', '/')
MECHS = 'mods/mechs'
STACK = ['tooru', 'genha']               # 積む順（2026-11-25 ゲンハ、調査記録 113: 透の改善版の出力の上に積む）
JA = {'tooru': '透', 'genha': 'ゲンハ'}  # summary.txt 用の表示名
SUMS = 'out/SHA256SUMS.txt'              # sha256 の記録（git に入れる。pac 自体は入れない）
PLACE_DEV, PLACE_REL = 'out/dev/Update3.pac', 'out/release/Update3.pac'
LOCK = 'work/BUILD.lock'
LOCK_STALE = 30 * 60                     # これより古いロックは消してよい（制作記録）
LOGDIR = (R + '/_ws/build_logs') if PC else (B + '/work/build_logs')


def cfg(m):
    p = '%s/%s/%s/mech_config.py' % (R, MECHS, m)
    spec = importlib.util.spec_from_file_location('mech_config_' + m, p)
    c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
    return c


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest().upper()


def read_sums():
    d = {}
    if os.path.isfile(R + '/' + SUMS):
        for l in open(R + '/' + SUMS, encoding='utf-8'):
            if l.strip() and not l.startswith('#'):
                h, p = l.split(None, 1)
                d[p.strip()] = h
    return d


def sync():
    """git から見えるファイルを _ws/proj に重ねる（消したファイルは _ws/proj からも消す）。"""
    out = subprocess.run(['git', '-c', 'core.quotepath=false', 'ls-files', '-co', '--exclude-standard', '-z'], cwd=R,
                         capture_output=True, check=True).stdout.decode('utf-8')
    files = [f for f in out.split('\0') if f]
    n = 0
    for f in files:
        s, d = R + '/' + f, WS + '/' + f
        if not os.path.isfile(s):
            continue                     # 作業ツリーで消してあるファイル
        if os.path.isfile(d) and os.path.getsize(s) == os.path.getsize(d) and open(s, 'rb').read() == open(d, 'rb').read():
            continue
        os.makedirs(os.path.dirname(d), exist_ok=True)
        shutil.copyfile(s, d); n += 1
    # 前回の同期で入れて、今回 git から見えなくなったファイルを消す（消したツールが import され続けるのを防ぐ）
    man = WS + '/.synced_files.txt'
    old = set(open(man, encoding='utf-8').read().split('\n')) if os.path.isfile(man) else set()
    gone = [f for f in old - set(files) if f and os.path.isfile(WS + '/' + f) and not os.path.isfile(R + '/' + f)]
    for f in gone:
        os.remove(WS + '/' + f)
    open(man, 'w', encoding='utf-8', newline='\n').write('\n'.join(sorted(files)))
    # Java 17 で読めるように、同梱 jar の class 版数を 61 に下げる（1 回当てれば以後は何もしない）
    jar = WS + '/tools/libs/hutool-core-json-5.8.17-src-build.jar'
    if os.path.isfile(jar):
        with zipfile.ZipFile(jar) as a:
            newer = any(i.filename.endswith('.class') and a.read(i)[7] > 61 for i in a.infolist())
        if newer:
            with zipfile.ZipFile(jar) as a, zipfile.ZipFile(jar + '.new', 'w', zipfile.ZIP_DEFLATED) as b:
                for i in a.infolist():
                    d = a.read(i)
                    if i.filename.endswith('.class') and d[7] > 61:
                        d = d[:7] + bytes([61]) + d[8:]
                    b.writestr(i, d)
            os.replace(jar + '.new', jar)
    print('sync: %d files updated, %d removed -> %s' % (n, len(gone), WS))


def build(m, tag):
    env = dict(os.environ, PYTHONUTF8='1')
    env.setdefault('BSDX_ART_DIR', R + '/art/select')   # 選択画面の絵（git に入れない。tools/select_art.py、調査記録 123）
    if PC:
        env['PYTHONPATH'] = S_TMP + '/py' + (os.pathsep + env['PYTHONPATH'] if env.get('PYTHONPATH') else '')
        if os.path.isdir(S_TMP + '/ogg'):     # PC は以前に作った ogg を使う（ffmpeg の版でバイトが変わるのを避ける）
            env['OGG_CACHE'] = S_TMP + '/ogg'
    os.makedirs(LOGDIR, exist_ok=True)
    log = '%s/%s.log' % (LOGDIR, tag)
    t = time.time()
    with open(log, 'w', encoding='utf-8') as f:
        r = subprocess.run([sys.executable, '%s/%s/build.py' % (MECHS, m)], cwd=B, env=env, stdout=f, stderr=subprocess.STDOUT)
    print('build %-16s %s  %.0fs  log: %s' % (tag, 'ok' if r.returncode == 0 else 'FAILED', time.time() - t, log))
    if r.returncode != 0:
        print(''.join(open(log, encoding='utf-8', errors='replace').readlines()[-25:]))
        sys.exit(1)


def artifacts(m, c, since):
    """この機体のビルドが出した pac: [('<機体>/port', path), ('<機体>/modified', path)]（改善版は出した機体だけ）"""
    o = B + '/' + c.OUT_DIR
    a = [(m + '/port', o + '/Update3.pac')]
    mp = o + '/modified/Update3.pac'
    if os.path.isfile(mp) and os.path.getmtime(mp) >= since - 1:
        a.append((m + '/modified', mp))
    assert os.path.isfile(a[0][1]) and os.path.getmtime(a[0][1]) >= since - 1, 'no fresh pac: ' + a[0][1]
    return a


def status():
    rec = read_sums(); bad = 0
    for p in sorted(k for k in rec if k.startswith('out/')):
        cur = sha(R + '/' + p) if os.path.isfile(R + '/' + p) else None
        ok = cur is not None and rec.get(p) == cur
        bad += not ok
        print('%-28s %s  %s' % (p, (cur or '(none)')[:8], '= recorded' if ok else 'DIFFERS from recorded %s' % rec[p][:8]))
    return bad


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    a = sys.argv[1:]
    frm = None
    if '--from' in a:
        i = a.index('--from'); frm = a[i + 1] if i + 1 < len(a) else ''; del a[i:i + 2]
        if frm not in STACK:
            sys.exit('--from: 機体は %s のどれか' % ' / '.join(STACK))
    unknown = [x for x in a if x not in ('--once', '--no-copy', '--sync-only', '--status', '--force', '--release', '--verify', '--port')]
    if unknown:
        sys.exit('unknown option: %s\n%s' % (' '.join(unknown), __doc__))
    if '--status' in a:
        sys.exit(1 if status() else 0)
    release = '--release' in a
    C = {m: cfg(m) for m in STACK}
    rel = [m for m in STACK if C[m].STATUS == 'release']
    assert rel == STACK[:len(rel)], 'release の機体は STACK の先頭に並べる: %s' % STACK
    if release and not rel:
        sys.exit('release の機体がありません（mech_config.STATUS）')
    run = rel if release else list(STACK)
    if frm:
        run = run[run.index(frm):] if frm in run else sys.exit('--from %s: この実行ではビルドしない機体です' % frm)
    lock = B + '/' + LOCK
    if os.path.isfile(lock):
        age = time.time() - os.path.getmtime(lock)
        if age < LOCK_STALE and '--force' not in a:
            sys.exit('LOCKED: BUILD.lock があります（%d 分前。他の作業がビルド中かもしれません）。待つか、--force を付けてください。' % (age // 60))
        os.remove(lock)
    if PC:
        sync()
    if '--sync-only' in a:
        return
    os.makedirs(os.path.dirname(lock), exist_ok=True)
    open(lock, 'w').write('build_packs.py %s\n' % time.strftime('%Y-%m-%d %H:%M:%S'))
    try:
        runs = 2 if (release or '--verify' in a) else 1
        res = []
        for i in range(runs):
            got = []
            for m in run:
                t0 = time.time()
                build(m, 'build_%d_%s' % (i + 1, m))
                got += artifacts(m, C[m], t0)
            res.append([(k, p, sha(p)) for k, p in got])
        if runs == 2 and [x[2] for x in res[0]] != [x[2] for x in res[1]]:
            for (k, _, h0), (_, _, h1) in zip(res[0], res[1]):
                if h0 != h1:
                    print('MISMATCH %s: %s / %s' % (k, h0[:8], h1[:8]))
            sys.exit('NONDETERMINISTIC: 2 回のビルドで sha256 が一致しません（決定的でない変更が入っています）。配置しません。')
    finally:
        if os.path.isfile(lock):
            os.remove(lock)
    new = res[-1]; H = {k: h for k, _, h in new}; P_ = {k: p for k, p, _ in new}; rec = read_sums()
    final = lambda m: (m + '/modified') if (m + '/modified') in H else (m + '/port')
    top = final(run[-1])
    place = [(PLACE_REL if release else PLACE_DEV, top)]
    if '--port' in a:
        place += [('out/port/%s/Update3.pac' % m, m + '/port') for m in run]
    if PC and '--no-copy' not in a:
        # 置いてある pac が記録と違う = 他の作業が置き換えた。黙って上書きしない
        moved = [d for d, _ in place if os.path.isfile(R + '/' + d) and rec.get(d) and sha(R + '/' + d) != rec[d]]
        if moved and '--force' not in a:
            sys.exit('PLACED-PAC-CHANGED: 置いてある pac が SHA256SUMS.txt の記録と違います（他の作業が置き換えた可能性）: %s\n確認のうえ --force で上書き。'
                     % ', '.join(moved))
        for d, k in place:
            os.makedirs(os.path.dirname(R + '/' + d), exist_ok=True)
            shutil.copyfile(P_[k], R + '/' + d)
            assert sha(R + '/' + d) == H[k], 'copy verify failed: ' + d
        for m in run:                    # 自動生成ファイル（notes の表・report）を作業ツリーに戻す
            c = C[m]
            for g in [getattr(c, n, None) for n in ('NOTES_PROVENANCE', 'NOTES_BALANCE', 'NOTES_TWEAKS')] + \
                     [c.WORK_DIR + '/report.txt', c.WORK_DIR + '/balance_table.md']:
                if g and os.path.isfile(B + '/' + g):
                    os.makedirs(os.path.dirname(R + '/' + g), exist_ok=True)
                    shutil.copyfile(B + '/' + g, R + '/' + g)
        out = dict(rec); out.update(H); out.update({d: H[k] for d, k in place})
        os.makedirs(os.path.dirname(R + '/' + SUMS), exist_ok=True)
        with open(R + '/' + SUMS, 'w', encoding='utf-8', newline='\n') as f:
            f.write('# sha256 の記録（tools/build_packs.py が書く。pac 自体は git に入れない）\n'
                    '# <機体>/port・<機体>/modified = 最後にビルドした出力（移植版は普段は配置しない）。out/... = 配置した pac\n')
            for k in [m + s for m in STACK for s in ('/port', '/modified')] + sorted(x for x in out if x.startswith('out/')):
                if k in out:
                    f.write('%s  %s\n' % (out[k], k))
        print('placed: %s -> %s' % (', '.join(d for d, _ in place), R))
    print()
    for k, _, h in new:
        old = rec.get(k)
        print('%-18s %s  %s' % (k, h[:8], 'same' if old == h else 'CHANGED (was %s)' % (old or 'none')[:8]))
    print('%-18s %s  = %s' % ('release pac' if release else 'dev pac', H[top][:8], top))
    # 制作記録 に貼る 1 行（UTF-8）
    same = lambda k: '（不変）' if rec.get(k) == H[k] else ''
    parts = []
    for m in run:
        s = '%s 移植版 %s%s' % (JA.get(m, m), H[m + '/port'][:8], same(m + '/port'))
        if m + '/modified' in H:
            s += ' / 改善版 %s%s' % (H[m + '/modified'][:8], same(m + '/modified'))
        parts.append(s)
    line = '%s → %sパック %s（%s）' % ('、'.join(parts), 'リリース' if release else '開発', H[top][:8],
                                   '2 回ビルド一致' if runs == 2 else '1 回ビルド')
    os.makedirs(LOGDIR, exist_ok=True)
    open(LOGDIR + '/summary.txt', 'w', encoding='utf-8', newline='\n').write(line + '\n')
    print('\nsummary line (UTF-8): %s' % (LOGDIR + '/summary.txt'))

if __name__ == '__main__':
    main()
