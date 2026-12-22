"""wq supplement: dissolved fraction of the Kd partitioning and the buildup–washoff
cycle. Regenerate only this page with make_guide_figs.py wq_models.
"""
from _terms import *

T = {'ja': {'a': '(a) Kd 分配の溶存率 f_d = 1/(1 + K_d C_ss)',
            'b': '(b) 表面蓄積と洗い出し(晴天 5 日 → 降雨 1 日 → 晴天 2 日)',
            'xa': '浮遊砂濃度 C_ss (kg/m³)', 'ya': '溶存率 f_d',
            'k3': 'K_d = 10³ L/kg(Zn)', 'k4': 'K_d = 10⁴ L/kg(Cs、Pb の下限)', 'k5': 'K_d = 10⁵ L/kg(Pb)',
            'xb': '時間 (day)', 'yb': 'プール B・洗い出した量 / B_max', 'rain': '降雨',
            'build': 'プール B(蓄積 dB/dt = r(1 − B/B_max)。降雨中も続く)',
            'wash': '洗い出した量の累積 ∫λB dt、λ = k_r P',
            'note': '(a) 浮遊砂が濃いほど粒子態の割合 1 − f_d が増え、浮遊砂と一緒に沈む。(b) 晴天で蓄積が B_max に近づき、'
                    '降雨中は洗い出しが蓄積を上回って B が下がる(ファーストフラッシュ)。蓄積は降雨中も続くので、洗い出した量の'
                    '累積は雨の前の B を超えうる。雨の後は蓄積が再び進む。r = 0.5 B_max/day、λ = 4 /day の式の曲線。'},
     'en': {'a': '(a) Dissolved fraction of Kd partitioning f_d = 1/(1 + K_d C_ss)',
            'b': '(b) Buildup and washoff (5 dry days, 1 day of rain, 2 dry days)',
            'xa': 'suspended-sediment concentration C_ss (kg/m³)', 'ya': 'dissolved fraction f_d',
            'k3': 'K_d = 10³ L/kg (Zn)', 'k4': 'K_d = 10⁴ L/kg (Cs; low end of Pb)', 'k5': 'K_d = 10⁵ L/kg (Pb)',
            'xb': 'time (day)', 'yb': 'pool B, washed-off amount / B_max', 'rain': 'rain',
            'build': 'pool B (buildup dB/dt = r(1 − B/B_max), which continues during rain)',
            'wash': 'cumulative washoff ∫λB dt, λ = k_r P',
            'note': '(a) The richer the suspended sediment, the larger the particulate share 1 − f_d that settles with it. '
                    '(b) Buildup approaches B_max in dry weather; during rain washoff outpaces buildup and B falls (first '
                    'flush). Buildup continues during rain, so the cumulative washoff can exceed the pool before the rain. '
                    'After the rain buildup resumes. Curves of the equations with r = 0.5 B_max/day and λ = 4 /day.'}}


def build(lang):
    t = T[lang]; fig, base = canvas(900)
    text(base, 48, 32, t['a'], 13, weight='bold'); text(base, 940, 32, t['b'], 13, weight='bold')
    ax = plot_axes(fig, 110, 90, 700, 480)
    css = np.logspace(-3, 1, 300); items = []
    for kd, col, ls, key in [(1e3, BLUE, '-', 'k3'), (1e4, ORANGE, '--', 'k4'), (1e5, '#8fbf6a', '-.', 'k5')]:
        ax.plot(css, 1 / (1 + 1e-3 * kd * css), color=col, lw=1.8, ls=ls, gid=key); items.append((col, ls, t[key]))
    ax.set(xscale='log', xlim=(1e-3, 10), ylim=(0, 1.05), xlabel=t['xa'], ylabel=t['ya'])
    legend_rows(base, 48, 640, items, 760, 40, 9.3)
    ax = plot_axes(fig, 1000, 90, 700, 480)
    # dB/dt = r(1 − B/B_max) − λB(λ は降雨中だけ)の厳密解と、洗い出した量の累積 W = ∫λB dt
    r, bmax, lam = 0.5, 1.0, 4.0
    t1 = np.linspace(0, 5, 200); b1 = bmax * (1 - np.exp(-r * t1 / bmax))
    k = r / bmax + lam; binf = r / k; b5 = b1[-1]
    t2 = np.linspace(5, 6, 200); b2 = binf + (b5 - binf) * np.exp(-k * (t2 - 5))
    w2 = lam * (binf * (t2 - 5) + (b5 - binf) * (1 - np.exp(-k * (t2 - 5))) / k)
    t3 = np.linspace(6, 8, 200); b3 = bmax - (bmax - b2[-1]) * np.exp(-r * (t3 - 6) / bmax)
    ax.plot(np.r_[t1, t2, t3], np.r_[b1, b2, b3], color=BLUE, lw=2, gid='buildup')
    ax.plot(np.r_[t2, 8], np.r_[w2, w2[-1]], color=ORANGE, lw=2, ls='--', gid='washoff')
    ax.axvspan(5, 6, color='#eef3fa', zorder=0, gid='rain')
    ax.text(5.5, 1.27, t['rain'], ha='center', va='top', fontsize=9, color=MUTED)
    ax.set(xlim=(0, 8), ylim=(0, 1.3), xlabel=t['xb'], ylabel=t['yb'])
    legend_rows(base, 940, 640, [(BLUE, '-', t['build']), (ORANGE, '--', t['wash'])], 760, 40, 9.3)
    y = mparagraph(base, 48, 772, t['note'], 1704, 9.3, MUTED) + 24
    fig.set_size_inches(fig.get_size_inches()[0], y / fig.dpi)    # 1 データ単位 = 1 ピクセルのまま詰める
    base.set_ylim(y, 0)
    for a in fig.axes:
        if a is not base:
            bx = a.get_position(); top = (1 - bx.y1) * 900; hp = bx.height * 900
            a.set_position([bx.x0, 1 - (top + hp) / y, bx.width, hp / y])
    return fig


def draw(lang):
    with drawing_style(): return export(build(lang), 'wq_models', lang)
