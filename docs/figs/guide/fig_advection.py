"""advection supplement: native bilingual schematic and unchanged numerical curves.

Regenerate only this page with make_guide_figs.py advection.
"""
from _terms import *

M = {'ja': {'a': '(a) 線 k 上の面値の再構成(面 c、q_c > 0 の場合)',
        'b': '(b) 限定器 $\\psi$(r)',
        'flow': '流れ q_c > 0',
        'face': '面 c',
        'cell_c': 'セル c',
        'cell_n': 'セル n',
        's2': 'スキーム 2: ū_c = u_m(1 次風上)',
        's3': 'スキーム 3: ū_c = u_m + $\\psi$(r)/2 · (u_e − u_m)',
        'r': 'r = (u_m − u_mm)/(u_e − u_m)',
        'vl': 'van Leer  $\\psi$ = (r + |r|)/(1 + |r|)',
        'central': '$\\psi$ = 1: 中心差分',
        'lw': '$\\psi$ = r',
        'tvd': 'TVD 領域内の比較帯（本文 §4.3）',
        'upwind': '$\\psi$ = 0: 1 次風上(スキーム 2)',
        'ext': 'r ≤ 0（勾配の符号反転など）で ψ = 0 → 1次風上',
        'xlabel': 'r(風上側勾配 / 風下側勾配)'},
 'en': {'a': '(a) Face-value reconstruction on line k (face c, q_c > 0)',
        'b': '(b) Limiter $\\psi$(r)',
        'flow': 'flow q_c > 0',
        'face': 'face c',
        'cell_c': 'cell c',
        'cell_n': 'cell n',
        's2': 'scheme 2: ū_c = u_m (first-order upwind)',
        's3': 'scheme 3: ū_c = u_m + $\\psi$(r)/2 · (u_e − u_m)',
        'r': 'r = (u_m − u_mm)/(u_e − u_m)',
        'vl': 'van Leer  $\\psi$ = (r + |r|)/(1 + |r|)',
        'central': '$\\psi$ = 1: central',
        'lw': '$\\psi$ = r',
        'tvd': 'Comparison band within the TVD region (§4.3)',
        'upwind': '$\\psi$ = 0: first-order upwind (scheme 2)',
        'ext': 'r ≤ 0 (e.g. opposite slopes): ψ = 0 → first-order upwind',
        'xlabel': 'r (upwind slope / downwind slope)'}}

CV = {'ja': {
 'a':'(a) スキーム1：セル中心で勾配を求め、エッジへ投影',
 'b':'(b) スキーム2・3：軸エッジの検査体積',
 'c':'(c) スキーム2・3：対角エッジの検査体積',
 'steps':['各セルで3×3の重み付き差分（風上側を重く）',
          'セルの移流項 T = −(u·∇)u を計算',
          '両側セルの T を平均し、法線方向へ投影 → Aₑ'],
 'stencil':'青：セルcの3×3 ／ 黄：セルnの3×3 ／ 破線：実効4×3セル。1次元では5エッジ幅の平滑化。',
 'axis_dim':'L = Δx、W = Δy', 'diag_dim':'L = Δr、W = ΔxΔy/Δr',
 'local':'矢印は流束の正方向。c → n が線kの正方向、側方面は外向きが正。正方セルの例。',
 'flow':'流向面：q_c、q_n = セル流量(m, n)のk方向投影。',
 'side':'側方面：面を横切るリンクの実流量の和（対角エッジは点線の2本の平均、\n軸エッジは点線の2本の半分ずつ＋面を横切る斜めリンク2本）。流入時の流速は\n平行なリンク u_t±（1次風上。対角エッジは面の前後の2本の平均）。',
 'area':'橙：運動量検査体積（面積 L×W）。正方セルでは軸・対角ともセル1個分。',
 'legend':'● セル中心：h, z, u, v, m, n    ■／◇ エッジ：uv, mn    橙の印：更新対象 u_e',
}, 'en': {
 'a':'(a) Scheme 1: cell-centre gradients, then projection to the edge',
 'b':'(b) Schemes 2, 3: control volume of an axis edge',
 'c':'(c) Schemes 2, 3: control volume of a diagonal edge',
 'steps':['Weighted 3×3 differences at each cell (upwind side weighted more)',
          'Compute cell advection T = −(u·∇)u',
          'Average T from the two cells, then project onto the normal → Aₑ'],
 'stencil':'Blue: 3×3 stencil at c. Yellow: 3×3 at n. Dashed: effective 4×3 cells; five-edge smoothing in 1D.',
 'axis_dim':'L = Δx, W = Δy', 'diag_dim':'L = Δr, W = ΔxΔy/Δr',
 'local':'Arrows show positive flux directions: c → n along k; outward on lateral faces. Square-cell examples.',
 'flow':'Flow-direction faces: q_c, q_n project cell flux (m, n) onto k.',
 'side':'Lateral faces: sum of the link fluxes crossing the face. Diagonal edge:\nmean of the two dotted links; axis edge: half of each dotted link plus the two\ncrossing diagonal links. Inflow uses the parallel links u_t± (first-order upwind;\nfor a diagonal edge, the mean of the two before and after the face).',
 'area':'Orange: momentum control volume, area L×W. One cell area for both axis and diagonal edges.',
 'legend':'● Cell centres: h, z, u, v, m, n    ■ / ◇ Edges: uv, mn    Orange marker: target u_e',
}}


def cv_geometry(diagonal=False):
    c=np.array([2.5,3.5]) if diagonal else np.array([3.5,1.5])
    n=c+([1,-1] if diagonal else [1,0])
    d=(n-c)/np.linalg.norm(n-c);t=np.array([-d[1],d[0]])
    L=np.linalg.norm(n-c);W=1/np.sqrt(2) if diagonal else 1.   # 対角は ΔxΔy/Δr(面積はセル 1 個分)
    poly=np.array([c-t*W/2,n-t*W/2,n+t*W/2,c+t*W/2])
    return c,n,d,t,L,W,poly


def build_cv(lang):
    t=CV[lang];fig,ax=canvas(1430)
    text(ax,48,32,t['a'],13,weight='bold')
    x,y,d=80,130,85
    rect(ax,x+d,y,3*d,3*d,'#dbe8fa',gid='stencil-c')
    rect(ax,x+2*d,y,3*d,3*d,'#fbefd8',alpha=.75,gid='stencil-n')
    grid(ax,x,y,6,3,d)
    rect(ax,x+d,y,4*d,3*d,'none',ORANGE,1.5,gid='stencil-union',ls='--')
    for i in range(6):
        for j in range(3):dot(ax,(x+(i+.5)*d,y+(j+.5)*d))
    for i,col,name in [(2,BLUE,'c'),(3,'#ac7a28','n')]:
        p=np.array([x+(i+.5)*d,y+1.5*d])
        for a in [-1,0,1]:
            for b in [-1,0,1]:
                if a or b:line(ax,[p+np.array([a,b])*20,p+np.array([a,b])*62],col,.9)
        text(ax,p[0]-15,p[1]-12,name,11,color=col,ha='right',va='bottom',weight='bold',bbox=dict(fc='white',ec='none',pad=.3))
    edge(ax,(x+3*d,y+1.5*d),ORANGE,gid='scheme1-edge')
    text(ax,x+3*d,y+1.5*d+24,'$u_e$',11,color=ORANGE,ha='center',bbox=dict(fc='white',ec='none',pad=.3))
    for i,s in enumerate(t['steps']):
        rect(ax,720,135+i*83,1032,66,'#f4f5f2')
        text(ax,740,152+i*83,str(i+1),11,color=BLUE,weight='bold')
        block(ax,786,152+i*83,s,940,10)
    block(ax,48,424,t['stencil'],1704,10,color=MUTED)
    line(ax,[(48,479),(1752,479)],RULE,.9)
    text(ax,48,514,t['b'],12.5,weight='bold');text(ax,970,514,t['c'],12.5,weight='bold')
    text(ax,48,564,t['local'],9.7,color=MUTED)
    for diag,x0,y0,dd,nx,ny in [(False,70,701,86,7,3),(True,1060,653,79,6,6)]:
        c,n,dv,tv,L,W,poly=cv_geometry(diag)
        pos=lambda p:np.array([x0,y0])+np.asarray(p)*dd
        mid=(c+n)/2
        grid(ax,x0,y0,nx,ny,dd)
        patch=Polygon(pos(poly),fc='#fdf1dc',ec='#d9922a',lw=1.8,zorder=3,gid='cv-diag' if diag else 'cv-axis');ax.add_patch(patch)
        for i in range(nx):
            for j in range(ny):dot(ax,pos([i+.5,j+.5]))
        for v,name in zip([-2,-1,0,1,2],['mm','m','e','p','pp']):
            p=pos(mid+v*(n-c));edge(ax,p,ORANGE if v==0 else BLUE,diag,gid=('diag-' if diag else 'axis-')+name)
            if diag and v==0:
                text(ax,p[0]-14,p[1]-14,'$u_e$',10,color=ORANGE,ha='right')
            else:
                text(ax,p[0]+(24 if diag else 0),p[1]+(4 if diag else 19),'$u_{'+name+'}$',10,color=ORANGE if v==0 else BLUE,ha='left' if diag else 'center')
        for sign,name in [(1,'+'),(-1,'−')]:
            # 平行なリンク: 軸は横の隣の 1 本、対角は面の前後にある反対偶奇の 2 本(横断方向に W、線 k 方向に ±L/2)
            ps=[mid+sign*tv*W+a*dv*L/2 for a in (-1,1)] if diag else [mid+sign*tv*W]
            for q in ps:edge(ax,pos(q),GREEN,diag)
            if diag:   # 対角は、横断方向の外側の 1 本の横に(流向面の q の文字と重ならないように)
                p=pos(ps[1] if sign>0 else ps[0])
                text(ax,p[0]+(12 if sign>0 else -12),p[1],'u_t'+name,9.4,color=GREEN,ha='left' if sign>0 else 'right',va='center')
            else:
                p=pos(ps[-1])
                text(ax,p[0]+21,p[1]-24,'u_t'+name,9.4,color=GREEN)
            face=mid+sign*tv*W/2
            arrow(ax,[pos(face-sign*tv*.23),pos(face+sign*tv*(.27 if diag else .42))],'#d9922a',1.25)
        # Streamwise face fluxes point c -> n; the lateral fluxes point outward.
        for p,shift,key in [(c,-.33,'c'),(n,.33,'n')]:
            pp=p+tv*.22
            arrow(ax,[pos(pp-dv*.25),pos(pp+dv*.25)],'#d9922a',1.3)
            q=pos(p-dv*.32-tv*.47) if key=='c' else pos(p+dv*.56-tv*.69)
            text(ax,*q,'q_'+key,10,color='#b2791a',ha='center')
        text(ax,*pos(c-tv*.14),'c',10,ha='center',va='bottom')
        text(ax,*pos(n-tv*.14),'n',10,ha='center',va='bottom')
        # 面を横切るリンク: 軸は横の隣のセルへの軸リンク、対角は横断方向の斜めリンク(長さ Δr)
        for p in [c,n]:line(ax,[pos(p),pos(p+tv*(np.sqrt(2) if diag else 1.))],GREEN,1.0,ls=':',z=5)
        if diag:
            text(ax,995,1159,t['diag_dim'],10.5,color='#b2791a')
        else:
            dimension(ax,(pos(c)[0],661),(pos(n)[0],661),'L',(pos(mid)[0],625))
            dimension(ax,pos(mid+dv*3.2-tv*W/2),pos(mid+dv*3.2+tv*W/2),'W',pos(mid+dv*3.7-tv*.16))
            block(ax,48,1060,t['axis_dim'],820,10.5,color='#b2791a')
            block(ax,48,1107,t['flow'],825,10)
    block(ax,970,1205,t['side'],782,9.6,color=GREEN)
    block(ax,48,1305,t['area'],880,10)
    text(ax,48,1367,t['legend'],9.8,color=MUTED)
    return fig


def build_muscl(lang):
    t=M[lang];fig,base=canvas(1050)
    text(base,48,32,'(a) '+('面cの再構成：q_c > 0' if lang=='ja' else 'Reconstruction at face c: q_c > 0'),13,weight='bold')
    text(base,1000,32,t['b'],13,weight='bold')
    ax=plot_axes(fig,65,117,835,470);ax.axis('off')
    xs=np.array([0,1,2,3,4]);us=np.array([.35,.45,.95,1.05,1.08])
    for x in xs:ax.axvline(x,color=RULE,lw=.8)
    ax.axvspan(1,2,color='#dbe8fa',alpha=.5);ax.axvspan(2,3,color='#fbefd8',alpha=.5)
    ax.axvline(1.5,color='#d9922a',lw=1.6,ls='--')
    ax.plot(xs,us,'o',color=BLUE,ms=6,gid='edge-values')
    for x,u,name in zip(xs,us,['mm','m','e','p','pp']):
        ax.text(x,u-.105,'$u_{'+name+'}$',fontsize=10,color=ORANGE if name=='e' else BLUE,ha='center',va='top')
    d=us[2]-us[1];r=(us[1]-us[0])/d;psi=(r+abs(r))/(1+abs(r));f3=us[1]+.5*psi*d
    ax.plot([1,1.5],[us[1],us[1]],color='#8fbf6a',lw=1.4)
    ax.plot([1.5],[us[1]],'s',color='#8fbf6a',ms=8,mfc='white',mew=1.6,gid='face-upwind')
    ax.plot([1,1.5],[us[1],f3],color=ORANGE,lw=1.6)
    ax.plot([1.5],[f3],'D',color=ORANGE,ms=7,gid='face-muscl')
    ax.text(1.70,us[1]-.01,'2',color=GREEN,fontsize=10,va='top')
    ax.text(1.70,f3+.025,'3',color=ORANGE,fontsize=10,va='bottom')
    ax.annotate('',xy=(.9,1.3),xytext=(.1,1.3),arrowprops={'arrowstyle':'-|>','color':BLUE,'lw':1.4})
    ax.text(.5,1.4,t['flow'],fontsize=9.5,ha='center',color=BLUE)
    ax.text(1.5,1.49,t['face'],fontsize=10,ha='center',color='#b2791a',bbox=dict(fc='#eef3fa',ec='none',pad=1))
    for x,key in [(1.20,'cell_c'),(2.5,'cell_n')]:ax.text(x,.08,t[key],fontsize=9,ha='center',color=MUTED)
    ax.set(xlim=(-.3,4.6),ylim=(0,1.6))
    for yy,key,col in [(631,'s2',GREEN),(691,'s3',ORANGE),(751,'r',ORANGE)]:block(base,48,yy,t[key],870,10,color=col)
    text(base,48,831,'r = 0.2,  ψ = 1/3,  ū_c = 0.5333…',10.5,color=ORANGE)
    block(base,48,900,'左図の5つの値：0.35, 0.45, 0.95, 1.05, 1.08。側方面の再構成は1次風上です。' if lang=='ja' else 'Five edge values: 0.35, 0.45, 0.95, 1.05, 1.08. Lateral faces remain first-order upwind.',870,9.7,color=MUTED)
    ax=plot_axes(fig,1050,117,692,470)
    rr=np.linspace(-1,4,400)
    lo=np.clip(np.minimum(rr,1),0,None);hi=np.clip(np.minimum(2*rr,2),0,None)
    ax.fill_between(rr,lo,hi,color='#eef3fa',zorder=0,gid='tvd-region')
    ax.plot(rr,(rr+np.abs(rr))/(1+np.abs(rr)),color=ORANGE,lw=2,gid='van-leer')
    ax.axhline(1,color=BLUE,lw=1,ls='--');ax.plot(rr,rr,color=MUTED,lw=.9,ls=':');ax.axhline(0,color=GREEN,lw=1,ls='-.')
    ax.set(xlim=(-1,4),ylim=(-.2,2.5),xlabel=t['xlabel'],ylabel=r'$\psi(r)$')
    legend_rows(base,1000,673,[(ORANGE,'-',t['vl']),(BLUE,'--',t['central']),(MUTED,':',t['lw']),(GREEN,'-.',t['upwind'])],752,58,9)
    rect(base,1000,922,32,22,'#eef3fa');text(base,1059,920,t['tvd'],9.5)
    block(base,1000,976,t['ext'],752,9.2,color=MUTED)
    return fig


def draw_cv(lang):
    with drawing_style():return export(build_cv(lang),'advection_cv',lang)


def draw_muscl(lang):
    with drawing_style():return export(build_muscl(lang),'advection_muscl',lang)


# ------------------------------------------------------------------ 既定の規則の図(本文の「既定の計算の要点」と §4.4)
PURPLE = '#9a3fb0'                     # 面のセルへ実際に入ってくる水
LAND, CHAN, FILM, POOL = '#f1ece3', '#8fb9ea', '#e6f0fb', '#b7d1f1'
CVF, CVE, CVT = '#fdf1dc', '#d9922a', '#b2791a'
BOX = '#f6f5f2'


def cxy(x0, y0, d, i, j):
    """セル (i, j)(列 i、上から行 j)の中心のピクセル座標。"""
    return np.array([x0 + (i + .5) * d, y0 + (j + .5) * d])


def cells(ax, x0, y0, d, nc, nr, fill=None, base='white'):
    fill = fill or {}
    for i in range(nc):
        for j in range(nr):
            rect(ax, x0 + i * d, y0 + j * d, d, d, fill.get((i, j), base))
    grid(ax, x0, y0, nc, nr, d)
    for i in range(nc):
        for j in range(nr):
            dot(ax, cxy(x0, y0, d, i, j))


def flow(ax, a, b, color, lw=2.0, size=12, s0=14, s1=20, ls='-', off=(0, 0)):
    """セル中心 a から b への流れの矢印(両端を縮める。off で横へずらす)。"""
    a = np.asarray(a, float) + off; b = np.asarray(b, float) + off
    v = (b - a) / np.linalg.norm(b - a)
    return arrow(ax, [a + v * s0, b - v * s1], color, lw, ls=ls, size=size)


def rows(ax, x, y, items, size=9.6, step=29):
    """(文字列, 色) を 1 行ずつ置く。数式を含むので折り返さない。次の行の y を返す。"""
    for s, col in items:
        text(ax, x, y, s, size, color=col)
        y += step
    return y


def cv_rect(ax, x, y, w, h):
    rect(ax, x, y, w, h, CVF, CVE, 1.8, zorder=3)


def film_mark(ax, x, y, d):
    rect(ax, x + 6, y + 6, d - 12, d - 12, 'none', BLUE, .9, ls=(0, (3, 3)), zorder=3)


RU = {'ja': {
 'title': 'エッジ e(c → n)の検査体積と、水が入る面の風上の値',
 'fc': '面 c', 'fn': '面 n', 'ft': '面 +t', 'ftm': '面 −t', 'k': '線 k',
 'linek': '線 k の\n上流のリンク', 'par': r'平行なリンク $u_\parallel$',
 'in_c': '面のセル c へ\n入ってくる水', 'in_t': '面を横切って\n入ってくる水',
 'note': '白は濡れたセル。橙の四角が更新するエッジ e、橙の領域が検査体積。',
 'b1': '流向面 c(水が入るとき)',
 'l1': [(r'$\bar u_k$:線 k の上流のリンクの値(MUSCL。§4.3)', BLUE),
        (r'$w$:そのリンクが、面のセルへ入ってくる水を代表する分(§4.4.2)', INK),
        (r'$\bar u_p$:面のセルへ入ってくる水から作る値(§4.4.3)', PURPLE),
        (r'$1-w$ の分では、到着した水の速さを上回る分の減速も数える(§4.4.3)', INK)],
 'b2': '側方面 ±t(水が入るとき)',
 'l2': [(r'$u_\parallel$:平行なリンクの流速', GREEN),
        (r'$w_t$:平行なリンクが、面を横切って入ってくる水を代表する分(§4.4.4)', INK),
        (r'$\Delta_\mathrm{join}$:別の向きから合流する水の運動量の不足分(§4.4.4)', PURPLE)],
 'b3': '移流項',
 'l3': [(r'水が出ていく面は $\bar u_f = u_e$(寄与 0)', INK),
        (r'海セル・区間流入のセルに接するエッジと、両側が乾いたエッジは $A_e = 0$(§4.4.1)', INK)],
}, 'en': {
 'title': 'Control volume of edge e (c → n) and the upwind values on inflow faces',
 'fc': 'face c', 'fn': 'face n', 'ft': 'face +t', 'ftm': 'face −t', 'k': 'line k',
 'linek': 'upstream link\non line k', 'par': r'parallel link $u_\parallel$',
 'in_c': 'water entering\nface cell c', 'in_t': 'water crossing\nthe face',
 'note': 'White: wet cells. Orange square: the edge e being updated; orange area: control volume.',
 'b1': 'Flow-direction face c (when water enters)',
 'l1': [(r'$\bar u_k$: value of the upstream link on line k (MUSCL; §4.3)', BLUE),
        (r'$w$: share of the water entering the face cell that this link represents (§4.4.2)', INK),
        (r'$\bar u_p$: value built from the water entering the face cell (§4.4.3)', PURPLE),
        (r'the $1-w$ part also counts the deceleration above the arrival speed (§4.4.3)', INK)],
 'b2': 'Lateral face ±t (when water enters)',
 'l2': [(r'$u_\parallel$: velocity of the parallel link', GREEN),
        (r'$w_t$: share of the water crossing the face that the parallel link represents (§4.4.4)', INK),
        (r'$\Delta_\mathrm{join}$: momentum deficit of water joining from another direction (§4.4.4)', PURPLE)],
 'b3': 'Advection term',
 'l3': [(r'Faces where water leaves: $\bar u_f = u_e$ (no contribution)', INK),
        (r'Edges touching sea cells or inflow-section cells, and edges dry on both sides: $A_e = 0$ (§4.4.1)', INK)],
}}


def build_rules(lang):
    t = RU[lang]; fig, ax = canvas(745)
    text(ax, 48, 32, t['title'], 12.5, weight='bold')
    x0, y0, d = 70, 150, 150
    cells(ax, x0, y0, d, 4, 3)
    cv_rect(ax, x0 + 1.5 * d, y0 + d, d, d)
    line(ax, [(x0 - 10, y0 + 1.5 * d), (x0 + 4 * d + 10, y0 + 1.5 * d)], MUTED, .9, ls=':', z=4)
    text(ax, x0 + 4 * d - 6, y0 + 1.5 * d - 6, t['k'], 9.5, color=MUTED, ha='right', va='bottom')
    C = lambda i, j: cxy(x0, y0, d, i, j)
    # 流向面 c: 線 k の上流のリンク(青)と、面のセル c へ入ってくる水(紫)
    flow(ax, C(0, 1), C(1, 1), BLUE, 2.6, 14, s1=24)
    for src in [(0, 0), (0, 2)]:
        flow(ax, C(*src), C(1, 1), PURPLE, 1.8, 12, s1=26)
    # 側方面 +t: 面を横切って入ってくる水(紫)
    flow(ax, C(1, 0), C(2, 1), PURPLE, 1.5, 11, s0=18, s1=26)
    flow(ax, C(2, 0), C(1, 1), PURPLE, 1.5, 11, s0=18, s1=26)
    edge(ax, (x0 + d, y0 + 1.5 * d), BLUE)
    edge(ax, (x0 + 2 * d, y0 + 1.5 * d), ORANGE)
    text(ax, x0 + 2 * d + 9, y0 + 1.5 * d + 8, '$u_e$', 11, color=ORANGE)
    for jj in (.5, 2.5):
        edge(ax, (x0 + 2 * d, y0 + jj * d), GREEN)
    text(ax, x0 + 2 * d, y0 + 14, t['par'], 9.5, color=GREEN, ha='center',
         bbox=dict(fc='white', ec='none', pad=1))
    text(ax, x0 + 12, y0 + 1.5 * d + 14, t['linek'], 9.2, color=BLUE)
    text(ax, x0 + 10, y0 + 2.5 * d + 18, t['in_c'], 9.2, color=PURPLE)
    text(ax, x0 + 3 * d + 12, y0 + 40, t['in_t'], 9.2, color=PURPLE)
    for (i, j), name in [((0, 1), 'B'), ((1, 1), 'c'), ((2, 1), 'n')]:
        p = C(i, j); text(ax, p[0] + 9, p[1] - 30, name, 12, weight='bold')
    for x, key in [(x0 + 1.5 * d, 'fc'), (x0 + 2 * d, 'ftm'), (x0 + 2.5 * d, 'fn')]:
        text(ax, x, y0 + 2 * d + 6, t[key], 9, color=CVT, ha='center')
    text(ax, x0 + 1.5 * d - 6, y0 + d - 4, t['ft'], 9, color=CVT, ha='right', va='bottom')
    block(ax, 48, y0 + 3 * d + 22, t['note'], 640, 9, color=MUTED)
    # 右: 式
    bx, bw = 720, 1032
    for y, h, col, head, formula, items in [
            (96, 214, BLUE, t['b1'], r'$\bar u_c = u_e + w\,(\bar u_k - u_e) + (1-w)\,(\bar u_p - u_e)$', t['l1']),
            (326, 184, GREEN, t['b2'], r'$\bar u_t = u_e + w_t\,(u_\parallel - u_e) + (1-w_t)\,\Delta_\mathrm{join}$', t['l2']),
            (526, 196, ORANGE, t['b3'], r'$A_e = -\dfrac{\ell_m}{\bar h_e\,L_k W_k}\,\sum_f\,Q_f\,(\bar u_f - u_e)$', t['l3'])]:
        rect(ax, bx, y, bw, h, BOX)
        rect(ax, bx, y, 5, h, col)
        text(ax, bx + 24, y + 12, head, 11, weight='bold')
        tall = 'dfrac' in formula      # 分数の式は、見出しと重ならないように下げる
        text(ax, bx + 24, y + (58 if tall else 44), formula, 13)
        rows(ax, bx + 24, y + (126 if tall else 86), items)
    return fig


ST = {'ja': {
 'a': '(a) 面のセル c へ水を運ぶリンク',
 'b': '(b) 供給元 B が、ほとんど流れていない角のセル',
 'c': '(c) 一様な流れでの流量の比',
 'la': [(BLUE, '-', r'線 k のリンク(B → c):$\omega = 1$'),
        (PURPLE, '-', r'前向きのリンク:$\omega = \theta + (1-\theta)(1-\omega_o)\,w_3$'),
        (None, None, r'$\theta = \min(1,\ \kappa\,Q_k/Q_l)$'),
        (MUTED, '-', r'直交・後ろ向きのリンク:$\omega = w_3$')],
 'na': '軸エッジの例。対角エッジでは、前向きのリンクは軸のリンク 2 本',
 'pool': '深いが、ほとんど\n流れていない', 'main': r'本流 $Q_l$ 大', 'qk': r'$Q_k$ 小',
 'lb': [('B(薄い青):深いが、ほとんど流れていない角のセル。', INK),
        ('水の大部分は、前向きのリンクから c へ入る。', INK),
        (r'$\theta = \kappa\,Q_k/Q_l \ll 1$ なので $w \ll 1$。B の遅い流速は、', INK),
        ('面の流束のうち B から来る分にだけ掛かる。', INK),
        (r'残りの $1-w$ の分は、面のセルへ入ってくる', PURPLE),
        ('水から作る(§4.4.3)。', PURPLE)],
 'cx': 'エッジと流れの向きのなす角 φ (°)', 'cy': r'$Q_k/Q_l$',
 'kap': r'$1/\kappa = 0.5$', 'w1': r'$\theta = 1$',
 'lc': [(r'$Q_k/Q_l = \cos\varphi\,/\cos(\varphi - 45^\circ)$', INK),
        (r'0.5 以上($\varphi \leq 61^\circ$)なら $\theta = 1$ で、$w = 1$', INK)],
}, 'en': {
 'a': '(a) Links carrying water into face cell c',
 'b': '(b) Donor B is a corner cell with almost no flow',
 'c': '(c) Flow ratio in uniform flow',
 'la': [(BLUE, '-', r'link on line k (B → c): $\omega = 1$'),
        (PURPLE, '-', r'forward links: $\omega = \theta + (1-\theta)(1-\omega_o)\,w_3$'),
        (None, None, r'$\theta = \min(1,\ \kappa\,Q_k/Q_l)$'),
        (MUTED, '-', r'orthogonal and backward links: $\omega = w_3$')],
 'na': 'Axis edge shown. On a diagonal edge, the forward links are the axis links.',
 'pool': 'deep, with\nalmost no flow', 'main': r'main flow, large $Q_l$', 'qk': r'small $Q_k$',
 'lb': [('B (light blue): a deep corner cell with almost no flow.', INK),
        ('Most water enters c through the forward link.', INK),
        (r'$\theta = \kappa\,Q_k/Q_l \ll 1$, so $w \ll 1$. The slow velocity of B', INK),
        ('multiplies only the part of the face flux from B.', INK),
        (r'The remaining $1-w$ is built from the water', PURPLE),
        ('entering the face cell (§4.4.3).', PURPLE)],
 'cx': 'angle φ between the edge and the flow (°)', 'cy': r'$Q_k/Q_l$',
 'kap': r'$1/\kappa = 0.5$', 'w1': r'$\theta = 1$',
 'lc': [(r'$Q_k/Q_l = \cos\varphi\,/\cos(\varphi - 45^\circ)$', INK),
        (r'At 0.5 or more ($\varphi \leq 61^\circ$), $\theta = 1$ and $w = 1$', INK)],
}}


def build_stream(lang):
    t = ST[lang]; fig, ax = canvas(760)
    # (a) リンクの分け方
    text(ax, 48, 32, t['a'], 12.5, weight='bold')
    x0, y0, d = 80, 100, 128
    cells(ax, x0, y0, d, 3, 3)
    cv_rect(ax, x0 + 1.5 * d, y0 + d, d / 2, d)
    C = lambda i, j: cxy(x0, y0, d, i, j)
    for src, col, lw in [((0, 1), BLUE, 2.6), ((0, 0), PURPLE, 2.0), ((0, 2), PURPLE, 2.0),
                         ((1, 0), MUTED, 1.4), ((1, 2), MUTED, 1.4), ((2, 0), MUTED, 1.4), ((2, 2), MUTED, 1.4)]:
        flow(ax, C(*src), C(1, 1), col, lw, 12, s0=16, s1=28)
    edge(ax, (x0 + 2 * d, y0 + 1.5 * d), ORANGE)
    text(ax, x0 + 2 * d + 8, y0 + 1.5 * d + 8, '$u_e$', 11, color=ORANGE)
    for (i, j), name in [((0, 1), 'B'), ((1, 1), 'c'), ((2, 1), 'n')]:
        p = C(i, j); text(ax, p[0] - 30, p[1] - 34, name, 12, weight='bold')
    y = y0 + 3 * d + 26
    for col, ls, s in t['la']:
        if col is not None:
            line(ax, [(48, y + 12), (88, y + 12)], col, 2.2, ls=ls)
        text(ax, 104 if col is not None else 130, y, s, 9.6, color=INK)
        y += 31
    block(ax, 48, y + 6, t['na'], 590, 9, color=MUTED)
    # (b) 格子に斜めの 1 セル幅の河道と、角のセル B
    text(ax, 650, 32, t['b'], 12.5, weight='bold')
    x0, y0, d = 672, 100, 104
    chan = [(0, 2), (1, 2), (2, 1), (3, 1), (4, 0)]
    cells(ax, x0, y0, d, 5, 3, {**{q: CHAN for q in chan}, (1, 1): POOL}, base=LAND)
    C = lambda i, j: cxy(x0, y0, d, i, j)
    cv_rect(ax, x0 + 2.5 * d, y0 + d, d, d)
    for a, b in [((0, 2), (1, 2)), ((2, 1), (3, 1)), ((3, 1), (4, 0))]:
        flow(ax, C(*a), C(*b), MUTED, 1.4, 10)
    flow(ax, C(1, 2), C(2, 1), PURPLE, 3.0, 15, s1=24)
    flow(ax, C(1, 1), C(2, 1), BLUE, 1.0, 8, s1=24)
    edge(ax, (x0 + 3 * d, y0 + 1.5 * d), ORANGE)
    text(ax, x0 + 3 * d + 8, y0 + 1.5 * d + 8, '$u_e$', 11, color=ORANGE)
    for (i, j), name in [((1, 1), 'B'), ((2, 1), 'c'), ((3, 1), 'n')]:
        p = C(i, j); text(ax, p[0] - 28, p[1] - 30, name, 12, weight='bold')
    p = C(1, 2); text(ax, p[0] + 30, p[1] + 14, t['main'], 9.2, color=PURPLE, bbox=dict(fc='white', ec='none', alpha=.85, pad=1))
    p = C(1, 1); text(ax, p[0] - 44, p[1] + 10, t['qk'], 9.2, color=BLUE)
    rows(ax, 650, y0 + 3 * d + 26, t['lb'], 9.6, 31)
    # (c) 一様な流れでの流量の比
    text(ax, 1262, 32, t['c'], 12.5, weight='bold')
    pa = plot_axes(fig, 1330, 100, 410, 300)
    ph = np.linspace(0, 90, 361); r = np.cos(np.radians(ph)) / np.cos(np.radians(ph - 45))
    phc = np.degrees(np.arctan((1 - .5 / np.sqrt(2)) / (.5 / np.sqrt(2))))
    pa.axvspan(0, phc, color='#eef3fa', zorder=0)
    pa.plot(ph, r, color=INK, lw=1.8)
    pa.axhline(.5, color=PURPLE, lw=1.2, ls='--')
    pa.axvline(phc, color=MUTED, lw=.9, ls=':')
    pa.text(3, .54, t['kap'], fontsize=9, color=PURPLE)
    pa.text(phc / 2, .12, t['w1'], fontsize=10, color=BLUE, ha='center')
    pa.text(phc + 2, 1.25, f'{phc:.0f}°', fontsize=9, color=MUTED)
    pa.set(xlim=(0, 90), ylim=(0, 1.5), xticks=[0, 15, 30, 45, 60, 75, 90])
    pa.set_xlabel(t['cx'], fontsize=9); pa.set_ylabel(t['cy'], fontsize=10)
    rows(ax, 1262, 470, t['lc'], 9.6, 31)
    return fig


BE = {'ja': {
 'a': '(a) 経路の値:屈曲の直後のエッジ e',
 'b': '(b) 到着した水の速さからの減速',
 'bank': '岸(壁・乾いたセル)\n→ $w = 0$', 'link': r'リンク $l$:$Q_l,\ s_l,\ h_{e,l}$',
 'edge': r'$u_e,\ Q_e$',
 'la': [(r'$\bar u_p = Q_\mathrm{in}\,/\,(W_e\,\breve h_\mathrm{in})$(c の流出の全部が e を通るとき)', INK),
        ('入ってきた水が、e の幅で、入ってきたときの水深のまま流れたときの流速。', INK),
        (r'$\breve h_\mathrm{in}$:入ってくる水の水深(流量と速さで重み付けた平均)', INK),
        (r'水深が変わらなければ $\bar u_p = u_e$(等流の屈曲に損失を作らない)', INK)],
 'cc': '面のセル c', 'cn': 'セル n', 'ce': 'エッジ e', 'surf': '水面',
 'eline': '到着した水の\nエネルギー水頭 $\\eta_c + a^2/2g$',
 'ha': r'$a^2/2g$', 'hu': r'$u_e^2/2g$', 'over': '超える分を\n減速として数える',
 'lb': [(r'$\Delta(\partial u_e/\partial t) = -(1-w)\,\max(u_e^2 - a^2,\ 0)\,/\,(2L_e)$', INK),
        (r'移流項 $u\,\partial u/\partial x = \partial(u^2/2)/\partial x$ を、到着した速さ $a$ から $u_e$ までの差で表した形。', INK),
        (r'定常では $\eta_n + u_e^2/2g = \eta_c + a^2/2g$ −(摩擦の分)。$u_e \leq a$ のときは何もしない。', INK)],
}, 'en': {
 'a': '(a) Path value: the edge e just after a bend',
 'b': '(b) Deceleration above the arrival speed',
 'bank': 'bank (wall, dry cell)\n→ $w = 0$', 'link': r'link $l$: $Q_l,\ s_l,\ h_{e,l}$',
 'edge': r'$u_e,\ Q_e$',
 'la': [(r'$\bar u_p = Q_\mathrm{in}\,/\,(W_e\,\breve h_\mathrm{in})$ (when all the outflow of c passes e)', INK),
        ('Velocity of the entering water through the width of e at its arrival depth.', INK),
        (r'$\breve h_\mathrm{in}$: depth of the entering water (mean weighted by discharge and speed)', INK),
        (r'With no change in depth, $\bar u_p = u_e$ (no loss in a bend of uniform flow)', INK)],
 'cc': 'face cell c', 'cn': 'cell n', 'ce': 'edge e', 'surf': 'water surface',
 'eline': 'energy head of the\narriving water $\\eta_c + a^2/2g$',
 'ha': r'$a^2/2g$', 'hu': r'$u_e^2/2g$', 'over': 'the excess is\ncounted as deceleration',
 'lb': [(r'$\Delta(\partial u_e/\partial t) = -(1-w)\,\max(u_e^2 - a^2,\ 0)\,/\,(2L_e)$', INK),
        (r'The advection term $u\,\partial u/\partial x = \partial(u^2/2)/\partial x$ taken from the arrival speed $a$ to $u_e$.', INK),
        (r'In steady flow $\eta_n + u_e^2/2g = \eta_c + a^2/2g$ minus friction. Nothing is done when $u_e \leq a$.', INK)],
}}


def build_bend(lang):
    t = BE[lang]; fig, ax = canvas(690)
    # (a) L 字の 1 セル幅の河道
    text(ax, 48, 32, t['a'], 12.5, weight='bold')
    x0, y0, d = 90, 100, 128
    chan = [(1, 2), (1, 1), (2, 1), (3, 1)]
    cells(ax, x0, y0, d, 4, 3, {q: CHAN for q in chan}, base=LAND)
    C = lambda i, j: cxy(x0, y0, d, i, j)
    cv_rect(ax, x0 + 1.5 * d, y0 + d, d, d)
    flow(ax, C(1, 2), C(1, 1), PURPLE, 2.8, 15, s1=24, off=(-16, 0))
    flow(ax, C(2, 1), C(3, 1), MUTED, 1.4, 10)
    edge(ax, (x0 + 2 * d, y0 + 1.5 * d), ORANGE)
    text(ax, x0 + 2 * d + 8, y0 + 1.5 * d + 10, t['edge'], 10.5, color=ORANGE)
    dimension(ax, (x0 + d, y0 + 2 * d + 14), (x0 + 2 * d, y0 + 2 * d + 14), '$W_l$', (x0 + 2 * d + 22, y0 + 2 * d + 4))
    dimension(ax, (x0 + 2 * d + 14, y0 + d), (x0 + 2 * d + 14, y0 + 2 * d), '$W_e$', (x0 + 2 * d + 40, y0 + d + 8))
    for (i, j), name in [((0, 1), 'B'), ((1, 1), 'c'), ((2, 1), 'n')]:
        p = C(i, j); text(ax, p[0] + 10, p[1] - 34, name, 12, weight='bold')
    text(ax, x0 + 8, y0 + 1.5 * d + 6, t['bank'], 9, color=MUTED)
    p = C(1, 2); text(ax, p[0] + 14, p[1] + 8, t['link'], 9.4, color=PURPLE, bbox=dict(fc=CHAN, ec='none', alpha=.0, pad=0))
    rows(ax, 48, y0 + 3 * d + 34, t['la'], 9.6, 31)
    # (b) エネルギー水頭の模式図(縦断)
    text(ax, 930, 32, t['b'], 12.5, weight='bold')
    xc0, xe, xn1, bed = 990, 1270, 1550, 470
    etac, etan = 330, 392
    rect(ax, xc0, etac, xe - xc0, bed - etac, WATER)
    rect(ax, xe, etan, xn1 - xe, bed - etan, WATER)
    rect(ax, xc0, bed, xn1 - xc0, 26, SOIL)
    line(ax, [(xc0, bed), (xn1, bed)], BED, 1.2)
    line(ax, [(xc0, etac), (xe, etac)], BLUE, 1.4)
    line(ax, [(xe, etan), (xn1, etan)], BLUE, 1.4)
    line(ax, [(xe, 200), (xe, bed)], CVE, 1.4, ls='--', z=4)
    text(ax, (xc0 + xe) / 2, bed + 34, t['cc'], 9.5, ha='center')
    text(ax, (xe + xn1) / 2, bed + 34, t['cn'], 9.5, ha='center')
    text(ax, xe, 186, t['ce'], 9.5, color=CVT, ha='center', va='bottom')
    text(ax, xc0 + 8, etac + 8, r'$\eta_c$', 10, color=BLUE)
    text(ax, xn1 - 8, etan + 8, r'$\eta_n$', 10, color=BLUE, ha='right')
    ea = 42; eu = 162
    E = etac - ea
    line(ax, [(xc0 - 10, E), (xn1 + 30, E)], PURPLE, 1.4, ls='--')
    text(ax, xc0 - 10, E - 8, t['eline'], 9.5, color=PURPLE, va='bottom')
    xa = xc0 + 70
    rect(ax, xa - 9, E, 18, ea, PURPLE, alpha=.75, zorder=5)
    text(ax, xa + 16, E + ea / 2, t['ha'], 10, color=PURPLE, va='center')
    xb = xe + 90
    rect(ax, xb - 9, E, 18, etan - E, ORANGE, alpha=.55, zorder=5)
    rect(ax, xb - 9, etan - eu, 18, eu - (etan - E), 'none', ORANGE, 1.4, hatch='////', zorder=5)
    text(ax, xb + 16, (E + etan) / 2, t['hu'], 10, color=ORANGE, va='center')
    text(ax, xb + 16, etan - eu - 2, t['over'], 9.2, color=ORANGE)
    arrow(ax, [(xc0 + 130, etac + 46), (xe - 26, etac + 46)], PURPLE, 2.0, size=13)
    arrow(ax, [(xe + 26, etan + 40), (xn1 - 30, etan + 40)], ORANGE, 2.6, size=14)
    text(ax, xc0 + 130, etac + 56, '$a$', 11, color=PURPLE)
    text(ax, xe + 150, etan + 50, '$u_e$', 11, color=ORANGE)
    rows(ax, 930, 562, t['lb'], 9.6, 31)
    return fig


LA = {'ja': {
 'a': '(a) 側方面 +t と平行リンク(軸エッジ)',
 'b': r'(b) 平行リンクが岸の薄い水膜のとき:$R^{\prime}$ が小さい',
 'c': r'(c) 平行リンクが隣を走る速い本流のとき:$R$ が小さい',
 'd': '(d) 別の向きから合流する水:合流の不足分',
 'par': r'平行リンク $u_\parallel$', 'ft': '面 +t', 'cross': '面を横切って入ってくる水\n(軸のリンクは半分ずつ)',
 'la': [(r'$\bar u_t = u_e + w_t\,(u_\parallel - u_e) + (1-w_t)\,\Delta_\mathrm{join},\quad w_t = w_\mathrm{dry}\,R^{\prime}\,R$', INK),
        (r'$w_\mathrm{dry}$:平行リンクが乾いていれば 0(水深 $dd$ まで連続に)', INK),
        ('対角エッジでは、面の前後の平行リンク 2 本のそれぞれに重みを掛けて平均する。', MUTED)],
 'film': '水膜', 'deep': '深いセル', 'parb': '平行リンク:水深は\n浅い方(水膜)',
 'inb': '入ってくる水',
 'lb': [(r'平行リンクの水深 $h_p$ が、入ってくる水の元のセルとエッジの水深の', INK),
        (r'$\varepsilon$ 倍より薄いと、その流入の分は $u_\parallel$ を使わない。', INK),
        ('雨で濡れた岸の水膜の遅い流速で、河道を減速させない。', MUTED)],
 'parc': '平行リンク:本流の\n斜めのリンク($a_p$ 大)',
 'inc': '入ってくる水:角のセル\nから($b_l$ 小)',
 'key': '薄い青:角のセル(深いが、ほとんど流れていない)。e は c から角のセル n へ向かう対角エッジ。',
 'lc': [(r'$r_l = \min(1,\ \kappa\,(b_l^{+} + q_0)\,/\,(|a_p| + q_0))$', INK),
        (r'平行リンクが、入ってくる水の元のセルの $\kappa$ 倍より多く流していれば、', INK),
        ('その比で下げる。角のセル・淵を通るエッジへ、隣の本流の速い流速を', INK),
        ('持ち込まない。', INK)],
 'main': '本川', 'trib': '支川', 'dry': '乾いた岸', 'deficit': r'不足分 $(1-\cos\theta)\,u_e$',
 'ld': [(r'$\Delta_\mathrm{join} = -u_e\,\Sigma_l\,Q_l\,\omega_X(1-\omega_o)(1-\cos\theta_l)\,/\,\Sigma_l\,Q_l$', INK),
        (r'横から入る水は、エッジの向きの運動量を $\cos\theta$ 倍しか持たないとみなす', INK),
        (r'(直交するリンク $90^\circ$、軸エッジの面を横切る斜めのリンク $45^\circ$)。', INK)],
}, 'en': {
 'a': '(a) Lateral face +t and the parallel link (axis edge)',
 'b': r"(b) The parallel link is a thin film on the bank: small $R^{\prime}$",
 'c': r'(c) The parallel link is the fast main flow alongside: small $R$',
 'd': '(d) Water joining from another direction: junction deficit',
 'par': r'parallel link $u_\parallel$', 'ft': 'face +t', 'cross': 'water crossing the face\n(axis links count half each)',
 'la': [(r'$\bar u_t = u_e + w_t\,(u_\parallel - u_e) + (1-w_t)\,\Delta_\mathrm{join},\quad w_t = w_\mathrm{dry}\,R^{\prime}\,R$', INK),
        (r'$w_\mathrm{dry}$: 0 when the parallel link is dry (continuous up to depth $dd$)', INK),
        ('For a diagonal edge, the two parallel links before and after the face', MUTED),
        ('are each weighted, then averaged.', MUTED)],
 'film': 'film', 'deep': 'deep cell', 'parb': 'parallel link: depth is\nthe shallower (film)',
 'inb': 'entering water',
 'lb': [(r'If the depth $h_p$ of the parallel link is below $\varepsilon$ times the depths of', INK),
        (r'the source cell and the edge, $u_\parallel$ is not used for that inflow.', INK),
        ('The slow velocity of a rain-wetted film on the bank does not brake the channel.', MUTED)],
 'parc': 'parallel link: diagonal\nof the main flow (large $a_p$)',
 'inc': 'entering water: from\nthe corner cell (small $b_l$)',
 'key': 'Light blue: corner cells (deep, almost no flow). e is the diagonal edge from c to the corner cell n.',
 'lc': [(r'$r_l = \min(1,\ \kappa\,(b_l^{+} + q_0)\,/\,(|a_p| + q_0))$', INK),
        (r'When the parallel link carries more than $\kappa$ times the source cell, the', INK),
        ('weight drops by that ratio: an edge through a corner cell or pool', INK),
        ('does not take the fast velocity of the main flow.', INK)],
 'main': 'main channel', 'trib': 'tributary', 'dry': 'dry bank', 'deficit': r'deficit $(1-\cos\theta)\,u_e$',
 'ld': [(r'$\Delta_\mathrm{join} = -u_e\,\Sigma_l\,Q_l\,\omega_X(1-\omega_o)(1-\cos\theta_l)\,/\,\Sigma_l\,Q_l$', INK),
        (r'Side inflow is taken to carry only $\cos\theta$ of the momentum along the edge', INK),
        (r'($90^\circ$ for orthogonal links, $45^\circ$ for diagonal links crossing the face of an axis edge).', INK)],
}}


def build_lateral(lang):
    t = LA[lang]; fig, ax = canvas(1240)
    # (a) 軸エッジの側方面 +t
    text(ax, 48, 32, t['a'], 12.5, weight='bold')
    x0, y0, d = 90, 100, 112
    cells(ax, x0, y0, d, 4, 3)
    C = lambda i, j: cxy(x0, y0, d, i, j)
    cv_rect(ax, x0 + 1.5 * d, y0 + d, d, d)
    line(ax, [(x0 + 1.5 * d, y0 + d), (x0 + 2.5 * d, y0 + d)], CVE, 3.2, z=4)
    flow(ax, C(1, 0), C(1, 1), PURPLE, 1.3, 10, s0=16, s1=22, ls='--', off=(-14, 0))
    flow(ax, C(2, 0), C(2, 1), PURPLE, 1.3, 10, s0=16, s1=22, ls='--', off=(14, 0))
    flow(ax, C(1, 0), C(2, 1), PURPLE, 1.8, 11, s0=18, s1=24)
    flow(ax, C(2, 0), C(1, 1), PURPLE, 1.8, 11, s0=18, s1=24)
    line(ax, [C(1, 0), C(2, 0)], GREEN, 1.4, ls=(0, (4, 3)), z=5)
    edge(ax, (x0 + 2 * d, y0 + .5 * d), GREEN)
    edge(ax, (x0 + 2 * d, y0 + 1.5 * d), ORANGE)
    text(ax, x0 + 2 * d + 8, y0 + 1.5 * d + 10, '$u_e$', 11, color=ORANGE)
    text(ax, x0 + 2 * d, y0 + 10, t['par'], 9.4, color=GREEN, ha='center', bbox=dict(fc='white', ec='none', pad=1))
    text(ax, x0 + 1.5 * d - 26, y0 + d + 4, t['ft'], 9, color=CVT, ha='right')
    text(ax, x0 + 4 * d + 14, y0 + 0.6 * d, t['cross'], 9, color=PURPLE)
    p = C(1, 1); text(ax, p[0] - 28, p[1] + 10, 'c', 12, weight='bold')
    p = C(2, 1); text(ax, p[0] + 10, p[1] + 10, 'n', 12, weight='bold')
    rows(ax, 48, y0 + 3 * d + 22, t['la'], 9.6, 31)
    # (b) 平行リンクの一端が岸の薄い水膜
    text(ax, 930, 32, t['b'], 12.5, weight='bold')
    x0, y0 = 972, 100
    fill = {(0, 1): CHAN, (1, 1): CHAN, (2, 1): CHAN, (3, 1): CHAN, (2, 0): CHAN, (1, 0): FILM}
    cells(ax, x0, y0, d, 4, 3, fill, base=LAND)
    film_mark(ax, x0 + d, y0, d)
    C = lambda i, j: cxy(x0, y0, d, i, j)
    cv_rect(ax, x0 + 1.5 * d, y0 + d, d, d)
    flow(ax, C(2, 0), C(2, 1), PURPLE, 1.6, 10, s0=16, s1=22, ls='--', off=(14, 0))
    flow(ax, C(2, 0), C(1, 1), PURPLE, 2.4, 13, s0=18, s1=24)
    line(ax, [C(1, 0), C(2, 0)], GREEN, 1.4, ls=(0, (4, 3)), z=5)
    edge(ax, (x0 + 2 * d, y0 + .5 * d), GREEN)
    edge(ax, (x0 + 2 * d, y0 + 1.5 * d), ORANGE)
    text(ax, x0 + d + 10, y0 + 10, t['film'], 9, color=BLUE)
    text(ax, x0 + 2 * d + 10, y0 + 10, t['deep'], 9, color=INK)
    text(ax, x0 + 4 * d + 14, y0 + 14, t['parb'], 9, color=GREEN)
    text(ax, x0 + 4 * d + 14, y0 + d + 2, t['inb'], 9, color=PURPLE)
    line(ax, [(x0 + 4 * d + 10, y0 + d + 12), (x0 + 2.3 * d, y0 + 0.95 * d)], MUTED, .8)
    p = C(1, 1); text(ax, p[0] - 28, p[1] + 10, 'c', 12, weight='bold')
    p = C(2, 1); text(ax, p[0] + 10, p[1] + 10, 'n', 12, weight='bold')
    rows(ax, 930, y0 + 3 * d + 22, t['lb'], 9.6, 31)
    # (c) 格子に斜めの河道の角のセルを通るエッジ(対角エッジ)
    text(ax, 48, 612, t['c'], 12.5, weight='bold')
    x0, y0, d = 90, 680, 90
    chan = [(0, 2), (1, 2), (2, 1), (3, 1), (4, 0)]
    cells(ax, x0, y0, d, 5, 4, {**{q: CHAN for q in chan}, (1, 1): POOL, (2, 2): POOL}, base=LAND)
    C = lambda i, j: cxy(x0, y0, d, i, j)
    cc, nn = np.array([.5, 2.5]), np.array([1.5, 1.5])
    dv = (nn - cc) / np.linalg.norm(nn - cc); tv = np.array([-dv[1], dv[0]]); W = 1 / np.sqrt(2)
    P = lambda q: np.array([x0, y0]) + np.asarray(q) * d
    ax.add_patch(Polygon(P([cc - tv * W / 2, nn - tv * W / 2, nn + tv * W / 2, cc + tv * W / 2]), fc=CVF, ec=CVE, lw=1.8, zorder=3))
    for a, b in [((0, 2), (1, 2)), ((2, 1), (3, 1)), ((3, 1), (4, 0))]:
        flow(ax, C(*a), C(*b), MUTED, 1.3, 10)
    flow(ax, C(1, 2), C(2, 1), GREEN, 3.0, 15, s1=22)
    flow(ax, C(2, 2), C(1, 1), PURPLE, 1.2, 9, s0=18, s1=22)
    edge(ax, P((cc + nn) / 2), ORANGE, True)
    edge(ax, P(np.array([2, 2])), GREEN, True)
    p = C(0, 2); text(ax, p[0] - 30, p[1] + 8, 'c', 12, weight='bold')
    p = C(1, 1); text(ax, p[0] - 6, p[1] - 36, 'n', 12, weight='bold')
    gx = x0 + 5 * d + 16
    text(ax, gx, y0 + 0.75 * d, t['parc'], 9, color=GREEN)
    line(ax, [(gx - 4, y0 + 0.95 * d), (x0 + 2.25 * d, y0 + 1.75 * d)], MUTED, .8)
    text(ax, gx, y0 + 2.45 * d, t['inc'], 9, color=PURPLE)
    line(ax, [(gx - 4, y0 + 2.65 * d), (x0 + 2.3 * d, y0 + 2.3 * d)], MUTED, .8)
    block(ax, 48, y0 + 4 * d + 12, t['key'], 830, 9, color=MUTED)
    rows(ax, 48, y0 + 4 * d + 56, t['lc'], 9.6, 31)
    # (d) 直角の合流
    text(ax, 930, 612, t['d'], 12.5, weight='bold')
    x0, y0, d = 972, 680, 112
    fill = {(0, 1): CHAN, (1, 1): CHAN, (2, 1): CHAN, (3, 1): CHAN, (2, 0): CHAN}
    cells(ax, x0, y0, d, 4, 3, fill, base=LAND)
    C = lambda i, j: cxy(x0, y0, d, i, j)
    cv_rect(ax, x0 + 1.5 * d, y0 + d, d, d)
    for a, b in [((0, 1), (1, 1)), ((2, 1), (3, 1))]:
        flow(ax, C(*a), C(*b), MUTED, 1.4, 10)
    flow(ax, C(2, 0), C(2, 1), PURPLE, 2.6, 14, s0=16, s1=22, off=(14, 0))
    edge(ax, (x0 + 2 * d, y0 + 1.5 * d), ORANGE)
    text(ax, x0 + 2 * d - 8, y0 + 1.5 * d + 10, '$u_e$', 11, color=ORANGE, ha='right')
    text(ax, x0 + 8, y0 + d + 8, t['main'], 9, color=INK)
    p = C(2, 0); text(ax, p[0] + 26, p[1] - 30, t['trib'], 9, color=PURPLE)
    p = C(1, 0); text(ax, p[0], p[1] - 40, t['dry'], 8.6, color=MUTED, ha='center')
    p = C(2, 0); text(ax, p[0] + 26, p[1] + 8, r'$\theta = 90^\circ$', 9.5, color=PURPLE)
    for (i, j), name in [((1, 1), 'c'), ((2, 1), 'n')]:
        p = C(i, j); text(ax, p[0] - 28, p[1] + 10, name, 12, weight='bold')
    # 合流の不足分のベクトル図(θ = 60° で描く)
    o = np.array([1460., 960.]); L = 220.; th = np.radians(60)
    arrow(ax, [o, o + [L, 0]], ORANGE, 2.2, size=13)
    arrow(ax, [o, o + [L * np.cos(th), -L * np.sin(th)]], PURPLE, 2.2, size=13)
    line(ax, [o + [L * np.cos(th), -L * np.sin(th)], o + [L * np.cos(th), 0]], MUTED, 1, ls=':')
    text(ax, o[0] + L + 8, o[1], '$u_e$', 11, color=ORANGE, va='center')
    text(ax, o[0] + 26, o[1] - 34, r'$\theta$', 11, color=PURPLE)
    text(ax, o[0] + L * np.cos(th) / 2, o[1] + 10, r'$u_e\cos\theta$', 10, color=INK, ha='center')
    line(ax, [o + [L * np.cos(th), 26], o + [L, 26]], ORANGE, 3.2)
    text(ax, o[0] + (L * np.cos(th) + L) / 2, o[1] + 34, t['deficit'], 9.5, color=ORANGE, ha='center')
    rows(ax, 930, y0 + 3 * d + 22, t['ld'], 9.6, 31)
    return fig


DG = {'ja': {
 'a': '(a) f_advection_diagonal = 0(既定)', 'b': '(b) f_advection_diagonal = 1',
 'comp': '北が上。N・W・NW は北・西・北西',
 'par': '平行なリンク', 'face': '側方面',
 'la': [(r'流量: 面を横切る対角のリンク 2 本(紫)の平均に、開口率 $\varphi$ を掛ける', PURPLE),
        (r'　　$q_t = \varphi\,(q_{c\to\mathrm{NW}} + q_{n\to\mathrm{NW}})\,/\,2$', PURPLE),
        (r'入る水の流速: 平行なリンク 2 本(緑)の平均', GREEN),
        ('段波を横切る所では、検査体積の水量のつり合いとも、', INK),
        ('隣の検査体積が数える流量とも合わない', INK)],
 'head': ('相手のエッジ(どれも北東向き)', '相手との間を通る流量'),
 'lb': [(BLUE, 'c の西隣のセルから出るもの', r'$\frac{1}{2}\,q_{c\to\mathrm{N}} + \frac{1}{4}\,(q_{c\to\mathrm{W}} + q_{n\to\mathrm{W}})$'),
        (PURPLE, 'c の北隣のセルから出るもの', r'$\frac{1}{2}\,q_{n\to\mathrm{W}} + \frac{1}{4}\,(q_{c\to\mathrm{N}} + q_{n\to\mathrm{N}})$'),
        (GREEN, 'c の北西のセルから出るもの', r'$\frac{1}{2}\,(q_{c\to\mathrm{NW}} + q_{n\to\mathrm{NW}})$')],
 'lc': ['相手ごとに、出る水と入る水を差し引きする。差し引きが入る向きの相手からだけ、流速の差を受け取る。',
        '相手の側も、同じ流量を、逆の向きに数える。',
        '6 本のリンクの流量は、この割合で分けると、検査体積の水量のつり合いも厳密に満たす(反対の側も同じ)。'],
}, 'en': {
 'a': '(a) f_advection_diagonal = 0 (default)', 'b': '(b) f_advection_diagonal = 1',
 'comp': 'North is up',
 'par': 'parallel links', 'face': 'lateral face',
 'la': [(r'Discharge: mean of the two diagonal links that cross the face (purple)', PURPLE),
        (r'  times the open fraction $\varphi$:  $q_t = \varphi\,(q_{c\to\mathrm{NW}} + q_{n\to\mathrm{NW}})\,/\,2$', PURPLE),
        (r'Velocity of entering water: mean of the two parallel links (green)', GREEN),
        ('Across a bore this agrees neither with the water balance of the control', INK),
        ('volume nor with the discharge that the neighbouring volume counts.', INK)],
 'head': ('Partner edge (all to the north-east)', 'Discharge exchanged with it'),
 'lb': [(BLUE, 'from the cell west of c', r'$\frac{1}{2}\,q_{c\to\mathrm{N}} + \frac{1}{4}\,(q_{c\to\mathrm{W}} + q_{n\to\mathrm{W}})$'),
        (PURPLE, 'from the cell north of c', r'$\frac{1}{2}\,q_{n\to\mathrm{W}} + \frac{1}{4}\,(q_{c\to\mathrm{N}} + q_{n\to\mathrm{N}})$'),
        (GREEN, 'from the cell north-west of c', r'$\frac{1}{2}\,(q_{c\to\mathrm{NW}} + q_{n\to\mathrm{NW}})$')],
 'lc': ['Outflow and inflow are netted for each partner. Velocity differences come only from partners whose net exchange is inflow.',
        'The partner counts the same discharge with the opposite sign.',
        'With these fractions the six links also satisfy the water balance of the control volume exactly (the other side is the same).'],
}}


def build_diagonal(lang):
    """側方面の数え方の 2 つの選択肢(f_advection_diagonal)。正方形のセルの、北東へ向かうエッジの北西の側"""
    t = DG[lang]; fig, ax = canvas(690)
    d = 118
    c, n = np.array([1.5, 2.5]), np.array([2.5, 1.5])
    dv = (n - c) / np.linalg.norm(n - c); tv = np.array([dv[1], -dv[0]]); W = 1 / np.sqrt(2)      # tv は北西向き(側方面の外向き)

    def brick(ax, P, a, fc, ec, z=3, lw=1.8):
        a = np.asarray(a, float); b = a + [1, -1]
        ax.add_patch(Polygon(P([a - tv * W / 2, b - tv * W / 2, b + tv * W / 2, a + tv * W / 2]), fc=fc, ec=ec, lw=lw, zorder=z))

    def names(ax, C):
        p = C(1, 2); text(ax, p[0] - 4, p[1] + 12, 'c', 12, weight='bold')
        p = C(2, 1); text(ax, p[0] + 12, p[1] - 6, 'n', 12, weight='bold')

    # (a) 既定
    text(ax, 48, 32, t['a'], 12.5, weight='bold')
    x0, y0 = 90, 92
    cells(ax, x0, y0, d, 3, 3)
    P = lambda q: np.array([x0, y0]) + np.asarray(q) * d
    C = lambda i, j: cxy(x0, y0, d, i, j)
    brick(ax, P, c, CVF, CVE)
    line(ax, P([c + tv * W / 2, n + tv * W / 2]), CVE, 4.2, z=4)
    for a, b in [((1, 2), (0, 1)), ((2, 1), (1, 0))]:
        flow(ax, C(*a), C(*b), PURPLE, 2.0, 12, s0=16, s1=22)
    for q in [(1, 2), (2, 1)]:
        edge(ax, P(q), GREEN, True)
    edge(ax, P((2, 2)), ORANGE, True)
    text(ax, *(P((2, 2)) + [12, 10]), 'e', 12, color=ORANGE, weight='bold')
    names(ax, C)
    text(ax, *(P((0.06, 2.12))), t['par'], 9, color=GREEN)
    line(ax, [P((0.6, 2.13)), P((0.92, 2.03))], MUTED, .8)
    text(ax, *(P((3, 0.1)) + [12, 0]), t['face'], 9, color=CVT)
    line(ax, [P((3, 0.2)) + [8, 0], P(n + tv * W / 2 - dv * .12)], MUTED, .8)
    text(ax, 48, y0 + 3 * d + 14, t['comp'], 8.6, color=MUTED)
    rows(ax, 48, y0 + 3 * d + 56, t['la'], 9.6, 34)
    # (b) 1
    X = 800
    text(ax, X - 42, 32, t['b'], 12.5, weight='bold')
    x0 = X
    cells(ax, x0, y0, d, 3, 3)
    P = lambda q: np.array([x0, y0]) + np.asarray(q) * d
    for a, fc, ec in [((.5, 2.5), '#e6f0fb', BLUE), ((1.5, 1.5), '#f4e8f7', PURPLE), ((.5, 1.5), '#e8f3e4', GREEN)]:
        brick(ax, P, a, fc, ec, z=2.8, lw=1.3)
    brick(ax, P, c, CVF, CVE)
    for i in range(3):
        for j in range(3):
            dot(ax, cxy(x0, y0, d, i, j))
    C = lambda i, j: cxy(x0, y0, d, i, j)
    for a, b in [((1, 2), (0, 2)), ((1, 2), (1, 1)), ((2, 1), (1, 1)), ((2, 1), (2, 0)), ((1, 2), (0, 1)), ((2, 1), (1, 0))]:
        flow(ax, C(*a), C(*b), INK, 1.5, 11, s0=16, s1=20)
    edge(ax, P((2, 2)), ORANGE, True)
    text(ax, *(P((2, 2)) + [12, 10]), 'e', 12, color=ORANGE, weight='bold')
    for q, col in [((1, 2), BLUE), ((2, 1), PURPLE), ((1, 1), GREEN)]:
        edge(ax, P(q), col, True)
    names(ax, C)
    tx = X + 3 * d + 60
    text(ax, tx, y0 + 4, t['head'][0], 9.8, weight='bold')
    text(ax, tx + 26, y0 + 40, t['head'][1], 9.4, color=MUTED)
    for i, (col, who, q) in enumerate(t['lb']):
        yy = y0 + 92 + i * 88
        rect(ax, tx, yy + 4, 14, 58, col)
        text(ax, tx + 26, yy, who, 9.8, color=col)
        text(ax, tx + 26, yy + 32, q, 11.5)
    y = y0 + 3 * d + 56
    for s in t['lc']:
        block(ax, X - 42, y, s, 1000, 9.6)
        y += 62 if lang == 'en' else 48
    return fig


TH = {'ja': {
 'a': '(a) 相手のエッジ p が細い流れのとき', 'b': '(b) このエッジ e が細い流れのとき', 'c': '(c) 重み',
 'corner': '角のセル(水に浸かる)', 'main': '本流', 'face': '側方面', 'end': '端の面',
 'la': [('本流(紫)は、端の面から p の検査体積(青)へ入り、p の上を流れずに、側方面から e の検査体積(橙)へ移る。', INK),
        ('この水を、p の遅い流速で動いていたと数えると、本流のエッジ e が余分に減速する。', INK),
        (r'→ $a_p$ が $b_p$ よりずっと少なければ、重み $\chi_p$ で減らす。', BLUE)],
 'lb': [('本流は、側方面から e の検査体積へ入り、e の上を流れずに、端の面から出ていく。', INK),
        ('この水の速い流速に押されると数えると、角のセルから河道へ出る流れが速まり、本流をせき止める。', INK),
        (r'→ $a_e$ が $b_e$ よりずっと少なければ、重み $\chi_e$ で減らす。', ORANGE)],
 'cy': r'重み $\chi$',
 'lc': ['横軸は、エッジの上の流れの、端の面を通る流れに対する比。',
        'A: 山地の川の、淵へつながるエッジの例。\nB: 岸が斜めの川で、浅い岸から深い所へ戻るエッジの例。',
        r'$\kappa_e$ は、A を減らし、B を減らさない値にした。'],
}, 'en': {
 'a': '(a) The partner edge p carries the weak flow', 'b': '(b) This edge e carries the weak flow', 'c': '(c) Weights',
 'corner': 'corner cell (under water)', 'main': 'main stream', 'face': 'lateral face', 'end': 'end face',
 'la': [('The main stream (purple) enters the control volume of p (blue) through the end face and moves across the lateral face to that of e (orange), without flowing over p.', INK),
        ('Counting this water as having moved with the slow velocity of p decelerates the main stream at e too much.', INK),
        (r'→ Where $a_p$ is much smaller than $b_p$, $\chi_p$ reduces it.', BLUE)],
 'lb': [('The main stream enters the control volume of e through the lateral face and leaves through the end face, without flowing over e.', INK),
        ('Counting its fast velocity as pushing e speeds up the flow from the corner cell to the channel, which holds back the main stream.', INK),
        (r'→ Where $a_e$ is much smaller than $b_e$, $\chi_e$ reduces it.', ORANGE)],
 'cy': r'weight $\chi$',
 'lc': ['Horizontal axis: flow over the edge relative to the flow through the end face.',
        'A: an edge leading to a pool in a mountain river.\nB: an edge from the shallow bank back to deeper water in a river with sloping banks.',
        r'$\kappa_e$ is chosen to reduce A but not B.'],
}}


def build_through(lang):
    """通り抜ける水の重み(f_advection_diagonal = 1 の χ_p・χ_e)。1 段だけずれる 1 セル幅の河道と、水に浸かった角のセル"""
    t = TH[lang]; fig, ax = canvas(690)
    d, y0, W = 140, 108, 1 / np.sqrt(2)
    tv = np.array([-1, -1]) / np.sqrt(2)                                            # 側方面の外向き(北西)。エッジは北東向き

    def brick(P, a, fc, ec, z, lw=1.8):
        a = np.asarray(a, float); b = a + [1, -1]
        ax.add_patch(Polygon(P([a - tv * W / 2, b - tv * W / 2, b + tv * W / 2, a + tv * W / 2]), fc=fc, ec=ec, lw=lw, zorder=z))

    for key, x0, corner in (('a', 60, (1, 0)), ('b', 690, (2, 1))):
        first = key == 'a'
        text(ax, x0 - 12, 32, t[key], 12.5, weight='bold')
        fill = {q: CHAN for q in ((0, 1), (1, 1), (2, 0), (3, 0))}; fill[corner] = FILM
        cells(ax, x0, y0, d, 4, 2, fill, base=LAND)
        P = lambda q: np.array([x0, y0]) + np.asarray(q) * d
        C = lambda i, j: cxy(x0, y0, d, i, j)
        main, thin = (1.5, 1.5), ((.5, 1.5) if first else (2.5, 1.5))               # 本流・細い流れのエッジの、基準のセルの中心
        e, p = (main, thin) if first else (thin, main)                              # e は橙、相手 p は青
        brick(P, p, '#e6f0fb', BLUE, 2.8); brick(P, e, CVF, CVE, 3)
        side = np.array(e) + tv * W / 2                                             # e と p の間の側方面
        line(ax, P([side, side + [1, -1]]), CVE, 4.2, z=4)
        end = np.array(thin) if first else np.array(thin) + [1, -1]                 # 本流が通り抜ける端の面
        line(ax, P([end - tv * W / 2, end + tv * W / 2]), PURPLE, 4.2, z=5)
        for a, b in (((0, 1), (1, 1)), ((1, 1), (2, 0)), ((2, 0), (3, 0))):         # 本流
            flow(ax, C(*a), C(*b), PURPLE, 3.4, 17, s0=12, s1=16)
        col = BLUE if first else ORANGE                                             # 細い流れ
        flow(ax, C(0, 1) if first else C(2, 1), C(1, 0) if first else C(3, 0), col, 1.3, 9, s0=24, s1=28)
        for i in range(4):
            for j in range(2):
                dot(ax, C(i, j))
        me, mp, q = P(np.array(e) + [.5, -.5]), P(np.array(p) + [.5, -.5]), P(end)
        edge(ax, me, ORANGE, True); edge(ax, mp, BLUE, True)
        text(ax, *(me + [14, 6]), 'e', 12, color=ORANGE, weight='bold')
        text(ax, *(mp + [-32, -36]), 'p', 12, color=BLUE, weight='bold')
        text(ax, *((mp if first else me) + [4, -60]), '$a_p$' if first else '$a_e$', 11, color=col)
        text(ax, *(P((.06, 1.82))), t['main'], 9.4, color=PURPLE)
        cx = P((corner[0] + .5, 0))[0]
        if first:
            text(ax, cx, y0 - 8, t['corner'], 9, color=MUTED, ha='center', va='bottom')
            text(ax, *(P((2.31, .05))), t['face'], 9, color=CVT)
            text(ax, q[0] - 66, q[1] - 96, t['end'], 9, color=PURPLE); text(ax, q[0] - 64, q[1] - 20, '$b_p$', 12, color=PURPLE)
        else:
            text(ax, cx, y0 + 2 * d + 6, t['corner'], 9, color=MUTED, ha='center')
            text(ax, *(P((3.16, .05))), t['face'], 9, color=CVT, ha='right')
            text(ax, q[0] + 64, q[1] - 63, t['end'], 9, color=PURPLE, ha='right'); text(ax, q[0] + 30, q[1] - 34, '$b_e$', 12, color=PURPLE)
        yy = y0 + 2 * d + 48
        for s, c in t['l' + key]:
            yy = mparagraph(ax, x0 - 12, yy, s, 568, 9.6, c) + 12
    # (c) 重みの形
    text(ax, 1330, 32, t['c'], 12.5, weight='bold')
    pa = plot_axes(fig, 1390, y0, 350, 256)
    r = np.linspace(0, 1, 401)
    for kap, col in ((2, BLUE), (4, ORANGE)):
        pa.plot(r, np.minimum(1, kap * r) ** 4, color=col, lw=2)
    for x, s in ((1 / 5.6, 'A'), (1 / 2.6, 'B')):
        pa.axvline(x, color=MUTED, lw=.9, ls=':'); pa.text(x, 1.10, s, fontsize=9.6, color=MUTED, ha='center')
    pa.text(.43, .22, r'$\chi_p$ ($\kappa_p = 2$)', fontsize=9.6, color=BLUE)
    pa.text(.006, .74, '$\\chi_e$\n($\\kappa_e = 4$)', fontsize=9, color=ORANGE, bbox=dict(fc='white', ec='none', pad=.5))
    pa.set(xlim=(0, 1), ylim=(0, 1.08), xticks=[0, .25, .5, .75, 1], yticks=[0, .5, 1])
    pa.set_xlabel(r'$(\,|a| + q_0)\,/\,(b + q_0)$', fontsize=9.6); pa.set_ylabel(t['cy'], fontsize=9.6)
    yy = y0 + 256 + 72
    for s in t['lc']:
        yy = mparagraph(ax, 1330, yy, s, 440, 9.6) + 12
    return fig


def draw_rules(lang):
    with drawing_style():return export(build_rules(lang),'advection_rules',lang)


def draw_stream(lang):
    with drawing_style():return export(build_stream(lang),'advection_stream',lang)


def draw_bend(lang):
    with drawing_style():return export(build_bend(lang),'advection_bend',lang)


def draw_lateral(lang):
    with drawing_style():return export(build_lateral(lang),'advection_lateral',lang)


def draw_diagonal(lang):
    with drawing_style():return export(build_diagonal(lang),'advection_diagonal',lang)


def draw_through(lang):
    with drawing_style():return export(build_through(lang),'advection_through',lang)


def draw(lang):
    draw_muscl(lang)
    draw_rules(lang)
    draw_stream(lang)
    draw_bend(lang)
    draw_lateral(lang)
    draw_diagonal(lang)
    draw_through(lang)
    return draw_cv(lang)
