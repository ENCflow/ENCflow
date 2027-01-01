"""overview_range: size of the area and time span of every example.

Both are read from the settings files of examples/; the field and the kind of comparison are read from docs/validation.md.
An example that is missing from the tables below stops the script, so that the figure keeps up with the list of examples.
"""
import re
from _overview import *

UNIT = {'d': 86400, 'day': 86400, 'h': 3600, 'hour': 3600, 'm': 60, 'min': 60, 's': 1, 'sec': 1}
# (longer side in m, simulated time in s) of the examples whose settings files or geometry are written by their scripts
MANUAL = {'paddy_basin': (10200., 48 * 3600.), 'detention_infiltration': (6000., 36 * 3600.), 'retention_basin': (12000., 60 * 3600.),
          'stratovolcano': (5000., 1.0e8), 'coarse_channel': (8000., 8 * 3600.), 'breach_forest': (4.84, 30.), 'canal_tracer': (5808., 13200.),
          'culvert_flume': (9.652, 4800.), 'dambreak_bend': (6.85, 16.), 'embankment_flume': (35.4, 160.), 'floodplain_forest': (190., 1200.),
          'joganji_flume': (114.3, 14400.), 'lava_lab': (0.93, 800.), 'missouri_dye': (10864., 10800.), 'street_washoff': (5.8, 420.),
          'toce_urban': (7.3, 60.), 'tsunami_harbor': (31.1, 240.), 'tsunami_mangrove': (27.65, 60.), 'tsunami_meander': (17.82, 6.5),
          'woodjam_flume': (0.7, 20.)}
# period (years) represented by every example that accelerates landform changes (morfac, gl_morfac) or compresses time: from the
# README of the example, or the simulated time of the settings file that is plotted times morfac
DAY = 1 / 365.2422
CAL = {'karst': 1500., 'tower_karst': 985626., 'glacier_valley': 6000., 'irrigation_salt': 30., 'terminal_lake': 25., 'reservoir_sediment': 20.,
       'stone_forest': 19713., 'sediment_bypass': 5., 'mountain_valley': 3.0e5, 'coastal_salinity_recovery': 20., 'breach_mississippi': 42 * DAY,
       'badland': 18000 * 500 / 86400 * DAY, 'badland_round': 86400 * 500 / 86400 * DAY, 'badland_storm': 90000 * 50 / 86400 * DAY,
       'mesa': 345600 * 500 / 86400 * DAY, 'delta': 54000 * 100 / 86400 * DAY, 'meander': 14400 * 50 / 86400 * DAY,
       'meander_cutoff': 10800 * 10 / 86400 * DAY, 'bedrock_cover': 6000 * 10 / 86400 * DAY}
# sections of docs/validation.md -> what is computed (W water, S sediment, land, ice and lava, F floating matter, C dissolved matter)
SECTION = {1: 'W', 2: 'W', 3: 'W', 4: 'W', 5: 'W', 6: 'W', 7: 'S', 8: 'S', 9: 'F', 10: 'C', 11: 'S', 12: 'W'}


def strip(path):
    with open(path, encoding='utf-8') as f:
        return '\n'.join(s.split('!')[0] for s in f.read().splitlines())


def value(txt, key):
    m = re.search(r'(?im)(?:^|[,\s])' + key + r'\s*=\s*([-+0-9.eEdD]+)', txt)
    return float(re.sub('[dD]', 'e', m.group(1))) if m else None


def seconds(txt, key):
    m = re.search(r'(?im)^\s*' + key + r'_c\s*=\s*["\']\s*([-+0-9.eE]+)\s*([a-z]+)', txt)
    return float(m.group(1)) * UNIT[m.group(2)] if m else value(txt, key)


def classes():
    """example -> (field, M compared with measurements, T with theory, N with neither), from the tables and lists"""
    sec, kind, out = None, None, {}
    with open(os.path.join(REPO, 'docs', 'validation.md'), encoding='utf-8') as f:
        for s in f:
            if s.startswith('## '):
                m = re.match(r'## (\d+)\.', s)
                sec, kind = (int(m.group(1)) if m else None), None
            elif s.startswith('### '):
                kind = 'M' if '実験' in s else 'T' if '解析解' in s else 'N'
            elif sec and kind and s.startswith(('|', '- ')):
                for c in re.findall(r'examples/([a-z0-9_]+)', s):
                    f0, k0 = out.get(c, (SECTION[sec], 'N'))
                    out[c] = (f0, min(k0, kind, key='MTN'.index))
    return out


def collect():
    """[(example, longer side in m, simulated time in s, field, comparison)]; param.txt, or else the longest run"""
    rows = []
    for c, kinds in sorted(classes().items()):
        d = os.path.join(REPO, 'examples', c)
        best = (None, *MANUAL[c]) if c in MANUAL else None
        for p in [] if best else sorted(glob.glob(d + '/**/param*.txt', recursive=True)):
            if f'{os.sep}en{os.sep}' in p:
                continue
            txt = strip(p)
            m = re.search(r"(?im)^\s*fn_geoinfo\s*=\s*'([^'-][^']*)'", txt)
            g = os.path.join(os.path.dirname(p), m.group(1)) if m else ''
            txt += '\n' + (strip(g) if os.path.isfile(g) else '')
            nx, ny, dx, dy, lx, ly = (value(txt, k) for k in ('nx', 'ny', 'dx', 'dy', 'lx', 'ly'))
            tt = seconds(txt, 'tt')
            side = max(lx or (nx or 0) * (dx or 0), ly or (ny or 1) * (dy or dx or 0))
            key = (os.path.basename(p) == 'param.txt', tt)
            if side and tt and (best is None or key > best[0]):
                best = (key, side, tt - (seconds(txt, 't0') or 0))
        if best is None:
            raise SystemExit(f'fig_overview_range: no size or time found for examples/{c}; add it to MANUAL')
        rows.append((c,) + best[1:] + kinds)
    return rows


K = {'W': BLUE, 'S': ORANGE, 'C': TEAL, 'F': MAGENTA}
YR = 365.2422 * 86400
T = {'ja': {
    'title': '1 m の模型実験から 300 km の津波まで、数秒から数十年まで',
    'sub': '点 1 つが例題 1 つ。横軸は計算領域の長い辺、縦軸は計算した時間(どちらも対数)。',
    'x': '計算領域の長い辺', 'y': '計算した時間',
    'xt': {1: '1 m', 10: '10 m', 100: '100 m', 1e3: '1 km', 1e4: '10 km', 1e5: '100 km'},
    'yt': {1: '1 秒', 60: '1 分', 3600: '1 時間', 86400: '1 日', 30.44 * 86400: '1 か月', YR: '1 年', 100 * YR: '100 年', 1e4 * YR: '1 万年', 1e6 * YR: '100 万年'},
    'kinds': [('W', '水'), ('S', '土砂・地形・溶岩・氷'), ('C', '溶けた物質'), ('F', '流れる物')],
    'm': '実験・観測と比べた例題', 'n': '比べる計測のない例題(理論との比較、仮想の条件の数値実験)',
    'a': '矢印: 地形や塩分の変化を早送りした計算が表す期間',
    'lab': {'dambreak_bend': 'ダム破壊流の実験', 'okushiri_tsunami': '奥尻島の津波', 'teton_dam': 'ティートンダムの決壊',
            'delaware_tide': 'デラウェア川の潮汐', 'freshlens_island': '島の淡水レンズ', 'debris_dam': '天然ダムの決壊', 'chichibu_flood': '山地流域の洪水',
            'snowpack_snotel': '積雪', 'glacier_valley': '氷河が削る谷', 'stone_forest': '石林', 'mountain_valley': '隆起する山の谷', 'tower_karst': '塔カルスト',
            'street_washoff': '街路の洗い出し', 'tsunami_debris': '漂う箱', 'missouri_dye': '川の染料', 'lava_lab': '溶岩の模型実験', 'irrigation_salt': '灌漑地の塩分',
            'shield_volcano': '楯状火山'}},
  'en': {
    'title': 'From 1 m laboratory models to tsunamis over 300 km, from seconds to decades',
    'sub': 'Each marker is one example. Horizontal: longer side of the domain. Vertical: simulated time (both logarithmic).',
    'x': 'longer side of the domain', 'y': 'simulated time',
    'xt': {1: '1 m', 10: '10 m', 100: '100 m', 1e3: '1 km', 1e4: '10 km', 1e5: '100 km'},
    'yt': {1: '1 s', 60: '1 min', 3600: '1 h', 86400: '1 day', 30.44 * 86400: '1 month', YR: '1 yr', 100 * YR: '100 yr', 1e4 * YR: '10,000 yr', 1e6 * YR: '1 million yr'},
    'kinds': [('W', 'water'), ('S', 'sediment, landform, lava, ice'), ('C', 'solutes'), ('F', 'floating objects')],
    'm': 'compared with measurements', 'n': 'no measurements to compare with (theory, or numerical experiments)',
    'a': 'arrows: period represented by runs that accelerate landform or salt changes',
    'lab': {'dambreak_bend': 'dam-break flume', 'okushiri_tsunami': 'Okushiri tsunami', 'teton_dam': 'Teton Dam failure',
            'delaware_tide': 'Delaware River tide', 'freshlens_island': 'freshwater lens', 'debris_dam': 'landslide dam', 'chichibu_flood': 'mountain flood',
            'snowpack_snotel': 'snowpack', 'glacier_valley': 'glacial valley', 'stone_forest': 'stone forest', 'mountain_valley': 'uplifting mountain valley', 'tower_karst': 'tower karst',
            'street_washoff': 'street wash-off', 'tsunami_debris': 'drifting boxes', 'missouri_dye': 'dye in a river', 'lava_lab': 'lava in the laboratory', 'irrigation_salt': 'irrigation salt',
            'shield_volcano': 'shield volcano'}}}
# label offset in points and alignment
OFF = {'dambreak_bend': (-2, -7, 'right', 'top'), 'okushiri_tsunami': (0, 9, 'center', 'bottom'), 'teton_dam': (8, 4, 'left', 'bottom'), 'delaware_tide': (8, 0, 'left', 'center'),
       'freshlens_island': (9, 0, 'left', 'center'), 'debris_dam': (3, -9, 'left', 'top'), 'chichibu_flood': (-9, 0, 'right', 'center'), 'snowpack_snotel': (-8, 3, 'right', 'bottom'),
       'glacier_valley': (8, -4, 'left', 'top'), 'stone_forest': (-8, 0, 'right', 'center'), 'mountain_valley': (-8, 0, 'right', 'center'), 'tower_karst': (8, -2, 'left', 'center'), 'street_washoff': (-8, 0, 'right', 'center'),
       'tsunami_debris': (8, -2, 'left', 'top'), 'missouri_dye': (13, -5, 'left', 'top'), 'lava_lab': (-2, 9, 'left', 'bottom'), 'irrigation_salt': (-8, 0, 'right', 'center'),
       'shield_volcano': (9, 2, 'left', 'center'), 'debris_fan_flume': (8, -3, 'left', 'top')}


def build(lang):
    t = T[lang]
    rows = collect()
    H = 1010
    fig, ax = canvas(H, W)
    title(ax, t['title'], t['sub'])
    l, r, top, bot = 150, 1440, 132, 800
    a = fig.add_axes([l / W, 1 - bot / H, (r - l) / W, (bot - top) / H])
    a.set(xscale='log', yscale='log', xlim=(0.5, 6e5), ylim=(2, 1.0e14))
    for s in ('top', 'right'):
        a.spines[s].set_visible(False)
    for s in ('left', 'bottom'):
        a.spines[s].set_color(RULE)
    a.set_xticks(list(t['xt']), list(t['xt'].values()))
    a.set_yticks([k for k in t['yt'] if k > 2], [v for k, v in t['yt'].items() if k > 2])
    a.minorticks_off()
    a.tick_params(length=0, labelsize=9.2, colors=MUTED, pad=6)
    a.grid(True, color='#e9edf1', lw=0.8)
    a.set_axisbelow(True)
    a.set_xlabel(t['x'], fontsize=9.8, color=INK, labelpad=6)
    a.set_ylabel(t['y'], fontsize=9.8, color=INK, labelpad=8)
    for c, L, tt, fld, k in rows:
        col = K[fld]
        if c in CAL:
            y2 = CAL[c] * YR
            a.annotate('', xy=(L, y2), xytext=(L, tt * 1.5), arrowprops=dict(arrowstyle='-|>', color=col, lw=1.2, alpha=0.75, shrinkA=0, shrinkB=0, mutation_scale=9), zorder=2)
        a.plot([L], [tt], 'o', ms=7.2, mfc=col if k == 'M' else WHITE, mec=WHITE if k == 'M' else col, mew=0.9 if k == 'M' else 1.5, zorder=4 if k == 'M' else 3)
        s = t['lab'].get(c)
        if s:
            ox, oy, ha, va = OFF[c]
            y0 = CAL[c] * YR if c in ('mountain_valley', 'stone_forest', 'glacier_valley', 'irrigation_salt', 'tower_karst') else tt
            a.annotate(s, xy=(L, y0), xytext=(ox, oy), textcoords='offset points', ha=ha, va=va, fontsize=8.6, color=INK, zorder=6, linespacing=1.25)
    # keys
    y = 884
    x = 150
    for k, s in t['kinds']:
        ax.add_patch(Circle((x + 8, y), 8, facecolor=K[k], edgecolor=WHITE, lw=1, zorder=5))
        text(ax, x + 26, y, s, 9.2, va='center')
        x += 26 + width(ax, s, 9.2) + 36
    y += 40
    x = 150
    for full, s in ((True, t['m']), (False, t['n'])):
        ax.add_patch(Circle((x + 8, y), 8 if full else 7, facecolor=MUTED if full else WHITE, edgecolor=WHITE if full else MUTED, lw=1 if full else 1.6, zorder=5))
        text(ax, x + 26, y, s, 9.2, va='center')
        x += 26 + width(ax, s, 9.2) + 36
    y += 40
    arrow(ax, [(158, y + 13), (158, y - 13)], MUTED, 1.3, size=10)
    text(ax, 176, y, t['a'], 9.2, va='center')
    return fig


def draw(lang):
    return render(build, 'overview_range', lang)
