#!/usr/bin/env python3
"""nhbreak: 砕波遡上の過大の原因切り分け(developer.md §69.6)

  使い方: ./Diag.py --run [case ...]   param.txt / param_h.txt から派生ケースを作って走らせる
                                         (result_x_<case>/。u, v も出力。引数なしで全ケース)
          ./Diag.py [case ...]          既存の result_x_<case>/ を解析して表を出す
          ./Diag.py --fig               figs/runup_diag.webp を描く(dt 収束・エネルギー履歴)
          ./Diag.py --figvisc           figs/runup_visc.webp を描く(渦粘性の効果・振幅系列)
          引数 en を加えると図のラベルを英語にして en/figs/ に書く
  各ケースについて、最大遡上高 R_max/H と、水面上のエネルギー E = Σ[½g((z+h−H)² − max(z−H,0)²)
  + ½h(u²+v²)]Δx/ny(単位幅、ρ = 1)の履歴を出す(前縁が汀線に達した時刻、遡上最大の時刻)。
  計算本体の外(方針 10)。numpy(+ matplotlib・Pillow。図は test/Scripts/figsave.py で保存する)。
"""
import sys, os, re, glob, subprocess
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Scripts"))   # figsave
from Runup import z_of, H, HTHR
G = 9.8
EN = "en" in sys.argv[1:]
def T(ja, en): return en if EN else ja
FIGDIR = "en/figs" if EN else "figs"

# ケース名: (元 param, 置換{namelist 変数: 値}, 説明)。dt は 0.02(Courant ≈ 0.28)が既定
CASES = {
    "base_nh":   ("param.txt",   {}, "NH + breaking switch (param.txt)"),
    "base_h":    ("param_h.txt", {}, "hydrostatic (param_h.txt)"),
    "base_ns":   ("param.txt",   {"f_nh_breaking": 0}, "NH, switch off"),
    "flat_nh":   ("param.txt",   {"f_nh_breaking": 0, "nh_hmin": 0.98}, "NH on the flat only (hydrostatic on the slope)"),
    "x120_h":    ("param_h.txt", {"f_user_routine": '"wave_solitary28_toe"', "tt": 40}, "hydrostatic, wave placed 30 m before the toe"),
    "x120_nh":   ("param.txt",   {"f_user_routine": '"wave_solitary28_toe"', "tt": 40}, "NH + switch, as above"),
    "dt01_nh":   ("param.txt",   {"dt": 0.01}, "NH + switch, dt/2"),
    "dt005_nh":  ("param.txt",   {"dt": 0.005}, "NH + switch, dt/4"),
    "dt01_h":    ("param_h.txt", {"dt": 0.01}, "hydrostatic, dt/2"),
    "dt005_h":   ("param_h.txt", {"dt": 0.005}, "hydrostatic, dt/4"),
    "dt01_ns":   ("param.txt",   {"dt": 0.01, "f_nh_breaking": 0}, "NH switch off, dt/2"),
    "ns005_nh":  ("param.txt",   {"dt": 0.005, "f_nh_breaking": 0}, "NH switch off, dt/4"),
    "dt01_flat": ("param.txt",   {"dt": 0.01, "f_nh_breaking": 0, "nh_hmin": 0.98}, "NH flat only, dt/2"),
    "x120_005h": ("param_h.txt", {"dt": 0.005, "f_user_routine": '"wave_solitary28_toe"', "tt": 40}, "hydrostatic, before the toe, dt/4"),
    "x145_h":    ("param_h.txt", {"f_user_routine": '"wave_solitary28_x145"', "tt": 30}, "hydrostatic, wave placed 5 m before the toe (layout of Titov & Synolakis 1995)"),
    "x145_005h": ("param_h.txt", {"dt": 0.005, "f_user_routine": '"wave_solitary28_x145"', "tt": 30}, "hydrostatic, 5 m before the toe, dt/4"),
    "x145_005nh":("param.txt",   {"dt": 0.005, "f_user_routine": '"wave_solitary28_x145"', "tt": 30}, "NH + switch, 5 m before the toe, dt/4"),
    "fric_h":    ("param_h.txt", {"rn0": 0.01}, "hydrostatic, Manning n = 0.01"),
    "fric_nh":   ("param.txt",   {"rn0": 0.01}, "NH + switch, n = 0.01"),
    "fric2_nh":  ("param.txt",   {"rn0": 0.02}, "NH + switch, n = 0.02"),
    "fricns_nh": ("param.txt",   {"rn0": 0.01, "f_nh_breaking": 0}, "NH switch off, n = 0.01"),
    "fric005_nh":("param.txt",   {"rn0": 0.01, "dt": 0.005}, "NH + switch, n = 0.01, dt/4"),
    "x120f_h":   ("param_h.txt", {"rn0": 0.01, "f_user_routine": '"wave_solitary28_toe"', "tt": 40}, "hydrostatic, before the toe, n = 0.01"),
    "fine_h":    ("param_h.txt", {"nx": 2080, "ny": 64, "dt": 0.01}, "hydrostatic, Δx/2 (same Courant)"),
    "fine_nh":   ("param.txt",   {"nx": 2080, "ny": 64, "dt": 0.01}, "NH + switch, Δx/2 (same Courant)"),
    "finef_nh":  ("param.txt",   {"nx": 2080, "ny": 64, "dt": 0.01, "rn0": 0.01}, "NH + switch, Δx/2, n = 0.01"),
    "fine0025_h":("param_h.txt", {"nx": 2080, "ny": 64, "dt": 0.0025}, "hydrostatic, Δx/2, dt/8 (Courant 0.07)"),
    "fine0025_nh":("param.txt",  {"nx": 2080, "ny": 64, "dt": 0.0025}, "NH + switch, Δx/2, dt/8 (Courant 0.07)"),
    "visc_nh":   ("param.txt",   {"nh_break_margin": "8\n  nh_break_visc = 1.44"}, "NH + switch + eddy viscosity 1.44"),
    "visc005_nh":("param.txt",   {"dt": 0.005, "nh_break_margin": "8\n  nh_break_visc = 1.44"}, "NH + switch + eddy viscosity, dt/4"),
    "viscf005_nh":("param.txt",  {"dt": 0.005, "rn0": 0.01, "nh_break_margin": "8\n  nh_break_visc = 1.44"}, "NH + switch + eddy viscosity, n = 0.01, dt/4"),
    "viscfine_nh":("param.txt",  {"nx": 2080, "ny": 64, "dt": 0.0025, "rn0": 0.01, "nh_break_margin": "8\n  nh_break_visc = 1.44"}, "NH + switch + eddy viscosity, n = 0.01, Δx/2, dt/8"),
    "finef0025_nh":("param.txt", {"nx": 2080, "ny": 64, "dt": 0.0025, "rn0": 0.01}, "NH + switch, n = 0.01, Δx/2, dt/8 (no eddy viscosity)"),
    "amp10_v":   ("param.txt",   {"dt": 0.005, "rn0": 0.01, "tt": 40, "f_user_routine": '"wave_solitary10_toe"', "nh_break_margin": "8\n  nh_break_visc = 1.44"}, "amplitude series a/H = 0.10 (x0 = 120), eddy viscosity + n = 0.01, dt/4"),
    "amp20_v":   ("param.txt",   {"dt": 0.005, "rn0": 0.01, "tt": 40, "f_user_routine": '"wave_solitary20_toe"', "nh_break_margin": "8\n  nh_break_visc = 1.44"}, "amplitude series a/H = 0.20, as above"),
    "amp28_v":   ("param.txt",   {"dt": 0.005, "rn0": 0.01, "tt": 40, "f_user_routine": '"wave_solitary28_toe"', "nh_break_margin": "8\n  nh_break_visc = 1.44"}, "amplitude series a/H = 0.28, as above"),
    "amp40_v":   ("param.txt",   {"dt": 0.005, "rn0": 0.01, "tt": 40, "f_user_routine": '"wave_solitary40_toe"', "nh_break_margin": "8\n  nh_break_visc = 1.44"}, "amplitude series a/H = 0.40, as above"),
    "amp10_0":   ("param.txt",   {"dt": 0.005, "rn0": 0.01, "tt": 40, "f_user_routine": '"wave_solitary10_toe"'}, "amplitude series a/H = 0.10, no eddy viscosity"),
    "amp20_0":   ("param.txt",   {"dt": 0.005, "rn0": 0.01, "tt": 40, "f_user_routine": '"wave_solitary20_toe"'}, "amplitude series a/H = 0.20, no eddy viscosity"),
    "amp28_0":   ("param.txt",   {"dt": 0.005, "rn0": 0.01, "tt": 40, "f_user_routine": '"wave_solitary28_toe"'}, "amplitude series a/H = 0.28, no eddy viscosity"),
    "amp40_0":   ("param.txt",   {"dt": 0.005, "rn0": 0.01, "tt": 40, "f_user_routine": '"wave_solitary40_toe"'}, "amplitude series a/H = 0.40, no eddy viscosity"),
}

def make_param(name):
    src, rep, _ = CASES[name]
    s = open(src, encoding="utf-8").read()
    def sub(s, pat, val):
        s2, n = re.subn(pat, val, s, flags=re.M); assert n == 1, (name, pat); return s2
    s = sub(s, r"^\s*f_out_hmax = .*$", "  f_out_hmax = 1\n  f_out_u = 1\n  f_out_v = 1")
    s = sub(s, r"^\s*dir_result = .*$", f"  dir_result = 'result_x_{name}'")
    for k, v in rep.items():
        if k == "f_user_routine":
            s = sub(s, r'"wave_solitary28"', v)          # list_initial 側だけ(geoinfo の beach_slope は不変)
        else:
            s = sub(s, rf"^\s*{k} = .*$", f"  {k} = {v}")
    if rep.get("nx") == 2080:                               # プローブの格子番号も倍に
        for a, b in [("560, 16", "1120, 32"), ("640, 16", "1280, 32"), ("680, 16", "1360, 32")]:
            assert a in s; s = s.replace(a, b)
    pf = f"param_x_{name}.txt"
    open(pf, "w", encoding="utf-8").write(s)
    return pf

def run(name):
    pf = make_param(name)
    with open(f"Screen_x_{name}.log", "w") as log:
        subprocess.run(["./encflow", pf], stdout=log, stderr=subprocess.STDOUT, check=True)
    os.remove(pf)

def times(resdir):
    t = {}
    for l in open(os.path.join(resdir, "FILENUMBER.csv")):
        if l.startswith("#"): continue
        c = l.split(","); t[int(c[0])] = float(c[2])
    return t

def history(name):
    """(t, PE, KE, R/H, eta_max, x_crest) の履歴"""
    resdir = f"result_x_{name}"
    dx = 0.125 if CASES[name][1].get("nx") == 2080 else 0.25
    tm = times(resdir); rows = []
    for f in sorted(glob.glob(os.path.join(resdir, "H[0-9][0-9][0-9][0-9].txt"))):
        if f.endswith(("H9998.txt", "H9999.txt")): continue
        k = int(os.path.basename(f)[1:5])
        h = np.loadtxt(f); ny, nx = h.shape
        x = (np.arange(nx) + 0.5) * dx
        z = np.broadcast_to(z_of(x), h.shape)
        wet = h > HTHR
        pe = 0.5 * G * ((z + h - H) ** 2 - np.maximum(z - H, 0.0) ** 2) * wet
        fu, fv = f.replace("/H", "/u"), f.replace("/H", "/v")
        if os.path.exists(fu):
            u = np.loadtxt(fu); v = np.loadtxt(fv) if os.path.exists(fv) else 0.0 * u
            ke = 0.5 * h * (u ** 2 + v ** 2) * wet
        else:
            ke = np.zeros_like(h)
        mid = h[ny // 2, :]; wetm = np.where(mid > HTHR)[0]
        xf = x[wetm[-1]] if len(wetm) else 0.0
        etam = np.where(mid > HTHR, mid + z[0] - H, -np.inf)
        rows.append((tm.get(k, np.nan), pe.sum() * dx / ny, ke.sum() * dx / ny, (z_of(xf) - H) / H,
                     etam.max(), x[int(np.argmax(etam))]))
    return np.array(rows)

def table(names):
    print(f"{'case':11s} {'R_max/H':>7s} {'t':>5s} {'E_toe':>6s} {'E_shore':>7s} {'E_Rmax':>6s} (E/E0; E0 = 2.29)  description")
    for n in names:
        if not os.path.isdir(f"result_x_{n}"): print(f"{n:11s} (not run)"); continue
        r = history(n); E = r[:, 1] + r[:, 2]
        i_toe = int(np.argmax(r[:, 5] >= 150.0)) if (r[:, 5] >= 150.0).any() else 0   # 波頂が脚に達した最初の出力
        i_sh = int(np.argmax(r[:, 3] > 0)) if (r[:, 3] > 0).any() else 0
        i_max = int(np.argmax(r[:, 3]))
        print(f"{n:11s} {r[i_max,3]:7.3f} {r[i_max,0]:5.1f} {E[i_toe]/E[0]:6.2f} {E[i_sh]/E[0]:7.2f} {E[i_max]/E[0]:6.2f}   {CASES[n][2]}")

def fig():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import figsave
    plt.rcParams.update({"font.family": ["DejaVu Sans"] if EN else ["IPAGothic", "DejaVu Sans"], "font.size": 10,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.grid": True, "grid.color": "#e3e2dd", "grid.linewidth": 0.6, "lines.linewidth": 1.5})
    C_NH, C_HY, C_NS, C_FR = "#2a78d6", "#eb6834", "#1baf7a", "#4a3aa7"
    os.makedirs(FIGDIR, exist_ok=True)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.2, 3.2))
    series = [(T("NH + スイッチ", "NH + switch"), ["base_nh", "dt01_nh", "dt005_nh"], C_NH, "o", "-"),
              (T("NH、スイッチなし", "NH, no switch"), ["base_ns", "dt01_ns", "ns005_nh"], C_NS, "s", "--"),
              (T("静水圧", "Hydrostatic"), ["base_h", "dt01_h", "dt005_h"], C_HY, "o", "-"),
              (T("NH + スイッチ、n = 0.01", "NH + switch, n = 0.01"), ["fric_nh", None, "fric005_nh"], C_FR, "^", "-")]
    dts = [0.02, 0.01, 0.005]
    for lab, names, col, mk, ls in series:
        pts = [(dt, history(n)[:, 3].max()) for dt, n in zip(dts, names) if n and os.path.isdir(f"result_x_{n}")]
        if pts:
            p = np.array(pts); ax1.plot(p[:, 0], p[:, 1], marker=mk, ls=ls, color=col, mec="white", mew=0.8, ms=7, label=lab)
    for lab, names, col, mk in [(T("NH + スイッチ、Δx/2", "NH + switch, Δx/2"), ["fine_nh", "fine0025_nh"], C_NH, "o"),
                                (T("静水圧、Δx/2", "Hydrostatic, Δx/2"), ["fine_h", "fine0025_h"], C_HY, "o")]:
        pts = [(dt, history(n)[:, 3].max()) for dt, n in zip([0.01, 0.0025], names) if os.path.isdir(f"result_x_{n}")]
        if pts:
            p = np.array(pts); ax1.plot(p[:, 0], p[:, 1], marker=mk, ls=":", color=col, mfc="white", mew=1.5, ms=7, label=lab)
    ax1.axhline(0.918 * 0.28 ** 0.606, color="#6b6a66", ls=":", lw=1.0, label=T("実験則 0.42", "Experimental law 0.42"))
    ax1.set_xscale("log"); ax1.set_xticks(dts + [0.0025]); ax1.set_xticklabels(["0.02", "0.01", "0.005", "0.0025"]); ax1.minorticks_off()
    ax1.set_xlim(0.025, 0.002); ax1.set_ylim(0.0, 0.9)
    ax1.set_xlabel(T("dt (s)  (実線: Δx = 0.25 m、白抜き: Δx = 0.125 m)", "dt (s)  (solid: Δx = 0.25 m, open: 0.125 m)")); ax1.set_ylabel("R_max / H")
    ax1.set_title(T("最大遡上高の dt 収束", "dt convergence of R_max"), fontsize=10, loc="left")
    ax1.legend(loc="lower center", frameon=False, fontsize=6.5, ncol=2)
    for lab, n, col, ls in [(T("NH + スイッチ dt 0.02", "NH + switch dt 0.02"), "base_nh", C_NH, "-"), (T("同 dt 0.005", "same, dt 0.005"), "dt005_nh", C_NH, "--"),
                            (T("静水圧 dt 0.02", "Hydrostatic dt 0.02"), "base_h", C_HY, "-"), (T("同 dt 0.005", "same, dt 0.005"), "dt005_h", C_HY, "--")]:
        if not os.path.isdir(f"result_x_{n}"): continue
        r = history(n); ax2.plot(r[:, 0], (r[:, 1] + r[:, 2]) / (r[0, 1] + r[0, 2]), color=col, ls=ls, label=lab)
    ax2.axvspan(28.5, 36, color="#9c9a94", alpha=0.15, lw=0)
    ax2.text(32.2, 0.98, T("斜面上", "on the slope"), ha="center", fontsize=8, color="#52514e")
    ax2.set_xlim(0, 50); ax2.set_ylim(0.3, 1.02)
    ax2.set_xlabel("t (s)"); ax2.set_ylabel(T("E / E₀(水面上の全エネルギー)", "E / E₀ (energy above still surface)"))
    ax2.set_title(T("エネルギー履歴", "Energy history"), fontsize=10, loc="left")
    ax2.legend(loc="lower left", frameon=False, fontsize=7)
    fig.tight_layout(); figsave.save(fig, f"{FIGDIR}/runup_diag.webp", dpi=150)
    print(f"written: {FIGDIR}/runup_diag.webp")

def fig_visc():
    """figs/runup_visc.webp: 渦粘性の効果(Δx/2・Cr 0.07・n = 0.01)の R(t) と E(t)、振幅系列"""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import figsave
    plt.rcParams.update({"font.family": ["DejaVu Sans"] if EN else ["IPAGothic", "DejaVu Sans"], "font.size": 10,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.grid": True, "grid.color": "#e3e2dd", "grid.linewidth": 0.6, "lines.linewidth": 1.5})
    C_NH, C_HY, C_V, C_TH = "#2a78d6", "#eb6834", "#4a3aa7", "#6b6a66"
    os.makedirs(FIGDIR, exist_ok=True)
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(10.5, 3.2))
    cases = [("fine0025_nh", T("NH + スイッチ(無摩擦)", "NH + switch (frictionless)"), C_NH, "--"),
             ("finef0025_nh", T("同 + 摩擦 n = 0.01", "same + friction n = 0.01"), C_NH, "-"),
             ("viscfine_nh", T("同 + 摩擦 + 渦粘性 1.44", "same + friction + eddy viscosity 1.44"), C_V, "-")]
    for n, lab, col, ls in cases:
        if not os.path.isdir(f"result_x_{n}"): continue
        r = history(n)
        ax1.plot(r[:, 0], r[:, 3], color=col, ls=ls, label=f"{lab}: {r[:, 3].max():.2f}")
        ax2.plot(r[:, 0], (r[:, 1] + r[:, 2]) / (r[0, 1] + r[0, 2]), color=col, ls=ls, label=lab)
    ax1.axhline(0.918 * 0.28 ** 0.606, color=C_TH, ls=":", lw=1.0, label=T("実験則 0.42", "Experimental law 0.42"))
    ax1.set_xlim(25, 50); ax1.set_ylim(-0.3, 0.8); ax1.set_xlabel("t (s)"); ax1.set_ylabel("R(t) / H")
    ax1.set_title(T("遡上高(Δx = H/8、Courant 0.07)", "Run-up height (Δx = H/8, Courant 0.07)"), fontsize=10, loc="left")
    ax1.legend(loc="upper left", frameon=False, fontsize=7)
    ax2.axvspan(28.5, 36, color="#9c9a94", alpha=0.15, lw=0)
    ax2.set_xlim(20, 50); ax2.set_ylim(0.3, 1.0); ax2.set_xlabel("t (s)"); ax2.set_ylabel("E / E₀")
    ax2.set_title(T("エネルギー履歴(灰帯: 斜面上)", "Energy history (grey band: on the slope)"), fontsize=10, loc="left")
    ax2.legend(loc="lower left", frameon=False, fontsize=7)
    amps = [(0.10, "amp10"), (0.20, "amp20"), (0.28, "amp28"), (0.40, "amp40")]
    for suf, lab, col, mk in [("_0", T("渦粘性なし", "No eddy viscosity"), C_NH, "o"), ("_v", T("渦粘性 1.44", "Eddy viscosity 1.44"), C_V, "s")]:
        pts = [(a, history(f"{n}{suf}")[:, 3].max()) for a, n in amps if os.path.isdir(f"result_x_{n}{suf}")]
        if pts:
            p = np.array(pts); ax3.plot(p[:, 0], p[:, 1], marker=mk, ls="-", color=col, mec="white", mew=0.8, ms=7, label=lab)
    aa = np.linspace(0.05, 0.45, 50)
    ax3.plot(aa, 0.918 * aa ** 0.606, color=C_TH, ls=":", lw=1.2, label=T("実験則 0.918 (a/H)^0.606", "Experimental law 0.918 (a/H)^0.606"))
    ax3.set_xlim(0.05, 0.45); ax3.set_ylim(0.1, 0.8); ax3.set_xlabel("a / H"); ax3.set_ylabel("R_max / H")
    ax3.set_title(T("振幅系列(Δx = H/4、dt 0.005、n = 0.01)", "Amplitude series (H/4, dt 0.005, n 0.01)"), fontsize=10, loc="left")
    ax3.legend(loc="upper left", frameon=False, fontsize=7)
    fig.tight_layout(); figsave.save(fig, f"{FIGDIR}/runup_visc.webp", dpi=150)
    print(f"written: {FIGDIR}/runup_visc.webp")

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--") and a != "en"]
    if "--run" in sys.argv:
        for n in (args or list(CASES)):
            print(f"running {n} ...", flush=True); run(n)
    if "--fig" in sys.argv:
        fig()
    if "--figvisc" in sys.argv:
        fig_visc()
    if not any(a in sys.argv for a in ("--run", "--fig", "--figvisc")) or args:
        table(args or list(CASES))
