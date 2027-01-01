"""program_modules: map of the source code.  Box areas and arrow numbers are counted from src/*.f90 when the figure is drawn."""
import re
from _overview import *

SRC = os.path.join(REPO, 'src')
# process families: key -> (colour, prefixes of the module names)
FAMILIES = [('flow', BLUE, ('m_swflow', 'm_ffactor', 'm_vegdrag')), ('ground', BLUE, ('m_gwflow',)), ('unit', BLUE, ('m_vzflow', 'm_sfm', 'm_zonerunoff', 'm_paddy')),
            ('bound', BLUE, ('m_boundary', 'm_tide')), ('wave', BLUE, ('m_wavefield',)), ('rain', BLUE, ('m_precip', 'm_intercept', 'm_meteo', 'm_snow', 'm_swi', 'm_evap')),
            ('ice', BLUE, ('m_glacier', 'm_flow8')), ('sed', ORANGE, ('m_geomorph', 'm_sedform', 'm_secflow', 'm_lavaflow', 'm_bedmotion')),
            ('salt', TEAL, ('m_saltwater',)), ('wq', TEAL, ('m_wq',)), ('float', MAGENTA, ('m_driftwood', 'm_vegloss', 'm_bldgdebris', 'm_drifters'))]
LAYERS = {'run': ('main', 'm_main', 'm_nest'), 'par': ('m_parallel',), 'base': ('m_fileio', 'm_restart', 'm_nmlfile', 'm_geotiff', 'm_georef', 'm_util', 'm_sysdep_util'),
          'shared': ('m_sysparam', 'm_geoinfo', 'm_state', 'm_record', 'm_output', 'user_')}


def family(name):
    for key, _, pre in FAMILIES:
        if any(name == p or name.startswith(p + '_') for p in pre):
            return key
    return None


def layer(name):
    for key, pre in LAYERS.items():
        if any(name == p or name.startswith(p + '_') or (p.endswith('_') and name.startswith(p)) for p in pre):
            return key
    if name.startswith('list_'):
        return 'list'
    if family(name) is None:
        raise SystemExit(f'fig_program_modules: {name} has no layer; add it to FAMILIES or LAYERS')
    return 'proc'


def count():
    """lines of every file, and the number of (file, used module) pairs between the layers"""
    lines, uses = {}, {}
    for path in sorted(glob.glob(os.path.join(SRC, '*.f90'))):
        name = os.path.basename(path)[:-4]
        with open(path, encoding='utf-8') as f:
            src = f.read()
        lines[name] = src.count('\n')
        code = '\n'.join(s.split('!')[0] for s in src.split('\n'))
        uses[name] = {u.lower() for u in re.findall(r'^\s*use\s+(\w+)', code, re.M | re.I)}
    pairs = {}
    for name, us in uses.items():
        if name == 'm_parallel_mpi':
            continue                                   # same module name as m_parallel_serial
        for u in us:
            if u == 'm_parallel' or u in lines:
                k = (layer(name), layer(u))
                pairs[k] = pairs.get(k, 0) + 1
    return lines, pairs


def squarify(items, x, y, w, h):
    """treemap: items = [(key, size)], areas proportional to size, near-square boxes -> {key: (x, y, w, h)}"""
    out = {}
    items = sorted(items, key=lambda a: -a[1])
    k = w * h / sum(s for _, s in items)
    items = [(key, s * k) for key, s in items]
    while items:
        side = min(w, h)
        row, best = [], None
        for n in range(1, len(items) + 1):
            s = sum(a for _, a in items[:n])
            worst = max(max(side * side * a / s / s, s * s / side / side / a) for _, a in items[:n])
            if best is not None and worst > best:
                break
            row, best = items[:n], worst
        s = sum(a for _, a in row)
        t = s / side
        p = 0.0
        for key, a in row:
            q = a / t
            out[key] = (x, y + p, t, q) if w >= h else (x + p, y, q, t)
            p += q
        if w >= h:
            x, w = x + t, w - t
        else:
            y, h = y + t, h - t
        items = items[len(row):]
    return out


T = {'ja': {
    'title': 'ソースコードの地図: 過程のモジュールが、全体のおよそ 4 分の 3 を占める',
    'sub': '四角の面積は、行数に比例(コメントと空行を含む)。中の白い線は、ファイルの境目。矢印は「使う」向きで、数字は、使うと宣言した組の数。',
    'l': ['進行役', '過程', '共有する\n情報', '土台'],
    'fam': {'flow': ('地表の流れ', 'swflow'), 'ground': ('地下水', 'gwflow'), 'unit': ('斜面の区画、水田', 'vzflow, sfm, paddy'), 'bound': ('境界、構造物、潮位', 'boundary, tide'),
            'wave': ('海岸の波', 'wavefield'), 'rain': ('雨、遮断、雪、蒸発散', 'precip, snow, evap …'), 'ice': ('氷河', 'glacier'), 'sed': ('土砂と地形、溶岩、地盤の変位', 'geomorph, lavaflow, bedmotion'),
            'salt': ('塩水', 'saltwater'), 'wq': ('水質', 'wq'), 'float': ('流木、瓦礫、漂流物', 'driftwood …')},
    'run': ('準備、くり返し、片づけ', 'main, m_main, m_nest'), 'shared': ('設定、地形、状態、計測と出力', 'sysparam, geoinfo, state, record, output, user_*'),
    'list': ('設定の読み込み', 'list_* ({} ファイル)'), 'base': ('ファイル、保存と再開、設定の検査、補助の手続き', 'fileio, geotiff, restart, nmlfile, util …'),
    'par': ('分担', 'parallel'), 'n': '{:,} 行', 'key': '1,000 行', 'self': '過程どうし\n{}', 'up': '逆向き {}', 'tot': '全部で {} ファイル、{:,} 行'},
  'en': {
    'title': 'Map of the source code: about three quarters of it are process modules',
    'sub': 'Area = number of lines (comments and blank lines included); white lines separate files. Arrow = "uses", with the number of such pairs.',
    'l': ['driver', 'process', 'shared', 'base'],
    'fam': {'flow': ('surface flow', 'swflow'), 'ground': ('groundwater', 'gwflow'), 'unit': ('hillslope units, paddies', 'vzflow, sfm, paddy'), 'bound': ('boundaries, structures, tide', 'boundary, tide'),
            'wave': ('coastal waves', 'wavefield'), 'rain': ('rain, snow, evaporation', 'precip, snow, evap …'), 'ice': ('glaciers', 'glacier'), 'sed': ('sediment, lava, displacement', 'geomorph, lavaflow, bedmotion'),
            'salt': ('salt water', 'saltwater'), 'wq': ('water quality', 'wq'), 'float': ('driftwood, debris', 'driftwood …')},
    'run': ('start, time loop, end', 'main, m_main, m_nest'), 'shared': ('settings, terrain, state, output', 'sysparam, geoinfo, state, record, output, user_*'),
    'list': ('reading of settings', 'list_* ({} files)'), 'base': ('files, restart, checks of settings, utilities', 'fileio, geotiff, restart, nmlfile, util …'),
    'par': ('parallel', 'parallel'), 'n': '{:,} lines', 'key': '1,000 lines', 'self': 'among\nprocesses\n{}', 'up': 'upward: {}', 'tot': '{} files, {:,} lines in total'}}


def build(lang):
    t = T[lang]
    lines, pairs = count()
    size = {}
    for n, c in lines.items():
        size.setdefault(layer(n), {})[n] = c
    tot = {k: sum(v.values()) for k, v in size.items()}
    dy = -96 if PAPER else 0
    X0, X1 = 168, 1362
    WP = X1 - X0
    HP = 440
    k = WP * HP / tot['proc']                         # px^2 per line, the same for every layer
    hr, hs, hb, gap = 62, 86, 64, 84
    y_run = 136 + dy
    y_proc = y_run + hr + gap
    y_sh = y_proc + HP + gap
    y_base = y_sh + hs + gap
    fig, ax = canvas(y_base + hb + 92, W)
    title(ax, t['title'], t['sub'])
    for y, h, s in ((y_run, hr, t['l'][0]), (y_proc, HP, t['l'][1]), (y_sh, hs, t['l'][2]), (y_base, hb, t['l'][3])):
        text(ax, 36, y + h / 2, s, 10.5, va='center', weight='bold')
        line(ax, [(148, y + 3), (148, y + h - 3)], GRID, 2.0)

    def block(x, y, w, h, files, face, edge=WHITE):
        for (bx, by, bw, bh) in squarify(list(files.items()), x, y, w, h).values():
            rect(ax, bx, by, bw, bh, face, edge, lw=1.1, z=3)

    # driver
    w = tot['run'] * k / hr
    block(X0, y_run, w, hr, size['run'], PANEL)
    rect(ax, X0, y_run, w, hr, 'none', INK, lw=1.2, z=5)
    text(ax, X0 + 14, y_run + 9, t['run'][0], 9.2, weight='bold')
    text(ax, X0 + 14, y_run + 35, t['run'][1], 8.0, color=MUTED)
    text(ax, X0 + w + 16, y_run + hr / 2, t['n'].format(tot['run']), 8.6, color=MUTED, va='center')
    # processes: colour groups, then families, then files
    fam = {}
    for n, c in size['proc'].items():
        fam.setdefault(family(n), {})[n] = c
    col = {key: c for key, c, _ in FAMILIES}
    groups = {}
    for key, files in fam.items():
        groups.setdefault(col[key], []).append((key, sum(files.values())))
    gbox = squarify([(c, sum(s for _, s in v)) for c, v in groups.items()], X0, y_proc, WP, HP)
    for c, v in groups.items():
        for key, (x, y, w, h) in squarify(v, *gbox[c]).items():
            block(x, y, w, h, fam[key], TINT[c])
            rect(ax, x + 1, y + 1, w - 2, h - 2, 'none', c, lw=1.3, z=5)
            a, b = t['fam'][key]
            s = sum(fam[key].values())
            big = w * h > 90000
            sa, sb = (11.5, 8.8) if big else (8.8, 7.8)
            a = kwrap_to(ax, a, w - 20, sa)
            la = a.count('\n') + 1
            text(ax, x + 11, y + 9, a, sa, weight='bold')
            yy = y + 9 + la * sa * 2.65 + 2
            if h > la * 26 + 44:
                text(ax, x + 11, yy, b if width(ax, b, sb) < w - 18 else b.split(',')[0] + (' …' if ',' in b else ''), sb, color=c)
                yy += sb * 2.65 + 1
            if h > la * 26 + 58:
                text(ax, x + 11, yy, t['n'].format(s), sb, color=MUTED)
    # shared information
    ws, wl = tot['shared'] * k / hs, tot['list'] * k / hs
    for x, w, key, face, edge in ((X0, ws, 'shared', TINT[BLUE], BLUE), (X1 - wl, wl, 'list', PANEL, GRID)):
        block(x, y_sh, w, hs, size[key], face)
        rect(ax, x, y_sh, w, hs, 'none', edge, lw=1.3, z=5)
        text(ax, x + 14, y_sh + 9, t[key][0], 9.2, weight='bold')
        text(ax, x + 14, y_sh + 35, t[key][1].format(len(size['list'])), 8.0, color=MUTED)
        text(ax, x + 14, y_sh + 59, t['n'].format(tot[key]), 8.0, color=MUTED)
    # base
    wb, wp = tot['base'] * k / hb, tot['par'] * k / hb
    xb = X0 + wp + 26
    for x, w, key in ((X0, wp, 'par'), (xb, wb, 'base')):
        block(x, y_base, w, hb, size[key], PANEL)
        rect(ax, x, y_base, w, hb, 'none', GRID, lw=1.3, z=5)
        text(ax, x + 12, y_base + 9, t[key][0], 9.2, weight='bold')
        text(ax, x + 12, y_base + 35, t[key][1] if key == 'base' else t['n'].format(tot[key]), 8.0, color=MUTED)
    text(ax, xb + wb + 16, y_base + hb / 2, t['n'].format(tot['base']), 8.6, color=MUTED, va='center')

    # arrows
    def num(*ks):
        return sum(pairs.get(q, 0) for q in ks)

    def down(x, y0, y1, n, color=INK):
        ax.add_patch(FancyArrowPatch((x, y0 + 4), (x, y1 - 4), arrowstyle='-|>', mutation_scale=14, color=color, lw=0.9 + n / 45, shrinkA=0, shrinkB=0, zorder=10))
        text(ax, x + 14, (y0 + y1) / 2, str(n), 9.6, va='center', weight='bold')
    down(X0 + 170, y_run + hr, y_proc, num(('run', 'proc')))
    down(X0 + ws / 2, y_proc + HP, y_sh, num(('proc', 'shared')))
    down(X1 - wl / 2, y_proc + HP, y_sh, num(('proc', 'list')))
    ym = y_sh + hs
    down(X0 + 260, ym, y_base, num(('shared', 'base'), ('shared', 'par')))
    xl = X1 - wl + 90
    arrow(ax, [(xl, ym + 4), (xl, ym + 42), (xb + wb - 60, ym + 42), (xb + wb - 60, y_base - 4)], INK, 0.9 + num(('list', 'base'), ('list', 'par')) / 45, size=12)
    text(ax, xl + 12, ym + 30, str(num(('list', 'base'), ('list', 'par'))), 9.6, va='center', weight='bold')
    for y, a, b, n in ((y_sh + hs * 0.36, X1 - wl - 3, X0 + ws + 4, num(('list', 'shared'))), (y_sh + hs * 0.80, X0 + ws + 3, X1 - wl - 4, num(('shared', 'list')))):
        arrow(ax, [(a, y), (b, y)], INK, 0.9 + n / 45, size=12)
        text(ax, (X1 - wl + X0 + ws) / 2, y - 15, str(n), 9.2, ha='center', va='center', weight='bold')
    # arrows that pass a layer run in the right margin
    xr = X1 + 26
    n = num(('proc', 'base'), ('proc', 'par'))
    arrow(ax, [(X1 + 2, y_proc + HP - 60), (xr + 18, y_proc + HP - 60), (xr + 18, y_base + 44), (xb + wb + 130, y_base + 44)], INK, 0.9 + n / 45, size=14)
    text(ax, xr + 32, y_sh + hs / 2, str(n), 9.6, va='center', weight='bold')
    n = num(('proc', 'proc'))
    arrow(ax, curve((X1 + 2, y_proc + 90), [('C', (X1 + 74, y_proc + 80), (X1 + 74, y_proc + 190), (X1 + 6, y_proc + 180))]), INK, 0.9 + n / 45, size=14)
    text(ax, X1 + 20, y_proc + 206, t['self'].format(n), 8.8)
    n = num(('run', 'shared'), ('run', 'base'), ('run', 'par'), ('run', 'list'))
    # upward use: the two exceptions
    n = num(('shared', 'proc'))
    xu = X0 + ws / 2 - 96
    ax.add_patch(FancyArrowPatch((xu, y_sh - 4), (xu, y_proc + HP + 4), arrowstyle='-|>', mutation_scale=12, color=INK, lw=1.3, ls=(0, (4, 3)), shrinkA=0, shrinkB=0, zorder=10))
    text(ax, xu - 12, (y_proc + HP + y_sh) / 2, t['up'].format(n), 8.8, ha='right', va='center')
    # scale and total
    q = (1000 * k) ** 0.5
    yk = y_base + hb + 24
    rect(ax, X0, yk, q * 1.6, q / 1.6, PANEL, MUTED, lw=1.0, z=4)
    text(ax, X0 + q * 1.6 + 14, yk + q / 3.2, '= ' + t['key'], 8.8, va='center')
    text(ax, X1, yk + q / 3.2, t['tot'].format(len(lines), sum(lines.values())), 8.8, color=MUTED, ha='right', va='center')
    return fig


def kwrap_to(ax, s, w, size):
    """break a label at 、 or a space when it is wider than w"""
    if width(ax, s, size, 'bold') <= w:
        return s
    sep = '、' if '、' in s else ' '
    parts, rows = s.split(sep), ['']
    for i, p in enumerate(parts):
        p = p + (sep if i < len(parts) - 1 else '')
        if rows[-1] and width(ax, rows[-1] + p.rstrip(), size, 'bold') > w:
            rows.append('')
        rows[-1] += p
    return '\n'.join(r.rstrip() for r in rows)


def draw(lang):
    return render(build, 'program_modules', lang)
