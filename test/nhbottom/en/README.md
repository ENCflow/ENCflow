# test/nhbottom — moving-bottom acceleration term (f_nh_bottom of the non-hydrostatic correction)

> English mirror of test/nhbottom/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This test checks the research option `f_nh_bottom`, which adds the vertical acceleration of a moving bottom to the one-layer
non-hydrostatic correction as a source term. Part of the bed of a channel of depth 10 m is raised in 1 s (a Hammack-type
uplift of a section[^hammack73]); the leading waves of three runs (hydrostatic, non-hydrostatic without the acceleration term,
non-hydrostatic with the term) are compared with the linear theory of each model and set beside the exact solution (linear
potential flow). Runs coupled with a submarine landslide (`f_bedslide`), and runs that give the same uplift through the
built-in prescribed bed motion (`fn_bedmotion`), are shown as well. A separate short channel, in which a bore advances while
the bed rises, checks that a non-hydrostatic run saved halfway and restarted is bit-identical to the straight run, that the
start of a run reports correctly the share of the cells outside the strip along open edges that stays hydrostatic (the
margin), and that different iterative methods reach the same solution. The method is in §3, §4, §7 and §8 of the
[non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md) chapter.

The maximum level of the leading wave matches the linear theory of its own model in all three runs (ENC/theory = 1.035, 1.013,
1.012), and the effect of the acceleration term (the ratio with / without, 0.8973) matches the theoretical ratio 0.8981 within
0.08 %. Against the exact solution the leading wave is +4.8 % with the term, +16.7 % without it and +45.6 % hydrostatic. In the
submarine landslide the term changes the waveforms near the shoreline and at the foot of the slope strongly, but an oscillation
with a period of 6 s and a half amplitude of 0.3–0.6 m stays at the foot until 120 s. The final state of the restarted run is
bit-identical to that of the straight run. The depths computed by the iterative methods 2 and 3 differ by less than
$`10^{-12}`$ m. The pass criteria of `./Run.sh` are a regression of `Log.txt` against the reference and the check of the
restart, of the report on the margin and of the iterative methods (`restart_check.sh`); the comparison with the linear theory is
judged by `./Run_theory.sh` (`Check_nhbottom.py`).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Layout: the uplift channel, the uplift time function and the bottom filter](figs/setup.webp)

**Figure 1** Layout of configurations 1 and 3. (a) Plan (y stretched 5×). All four sides are walls; grey is the uplifted
section. P1–P4 are the recording points, and P3 is used for the judgement. (b) Section across the uplift (after the uplift).
(c) Uplift time function $`r(t)`$. (d) The filter $`F(kH)`$ that maps the bottom motion onto the surface (see Theory; drawn with
the continuous wavenumber) and the wavenumber spectrum of the uplift shape $`\lvert\sin kb/kb\rvert`$. The spectrum has content
up to its first zero $`kH = \pi H/(2b) = 1.57`$, the band where the term and the exact solution differ visibly.

| Item | Value |
|---|---|
| Domain | 1000 m × 40 m (800 × 32 cells, Δx = Δy = 1.25 m = H/8). The 32 rows keep the effect of the diagonal edges missing at the walls below 1 % |
| Bed, boundaries, initial state | Flat (z = 0), no friction. Walls on all four sides. Still water of depth H = 10 m |
| Bottom motion | x = 480–520 m (centre x_c = 500 m, half-width b = 20 m, b/H = 2) is raised by ζ₀ = 0.2 m (ζ₀/H = 2 %) in t_c = 1 s. In configuration 1 the driver `uplift` (`uplift.f90`; constants in `uplift.txt`) sets it every step through the library API (`m_main_set_value('z')`); in configuration 3 the `fn_bedmotion` snapshot table does (`bm/`, written by `Bedmotion_inputs.py`; every step during the uplift, 81 snapshots) |
| Non-hydrostatic | One layer (`f_nonhydrostatic = 1`), CG (`nh_solver = 2`, `nh_tol = 1e-6`), acceleration term (`f_nh_bottom = 1`) |
| Others | Edge depth is the mean of both sides (`f_hcap_upwind = 0`), `f_exflux_reduction = 0`, `f_gravity_correction = 0` |
| Time step | Δt = 0.0125 s (Courant number 0.099–0.101; Cn_max in `Log.txt`), adaptive Runge–Kutta |
| Duration | 40 s (until the leading wave reaches x = 500 ± 400 m, before the reflection from the end walls) |
| Recording points | x = 499.4, 599.4, 699.4, 799.4 m on row j = 16 (y = 20.6 m) (P1–P4: the centre of the uplift and +100, +200, +300 m), every 0.05 s |
| Output | `Log.txt` every 1 s (the S column with all significant digits; `f_disp_debug = 1`), surface maps every 1 s |

![Layout: plan and section of the lake with the submarine slide](figs/setup_landslide.webp)

**Figure 2** Layout of configuration 2 (the same bed and slide mass as C of
[examples/landslide_tsunami](../../../examples/landslide_tsunami/en/README.md)). (a) Plan. Contours are the bed elevation
(m), grey is the slide mass that starts moving at t = 1 s, and P1–P6 are the recording points (P1 is on land and stays dry).
The dashed black frame is the area solved non-hydrostatically; the margin of 85 m along the open east, south and north edges
stays hydrostatic. (b) Section along the centre row (y = 202.5 m).

| Item | Value |
|---|---|
| Domain | 700 m × 400 m (140 × 80 cells, Δx = 5 m), large enough for the slide mass and the recording points to lie clear of the margins ([size of the lake](../../../examples/landslide_tsunami/en/README.md#size-of-the-lake) in the example) |
| Bed | A slope of tanθ = 0.4 runs from the land in the west down into a lake of depth 40 m (`z.txt`, from `make_init.py` of the example). The still shoreline is at x = 200 m and the foot of the slope at x ≈ 300 m |
| Slide mass | Failure-depth distribution on the submerged part of the slope (`submarine.txt`), 19,110 m³. An inertia-less bed layer that starts moving at t = 1 s (`f_bedslide = 1`, Voellmy type `f_bsres = 1`, μ = 0.15, ξ = 500 m/s², bulk density 2000 kg/m³). A cell stops once its speed stays below 0.05 m/s for 15 s (`bs_vstop`, `bs_tstop`) |
| Boundaries, initial state, roughness | Wall in the west, long-wave radiation in the east, south and north. Still water (surface e = 0 m). Manning n = 0.03 |
| Non-hydrostatic | One layer, CG (cap on the iterations `nh_itmax = 2000`), bottom-slope terms (`f_nh_slope = 1`). The margin has the automatic width (`nh_bc_margin = 0`), 16 cells. Gravity correction for steep slopes `f_gravity_correction = 2` |
| Time and output | Δt = 0.05 s for 120 s. Recording points P1–P6 (Figure 2) every 0.25 s; maps of level, bed elevation and velocity every 5 s |

There are four configurations. The three runs of configuration 1, `param_bm.txt` of configuration 3 and all the runs of
configuration 4 are judged; the others are runs for comparison.

| Configuration | File | Difference | Judged by |
|---|---|---|---|
| 1 | `param.txt` | NH + acceleration term (`./uplift param.txt`) | `./Run.sh`: `Log.txt` against the reference. `./Run_theory.sh`: items 1 and 2 |
| 1 | `param_h.txt` | Hydrostatic | `./Run_theory.sh`: item 1 |
| 1 | `param_n.txt` | NH, no acceleration term (`f_nh_bottom = 0`) | `./Run_theory.sh`: items 1 and 2 |
| 3 | `param_bm.txt` | The uplift of `param.txt` given through `fn_bedmotion` (`./encflow`) | `./Run_bm.sh`: `result_bm/Log.txt` against the same reference |
| 3 | `param_bm_s.txt` → `_r`, `param_bmh.txt` and `param_bmh_s.txt` → `_r` | Save at 0.5 s and restart (NH + term, and hydrostatic) | none (compared with the straight run) |
| 2 | `param_ls_h.txt`, `_n`, `_b` | Hydrostatic, NH without the term, NH + term | none (figure and tables) |
| 2 | `param_ls_b025.txt`, `param_ls_n025.txt` | Δt of `_b` and `_n` halved to 0.025 s | none (tables) |
| 2 | `param_ls_bd.txt` | `_b` + momentum diffusion (ν = 0.3 m²/s) | none (figure and tables) |
| 2 | `param_ls_bb.txt` | `_b` + prescribed uplift of the lake bed (`fn_bedmotion`; x = 420–480 m, y = 170–230 m raised by 0.3 m over t = 5–7 s) | none (sum of the bed elevation) |
| 4 | `param_rt.txt`, `nest_rt.txt` and `param_rt_c.txt` | A short channel, saved halfway and restarted: one grid, and with a child grid. Also runs of only 2 steps with other margin widths, and runs with other iterative methods | `./Run.sh`, `./Run_MPI.sh` (`restart_check.sh`): items 3–9 |

**Configuration 4: the check of the restart, of the report on the margin and of the iterative methods.** A run of 8 s in a flat channel of 80 m × 8 m (160 × 16 cells, Δx = 0.5 m, Manning
n = 0.02, Δt = 0.02 s) in which a bore advances to the east and the bed ahead of it rises. The functions of the
non-hydrostatic correction are combined so that every value carried to the next step is in use.

| Item | Value |
|---|---|
| Initial depth | 1 m, and 1.6 m in the 5 m at the western end, where the collapsing water forms the bore. Varied across the channel as a cosine with an amplitude of 0.02 m |
| Boundaries | Long-wave radiation at the eastern side (`f_bc_e = 2`, still-water level 1.0 m), walls at the other three sides |
| Bed motion | A rise centred on x = 55 m (half width 4 m at 1/e) reaches 0.25 m in 6 s and stops (`fn_bedmotion`; `bm_rt/`). Its height varies by ±30 % across the channel |
| Non-hydrostatic | The acceleration term (`f_nh_bottom`), the advective term (`f_nh_advection`), breaking criterion 1 with the eddy viscosity (`f_nh_breaking`, `nh_break_visc = 1.44`) and time centering (`f_time_center`). The margin of the forced boundary has the automatic width (`nh_bc_margin = 0`) |
| Breaking thresholds | Lowered (`nh_break_alpha = 0.4`, `nh_break_beta = 0.2`, `nh_break_slope = 0.06`) so that breaking and the eddy viscosity act at the slope of the bore on this coarse grid (about 0.2). They cannot be used for comparison with the physics |
| Child grid | x = 10–35 m, y = 1–7 m, 100 × 24 cells, Δx = 0.25 m, Δt = 0.01 s. One-way (`nest_fb = 0`); the boundary band receives φ of the parent (`nest_nh = 1`). It uses the non-hydrostatic correction only, without the functions above |

| Run | Computation |
|---|---|
| `rt` | Straight run (0–8 s) |
| `rt_s` → `rt_r` | Saved and ended at 3.44 s, restarted to 8 s |
| `rt_h` → `rt_hr` | Hydrostatic to 3.44 s and saved, restarted non-hydrostatic to 4 s |
| `rtn`, `rtn_s` → `rtn_r` | The same as `rt` and `rt_s` → `rt_r`, with the child grid |
| `rt_m4`, `rt_m5` | Long-wave radiation at the northern and southern sides too, with the margin set to 4 and 5 cells; only 0.04 s (2 steps) |
| `rt_20`, `rt_30`, `rt_21`, `rt_31` | The iterative methods `nh_solver` = 2 and 3 (first digit) with the bottom-slope terms `f_nh_slope` = 0 and 1 (second digit); only 2 s. The convergence criterion is `nh_tol` = 1e-12, and the treatment of breaking (`f_nh_breaking`, `nh_break_visc`) is off |
| `rtn_1`, `rtn_p` | With the child grid and the bottom-slope terms in both grids, with the default method (`nh_solver = 3`); only 4 s. `rtn_1` runs on 1 rank with 1 thread, `rtn_p` in parallel (3 threads in `./Run.sh`, N ranks in `./Run_MPI.sh N`) |

## Theory

**Non-hydrostatic pressure over a moving bottom.** The one-layer non-hydrostatic correction[^sz03] puts the kinematic
condition at the bottom $`w_b = \partial z_b/\partial t + \mathbf{u}\cdot\nabla z_b`$ into the layer-mean vertical velocity
$`\bar w = (w_s + w_b)/2`$ and writes the non-hydrostatic potential $`\phi`$ with the horizontal acceleration
$`\mathbf{a} = \partial\mathbf{u}/\partial t`$ (users guide §2).

```math
\phi = \frac{h^2}{4}\,\nabla\cdot\mathbf{a} - \frac{h}{2}\,\mathbf{a}\cdot\nabla z_b - \frac{h}{2}\,\ddot z_b
```

$`\partial z_b/\partial t`$ itself is already handled by the hydrostatic part (the bed moves without changing $`h`$, so the
surface rises with it). What the non-hydrostatic part adds is the last term, the inertial reaction to accelerating the water
column vertically, and `f_nh_bottom` adds it.

**Linear one-dimensional equations.** For small amplitudes over a flat bed of depth $`H`$, with $`\beta = H^2/4`$,

```math
\frac{\partial \eta}{\partial t} = \frac{\partial z_b}{\partial t} - H\,\frac{\partial u}{\partial x},
\qquad
\frac{\partial u}{\partial t} = -g\,\frac{\partial \eta}{\partial x} + \frac{\partial \phi}{\partial x},
\qquad
\phi = \beta\,\frac{\partial^2 u}{\partial x\,\partial t} + S
```

The source $`S`$ is 0 without the acceleration term and $`-(H/2)\ddot z_b`$ in the naive form as derived; the implementation
smooths half of the source with the same Helmholtz operator, as below. $`L`$ is the ENC discretisation of
$`-\partial^2/\partial x^2`$, whose symbol at wavenumber $`k`$ is $`\Lambda = 2(1 - \cos k\Delta x)/\Delta x^2`$ ($`k^2`$ in
the continuum).

```math
S = -\frac{H}{4}\bigl(\ddot z_b + \ddot z_s\bigr),
\qquad
(1 + \beta L)\,\ddot z_s = \ddot z_b
```

Eliminating $`u`$ turns each Fourier component of the surface into an oscillator forced by the bottom acceleration,
$`\ddot{\hat\eta} + \omega^2\hat\eta = F\,\ddot{\hat z}_b`$, with the angular frequency $`\omega`$ and the filter $`F`$ of each
model as follows.

| Model | $`\omega^2`$ | $`F`$ |
|---|---|---|
| Hydrostatic | $`gH\Lambda`$ | 1 |
| NH, no acceleration term | $`gH\Lambda/(1 + \beta\Lambda)`$ | 1 |
| NH + acceleration term (implemented) | $`gH\Lambda/(1 + \beta\Lambda)`$ | $`1/(1 + \beta\Lambda)^2`$ |
| NH, naive source | $`gH\Lambda/(1 + \beta\Lambda)`$ | $`(1 - \beta\Lambda)/(1 + \beta\Lambda)`$ |
| Exact (linear potential flow) | $`gk\tanh kH`$ | $`1/\cosh kH`$ |

The filter of the exact solution, $`1/\cosh kH`$, is Kajiura's filter[^kajiura63]. Expanded in the continuous wavenumber, the
implemented form agrees exactly up to $`(kH)^2`$, has a close $`(kH)^4`$ coefficient, is non-negative at all wavenumbers and
goes to 0 at the grid scale. The naive form changes sign for $`kH > 2`$ and goes to −1 at the grid scale.

```math
\frac{1}{(1 + \beta k^2)^2} = 1 - \frac{(kH)^2}{2} + \frac{3\,(kH)^4}{16} - \cdots,
\qquad
\frac{1}{\cosh kH} = 1 - \frac{(kH)^2}{2} + \frac{5\,(kH)^4}{24} - \cdots,
\qquad
\frac{1 - \beta k^2}{1 + \beta k^2} = 1 - \frac{(kH)^2}{2} + \frac{(kH)^4}{8} - \cdots
```

**Solution for the uplift of a section.** The bottom is $`z_b = \zeta_0\,s(x)\,r(t)`$, where $`s`$ is 1 for
$`\lvert x - x_c\rvert < b`$ and $`r = (1 - \cos(\pi t/t_c))/2`$ ($`t < t_c`$; 1 afterwards). `Theory.py` sums the Duhamel
integral of each component on a fine periodic grid (8192 points). The hydrostatic model and the three NH models are
semi-discrete solutions with the ENC symbol $`\Lambda`$, so they include the effect of the spatial discretisation.

```math
\hat\eta_k(t) = F_k\,\zeta_0\,\hat s_k \int_0^{\min(t,\,t_c)} \frac{\sin\omega_k (t - \tau)}{\omega_k}\,\ddot r(\tau)\,d\tau
```

**How the bottom acceleration is obtained.** $`\ddot z_b`$ is a difference with the $`z`$ and $`\dot z`$ of the previous step,
which the non-hydrostatic module keeps ($`\dot z^{\,n} = (z^n - z^{n-1})/\Delta t`$,
$`\ddot z_b^{\,n} = (\dot z^{\,n} - \dot z^{\,n-1})/\Delta t`$). It lags by one step and works for every process that moves
$`z`$ (the driver, `fn_bedmotion`, `f_bedslide` and so on). In the first step of a run $`\ddot z_b = 0`$; a restart continues
from the saved $`z`$ and $`\dot z`$. Only in the steps where the bottom moves is $`\ddot z_s`$ solved once more, with the same
operator and solver.

**Cut-off frequency of the one-layer model.** The NH dispersion $`\omega^2 = gHk^2/(1 + (kH)^2/4)`$ approaches $`4g/H`$ as
$`k \to \infty`$, and the group velocity goes to 0. Short waves near this frequency stay where they are generated. At the foot
of the slope in configuration 2 ($`H = 39`$ m), $`\sqrt{4g/H} = 1.0`$ rad/s, a period of 6.3 s.

| Symbol | Meaning | Unit |
|---|---|---|
| $`H`$, $`\eta`$, $`z_b`$ | Still-water depth (10 m in configuration 1), surface elevation (from the still level), bed elevation | m |
| $`\zeta_0`$, $`b`$, $`x_c`$, $`t_c`$ | Uplift 0.2 m, half-width 20 m, centre 500 m, uplift time 1 s | m, s |
| $`\phi`$ | Non-hydrostatic potential | m²/s² |
| $`\beta`$ | $`H^2/4`$ ($`h^2/4`$ of the cell in the implementation) | m² |
| $`k`$, $`\Lambda`$, $`\omega`$ | Wavenumber, one-dimensional ENC symbol, angular frequency | 1/m, 1/m², rad/s |
| $`F`$ | Filter mapping the bottom acceleration onto the surface | — |

## Pass criteria

**Item 1 (maximum level and time of the leading wave; `Check_nhbottom.py`).** For each of the three runs of configuration 1,
the maximum $`\eta_{\max}`$ of the surface $`\eta = z + h - H`$ at P3 (x = 699.4 m) and its time $`t_{\max}`$ are compared with
the maximum $`\eta^{\mathrm{th}}_{\max}`$ and its time $`t^{\mathrm{th}}_{\max}`$ of the same model's linear theory at
the same position (the centre of the cell of P3; 0–40 s, every 0.05 s). The tolerance $`\varepsilon`$ is 0.05 for the
hydrostatic run and 0.02 for the two non-hydrostatic runs. The arrival times of the models differ by about 3 s, and 0.6 s
is a fifth of that.

```math
\left|\frac{\eta_{\max}}{\eta^{\mathrm{th}}_{\max}} - 1\right| \le \varepsilon,
\qquad
\bigl|t_{\max} - t^{\mathrm{th}}_{\max}\bigr| \le 0.6\ \mathrm{s}
```

**Item 2 (effect of the acceleration term).** The ratio of the maximum levels with the term (superscript 1) and without it
(superscript 0) is compared between the runs and the theory. The differences in discretisation and non-linearity common to
both cancel, so the tolerance can be narrowed to 1 %. If the term did not act, $`E = 1`$, 11 % away from the theoretical
0.8981. When all four lines read `ok`, the script prints `=== nhbottom check PASS ===`.

```math
\left|\frac{E}{\Theta} - 1\right| \le 0.01,
\qquad
E = \frac{\eta^{(1)}_{\max}}{\eta^{(0)}_{\max}},
\qquad
\Theta = \frac{\eta^{\mathrm{th}(1)}_{\max}}{\eta^{\mathrm{th}(0)}_{\max}}
```

**Regression (`./Run.sh`, `./Run_MPI.sh`, `./Run_bm.sh`).** The numbers in `Log.txt` are compared with the numbers at the same
positions in `reference/Log.txt`. $`y`$ is the run, $`y_{\mathrm{ref}}`$ the reference value and $`q`$ the last printed digit
of that number (the finer of the two printings; $`10^{-14}`$ m for S, $`10^{-4}`$ m for h_max and so on). The run passes when
every compared number satisfies the following, and the non-numeric items such as the time and the numbers of rows and columns
match. No relative tolerance is used (RTOL = 0).

```math
\mathrm{round}\!\left(\frac{|y - y_{\mathrm{ref}}|}{q}\right) \le \mathrm{ULP}
```

`./Run.sh` compares `result/Log.txt` of `./uplift param.txt`, and `./Run_MPI.sh N` an N-rank run (2 by default), with the same
serial reference. Both use ULP = 0 and require the numbers of every column to agree in all printed digits. `./Run_bm.sh`
compares `result_bm/Log.txt` of `./encflow param_bm.txt` with the same reference, made with the driver. Because it is a
different computation, in which the uplift is given in another way, it uses ULP = 1 and does not compare column 4, Runge (the
fraction of edges recomputed by the adaptive Runge–Kutta). In every case the comparison stops as impossible when `param.txt`
in the case directory differs from `reference/param.txt`.

**Items 3–6 (restart, `restart_check.sh`).** These use the runs `rt` to `rtn_r` of configuration 4. The state files that the straight run and the restarted
run save at the end (8 s) are compared with `cmp`: `state.dat` (depth, bed elevation and so on) and `swflow_enc.dat` (edge
velocities, edge discharges and so on). $`m`$ is the width of the margin (number of cells) in the line
`forced-boundary cells kept hydrostatic` on the screen.

- **Item 3**: the two files of the restarted `rt_r` are bit-identical to those of the straight run `rt`.
- **Item 4**: the width of the margin in the restarted run is that of the straight run ($`m_{r} = m`$). This shows that it is
  not decided again from the depth at the time of the restart.
- **Item 5**: `rt_hr`, a non-hydrostatic restart from the state of a hydrostatic run, proceeds without stopping, the screen
  announces that the carried values are missing, and the width of the margin differs from that of the straight run
  ($`m_{h} \ne m`$). The different width shows that item 4 can detect a failure to carry it over.
- **Item 6**: with the child grid, the two files of the parent and the two files of the child are bit-identical to those of the
  straight run.

**Item 7 (report of the share outside the margin, `restart_check.sh`).** The share and the numbers of cells in the line
`wet cells outside this margin` at the start of a run must equal the counted values. All 160 × 16 cells of the channel hold water
from the start, and the margin reaches $`m`$ cells inward from the cells of the open sides. The cells outside it are therefore
$`(159 - m) \times 16`$ in `rt`, where only the eastern side is open, and $`(159 - m)(14 - 2m)`$ in `rt_m4` and `rt_m5`, where
the northern and southern sides are open too. The warning must appear once in `rt_m5`, whose share is below 25 %, and in no
other.

**Item 8 (independence of the iterative method, `restart_check.sh`).** The depths at 2 s computed by method 2 (the conjugate
gradient method without preconditioning), $`h_2`$, and by method 3 (the conjugate gradient method with diagonal preconditioning;
the BiCGStab method with the bottom-slope terms), $`h_3`$, are compared from the saved states (`Statediff.py`). The superscript
tells whether the bottom-slope terms are off (0) or on (1), and the first condition has to hold for both. The second condition
confirms that the bottom-slope terms act strongly enough in this run for a method that dropped them to be detected.

```math
\max_i \bigl|h_{3,i}^{(s)} - h_{2,i}^{(s)}\bigr| \le 10^{-10}\ \mathrm{m} \quad (s = 0, 1),
\qquad
\max_i \bigl|h_{3,i}^{(1)} - h_{3,i}^{(0)}\bigr| \ge 10^{-3}\ \mathrm{m}
```

The convergence criterion is as small as 1e-12 so that no error of an iteration stopped early remains and only the equality of
the equations is seen. The treatment of breaking is off because the result jumps when a cell crosses its threshold, so that a
difference of the size of the rounding can look large.

**Item 9 (independence of the degree of parallelism, `restart_check.sh`).** A run with the default method, the bottom-slope
terms and the child grid is made on 1 rank with 1 thread and in parallel, and the two files of the parent and the two files of
the child must be bit-identical. `solver=BiCGStab` at the start of the screen output confirms that the equations including the
bottom-slope terms are solved.

## Results

### Configuration 1: uplift of a section

![Results: surface of the uplift runs and the linear theory](figs/uplift.webp)

**Figure 3** The three uplift runs. (a)–(c) Surface along the row of the recording points (t = 1, 5, 20 s). Solid lines are
ENCflow, dashed lines the linear theory of each model (`Theory.py`), the dotted line the exact solution. (d) Surface time
series at P3. (e) Judged values: the difference of the maximum level of the leading wave from the theory (%) with the time
difference Δt, and the effect ratio E/Θ (◆); the grey bands are the tolerances.

| Run | $`\eta_{\max}`$ (m) | Time (s) | $`\eta^{\mathrm{th}}_{\max}`$ (m) | Time (s) | ENC/theory (tolerance) | Time difference (s) | Theory/exact | ENC/exact |
|---|---:|---:|---:|---:|---|---:|---:|---:|
| Hydrostatic (`param_h.txt`) | 0.1197 | 19.15 | 0.1156 | 19.40 | 1.035 (1 ± 0.05) | −0.25 | 1.407 | 1.456 |
| NH, no acceleration term (`param_n.txt`) | 0.0960 | 22.14 | 0.0947 | 22.35 | 1.013 (1 ± 0.02) | −0.21 | 1.152 | 1.167 |
| NH + acceleration term (`param.txt`) | 0.0861 | 21.96 | 0.0850 | 22.15 | 1.012 (1 ± 0.02) | −0.19 | 1.035 | 1.048 |
| Exact (linear potential flow) | — | — | 0.0822 | 22.40 | — | — | 1 | — |
| Effect ratios E and Θ | 0.8973 | — | 0.8981 | — | E/Θ = 0.9992 (1 ± 0.01) | — | — | — |

- All three match the linear theory of their own model: +1.2 to +1.3 % non-hydrostatic and +3.5 % hydrostatic (the box pulse
  steepens), each arriving 0.19–0.25 s early. The differences come mainly from the non-linearity of the amplitude
  ζ₀/H = 2 % (the leading wave is slightly faster and higher) and the time discretisation. The margins to the tolerances are
  0.7–1.5 points in amplitude and 0.35–0.41 s in time. The effect ratio matches the theory within 0.08 %.
- Against the exact solution the leading wave is higher by +4.8 % with the term, +16.7 % without it and +45.6 % hydrostatic.
  These are the differences of the models' linear theories themselves (+3.5 %, +15.2 %, +40.7 %) multiplied by the ENC/theory
  factor. The linear theory of the naive source gives 0.0847 m (1.031 times the exact value), hardly different from the
  implemented form, but it diverges when coupled with a submarine landslide (record below).
- At t = 1 s the surface right above the uplift keeps a box shape in the hydrostatic run and takes a rounded form on top of
  the exact solution with the term (at x = x_c the linear theory gives 0.1839 m and the exact solution 0.1840 m; table of
  `python3 Theory.py`). Without the term it lies in between (0.1976 m).
- NH without the term maps the short-wavelength content of the steps at the edges of the uplift onto the surface unchanged
  ($`F = 1`$), and those short waves stay near the uplifted section because their group velocity is almost 0 (the fine waves
  in (b) and (c); the dashed linear theory has the same). The term removes them with $`1/(1 + \beta\Lambda)^2`$.
- CG iterations average 54 (maximum 114) with the term and 50 (maximum 55) without it (the `swflow_enc_nh` line on screen).
  This is because $`\ddot z_s`$ is solved once more only in the roughly 80 steps in which the bottom moves.

### Regression and configuration 3 (prescribed bed motion, restart, coexistence with the landslide)

![Results: Log.txt compared with the reference](figs/result_log.webp)

**Figure 4** `result/Log.txt` of `./Run.sh` and `result_bm/Log.txt` of `./Run_bm.sh` compared with `reference/Log.txt`.
Time series of (a) the largest depth h_max and (b) the largest unit discharge Q_max. (c) The largest difference from the
reference in each column (in last printed digits). The grey bands are the tolerance of each run: a difference of 0 only
for `./Run.sh` (ULP = 0), and up to one last digit for `./Run_bm.sh` (ULP = 1). The Runge column, which `./Run_bm.sh`
does not compare, is drawn for that run as an open marker without a band.

| Run | Rows | Difference from the reference | Result |
|---|---:|---|---|
| `./Run.sh` (`result/Log.txt`) | 41 | None. The numbers of the 7 columns (S, Runge, ex_flux, Cn_max, h_max, V_max, Q_max) agree in every printed digit | `PASS: result/Log.txt (identical)` |
| `./Run_bm.sh` (`result_bm/Log.txt`) | 41 | One last digit ($`10^{-14}`$ m) in S (domain-mean storage height) at 10 places (3, 4, 5, 10, 14, 16, 19, 20, 25, 33 s). Runge, the column that is not compared, differs by one last digit (0.1 %) at 7 places (2, 8, 11, 20, 36, 38, 39 s). The other 5 columns agree | `PASS: result_bm/Log.txt (within tolerance)` (`10 small differences within tolerance`) |

- The uplift given through `fn_bedmotion` agrees with the driver run except for the last digits of S and Runge. Summing
  displacement increments and setting absolute values round differently, so the runs are not bit-identical
  (developer.md §70).
- A run saved at 0.5 s, in the middle of the uplift, and restarted agrees with the straight run in the 40 rows of `Log.txt`
  from 1 to 40 s, both hydrostatic and with NH + term. The only difference is the Runge column of the first row (1 s) with
  NH + term (1.7 % against 1.8 % of the straight run): this column is the fraction since the previous row, so in the restarted
  run it covers only the time after 0.5 s.
- With the submarine landslide and a prescribed uplift of the lake bed together (`param_ls_bb.txt`), the sum over all cells of
  the change of bed elevation $`\sum(z - z_0)`$ matches the sum of the prescribed displacement
  $`\sum d`$ = 0.3 m × 144 cells = 43.2 m (43.2010 m at 10 s and 43.2008 m at 120 s). Over all outputs every 5 s,
  $`\sum(z - z_0) - \sum d`$ lies in −0.0014 to +0.0020 m, and $`\sum(z - z_0)`$ of `param_ls_b.txt` without the uplift in
  −0.0014 to +0.0018 m, both within the rounding of the printed bed elevation ($`10^{-4}`$ m) over 11,200 cells. The movement of
  the bed layer sums to 0.

### Configuration 4: the check of the restart, of the report on the margin and of the iterative methods

| Item | Run | Result | Verdict |
|---|---|---|---|
| 3 | One grid, saved at 3.44 s and restarted to 8 s | Both `state.dat` and `swflow_enc.dat` bit-identical to the straight run | Pass |
| 4 | The margin width of the same run | 7 cells (7 cells in the straight run) | Pass |
| 5 | Non-hydrostatic restart from the state of a hydrostatic run | Announced on the screen; the margin is 6 cells wide | Pass |
| 6 | With the child grid, saved at 3.44 s and restarted to 8 s | All four files of parent and child bit-identical to the straight run | Pass |
| 7 | Share outside the margin: `rt` ($`m = 7`$), `rt_m4`, `rt_m5` | 95 % (2432 / 2560), 36 % (930 / 2560), 24 % (616 / 2560). One warning, in `rt_m5` only | Pass |
| 8 | Largest difference in depth at 2 s between methods 2 and 3 | 4.4e-13 m without the bottom-slope terms and 2.2e-13 m with them. The terms change the depth by 5.0e-3 m | Pass |
| 9 | 4 s with the child grid, the default method and the bottom-slope terms | All four files of parent and child bit-identical on 1 rank with 1 thread and in parallel | Pass |

- The width of the margin is decided from the maximum initial depth of 1.62 m: $`\lceil 2H_{\max}/\Delta x \rceil`$ = 7 cells.
  At 3.44 s the initial step has collapsed and the maximum depth is below 1.5 m, from which the width would be 6 cells.
- The mean number of iterations per step in item 8 is 63 with method 3 and 66 with method 2 without the bottom-slope terms, and
  51 and 198 with them. The depth of this channel is almost uniform, so without the terms the preconditioning hardly changes the
  count. With the terms, method 2 moves them to the right-hand side and solves the equations again and again, which takes more
  iterations (one iteration of the BiCGStab method computes two matrix-vector products).
- With 2 and 4 ranks of `./Run_MPI.sh` the seven items also pass, and the saved states are bit-identical to those of the serial
  run.

### Configuration 2: submarine landslide

![Results: surface at the recording points and along the centre row of the landslide runs](figs/landslide.webp)

**Figure 5** The three landslide runs. (a)–(d) Surface time series at P2–P5. (e) Surface along the centre row (t = 20 s) and
the bottom (z/10) of the run with the term. (f) P3 from 60 to 120 s. Adding momentum diffusion to the run with the term
(dashed) does not reduce the oscillation.

| Point | Quantity | Hydrostatic | NH, no acceleration term | NH + acceleration term | Same, Δt = 0.025 s |
|---|---|---:|---:|---:|---:|
| P2 (x = 212.5 m, depth 5 m) | Lowest (m) | −2.761 | −2.880 | −2.131 | −2.124 |
| P2 (x = 212.5 m, depth 5 m) | Highest (m) | 1.440 | 1.454 | 1.528 | 1.532 |
| P3 (x = 297.5 m, depth 39 m) | Lowest (m) | −1.214 | −2.263 | −1.047 | −1.056 |
| P3 (x = 297.5 m, depth 39 m) | Highest (m) | 1.653 | 2.133 | 0.915 | 0.896 |
| P4 (x = 397.5 m, lake centre) | Lowest (m) | −0.578 | −0.701 | −0.527 | −0.519 |
| P4 (x = 397.5 m, lake centre) | Highest (m) | 1.206 | 0.559 | 0.406 | 0.402 |
| P5 (x = 547.5 m, far-shore side) | Lowest (m) | −0.409 | −0.357 | −0.293 | −0.290 |
| P5 (x = 547.5 m, far-shore side) | Highest (m) | 0.792 | 0.362 | 0.283 | 0.279 |

| Point | Difference from halved Δt, with the term (m) | Same, without the term (m) | Effect of the term (m) | Effect ÷ amplitude without the term |
|---|---:|---:|---:|---:|
| P2 | 0.067 | 0.034 | 2.041 | 0.71 |
| P3 | 0.084 | 0.068 | 1.442 | 0.64 |
| P4 | 0.022 | 0.023 | 0.288 | 0.41 |
| P5 | 0.008 | 0.007 | 0.156 | 0.43 |

| Run | P3 half amplitude 20–80 s (m) | 60–120 s (m) | 100–120 s (m) | Slide mass still moving at 120 s (m³) |
|---|---:|---:|---:|---:|
| NH + acceleration term (`_b`) | 0.578 | 0.351 | 0.264 | 536 |
| Same, Δt = 0.025 s (`_b025`) | 0.549 | 0.352 | 0.301 | 5,100 |
| Same + diffusion ν = 0.3 m²/s (`_bd`) | 0.569 | 0.339 | 0.256 | 541 |
| NH, no acceleration term (`_n`) | 0.522 | 0.214 | 0.146 | 41.4 |
| Same, Δt = 0.025 s (`_n025`) | 0.503 | 0.214 | 0.142 | 133 |
| Hydrostatic (`_h`) | 0.148 | 0.028 | 0.005 | 12.9 |

In the second table the differences and the effect are the largest absolute difference of the time series
($`\max_t\lvert\eta_1 - \eta_2\rvert`$), and the amplitude is the larger magnitude of the highest and lowest levels without the
term. The half amplitude is half the range between the highest and lowest levels in the window, and the moving slide mass is
the `bedslide ... still moving` value printed at the end of the run.

- **The effect of the term is large in the near field.** The drawdown just off the shoreline (P2) changes from −2.9 to
  −2.1 m, and at the foot of the slope (P3) the drawdown from −2.3 to −1.0 m and the crest from 2.1 to 0.9 m, the same with
  Δt = 0.025 s. The front of the slide mass is a step of 1–2 cells ($`kH \gg 2`$); NH without the term and the hydrostatic run
  map that bottom displacement onto the surface unchanged, while the term filters it out. From the lake centre on (P4, P5)
  the difference is 0.2–0.3 m (4 tenths of the amplitude without the term). As for the one-step lag, the difference from
  halved Δt is of much the same size with the term (0.01–0.08 m) as without it (0.01–0.07 m), so it cannot be told apart from
  the sensitivity to the time step itself.
- **Oscillation at the foot of the slope.** An oscillation with a period of 6.0 s (mean interval of upward zero crossings in
  60–120 s) and a half amplitude of 0.3–0.6 m stays at P3 until 120 s. Without the term an oscillation of 0.2 m also stays
  after 60 s, and hydrostatic it is almost 0 (0.03 m). The period is close to the cut-off period of 6.3 s of the one-layer non-hydrostatic model, and
  the oscillation is taken to be short waves excited by the front of the slide mass (grid scale) that stay where they were
  generated. In the hydrostatic run even grid-scale waves escape at $`\sqrt{gH}`$, so nothing stays. The difference
  from halved Δt at the foot is at most 0.075 m in the first 10 s. After 80 s it grows to 0.084 m, because this oscillation
  decays at a different rate.
- The oscillation shakes the driving head of the bed layer $`\Phi = z + r h`$ ($`r = \rho_w/\rho_s = 0.5`$), and part of the
  slide mass (536 m³ = 3 %) has still not stopped at 120 s (its speed does not stay below 0.05 m/s for 15 s). Without the
  term it is 41 m³, and 13 m³ hydrostatic. With halved Δt this amount becomes 5,100 m³ (27 %), so it is not a settled value.
- Adding momentum diffusion (ν = 0.3 m²/s: an e-folding time of 8 s at the grid scale; a 100 m wavelength decays by 13 % in
  120 s) leaves the half amplitudes in 20 s windows within 0.012 m of the run without diffusion. This is taken as a
  self-excited oscillation from the coupling with the bed layer rather than a free grid mode (developer.md §69.10).

### Runs not in Run.sh (record)

The following three are trials that changed the computational core, and they cannot be rerun with the files of this case. The
values of the first two are the record in developer.md §69.10 (with a lake of 600 m × 200 m) and have not been rerun with the
current settings.

- **Divergence of the naive source.** With the source left as $`-(h/2)\ddot z_b`$, configuration 2 diverged from
  t ≈ 10 s (surface +14 m, bed-layer speed 20 m/s; +8 m even with halved Δt). The inertia-less bed layer responds instantly to
  the gradient of the driving head, which closes a one-step loop of depth disturbance → bottom change → $`\ddot z_b`$ →
  $`\phi`$ → depth disturbance, and the naive filter, which goes to $`F \to -1`$ at the grid scale, makes it a positive
  feedback. The smoothing ($`F \to 0`$) made it stable.
- **Time relaxation of the bottom velocity.** Relaxation times τ = 0.5–2 s did not stop the divergence of the naive source
  (5 s did, but that is a delay as long as the event). For the oscillation at the foot after the smoothing, τ = 1 s amplified
  it through the phase lag (±2.7 m), and τ = 2 s removed it but also removed the effect of the term (the near-field waveforms
  returned to those without the term), so neither is used.
- **Leaving out the carried values one by one at the restart.** When a trial version reads one of the six values of
  configuration 4 and throws it away, item 3 or item 6 fails for each of them. The largest difference in depth at 8 s is
  114 mm for the cells that were breaking (at the bore), 0.39 mm for the eddy viscosity of the breaking zone, 0.14 mm for the
  width of the margin, 0.036 mm for the height and speed of the bed in the previous step, 0.0021 mm for the advective term and
  0.032 mm for φ passed to the child grid (in the child only). With none of them restored it is 114 mm in the parent and 250 mm
  in the child (developer.md §69.14).

## Limitations

- Only the maximum level and time of the leading wave in configuration 1, as ratios to the linear theory, and the effect ratio
  of the term are judged. The difference from the exact solution, the trailing waves and the values of configuration 2 are not
  judged. Configuration 3 is compared with the reference by `./Run_bm.sh`; its restart at 0.5 s and the coexistence with the
  landslide are not judged.
- Configuration 1 is a single uplift with b/H = 2 and t_c = 1 s within the linear range (amplitude 2 %). Large amplitudes, long
  landslides (where the term does not act) and the far field are not checked. The phase-speed error of the one-layer model is
  −3.7 % at $`kH = 3`$, and for shorter waves the dispersion saturates at the cut-off frequency and departs from the exact
  solution (users guide §2).
- Configuration 2 only compares the three models; it is compared with neither experiments nor exact solutions. The
  self-excited oscillation stays at the foot of the slope, so the water level right above the deposit area cannot be used
  (users guide §7). The proper remedies would be a multi-layer non-hydrostatic model or inertia in the bed layer, but the
  non-hydrostatic correction of ENCflow has one layer only and the moving bed layer is only the inertia-less Voellmy type.
- Configuration 4 only confirms that the restarted run equals the straight run and that the share outside the margin is reported
  correctly. Whether the share is enough (whether the wave source and the places of interest lie clear of the margin) cannot be
  told from the number. Its breaking thresholds are lowered, so it does
  not check the physics of the bore and of breaking. Breaking criterion 2 (`nh_break_type = 2`) and the active set
  (`f_nh_adaptive = 1`) are not included. The bottom-slope terms (`f_nh_slope = 1`) are used in items 8 and 9 only and are not
  checked at a restart. The child grid is a single one-way
  case; with two-way nesting (`nest_fb` = 1–3) a restarted run differs slightly
  ([restart](../../../docs/en/users_guide/restart.md#agreement-with-an-uninterrupted-run)).
- Item 8 does not compare the Jacobi method (`nh_solver = 1`). When the bottom moves and the bottom-slope terms are used, only
  the Jacobi method puts these terms into the equation that smooths the acceleration of the bottom ($`\ddot z_s`$ of the theory
  section), so its solution is 2e-6 m apart. Without the bottom-slope terms it differs from method 3 by 5e-13 m.
- The one-step lag of $`\ddot z_b`$ is only seen as the difference from halved Δt and is not judged separately. The moving
  bed layer itself is checked by [test/bedslide](../../bedslide/en/README.md) and the dispersion relation by
  [test/nhwave_nh](../../nhwave_nh/en/README.md).

## How to run

```sh
make                 # uplift (links libencflow.a of src), link to encflow, inputs z.txt and submarine.txt of configuration 2
./Run.sh             # param.txt of configuration 1 + regression, check of configuration 4 (about 3 min of CPU with one thread)
./Run_MPI.sh 2       # the same with 2 ranks (the regression against the same serial reference)
./restart_check.sh ./encflow    # only the check of configuration 4 (items 3-9; about 40 s with one thread; also writes bm_rt/)
./Run_theory.sh      # the three runs of configuration 1 + Check_nhbottom.py (about 8 min of CPU)
./Run_bm.sh          # configuration 3 + regression (about 3 min of CPU; writes bm/ if missing)
python3 Fig.py       # figures and tables (figs/; python3 Fig.py en writes en/figs/)
```

Configuration 2 and the restart comparisons of configuration 3 are run by hand. With one thread the CPU time is about 1 min for
`param_ls_h.txt`, about 8 min for `_n`, `_b`, `_bd` and `_bb`, about 15 min for `_b025` and `_n025`, about 2 min for
`param_bmh.txt`, and about 5 min for the two restart pairs together.

```sh
./encflow param_ls_h.txt          # likewise for _n, _b, _b025, _n025 and _bd
make inputs_bm                    # bm/ and bm_ls/ (the lake-bed uplift of param_ls_bb.txt)
./encflow param_ls_bb.txt
./encflow param_bm_s.txt && ./encflow param_bm_r.txt     # compare with the result of param_bm.txt (hydrostatic: param_bmh*.txt)
python3 Theory.py                 # table of the linear theory (5 models including the naive source)
```

`./Run.sh` prints `=== nhbottom regression test and restart check PASS ===` when both the regression (`Compare_ref.sh`) and the
restart check (`restart_check.sh`) pass. `Compare_ref.sh` gives the verdict of `./Run_bm.sh` (`=== regression test PASS ===`),
and `Check_nhbottom.py` (which uses numpy) that of `./Run_theory.sh`. `uplift.webp` of `Fig.py` draws all three runs when
`result_h` and `result_n` (from `./Run_theory.sh`) exist, and `landslide.webp` is drawn only when `result_ls_h`, `_n` and `_b`
exist.

| File | Contents |
|---|---|
| `uplift.f90`, `uplift.txt` | Driver that gives the uplift of configuration 1 (library API) and the uplift constants |
| `Theory.py`, `Check_nhbottom.py` | Linear theory (Duhamel integrals of 5 models) and the judgement against it |
| `Run.sh`, `Run_MPI.sh`, `Run_theory.sh`, `Run_bm.sh` | Regression and restart check, judgement against the linear theory, regression of configuration 3 |
| `restart_check.sh`, `param_rt.txt`, `param_rt_c.txt`, `nest_rt.txt` | The check of the restart, of the report on the margin and of the iterative methods, and its settings (parent, child, pair) |
| `Statediff.py` | Prints the largest difference in depth between two saved states (item 8) |
| `Bedmotion_inputs.py` | Inputs of `fn_bedmotion` (`bm/`; with the argument `ls`, `bm_ls/` of `param_ls_bb.txt`; with `rt`, the initial depth and bed motion of configuration 4 in `bm_rt/`) |
| `Fig.py`, `Landslide.py` | Figures and tables |
| `reference/` | Regression reference (`Log.txt`, `param.txt`) |

## Related documents

- [Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md) §2 (equations), §4
  ([choosing the size of the water body](../../../docs/en/users_guide/nonhydrostatic.md#choosing-the-size-of-the-water-body)),
  §7 (moving-bottom acceleration term), §8 (practical points)
- [Prescribed bed motion](../../../docs/en/users_guide/bedmotion.md) and
  [its explanation](../../../docs/en/users_guide/bedmotion_models.md) §6 (configuration 3)
- [Debris flow, slope failure and moving bed layer](../../../docs/en/users_guide/massflow.md) §5 (moving bed layer)
- [The diffusion term of the momentum equation](../../../docs/en/users_guide/diffusion.md) (`param_ls_bd.txt`)
- [Suspend and restart](../../../docs/en/users_guide/restart.md#agreement-with-an-uninterrupted-run) (to what extent a restarted
  run equals the straight run)
- developer.md §69.10 (moving-bottom acceleration term), §69.14 (values carried over a restart), §69.15 (the share outside the
  margin and the size of the lake), §69.16 (the iterative methods), §70 (prescribed bed motion)
- [examples/landslide_tsunami](../../../examples/landslide_tsunami/en/README.md) (the example configuration 2 comes from),
  [test/bedslide](../../bedslide/en/README.md) (moving bed layer), [test/nhwave_nh](../../nhwave_nh/en/README.md) (dispersion
  relation), [test/nhshelf](../../nhshelf/en/README.md) (bottom-slope terms)

## References

[^hammack73]: Hammack, J. L. (1973): A note on tsunamis: their generation and propagation in an ocean of uniform depth. *J. Fluid Mech.*, 60, 769–799.
[^kajiura63]: Kajiura, K. (1963): The leading wave of a tsunami. *Bull. Earthq. Res. Inst.*, 41, 535–571.
[^sz03]: Stelling, G. S. and Zijlema, M. (2003): An accurate and efficient finite-difference algorithm for non-hydrostatic free-surface flow with application to wave propagation. *Int. J. Numer. Meth. Fluids*, 43, 1–23.
