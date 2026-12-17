"""地理情報の章(docs/users_guide/geoinfo.md)の説明の図。

Regenerate only these figures with make_guide_figs.py geoinfo.

geoinfo_layers(図 1): Co-registered geographic input layers, not vertical strata or solver output.
  All nine panels share one illustrative 10 x 8 raster and one marked cell P. Cell fills, grid lines and
  outlines use the same coordinate transform. The seawall panel depicts land-side crest-holder cells
  (including diagonal neighbours), with channel cells left open; it does not thicken the terrain.
geoinfo_mask(図 2): 領域マスクの決まり方。m_geoinfo の read_mask(f_masktype = 0・1・2、fn_mask と fn_sw の併用で
  入力のマスクのセルに 8 近傍で接する海のセルを 1 回だけ加える。加えるのは外周の行と列を除くマスクのセルの隣)、
  do_sw2x(海でないセルと、海でないセルに 8 近傍で接する海のセル)、m_output の X0000 の値(0・1・2)、
  n_valcells(x > 0 かつ sw = 0)と、calc_wxy の窓(領域内のセルとその隣を囲む行と列)・確保範囲(窓 ± nhalo = 2)に合わせる。
geoinfo_seawall(図 4): 海岸堤防。m_geoinfo の setup_seawall(seawall0 は海側に 8 近傍で接する陸のセルへ。河道のセルは開口)と
  m_swflow_enc_channel の seawall_wall(天端を持つ陸のセルと海側のセルの間の全部の辺。モード 0・1・2)に合わせる。
geoinfo_pond(図 3): ため池。m_swflow_enc_bc の吸収(余力まで吸い、満水の後は地表に残す。雨は吸収の後に足す)、
  m_boundary_structure のポンプ(ため池から汲む)、m_evap の蒸発(地表の水の後に hrs から)に合わせる。
データ不要。
"""
from io import StringIO
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import Rectangle, Polygon
from _schematic import drawing_style, text, block, line, curve, INK, MUTED, RULE
from _terms import canvas, rect, export, arrow, mparagraph, BLUE, ORANGE

CANVAS, DPI = (1575, 1790), 150
NX, NY, CELL = 10, 8, 20
MARK = (6, 4)  # Zero-based; label P corresponds to one-based cell (7, 5).
ALL = {(i,j) for i in range(NX) for j in range(NY)}
SEA = {(i,j) for i,j in ALL if i < 2 + (j >= 4)}
CHANNEL = {(2,1),(3,1),(3,2),(4,2),(5,2),(5,3),(6,3),(6,4),(7,4),(8,4),(9,4)}
OUTSIDE = {(8,7),(9,7),(9,6)}
BUILDINGS = {(7,2),(8,2),(7,3),(8,3),(8,5),(8,6)}
PONDS = {(4,5),(5,5),(7,0)}
NEIGHBOURS = tuple((di,dj) for di in (-1,0,1) for dj in (-1,0,1) if (di,dj)!=(0,0))
COAST = {c for c in ALL-SEA-OUTSIDE if any((c[0]+di,c[1]+dj) in SEA for di,dj in NEIGHBOURS)}
CRESTS = COAST-CHANNEL
KEYS = ('z','n','mask','sw','rw','gv','rs','sd','wall')
WHITE, SEA_C, RIVER_C, WALL_C = '#ffffff', '#a9d3ed', '#4d9ccf', '#cd6634'
SOIL = ('#eee5d3','#d9c8a6','#baa37d','#9c815f')
GREEN, GOLD, BUILD_C = '#cfe0bb', '#ecc869', '#969a9b'

T = {
 'ja': {
    'title':'地理情報レイヤー  |  ひとつの格子に、異なる属性を与える',
    'sub':'&list_geoinfo  •  同じ範囲を並べた入力分布の模式図。上下の地層や計算結果を表すものではない。',
    'grid_title':'共通の格子',
    'grid':'nx・ny と dx・dy または lx・ly で定義。epsg は座標系（既定 0: 不明）。',
    'alignment':'セル数・位置・解像度・座標系を統一。P は左上から列7・行5（全パネル共通）。',
    'z':('地盤高 z','f_ztype: 0 → z0 / 1 → fn_z\nmag_z: 固定値・分布の両方に乗じる',
         '未指定でも z0 = 0 m を使用。', [('低い',SOIL[0]),('高い',SOIL[-1])]),
    'n':('粗度（Manning の n）','f_rntype: 0 → rn0 / 1 → fn_rn\n値を直接入力（土地利用からの変換は前処理）',
         '未指定でも rn0 = 0.015 を使用。', [('小さい',GREEN),('大きい',GOLD)]),
    'mask':('領域マスク','f_masktype: 0 → 全域 / 1 → fn_mask\n2 → 陸域 + 隣接する海域1セル幅',
         '0のセルは物理計算から除外。マスクを囲む窓の外は記憶領域も持たない（図 2）。', [('1: 領域内',WHITE),('0: 対象外','#d6d8d8')]),
    'sw':('海域マスク sw','fn_sw: 1 → 海域セル\n水位境界として扱う海域（潮位など）',
         'このセルでは流れを解かない。波を伝播させる海は通常セルで扱う。', [('1: 海域',SEA_C),('0: 通常セル',WHITE)]),
    'rw':('河道マスク rw','fn_rw: 1 → 河道セル\ndepth_rw / fn_depth_rw: 掘り込み\nrn0_rw > 0: 河道粗度を上書き',
         '掘り込みと粗度の上書きは独立。幅・断面・河川堤防は fn_channel。', [('1: 河道',RIVER_C),('0: 非河道',WHITE)]),
    'gv':('家屋群の空隙率・寸法','fn_gv: 空隙率（建蔽されない割合）\nfn_bb: 家屋の平均寸法 [m]',
         'セル平均の貯留空間と抗力を表す。建物1棟ずつの輪郭ではない。', [('家屋群のあるセル',BUILD_C),('家屋群なし',WHITE)]),
    'rs':('ため池の貯留容量','fn_rscap: 限界貯留高 [m]\n正値のセルがため池',
         '地表水とは別枠の貯留 hrs。未指定の容量は0。', [('容量 > 0',RIVER_C),('容量 = 0',WHITE)]),
    'sd':('土層厚 sd','f_sdtype: 0 → sd0 / 1 → fn_sd\n地下水・地形変化の各過程で使用',
         'sy0 は地下水の比湧水量。土層を要する過程の条件に従って入力する。', [('土層あり',SOIL[1]),('土層厚 = 0',WHITE)]),
    'wall':('海岸堤防の天端・海側','fn_seaside: 海側判定（sw > 0 も海側）\nfn_seawall / seawall0: 陸側セルの天端\nf_seawall_datum / f_seawall_mode',
         '斜めの隣接も対象。河道セルは開口。壁面の仕組みと設定値は本文参照。', [('海側',SEA_C),('天端を持つ陸側',WALL_C),('河口の開口',RIVER_C)]),
    'defaults':'固定値・既定値と、分布ファイルを使い分ける',
    'default_note':'基本場は未指定でも既定値で初期化する。追加の場は利用過程や入力設定に応じて扱う。',
    'mask_note':'領域マスクは計算対象を選ぶ設定、海域マスクはセルの役割を指定する設定。両者は別のもの。',
    'footer':'10 × 8セルの説明用配置。色は各パネルの凡例に対応し、パネル間で共通の物理量・数値尺度を表さない。',
 },
 'en': {
    'title':'Geographic layers  |  Different attributes on one shared grid',
    'sub':'&list_geoinfo  •  Schematic input maps of the same area; not vertical strata or solver output.',
    'grid_title':'Shared grid',
    'grid':'Define nx, ny and dx, dy or lx, ly. epsg identifies the CRS (default 0: unknown).',
    'alignment':'Match cell counts, location, resolution and CRS. P: column 7, row 5 from the top left (all panels).',
    'z':('Ground elevation z','f_ztype: 0 → z0 / 1 → fn_z\nmag_z scales both fixed and file values.',
         'Default: z0 = 0 m, even without a file.', [('Lower',SOIL[0]),('Higher',SOIL[-1])]),
    'n':('Roughness (Manning n)','f_rntype: 0 → rn0 / 1 → fn_rn\nSupply values directly; map land use beforehand.',
         'Default: rn0 = 0.015, even without a file.', [('Lower',GREEN),('Higher',GOLD)]),
    'mask':('Domain mask','f_masktype: 0 → all / 1 → fn_mask\n2 → land + one adjacent sea-cell strip',
         'Cells with 0 are excluded from physics. No storage is kept outside the window around the mask (Figure 2).', [('1: in domain',WHITE),('0: excluded','#d6d8d8')]),
    'sw':('Sea mask sw','fn_sw: 1 → sea cell\nSea treated as a water-level boundary (e.g. tide)',
         'Flow is not solved in these cells. Use ordinary cells for wave propagation at sea.', [('1: sea',SEA_C),('0: ordinary cell',WHITE)]),
    'rw':('Channel mask rw','fn_rw: 1 → channel cell\ndepth_rw / fn_depth_rw: incision\nrn0_rw > 0: override channel roughness',
         'Incision and roughness override are independent. Width, section, levees: fn_channel.', [('1: channel',RIVER_C),('0: non-channel',WHITE)]),
    'gv':('Building void fraction and size','fn_gv: void fraction (unbuilt fraction)\nfn_bb: mean building size [m]',
         'Cell-averaged storage space and drag, not individual building outlines.', [('Building clusters',BUILD_C),('No buildings',WHITE)]),
    'rs':('Pond storage capacity','fn_rscap: storage limit depth [m]\nPositive values identify pond cells.',
         'Storage hrs is separate from surface water. Unspecified capacity is zero.', [('Capacity > 0',RIVER_C),('Capacity = 0',WHITE)]),
    'sd':('Soil depth sd','f_sdtype: 0 → sd0 / 1 → fn_sd\nUsed by groundwater / landform processes',
         'sy0: groundwater specific yield. Supply soil depth as required by the active processes.', [('Soil present',SOIL[1]),('Soil depth = 0',WHITE)]),
    'wall':('Seawall crest and sea side','fn_seaside: sea side (also includes sw > 0)\nfn_seawall / seawall0: crest at land cells\nf_seawall_datum / f_seawall_mode',
         'Diagonal neighbours count. Channel cells stay open. See text for wall behaviour and settings.', [('Sea side',SEA_C),('Land-side crest',WALL_C),('River-mouth opening',RIVER_C)]),
    'defaults':'Use fixed/default values or spatial files as appropriate',
    'default_note':'Basic fields are initialized even without explicit input. Additional fields depend on the active processes and settings.',
    'mask_note':'The domain mask selects the computed area; the sea mask assigns a cell role. They serve different purposes.',
    'footer':'Illustrative 10 × 8 grid. Colours refer to each panel legend; they do not share a physical quantity or numerical scale across panels.',
 },
}


def cell_xy(x, y, i, j):
    """Top-left display corner; raster row j increases southwards."""
    return x+i*CELL, y+j*CELL


def colour(key, c):
    i,j=c
    if key=='z': return SOIL[0] if c in SEA else SOIL[min(3,(i+j)//5)]
    if key=='n': return GOLD if c in BUILDINGS or (3<=i<=5 and j>=5) else GREEN
    if key=='mask': return '#d6d8d8' if c in OUTSIDE else WHITE
    if key=='sw': return SEA_C if c in SEA else WHITE
    if key=='rw': return RIVER_C if c in CHANNEL else WHITE
    if key=='gv': return BUILD_C if c in BUILDINGS else WHITE
    if key=='rs': return RIVER_C if c in PONDS else WHITE
    if key=='sd': return SOIL[1] if c not in SEA else WHITE
    if key=='wall':
        if c in SEA: return SEA_C
        if c in CRESTS: return WALL_C
        if c in COAST & CHANNEL: return RIVER_C
        return WHITE
    raise ValueError(key)


def raster(ax, x, y, key):
    for j in range(NY):
        for i in range(NX):
            p=Rectangle(cell_xy(x,y,i,j),CELL,CELL,facecolor=colour(key,(i,j)),edgecolor='none',zorder=2)
            p.set_gid(f'{key}_cell_{i}_{j}'); ax.add_patch(p)
    for i in range(NX+1):
        line(ax,[(x+i*CELL,y),(x+i*CELL,y+NY*CELL)],'#b8bcbb',.4,z=3)
    for j in range(NY+1):
        line(ax,[(x,y+j*CELL),(x+NX*CELL,y+j*CELL)],'#b8bcbb',.4,z=3)
    border=Rectangle((x,y),NX*CELL,NY*CELL,facecolor='none',edgecolor=MUTED,linewidth=.85,zorder=4)
    border.set_gid(f'{key}_border'); ax.add_patch(border)
    xp,yp=cell_xy(x,y,*MARK)
    p=Rectangle((xp,yp),CELL,CELL,facecolor='none',edgecolor=INK,linewidth=1.4,zorder=8)
    p.set_gid(f'{key}_mark'); ax.add_patch(p)
    text(ax,xp+CELL/2,yp+CELL/2,'P',size=6.4,ha='center',va='center',weight='bold')


def panel(ax,x,y,key,lang,index):
    title,params,note,legend=T[lang][key]
    ax.add_patch(Rectangle((x,y),485,420,facecolor='#f8f9f8',edgecolor=RULE,linewidth=.65,zorder=0))
    text(ax,x+20,y+17,f'({chr(97+index)}) {title}',size=9.6,weight='bold')
    raster(ax,x+20,y+76,key)
    for k,(label,fc) in enumerate(legend):
        ly=y+85+k*47
        ax.add_patch(Rectangle((x+243,ly+3),15,15,facecolor=fc,edgecolor=MUTED,linewidth=.5))
        block(ax,x+268,ly,label,197,size=8)
    block(ax,x+20,y+263,params,445,size=8.3)
    block(ax,x+20,y+358,note,445,size=8.0,color=MUTED)


def build(lang):
    t=T[lang]
    fig=plt.figure(figsize=(CANVAS[0]/DPI,CANVAS[1]/DPI),dpi=DPI)
    ax=fig.add_axes([0,0,1,1]); ax.set(xlim=(0,CANVAS[0]),ylim=(CANVAS[1],0)); ax.axis('off')
    text(ax,30,20,t['title'],size=12,weight='bold')
    text(ax,30,66,t['sub'],size=9,color=MUTED)
    ax.add_patch(Rectangle((30,112),1515,105,facecolor='#edf3f5',edgecolor='none',zorder=0))
    text(ax,50,130,t['grid_title'],size=10,weight='bold')
    text(ax,310,130,t['grid'],size=9.2)
    text(ax,310,174,t['alignment'],size=8.9)
    for k,key in enumerate(KEYS):
        panel(ax,30+(k%3)*515,246+(k//3)*445,key,lang,k)
    text(ax,30,1590,t['defaults'],size=10,weight='bold')
    text(ax,30,1637,t['default_note'],size=9)
    text(ax,30,1679,t['mask_note'],size=9)
    line(ax,[(30,1731),(1545,1731)],RULE,.8)
    text(ax,30,1754,t['footer'],size=8.0,color=MUTED)
    return fig


def draw_layers(lang):
    out=Path(__file__).resolve().parents[1]/('geoinfo_layers'+('' if lang=='ja' else '_en')+'.png')
    fig=build(lang)
    try:
        fig.savefig(out,dpi=DPI)
        svg=StringIO()
        fig.savefig(svg,format='svg',metadata={'Date':None,
            'Description':'ENCflow geographic input layers on one shared illustrative grid. Not vertical strata, not solver output. Seawall crest-holder cells include diagonal adjacency and exclude channel openings.'})
        out.with_suffix('.svg').write_text('\n'.join(s.rstrip() for s in svg.getvalue().splitlines())+'\n',encoding='utf-8',newline='\n')
    finally:
        plt.close(fig)
    return str(out)


# ---------------------------------------------------------------- 図 2〜4 の共通の部品
DASH = (0, (3.5, 2.5))
LEFT, RIGHT = 48, 1752


def bullets(ax, x, y, items, width, size=9.6, gap=6):
    """「・」付きの段落を順に置き、最後の下端の y を返す。"""
    for s in items:
        text(ax, x, y, '•', size, MUTED)
        y = mparagraph(ax, x + 16, y, s, width - 16, size, INK) + gap
    return y


def fit_height(fig, ax, h):
    """説明用キャンバスの高さを h ピクセルに詰める(1 データ単位 = 1 ピクセルのまま)。"""
    fig.set_size_inches(fig.get_size_inches()[0], h / fig.dpi)
    ax.set_ylim(h, 0)


def footer(ax, y, s):
    line(ax, [(LEFT, y), (RIGHT, y)], RULE, .9)
    text(ax, LEFT, y + 12, s, 9.0, MUTED)
    return y + 48


def grid_lines(ax, x0, y0, nx, ny, cs, color=RULE, lw=.7, z=2):
    for i in range(nx + 1):
        line(ax, [(x0 + i * cs, y0), (x0 + i * cs, y0 + ny * cs)], color, lw, z=z)
    for j in range(ny + 1):
        line(ax, [(x0, y0 + j * cs), (x0 + nx * cs, y0 + j * cs)], color, lw, z=z)


def outline(ax, x0, y0, cs, cells, color, lw, ls='-', z=7):
    """セルの集合の外周(集合の外と接する面)を描く。"""
    for i, j in cells:
        x, y = x0 + i * cs, y0 + j * cs
        if (i - 1, j) not in cells: line(ax, [(x, y), (x, y + cs)], color, lw, ls=ls, z=z)
        if (i + 1, j) not in cells: line(ax, [(x + cs, y), (x + cs, y + cs)], color, lw, ls=ls, z=z)
        if (i, j - 1) not in cells: line(ax, [(x, y), (x + cs, y)], color, lw, ls=ls, z=z)
        if (i, j + 1) not in cells: line(ax, [(x, y + cs), (x + cs, y + cs)], color, lw, ls=ls, z=z)


def swatch(ax, x, y, fill, label, size=9.4, edge=MUTED, hatch=None):
    rect(ax, x, y + 1, 22, 22, fill, edge, .8, zorder=4, hatch=hatch)
    return text(ax, x + 34, y + 2, label, size)


def right_of(ax, a):
    """文字 a の右端の x(データ座標)。"""
    bb = a.get_window_extent(ax.figure.canvas.get_renderer())
    return ax.transData.inverted().transform((bb.x1, bb.y0))[0]


def legend_flow(ax, x, y, items, size=9.4, gap=44, step=40):
    """凡例を左から並べ、右端を越えるときは次の行へ送る。items: (描く関数, ラベル)。最後の行の下の y を返す。"""
    x0 = x
    for draw_key, label in items:
        a = text(ax, x + 34, y + 2, label, size)
        if right_of(ax, a) > RIGHT and x > x0:
            a.remove()
            x, y = x0, y + step
            a = text(ax, x + 34, y + 2, label, size)
        draw_key(x, y)
        x = right_of(ax, a) + gap
    return y + step


# ---------------------------------------------------------------- 図 2 領域マスクの決まり方
NXM, NYM, CSM = 12, 9, 34
SEA_W = (2, 3, 3, 4, 4, 3, 3, 2, 2)                    # 行 j(北から 0)で西から何セルが海か(fn_sw)
SEAM = {(i, j) for j in range(NYM) for i in range(SEA_W[j])}
ALLM = {(i, j) for i in range(NXM) for j in range(NYM)}
BASIN_W = {1: (5, 8), 2: (3, 9), 3: (4, 9), 4: (4, 10), 5: (3, 9), 6: (5, 8)}   # fn_mask = 1 の列(両端を含む)
BASIN = {(i, j) for j, (a, b) in BASIN_W.items() for i in range(a, b + 1)}
X0_FILL = {0: '#dedad2', 1: '#ffffff', 2: '#bcd6f1'}
COAST_C = '#1f5fa8'
NXW, NYW, CSW = 32, 11, 22                             # (d) 大きな格子の小さなマスク
BLOB_W = {3: (7, 10), 4: (5, 11), 5: (5, 12), 6: (6, 11), 7: (8, 10)}
BLOB = {(i, j) for j, (a, b) in BLOB_W.items() for i in range(a, b + 1)}


def mask_x(kind):
    """f_masktype = kind の有効マスク(read_mask と同じ規則)と、自動で加わった海のセルを返す。"""
    if kind == 0:
        return set(ALLM), set()
    if kind == 1:
        add = set()
        for i, j in BASIN:
            if not (1 <= i <= NXM - 2 and 1 <= j <= NYM - 2):
                continue                                # 外周の行と列のセルの隣には加えない
            for di, dj in NEIGHBOURS:
                n = (i + di, j + dj)
                if n not in BASIN and n in SEAM:
                    add.add(n)
        return BASIN | add, add
    land = ALLM - SEAM
    near = {c for c in SEAM if any((c[0] + di, c[1] + dj) in land for di, dj in NEIGHBOURS)}
    return land | near, set()


def x0000(xs, c):
    return 0 if c not in xs else (2 if c in SEAM else 1)


def coastline(ax, x0, y0, cs, lw=2.4):
    for j in range(NYM):
        x = x0 + SEA_W[j] * cs
        line(ax, [(x, y0 + j * cs), (x, y0 + (j + 1) * cs)], COAST_C, lw, z=8)
    for j in range(NYM - 1):
        a, b = sorted((SEA_W[j], SEA_W[j + 1]))
        if a != b:
            y = y0 + (j + 1) * cs
            line(ax, [(x0 + a * cs, y), (x0 + b * cs, y)], COAST_C, lw, z=8)


T2 = {'ja': {
 'title': '領域マスクの決まり方(同じ海岸の 12 列 × 9 行)',
 'sub': 'セルの色は出力 X0000 の値です。青い太線は海域マスク fn_sw の海岸線(海と陸の境)です。',
 'pa': '(a) f_masktype = 0(全域)', 'pb': '(b) f_masktype = 1(fn_mask)と fn_sw', 'pc': '(c) f_masktype = 2(fn_sw から)',
 'da': '全部のセルが領域内。海域マスクの海は 2、陸は 1。',
 'db': '入力のマスク(破線)に、8 近傍で接する海のセル(+)が自動で加わる(水の出口)。',
 'dc': '陸のすべてと、陸に 8 近傍で接する海のセル。沖の海は 0。',
 'count': '計算対象のセル(1 の数): {}',
 'k0': '0: 領域外', 'k1': '1: 陸(計算対象のセル)', 'k2': '2: 海(流れを解かず、水位を与える)',
 'kc': '海岸線', 'km': '入力の fn_mask の範囲', 'kp': '自動で加わった海のセル',
 'pd': '(d) 窓と確保する範囲(大きな格子に小さなマスクを置いたとき)',
 'win': '窓(破線): 領域内のセル(海のセルを含む)と、その隣のセルを囲む行と列の範囲。時間の計算はこの中だけを回ります。',
 'alloc': '確保する範囲(実線): 窓の周り 2 セルまで。地盤高・粗度などの配列と状態量は、この範囲だけに持ちます'
          '(マスクの配列は初期化の間だけ全域)。',
 'none': '確保しない範囲(斜線): 記憶も計算もしません。分布ファイルでは out_fill の値(既定 0)で埋まります。',
 'inwin': '窓の中の領域外のセル: 記憶はありますが計算しません。分布ファイルには内部の値(水深 0、地盤高は入力の値)が出ます。',
 'notes': ['画面に出る number of valid cells は、領域内の陸のセル(X0000 = 1)の数です。海のセル(2)は数えません。',
           '領域マスクは計算する範囲を選びます。海域マスクは、領域内のセルを水位を与える海にします。',
           'X0000 は窓によらず常に全域の値で書かれます。'],
 'foot': '模式図。セルの数・海岸とマスクの形は例です。'},
 'en': {
 'title': 'How the domain mask is formed (the same coast, 12 columns × 9 rows)',
 'sub': 'Cell colours are the values written to X0000. The thick blue line is the coastline of the sea mask fn_sw '
        '(the border between sea and land).',
 'pa': '(a) f_masktype = 0 (whole grid)', 'pb': '(b) f_masktype = 1 (fn_mask) with fn_sw', 'pc': '(c) f_masktype = 2 (from fn_sw)',
 'da': 'Every cell is in the domain. Sea cells of the sea mask are 2, land cells 1.',
 'db': 'Sea cells that touch the input mask (dashed) among their eight neighbours (+) are added automatically '
       '(an outlet for the water).',
 'dc': 'All land cells, and the sea cells that touch land among their eight neighbours. The open sea is 0.',
 'count': 'Cells computed (number of 1s): {}',
 'k0': '0: outside the domain', 'k1': '1: land (a cell computed)', 'k2': '2: sea (no flow solved; gives the water level)',
 'kc': 'coastline', 'km': 'extent of the input fn_mask', 'kp': 'sea cell added automatically',
 'pd': '(d) The window and the allocated range (a small mask on a large grid)',
 'win': 'Window (dashed): the rows and columns around the cells in the domain (sea cells included) and their '
        'neighbours. The time loop runs only inside it.',
 'alloc': 'Allocated range (solid): the window plus two cells around it. The arrays of elevation, roughness and '
          'so on, and the state variables, exist only in this range (the mask arrays cover the whole grid only during start-up).',
 'none': 'Not allocated (hatched): neither stored nor computed. Distribution files fill it with the value of '
         'out_fill (default 0).',
 'inwin': 'Cells outside the domain inside the window: stored but not computed. Distribution files show their '
          'internal values (depth 0, elevation as read).',
 'notes': ['The number of valid cells shown on screen counts the land cells in the domain (X0000 = 1). Sea cells '
           '(2) are not counted.',
           'The domain mask selects the cells to compute. The sea mask makes cells in the domain a sea that '
           'gives the water level.',
           'X0000 is always written with the values of the whole grid, whatever the window.'],
 'foot': 'Schematic. The number of cells and the shapes of the coast and the mask are examples.'}}


def mask_panel(ax, x0, y0, kind):
    xs, added = mask_x(kind)
    for c in ALLM:
        rect(ax, x0 + c[0] * CSM, y0 + c[1] * CSM, CSM, CSM, X0_FILL[x0000(xs, c)], zorder=1)
    grid_lines(ax, x0, y0, NXM, NYM, CSM, '#c9c6bf', .6)
    rect(ax, x0, y0, NXM * CSM, NYM * CSM, 'none', MUTED, .9, zorder=9)
    coastline(ax, x0, y0, CSM)
    if kind == 1:
        outline(ax, x0, y0, CSM, BASIN, INK, 1.6, ls=DASH, z=10)
    for i, j in added:
        text(ax, x0 + (i + .5) * CSM, y0 + (j + .5) * CSM, '+', 13, COAST_C, ha='center', va='center', weight='bold')
    return sum(1 for c in ALLM if x0000(xs, c) == 1)


def build_mask(lang):
    t = T2[lang]
    fig, ax = canvas(1500)
    text(ax, LEFT, 30, t['title'], 12.5, weight='bold')
    mparagraph(ax, LEFT, 66, t['sub'], 1700, 9.4, MUTED)
    W = NXM * CSM
    gap = (RIGHT - LEFT - 3 * W) / 2
    y0 = 150
    yb = 0
    for k, key in enumerate(('a', 'b', 'c')):
        x0 = LEFT + k * (W + gap)
        text(ax, x0, y0 - 36, t['p' + key], 10.6, weight='bold')
        n = mask_panel(ax, x0, y0, k)
        y = mparagraph(ax, x0, y0 + NYM * CSM + 14, t['d' + key], W, 9.4) + 8
        text(ax, x0, y, t['count'].format(n), 9.4, weight='bold')
        yb = max(yb, y + 30)
    # 凡例
    sw = lambda v: (lambda x, y: rect(ax, x, y + 1, 22, 22, X0_FILL[v], MUTED, .8, zorder=4))
    items = [(sw(0), t['k0']), (sw(1), t['k1']), (sw(2), t['k2']),
             (lambda x, y: line(ax, [(x - 4, y + 12), (x + 24, y + 12)], COAST_C, 2.4), t['kc']),
             (lambda x, y: line(ax, [(x - 6, y + 12), (x + 26, y + 12)], INK, 1.6, ls=DASH), t['km']),
             (lambda x, y: text(ax, x + 11, y + 12, '+', 13, COAST_C, ha='center', va='center', weight='bold'), t['kp'])]
    y = legend_flow(ax, LEFT, yb + 14, items) - 40
    # (d) 窓と確保する範囲
    y = y + 70
    text(ax, LEFT, y, t['pd'], 10.6, weight='bold')
    gx, gy = LEFT, y + 40
    i_lo, i_hi = min(i for i, _ in BLOB), max(i for i, _ in BLOB)
    j_lo, j_hi = min(j for _, j in BLOB), max(j for _, j in BLOB)
    wi = (max(0, i_lo - 1), min(NXW - 1, i_hi + 1))
    wj = (max(0, j_lo - 1), min(NYW - 1, j_hi + 1))
    ai = (max(0, wi[0] - 2), min(NXW - 1, wi[1] + 2))
    aj = (max(0, wj[0] - 2), min(NYW - 1, wj[1] + 2))
    for i in range(NXW):
        for j in range(NYW):
            inside = ai[0] <= i <= ai[1] and aj[0] <= j <= aj[1]
            if (i, j) in BLOB:
                fill, hatch = '#ffffff', None
            elif inside:
                fill, hatch = '#ece9e2', None
            else:
                fill, hatch = '#dedad2', '////'
            r = rect(ax, gx + i * CSW, gy + j * CSW, CSW, CSW, fill, '#b9b4a9' if hatch else 'none', 0,
                     zorder=1, hatch=hatch)
    grid_lines(ax, gx, gy, NXW, NYW, CSW, '#c9c6bf', .5)
    rect(ax, gx, gy, NXW * CSW, NYW * CSW, 'none', MUTED, .9, zorder=9)
    outline(ax, gx, gy, CSW, BLOB, INK, 1.2, z=8)
    rect(ax, gx + wi[0] * CSW, gy + wj[0] * CSW, (wi[1] - wi[0] + 1) * CSW, (wj[1] - wj[0] + 1) * CSW,
         'none', INK, 1.8, zorder=11, ls=DASH)
    rect(ax, gx + ai[0] * CSW, gy + aj[0] * CSW, (ai[1] - ai[0] + 1) * CSW, (aj[1] - aj[0] + 1) * CSW,
         'none', INK, 2.2, zorder=12)
    tx = gx + NXW * CSW + 40
    ty = gy - 4
    for key in ('win', 'alloc', 'none', 'inwin'):
        ty = mparagraph(ax, tx, ty, t[key], RIGHT - tx, 9.4) + 12
    y = max(gy + NYW * CSW, ty) + 30
    y = bullets(ax, LEFT, y, t['notes'], RIGHT - LEFT)
    fit_height(fig, ax, footer(ax, y + 6, t['foot']))
    return fig


# ---------------------------------------------------------------- 図 4 海岸堤防
NXS, NYS, CSS = 9, 7, 46
SEA_S = (3, 3, 3, 4, 4, 4, 4)
SEAS = {(i, j) for j in range(NYS) for i in range(SEA_S[j])}
ALLS = {(i, j) for i in range(NXS) for j in range(NYS)}
RIVER_S = {(i, 5) for i in range(4, NXS)}
CORNER = (4, 2)                                        # 海側のセルと角(対角)だけで接する陸のセル


def touches_sea(c):
    return any((c[0] + di, c[1] + dj) in SEAS for di, dj in NEIGHBOURS)


AUTO = {c for c in ALLS - SEAS - RIVER_S if touches_sea(c)}               # seawall0 が天端を付けるセル
PAINT = {(3, 0), (3, 1), (3, 2), (4, 3), (4, 4), (4, 6), (7, 1), (7, 2), (7, 3)}   # fn_seawall の例(角を塗り忘れ)
CREST_F, CREST_E, WALL = '#f8dccb', '#cd6634', '#c4511f'
RIVER_F, SEA_F, LEAK = '#7fb2e5', '#bcd6f1', '#c8102e'


def wall_link(ax, x0, y0, c, n, lw=4.2):
    """天端を持つ陸のセル c と海側のセル n の間の辺に壁を描く(縦横は共有する面、斜めは角の上の短い棒)。"""
    (i, j), (k, l) = c, n
    mx, my = x0 + (i + k + 1) * CSS / 2, y0 + (j + l + 1) * CSS / 2
    dx, dy = k - i, l - j
    if dx == 0:
        line(ax, [(mx - CSS / 2, my), (mx + CSS / 2, my)], WALL, lw, z=12)
    elif dy == 0:
        line(ax, [(mx, my - CSS / 2), (mx, my + CSS / 2)], WALL, lw, z=12)
    else:
        L = CSS * .27
        px, py = -dy / 2 ** .5, dx / 2 ** .5
        line(ax, [(mx - px * L, my - py * L), (mx + px * L, my + py * L)], WALL, lw * .8, z=12)


def plan(ax, x0, y0, crest):
    for c in ALLS:
        fill = SEA_F if c in SEAS else RIVER_F if c in RIVER_S else CREST_F if c in crest else '#ffffff'
        rect(ax, x0 + c[0] * CSS, y0 + c[1] * CSS, CSS, CSS, fill, zorder=1)
    grid_lines(ax, x0, y0, NXS, NYS, CSS, '#c9c6bf', .6)
    rect(ax, x0, y0, NXS * CSS, NYS * CSS, 'none', MUTED, .9, zorder=9)
    for c in crest:
        rect(ax, x0 + c[0] * CSS + 1.5, y0 + c[1] * CSS + 1.5, CSS - 3, CSS - 3, 'none', CREST_E, 1.1, zorder=3)
        for di, dj in NEIGHBOURS:
            n = (c[0] + di, c[1] + dj)
            if n in SEAS:
                wall_link(ax, x0, y0, c, n)


def ctr(x0, y0, c):
    return x0 + (c[0] + .5) * CSS, y0 + (c[1] + .5) * CSS


T3 = {'ja': {
 'title': '海岸堤防(天端は陸の側のセルに持たせ、海側のセルとの間の辺に壁を立てる)',
 'pa': '(a) 一律値 seawall0', 'pb': '(b) 分布 fn_seawall の塗り方',
 'na': ['海側に 8 近傍で接する陸のセルへ、天端が自動で付きます(角だけで接するセルも)。',
        '河道のセル(fn_rw)には付かず、河口は開いたままです。'],
 'nb': ['角だけで接するセル(赤の破線)を塗り忘れると、その斜めの辺に壁が立たず、海の水が入ります(赤の矢印)。',
        '海側に接しないセルの天端は壁になりません(起動時に数が表示されるだけ)。帯状に広く塗れば角の漏れも防げます。'],
 'mouth': '河口\n(開口)', 'leak': '漏れ', 'miss': '塗り忘れ',
 'k': [('sea', '海側のセル(fn_sw の海、または fn_seaside)'), ('crest', '天端を持つ陸のセル'), ('river', '河道のセル(fn_rw)'),
       ('wall', '壁(縦横の辺は面、斜めの辺は角の上の棒)')],
 'pc': '(c) 水理モード f_seawall_mode と、壁を通る流れ(断面。左が海、右が陸)',
 'cols': ['陸が高い(どちらも天端より下)', '海が高い(どちらも天端より下)', '海が天端を超える'],
 'rows': ['0: 越流のみ', '1: フラップ\n(陸閘・水門)', '2: 強制排水\n(理想化)'],
 'cells': [['止まる', '止まる', '越流(本間の式)'],
           ['通常の計算で流す\n(海から陸へは 0)', '閉じる', '越流(本間の式)'],
           ['陸の水深から\n限界流で流し出す', '海の水位によらず\n流し出す', '越流(本間の式)']],
 'crest': '天端',
 'notes': ['陸の水位が天端を超えたときは、0 と 2 は陸から海へ越流し、1 は通常の計算で陸から海へ流します。',
           '天端は計算の始めに決まり、地形変化で地盤が動いても変わりません。破堤は扱いません。'],
 'foot': '模式図。セルの数と海岸の形は例です。矢印は流れの向きで、流量の大きさではありません。'},
 'en': {
 'title': 'Seawalls (the crest belongs to the land-side cell; walls stand on the edges to sea-side cells)',
 'pa': '(a) Uniform value seawall0', 'pb': '(b) Painting a distribution fn_seawall',
 'na': ['Every land cell that touches the sea side among its eight neighbours gets the crest automatically, '
        'including cells that touch it only at a corner.',
        'Channel cells (fn_rw) get none, so the river mouth stays open.'],
 'nb': ['If you leave out a cell that touches the sea side only at a corner (red dashes), its diagonal edge has '
        'no wall and sea water enters (red arrow).',
        'A crest on a cell that does not touch the sea side makes no wall (only its count is shown at start-up). '
        'Painting a wide band along the coast also closes the corner leaks.'],
 'mouth': 'river mouth\n(open)', 'leak': 'leak', 'miss': 'left out',
 'k': [('sea', 'sea-side cell (sea of fn_sw, or fn_seaside)'), ('crest', 'land cell with a crest'),
       ('river', 'channel cell (fn_rw)'), ('wall', 'wall (a face on axis edges, a bar over the corner on diagonal edges)')],
 'pc': '(c) Hydraulic modes f_seawall_mode and the flow through the wall (section: sea on the left, land on the right)',
 'cols': ['Land higher (both below the crest)', 'Sea higher (both below the crest)', 'Sea above the crest'],
 'rows': ['0: overflow only', '1: flap\n(gate, sluice)', '2: forced drainage\n(idealized)'],
 'cells': [['blocked', 'blocked', 'overflow (Homma)'],
           ['passes as computed\n(none from sea to land)', 'closed', 'overflow (Homma)'],
           ['drains at critical flow\nfrom the land depth', 'drains whatever\nthe sea level', 'overflow (Homma)']],
 'crest': 'crest',
 'notes': ['When the land level rises above the crest, modes 0 and 2 overflow from land to sea, and mode 1 lets '
           'the computed flow pass from land to sea.',
           'The crest is fixed at the start of the run and does not follow ground changes from landform evolution. '
           'Breaching is not modelled.'],
 'foot': 'Schematic. The number of cells and the shape of the coast are examples. Arrows show directions, not '
         'discharges.'}}


def mini_section(ax, x, y, w, h, sea_lv, land_lv, flow, label, t, crest_label=True):
    """断面の小さな図。水位は 0(下)〜1(上)の割合。flow: block / gate / over。"""
    lv = lambda s: y + h - s * h
    gs, gl, cr = .08, .26, .74                                   # 海底・陸の地盤・天端
    xm = x + w / 2
    rect(ax, x, lv(gs), w / 2, lv(0) - lv(gs) + 1, '#e4d9c8', zorder=1)
    rect(ax, xm, lv(gl), w / 2, lv(0) - lv(gl) + 1, '#e4d9c8', zorder=1)
    rect(ax, x, lv(sea_lv), w / 2 - 4, lv(gs) - lv(sea_lv), SEA_F, zorder=2)
    if land_lv > gl:
        rect(ax, xm + 4, lv(land_lv), w / 2 - 4, lv(gl) - lv(land_lv), SEA_F, zorder=2)
    line(ax, [(x, lv(gs)), (xm, lv(gs)), (xm, lv(gl)), (x + w, lv(gl))], '#8c7b63', 1.1, z=4)
    line(ax, [(x, lv(sea_lv)), (xm - 4, lv(sea_lv))], BLUE, 1.2, z=5)
    if land_lv > gl:
        line(ax, [(xm + 4, lv(land_lv)), (x + w, lv(land_lv))], BLUE, 1.2, z=5)
    yy = lv((gl + min(land_lv, sea_lv)) / 2)
    if flow == 'gate':                                           # 壁の下の開口を通す
        line(ax, [(xm, lv(gl)), (xm, yy + 9)], WALL, 4.6, z=8)
        line(ax, [(xm, yy - 9), (xm, lv(cr))], WALL, 4.6, z=8)
    else:
        line(ax, [(xm, lv(gl)), (xm, lv(cr))], WALL, 4.6, z=8)
    if crest_label:
        text(ax, xm + 10, lv(cr) - 2, t['crest'], 8.4, MUTED, va='center')
    line(ax, [(xm - 16, lv(cr)), (xm + 4, lv(cr))], MUTED, .8, ls=DASH, z=7)
    if flow == 'block':
        yb = lv(max(sea_lv, land_lv)) + 14
        for s in (-1, 1):
            line(ax, [(xm - 9, yb - 9 * s), (xm + 9, yb + 9 * s)], LEAK, 2.2, z=14)
    elif flow == 'gate':
        arrow(ax, [(xm + 52, yy), (xm - 52, yy)], INK, 1.8, size=11, z=14)
    else:
        arrow(ax, curve((xm - 56, lv(sea_lv) + 6), [('Q', (xm, lv(cr) - 40), (xm + 56, lv(land_lv) - 10))]),
              INK, 1.8, size=11, z=14)
    text(ax, x + w / 2, y + h + 10, label, 9.0, ha='center')


def build_seawall(lang):
    t = T3[lang]
    fig, ax = canvas(1700)
    text(ax, LEFT, 30, t['title'], 12.5, weight='bold')
    W = NXS * CSS
    y0 = 120
    for k, (key, crest) in enumerate((('a', AUTO), ('b', PAINT))):
        x0 = LEFT + 40 + k * 860
        text(ax, x0 - 40, y0 - 40, t['p' + key], 10.6, weight='bold')
        plan(ax, x0, y0, crest)
        if key == 'a':
            mx, my = ctr(x0, y0, (4, 5))
            sx, sy = ctr(x0, y0, (3, 5))
            arrow(ax, [(mx + 6, my), (sx - 4, sy)], INK, 1.6, size=10, z=14)
            text(ax, x0 + W + 14, my, t['mouth'], 9.2, va='center')
            line(ax, [(x0 + W + 10, my), (mx + CSS / 2 + 4, my)], MUTED, .7, z=13)
        else:
            cx, cy = ctr(x0, y0, CORNER)
            rect(ax, cx - CSS / 2 + 2, cy - CSS / 2 + 2, CSS - 4, CSS - 4, 'none', LEAK, 1.6, zorder=13, ls=DASH)
            text(ax, cx + CSS / 2 + 8, cy - CSS / 2 - 4, t['miss'], 9.2, LEAK, weight='bold')
            sx, sy = ctr(x0, y0, (3, 3))
            arrow(ax, [(sx, sy), (cx - 9, cy + 9)], LEAK, 2.0, size=11, z=15)
            text(ax, sx - 30, sy + 26, t['leak'], 9.4, LEAK, ha='center', weight='bold')
        y = y0 + NYS * CSS + 16
        bullets(ax, x0 - 40, y, t['n' + key], W + 380, 9.2)
    # 凡例
    ky = y0 + NYS * CSS + 150
    fills = {'sea': (SEA_F, MUTED), 'crest': (CREST_F, CREST_E), 'river': (RIVER_F, MUTED)}
    def key_of(k):
        if k == 'wall':
            return lambda x, y: line(ax, [(x, y + 12), (x + 22, y + 12)], WALL, 4.2)
        return lambda x, y: rect(ax, x, y + 1, 22, 22, fills[k][0], fills[k][1], .8, zorder=4)
    y = legend_flow(ax, LEFT, ky, [(key_of(k), label) for k, label in t['k']], 9.2)
    # (c) モードの表
    y = y + 30
    text(ax, LEFT, y, t['pc'], 10.6, weight='bold')
    cx0, cw, ch, cg = 300, 420, 120, 31
    y += 44
    for c, s in enumerate(t['cols']):
        text(ax, cx0 + c * (cw + cg) + cw / 2, y, s, 9.6, ha='center', weight='bold')
    y += 36
    levels = ((.36, .52), (.6, .4), (.9, .4))
    for r in range(3):
        ry = y + r * (ch + 64)
        text(ax, LEFT, ry + ch / 2, t['rows'][r], 10.0, va='center', weight='bold')
        for c in range(3):
            flow = ('block', 'block', 'over') if r == 0 else ('gate', 'block', 'over') if r == 1 else ('gate', 'gate', 'over')
            mini_section(ax, cx0 + c * (cw + cg), ry, cw, ch, *levels[c], flow[c], t['cells'][r][c], t, c < 2)
    y = y + 3 * (ch + 64) + 10
    y = bullets(ax, LEFT, y, t['notes'], RIGHT - LEFT)
    fit_height(fig, ax, footer(ax, y + 6, t['foot']))
    return fig


# ---------------------------------------------------------------- 図 3 ため池
T4 = {'ja': {
 'title': 'ため池(fn_rscap > 0 のセル)の貯留 hrs の出入り',
 'pa': '(a) 余力があるとき', 'pb': '(b) 満水のとき', 'pc': '(c) 貯留が減る道',
 'cell': ['隣のセル', 'ため池のセル', '隣のセル'],
 'cap': '容量 rscap', 'hrs': '貯留 hrs', 'surf': '地表の水',
 'da': '地表の水を、余力 rscap − hrs まで毎刻み吸います。余力が足りれば、ため池のセルの地表は 0 になります。',
 'db': '満水(hrs = rscap)の後は吸わず、地表の水のまま流れていきます。',
 'dc': '減らすのは、ポンプの取水(取水セルがため池なら hrs から汲む。基準は f_pump_ref = 1 の水深)と、'
       '蒸発(地表の水が尽きた後に hrs から)だけです。地表へは戻りません。',
 'pump': 'ポンプ', 'evap': '蒸発', 'back': '戻らない',
 'notes': ['雨はその刻みの吸収の後に地表へ加わり、次の刻みで吸われます。',
           'ポンプも蒸発もなければ、はじめに容量の分を吸った後は、ため池が無いのと同じに流れます(はじめの損失)。',
           'ため池のセルには、カルバート・分水・ダムと湖沼を置けません(起動時に止まる)。',
           '水質を計算するときは、吸った水の物質がため池のプールに入り、ポンプの取水と一緒に運ばれます。'],
 'foot': '模式図。貯留はセルの地表と別に持つ量で、地盤の下の形を表すものではありません。'},
 'en': {
 'title': 'Inflow and outflow of the storage hrs of a pond (cells with fn_rscap > 0)',
 'pa': '(a) With spare capacity', 'pb': '(b) When full', 'pc': '(c) Ways the storage decreases',
 'cell': ['neighbour', 'pond cell', 'neighbour'],
 'cap': 'capacity rscap', 'hrs': 'storage hrs', 'surf': 'surface water',
 'da': 'Each step, the pond absorbs surface water up to the spare capacity rscap − hrs. If the spare capacity is '
       'enough, the surface of the pond cell becomes dry.',
 'db': 'Once full (hrs = rscap), it absorbs nothing and the surface water flows on.',
 'dc': 'Only pump intake (a pump whose intake cell is a pond draws from hrs; its reference is the depth, '
       'f_pump_ref = 1) and evaporation (from hrs after the surface water is used up) decrease it. Nothing '
       'returns to the surface.',
 'pump': 'pump', 'evap': 'evaporation', 'back': 'no return',
 'notes': ['Rain is added to the surface after the absorption of the step, and is absorbed in the next step.',
           'Without pumps or evaporation, once the capacity is filled the water flows as if there were no pond '
           '(an initial loss).',
           'Culverts, diversions, dams and lakes cannot use pond cells (the run stops at start-up).',
           'When water quality is computed, the matter in the absorbed water enters the pond pool and leaves '
           'with the pump intake.'],
 'foot': 'Schematic. The storage is kept apart from the surface of the cell; it does not depict a shape below '
         'the ground.'}}


def pond_panel(ax, x, y, t, stage):
    cw, gy = 160, y + 110                                        # セルの幅、地表の線
    for k in range(3):
        rect(ax, x + k * cw, gy, cw, 30, '#e4d9c8', zorder=1)
        line(ax, [(x + k * cw, gy - 80), (x + k * cw, gy + 30)], RULE, .7, z=2)
        text(ax, x + (k + .5) * cw, gy - 104, t['cell'][k], 8.8, MUTED, ha='center')
    line(ax, [(x + 3 * cw, gy - 80), (x + 3 * cw, gy + 30)], RULE, .7, z=2)
    line(ax, [(x, gy), (x + 3 * cw, gy)], '#8c7b63', 1.1, z=4)
    tx, ty, tw, th = x + cw + 20, gy + 70, cw - 40, 90           # 貯留(別枠)の枠
    fill = {'a': .35, 'b': 1.0, 'c': .7}[stage]
    rect(ax, tx, ty + th * (1 - fill), tw, th * fill, SEA_F, zorder=3)
    rect(ax, tx, ty, tw, th, 'none', INK, 1.3, zorder=5, ls=DASH)
    text(ax, tx + tw + 8, ty, t['cap'], 8.6, MUTED)
    text(ax, tx + tw / 2, ty + th - 22, t['hrs'], 8.6, ha='center')
    line(ax, [(x + cw + cw / 2, gy + 30), (x + cw + cw / 2, ty)], MUTED, .8, ls=DASH, z=4)
    if stage == 'a':
        rect(ax, x, gy - 22, cw, 22, SEA_F, zorder=3)
        arrow(ax, [(x + 40, gy - 34), (x + cw + 40, gy - 34)], INK, 1.6, size=10)
        arrow(ax, curve((x + cw + 60, gy - 30), [('Q', (x + cw + cw / 2, gy - 20), (x + cw + cw / 2, ty + th * (1 - fill) - 6))]),
              BLUE, 2.0, size=11, z=12)
        text(ax, x + 6, gy - 70, t['surf'], 8.6, MUTED)
    elif stage == 'b':
        rect(ax, x, gy - 22, 3 * cw, 22, SEA_F, zorder=3)
        arrow(ax, [(x + 40, gy - 34), (x + 3 * cw - 30, gy - 34)], INK, 1.6, size=10)
        text(ax, x + 6, gy - 70, t['surf'], 8.6, MUTED)
    else:
        arrow(ax, [(tx + tw, ty + th - 30), (x + 3 * cw - 12, ty + th - 30)], INK, 1.8, size=11, z=12)
        text(ax, x + 3 * cw - 12, ty + th - 22, t['pump'], 8.8, ha='right')
        for k, dx in enumerate((-22, 0, 22)):
            xx = tx + tw / 2 + dx
            arrow(ax, curve((xx, ty - 4), [('C', (xx - 8, ty - 40), (xx + 8, ty - 70), (xx, gy - 50))]),
                  MUTED, 1.2, size=8, z=12)
        text(ax, tx + tw / 2 + 36, gy - 70, t['evap'], 8.8, MUTED)
        xx = tx - 26
        arrow(ax, [(xx, ty + 20), (xx, gy - 8)], RULE, 1.4, size=9, z=11)
        yy = (ty + 20 + gy) / 2
        for s in (-1, 1):
            line(ax, [(xx - 8, yy - 8 * s), (xx + 8, yy + 8 * s)], LEAK, 2.0, z=14)
        text(ax, xx - 14, yy, t['back'], 8.6, LEAK, ha='right', va='center')
    return ty + th


def build_pond(lang):
    t = T4[lang]
    fig, ax = canvas(1000)
    text(ax, LEFT, 30, t['title'], 12.5, weight='bold')
    pw, gap = 480, (RIGHT - LEFT - 3 * 480) / 2
    y0 = 100
    yb = 0
    for k, key in enumerate(('a', 'b', 'c')):
        x = LEFT + k * (pw + gap)
        text(ax, x, y0, t['p' + key], 10.6, weight='bold')
        yy = pond_panel(ax, x, y0 + 70, t, key)
        yb = max(yb, mparagraph(ax, x, yy + 24, t['d' + key], pw, 9.2))
    y = bullets(ax, LEFT, yb + 30, t['notes'], RIGHT - LEFT)
    fit_height(fig, ax, footer(ax, y + 6, t['foot']))
    return fig


def draw(lang):
    if lang not in T: raise ValueError('lang must be ja or en')
    with drawing_style():
        out = draw_layers(lang)
        export(build_mask(lang), 'geoinfo_mask', lang)
        export(build_seawall(lang), 'geoinfo_seawall', lang)
        export(build_pond(lang), 'geoinfo_pond', lang)
    return out
