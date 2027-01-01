# test/wave_shore — Checking wave-driven longshore transport (fn_wave) against the linear theory of a straight shoreline and a submerged breakwater

> English mirror of test/wave_shore/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This case checks the mechanism that drives longshore transport from the shoreline orientation in the surf zone with the
offshore waves as given forcing (`fn_wave`), using a sinusoidal shoreline perturbation on a beach of uniform slope. With
10 configurations it checks that the perturbation decays under low-angle waves (α = 20°) at the rate of the linear theory
of Ashton & Murray (2006) and grows under high-angle waves (α = 60°), that the shoreline smoothing length `wave_lsm`
suppresses bars one cell wide, that the partial shadowing of a submerged breakwater (`f_wave_shadow`) makes the lee beach
rest, that the computation does not change when the process is disabled, that swapping the direction of the drift
between right and left only swaps right and left in the result, and that a run saved and restarted on the way agrees with
the straight run. The mechanism is described in the chapter
[wave-driven longshore transport](../../../docs/en/users_guide/geomorph.md#wave-driven-longshore-transport-fn_wave).

Over 5 morphological hours, the amplitude of the low-angle perturbation falls 6.00 → 3.10 → 1.51 m, and the measured
decay rate is 1.03 times the theory. The high-angle amplitude grows 6.00 → 10.24 → 13.67 m, but the growth rate is
0.80 times the theory, and over the second 2.5 h alone it slows to 0.56 times (derived). The bed change in the centre of
the breakwater's lee is 0.23 times that without shadowing. With the terrain and the waves mirrored east to west, the bed
elevation agrees with the mirror image to the last output digit (1e-4 m). When a run is saved while the direction of the
waves is changing and then restarted, the state saved at the end is byte-identical to that of the straight run.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan of the perturbed beach, plan of the breakwater, cross-shore section](figs/setup.webp)

**Figure 1** Setup. (a) Plan of low, high, high0, off and nowave (north up; the blue shade is the depth). The shoreline
of the dry beach in the north is a sine of amplitude 6 m and wavelength 200 m about y = 20 m; the solid line is the
0.5 m depth contour (used for the amplitude) and the dashed line the 0.8 m contour (used for the roughness). The dotted
lines are the ends of the measurement section x = 200–600 m, and the arrows are the wave directions (blue 110°, orange
150°). (b) Plan of bar and bar0 (straight shoreline; zoom on x = 230–570 m). The dark grey box is the submerged
breakwater, the dotted boxes are the 3 areas of criterion 5, and the arrow at the top right is the direction of
longshore transport (west). (c) Cross-shore section at x = 400 m. The fill is the bar bathymetry, the dashed line the
beach without the breakwater (the same as the low section at x = 400 m), and the yellow band the surf zone (the 43 m
wide strip where the depth is at most the breaking depth $`h_b`$). The small beach of right and left is drawn in
Figure 4 (a) and (b), under the results, and that of turn in Figure 5.

| Item | Value |
|---|---|
| Domain | 800 m × 240 m (320 × 96 cells, Δx = 2.5 m). right, left and turn: 200 m × 100 m (80 × 40 cells, same Δx). Walls on all four edges (closed) |
| Bathymetry | $`z = -0.02\,(y - 20 - \eta_0)`$, $`\eta_0 = 6 \sin(2\pi x/200)`$ m. y is the distance from the north edge; the bed deepens southward (about 4.4 m at the south edge). right has one wavelength of the same perturbation (x = 0–200 m), and left is that terrain mirrored east to west. Soil depth 10 m |
| Obstacles (turn) | In the surf zone of the right beach, a submerged bar (x = 60–100 m, y = 40–47.5 m, crest depth 0.2 m) and a dry island (x = 130–155 m, y = 42.5–50 m, ground level 0.5 m). Soil depth 0 on both (non-erodible) |
| Breakwater (bar, bar0) | Off the straight shoreline ($`\eta_0 = 0`$), x = 350–450 m, y = 45–55 m (25–35 m from the shoreline). Crest depth 0.2 m, soil depth 0 (non-erodible) |
| Initial state | Still water at level 0 (`f_htype = 2`). The 2560 cells (8 rows' worth) north of the shoreline are dry (derived) |
| Hydraulics | Manning n = 0.025, dt = 0.15 s, 3600 s of flow (900 s for right and left, 120 s for turn). The flow is the weak one caused by the bed change (the maximum speed on screen is 0.12 m/s or less) |
| Bed load | `f_fluvial = 1` (`f_qbform = 1`, d = 0.5 mm, τ*c = 0.05, λ = 0.4, s = 1.65, `fluv_dzmax` = 0.05 m). A prerequisite for the longshore transport to ride on the bed-load edge fluxes (required by `fn_wave`) |
| Morphological time | `dt_geomorph` = 1 s, `morfac` = 5. 3600 s of flow = 5 morphological hours (1.25 h for right and left, 10 min for turn). The bed is updated every 1.05 s (7 steps) |
| Waves | Offshore H₀ = 0.5 m, T = 5 s, K₂ = 0.34, γ = 0.78 (defaults). Direction in the configuration table. `wave_lsm` = 5 m (= 2Δx), `wave_bslp` = 5 |
| Output | Z, H and Sd at 0, 1800 and 3600 s (morphological 0, 2.5 and 5 h); at 0 and 900 s for right and left. turn writes only Z, at 0 and 120 s. Z has 4 decimals |

| Configuration | Wave direction | Difference | Role | Criteria |
|---|---|---|---|---|
| low | 110° (α = 20°) | — | Low angle: the perturbation decays by diffusion | 1, 3 |
| high | 150° (α = 60°) | — | High angle: the perturbation grows | 2, 3 |
| high0 | 150° (α = 60°) | `wave_lsm` = 0 (cell-radius-2 kernel) | Record that bars one cell wide grow | 2b |
| bar | 110° (α = 20°) | Straight shoreline + breakwater, `f_wave_shadow` = 1 | The lee rests, the updrift edge accretes, downdrift erodes | 5 |
| bar0 | 110° (α = 20°) | Straight shoreline + breakwater, `f_wave_shadow` = 0 | Control without shadowing | 5 |
| off | 110° (α = 20°) | `f_wave_longshore` = 0 | The computation does not change when disabled | 4 |
| nowave | — | No `fn_wave` | Reference for off | 4 |
| right | 110° (α = 20°) | Small beach (200 m × 100 m) | The drift goes to the right as seen facing the sea (west) | 6 |
| left | 70° (α = −20°) | The beach of right mirrored east to west | The drift goes to the left (east); the result should be the mirror image of right | 6 |
| turn | 150° → 30° (changes at 60 s of flow) | The right beach + submerged bar + island, `f_wave_shadow` = 1 | Save and restart while the direction of the waves is changing | 7–9 |

## Theory

**Breaking depth and surf zone.** The breaker height is computed from the offshore wave height $`H_0`$ and period $`T`$
[^kg72] and divided by the breaker index $`\gamma`$ to give the breaking depth. Wet cells with depth at most $`h_b`$ form
the surf zone.

```math
H_b = 0.39\,g^{1/5}\left(T H_0^2\right)^{2/5} = 0.673\ \mathrm{m},
\qquad
h_b = \frac{H_b}{\gamma} = 0.863\ \mathrm{m},
\qquad
W_b = \frac{h_b}{S} = 43.1\ \mathrm{m}
```

On the beach of slope 0.02, the surf zone is the 43 m from the shoreline (y = 20–63 m where there is no perturbation).

**Longshore flux.** In surf-zone cells, the alongshore transport of the deep-water CERC formula
[^am06] is divided by the surf-zone width to give a shore-parallel flux. $`\alpha`$ is the angle between the wave
direction and the shoreward normal, and the normal is taken from the gradient of the smoothed depth $`h_s`$.

```math
Q_s = K_2\,H_0^{12/5}\,T^{1/5}\cos^{6/5}\alpha\,\sin\alpha,
\qquad
\mathbf q = \frac{1-\lambda}{W_b}\left(Q_s\,\hat{\mathbf t} + \lvert Q_s\rvert\,\beta\,\nabla(h - h_s)\right),
\qquad
W_b = \max\left(\frac{h_b}{\lVert\nabla h_s\rVert},\ \Delta x\right)
```

$`\hat{\mathbf t}`$ is the shore-parallel unit vector. The sign of $`\alpha`$ and $`Q_s`$ gives the direction of the
drift, positive to the right as seen facing the sea. The second term, the local slope term (coefficient
β = `wave_bslp`; ENCflow's own), pushes sand into local holes along the gradient of the depth's deviation from the
smoothed depth and evens out bumps smaller than σ. The side to push to does not depend on the direction of the drift, so
the term is proportional to the magnitude $`\lvert Q_s\rvert`$. It acts only when `wave_lsm` > 0. On the straight beach
$`Q_s`$ = 0.0282 m³/s (α = 20°) and 0.0335 m³/s (α = 60°; bulk volume), and the flux is westward. The flux is applied to
the bed as edge fluxes in the same way as bed load, so in the closed domain the sediment volume is conserved,
$`\sum (z - z_0)\,\Delta x^2 = 0`$.

**Smoothing of the shoreline orientation.** With `wave_lsm` = σ > 0, the same 5-point kernel is applied
$`N = 4(\sigma/\Delta x)^2`$ = 16 times to the depth of the wet cells and to the mask (wet 1, dry 0), and their ratio is
$`h_s`$ (the dry beach is not mixed in as depth 0). With the kernel weight w = 1/8, the fraction of the orientation of a
bump of wavelength $`L`$ that survives the smoothing is

```math
G(L) = \left[1 - 4w\,\sin^2\!\left(\frac{\pi\,\Delta x}{L}\right)\right]^{N}
```

With σ = 5 m, $`G`$ = 0.99 (200 m), 0.64 (33 m) and 0.01 (10 m): the orientation of the 200 m perturbation survives
almost intact, and that of bumps close to the grid spacing almost vanishes. The `wave_lsm` = 0 of high0 is a Gaussian
kernel of radius 2 cells (variance 1 cell², dry cells as depth 0); it keeps 0.29 of the orientation of 10 m bumps, and
the local slope term does not act (the kernel transfer factors are derived).

**Linear theory of a straight shoreline.** Ashton & Murray (2006) [^am06] derived a diffusion equation for small
perturbations of a straight shoreline, with the gradient of the alongshore transport moving the shoreline. With η the
offshore displacement of the shoreline (depth contour) and x taken in the downdrift direction, the incidence angle
changes where the shoreline is tilted.

```math
h_b\,\frac{\partial \eta}{\partial t_m} = -\frac{\partial Q_s}{\partial x},
\qquad
\alpha = \alpha_0 - \frac{\partial \eta}{\partial x}
\quad\Longrightarrow\quad
\frac{\partial \eta}{\partial t_m} = D\,\frac{\partial^2 \eta}{\partial x^2},
\qquad
D = \frac{Q_s'(\alpha_0)}{h_b}
```

The depth that the shoreline movement acts over is set to the depth of the surf zone where the flux is placed,
$`h_b`$ (with the flux spread uniformly over the width $`W_b`$, a parallel shift of the profile by η has the volume
$`h_b\,\eta`$; this is ENCflow's choice and the same as in `Check_wave_shore.py`). The amplitude of $`\eta = a \sin kx`$
($`k = 2\pi/L`$) changes as

```math
Q_s'(\alpha) = \frac{dQ_s}{d\alpha} = K_2\,H_0^{12/5}\,T^{1/5}\cos^{1/5}\alpha\left(\cos^2\alpha - \frac{6}{5}\sin^2\alpha\right),
\qquad
a(t_m) = a_0 \exp\left(-D k^2 t_m\right)
```

$`Q_s'`$ is 0 at α = 42.4°. At low angle (α = 20°), $`Q_s'`$ = 0.0652 m³/s, D = 0.0755 m²/s and
$`Dk^2`$ = 7.456e-5 /s, and the perturbation decays. At high angle (α = 60°), $`Q_s'`$ = −0.0503 m³/s and
D = −0.0583 m²/s, and it grows at the rate $`\lvert D\rvert k^2`$ = 5.752e-5 /s. At high angle the rate is proportional
to $`k^2`$, so shorter wavelengths grow faster, and which wavelengths grow is decided by the cutoff of the smoothing.

**Partial shadowing by a submerged breakwater (ENCflow's own).** The exposure E (the fraction of the waves that
arrives) is 1 in wet cells deeper than the surf zone, and shallower cells copy the previous value of their neighbour
upwave (one cell per morphological update; 0 in dry cells). With `f_wave_shadow` = 1, when the shoreward neighbour is
deeper than the cell itself, a factor is applied in the copy, based on the shallow-water energy flux being proportional
to the wave height to the power 5/2 (after breaking the height is at most γh), and the flux is multiplied by E.

```math
E_i \leftarrow E_{\mathrm{up}} \times
\begin{cases}
\left(h_i / h_{\mathrm{sh}}\right)^{5/2} & h_{\mathrm{sh}} > h_i \\
1 & h_{\mathrm{sh}} \le h_i
\end{cases},
\qquad
\mathbf q \rightarrow E\,\mathbf q
```

$`E_{\mathrm{up}}`$ is the neighbour upwave (the reverse wave direction rounded to 8 directions; the south neighbour for
110°), and $`h_{\mathrm{sh}}`$ is the depth of the shoreward neighbour. On a monotonically shoaling beach the factor is
1, and past the breakwater $`(h_c/h_t)^{5/2}`$ applies to the whole lee column. For the initial bathymetry of this case
it is $`(0.2/0.475)^{5/2}`$ = 0.115 (derived). This is the same treatment as the transmission coefficient of a
breakwater in a one-line model, and since diffraction is not represented, sand collects on the updrift edge of the lee
rather than its centre, and the downdrift side erodes (developer.md §84.15). Without shadowing (bar0) the exposure is 0
or 1, and cells with $`E \ge 0.5`$ form the surf zone.

**Symmetry between right and left.** Nothing in the formulas above tells right from left. When the terrain
$`z(x, y)`$ and the wave direction $`\varphi`$ (110°) are mirrored east to west ($`X`$ is the east-west length of the
domain), the solution is only mirrored east to west as well. The drift changes from right to left as seen facing the sea.

```math
z_0(x, y) \rightarrow z_0(X - x,\ y),
\qquad
\varphi \rightarrow 180^\circ - \varphi
\quad\Longrightarrow\quad
z(x, y, t_m) \rightarrow z(X - x,\ y,\ t_m)
```

**Restart and the exposure.** At each update the exposure E copies the previous value of the upwave neighbour, so the bed
and the waves of the moment do not determine it. When the direction of the waves changes, the shadow of the new direction
spreads to the shore from the offshore side and from the obstacles by one cell per update, and until it arrives, the
shadow of the former direction remains near the shore. For the continuation of a saved run to agree with the straight run,
this intermediate state of E has to be carried over as well, together with the bed, the depths and the velocities. ENCflow
saves E in `geomorph_wave.dat` and reads it back on restart.

| Symbol | Meaning | Unit |
|---|---|---|
| $`H_0`$, $`T`$ | Offshore significant wave height (0.5) and period (5) | m, s |
| $`H_b`$, $`h_b`$ | Breaker height and breaking depth | m |
| $`\gamma`$ | Breaker index (0.78) | — |
| $`g`$ | Gravitational acceleration (9.8) | m/s² |
| $`S`$ | Beach slope (0.02) | — |
| $`W_b`$ | Surf-zone width | m |
| $`Q_s`$, $`Q_s'`$ | Alongshore transport (bulk volume) and its derivative with respect to α | m³/s |
| $`K_2`$ | Coefficient of the deep-water CERC formula (0.34) | m^(3/5) s^(−6/5) |
| $`\alpha`$, $`\alpha_0`$ | Angle between the wave direction and the shoreward normal (local value and straight-shoreline value) | — |
| $`\varphi`$ | Wave direction (`wave_dir`, counterclockwise from east) | deg |
| $`\mathbf q`$, $`\hat{\mathbf t}`$ | Solid flux per unit width and the shore-parallel unit vector | m²/s, — |
| $`h`$, $`h_s`$ | Depth and smoothed depth | m |
| $`X`$ | East-west length of the domain of right and left (200) | m |
| $`\sigma`$, $`N`$, $`w`$ | Smoothing length (`wave_lsm` = 5), number of kernel applications (16), kernel weight (1/8) | m, —, — |
| $`\beta`$ | Coefficient of the local slope term (`wave_bslp` = 5) | — |
| $`\lambda`$ | Bed porosity (0.4) | — |
| $`\eta`$, $`a`$, $`a_0`$ | Offshore displacement of the shoreline (contour), amplitude of the L = 200 m component, its initial value (6) | m |
| $`L`$, $`k`$ | Wavelength of the perturbation (200) and wavenumber | m, 1/m |
| $`D`$ | Shoreline diffusivity (anti-diffusion if negative) | m²/s |
| $`E`$ | Exposure (wave transmission) | — |
| $`h_c`$, $`h_t`$ | Crest depth of the breakwater (0.2) and the depth shoreward of it | m |
| $`z`$, $`z_0`$ | Bed elevation and its initial value (output Z) | m |
| $`t_m`$ | Morphological time (hydraulic time × `morfac`) | s |

## Pass criteria

`Check_wave_shore.py` reads the outputs Z0000, Z0001 and Z0002 (morphological 0, 2.5 and 5 h) of each configuration.
The contour position $`y_c(x_i)`$ is the linear interpolation between the centre of the first cell in column i, seen
from the north, whose depth reaches the contour value and the centre of the cell north of it. The amplitude is obtained
by projecting the 0.5 m contour of the measurement section W (the 160 columns of x = 200–600 m) onto sin and cos.

```math
a = \sqrt{a_s^2 + a_c^2},
\qquad
\begin{pmatrix} a_s \\ a_c \end{pmatrix} = \frac{2}{160}\sum_{i \in W}\left(y_c(x_i) - \overline{y_c}\right)\begin{pmatrix} \sin k x_i \\ \cos k x_i \end{pmatrix}
```

The rate r is the negated slope of the least-squares line fitted to ln a at the 3 times ($`t_m`$ = 0, 9000 and
18000 s) (positive for decay, negative for growth).

**1. The low-angle perturbation decays at the theoretical rate** (low).

```math
\left\lvert \frac{r}{D k^2} - 1 \right\rvert < 0.35,
\qquad
a(0) > a(2.5\ \mathrm{h}) > a(5\ \mathrm{h})
```

**2. The high-angle perturbation grows at the theoretical rate without bars one cell wide** (high). r and D are both
negative. $`P_{<10}`$ is the fraction of the power of the discrete Fourier transform of the 0.8 m contour in the
measurement section at morphological 5 h (missing columns filled with the mean, mean removed) at wavelengths below
10 m (excluding the mean component).

```math
0.5 < \frac{r}{D k^2} < 1.5,
\qquad
a(0) < a(2.5\ \mathrm{h}) < a(5\ \mathrm{h}),
\qquad
P_{<10} = \frac{\sum_{L_m < 10\ \mathrm{m}} \lvert \hat y_m \rvert^2}{\sum_{m \ge 1} \lvert \hat y_m \rvert^2} < 15\,\%,
\qquad
L_m = \frac{160\,\Delta x}{m}
```

**2b. With the old kernel, bars one cell wide grow** (high0). A record that a physical smoothing length is needed.

```math
P_{<10} \ge 20\,\%
```

**3. Volume conservation** (low, high). The tolerance is half the output rounding of 1e-4 m times the number of cells.

```math
\left\lvert \sum \left(Z_2 - Z_0\right)\Delta x^2 \right\rvert < 10^{-4} \times 320 \times 96 \times \Delta x^2 \times 0.5 = 9.6\ \mathrm{m}^3
```

**4. The computation does not change when disabled** (off, nowave). `Run.sh` compares `save_off/state.dat` with
`save_nowave/state.dat` by `cmp`, and passes when they are identical byte for byte.

**5. The breakwater's lee rests, its updrift edge accretes and the downdrift side erodes** (bar, bar0).
$`\Delta Z = Z_2 - Z_0`$ is summed over 3 areas (cells whose centres are inside). The lee centre $`\Omega_c`$ is
x = 360–440 m, y = 20–45 m; the updrift edge $`\Omega_u`$ is x = 440–500 m, y = 20–55 m; downdrift $`\Omega_d`$ is
x = 250–350 m, y = 20–55 m. To avoid division by 0, the denominators of the ratios are clipped: $`V_c`$ and $`V_u`$ to
1e-6 or more, $`V_d`$ to −1e-6 or less.

```math
V_c = \sum_{\Omega_c} \lvert \Delta Z \rvert\,\Delta x^2,
\qquad
V_u = \sum_{\Omega_u} \Delta Z\,\Delta x^2,
\qquad
V_d = \sum_{\Omega_d} \Delta Z\,\Delta x^2
```

```math
\frac{V_c^{\mathrm{bar}}}{V_c^{\mathrm{bar0}}} < 0.5,
\qquad
V_u^{\mathrm{bar}} > 0,\quad \frac{V_u^{\mathrm{bar}}}{V_u^{\mathrm{bar0}}} > 1.5,
\qquad
V_d^{\mathrm{bar}} < 0,\quad \frac{V_d^{\mathrm{bar}}}{V_d^{\mathrm{bar0}}} > 1.5
```

**6. Swapping the direction of the drift between right and left gives the mirror image** (right, left). $`Z_1`$ is the
bed elevation at 900 s of flow (morphological 1.25 h). The tolerance of 1e-3 m is 10 times the last output digit. The
check also makes sure that the bed moves.

```math
\max_{x,y} \left\lvert Z_1^{\mathrm{right}}(x, y) - Z_1^{\mathrm{left}}(X - x,\ y) \right\rvert < 10^{-3}\ \mathrm{m},
\qquad
\max_{x,y} \left\lvert Z_1^{\mathrm{right}} - Z_0^{\mathrm{right}} \right\rvert > 0.1\ \mathrm{m}
```

**7. A run saved and restarted on the way is byte-identical to the straight run** (turn). The run is saved and ended after
the fifth update of the bed with the new direction (66 s of flow), and its continuation is computed to 120 s. The three files
saved at the end (`state.dat`, `swflow_enc.dat` and `geomorph_wave.dat`) are compared with those of the straight run by
`cmp`.

**8. A saved state without the exposure also starts, with a message** (turn). `geomorph_wave.dat` is removed from the state
saved at 66 s, and the run is restarted from it. It passes if the run reaches its end, the message is on the screen, and the
bed elevation $`Z_E`$ at 120 s differs from $`Z`$ of the straight run by more than the following threshold. The threshold
makes sure that criterion 7 can tell an error in carrying E over.

```math
\max_{x,y} \left\lvert Z_E - Z \right\rvert > 5\ \mathrm{mm}
```

**9. A run without the longshore transport leaves no exposure of an earlier run** (the turn beach without `fn_wave`). When
the run saves its state in a place that holds `geomorph_wave.dat` of an earlier run, it passes if that file disappears and
the message is on the screen. If the file remained, a run restarted later with waves would start from the exposure of a
different run.

`Run.sh` fails if any of criteria 1–3, 5 and 6 (`Check_wave_shore.py`), criterion 4 or criteria 7–9 (`restart_check.sh`)
fails. There is no comparison with a reference.

## Results

![Results: contour displacement, decay and growth of the amplitude, high-angle roughness](figs/result.webp)

**Figure 2** Linear-theory checks. (a) Offshore displacement of the 0.5 m contour of low (from its unperturbed position
y = 45 m). Dashed is the initial state, blue morphological 2.5 h, orange 5 h; yellow is the measurement section.
(b) The same for high (different vertical range). (c) Amplitude of the L = 200 m component in the measurement section
(log scale). The black solid and dashed lines are the linear theory $`a_0 \exp(-Dk^2 t_m)`$ (low, high), the grey bands
are the accepted rate ranges drawn from the initial value, and the ratios in the legend are the judged quantities.
(d) The 0.8 m contours of high and high0 at morphological 5 h (high0 drawn 45 m lower). The legend gives the power
fraction at wavelengths below 10 m and the threshold.

![Results: bed change around the breakwater, alongshore distribution, the 3 judged areas](figs/result_bar.webp)

**Figure 3** Submerged-breakwater check (morphological 5 h). (a) bar0 and (b) bar bed change $`\Delta Z`$ (colours
saturate beyond ±0.6 m). The dotted boxes are the 3 judged areas and the solid box the breakwater. (c) Alongshore
distribution of the sum of $`\Delta Z`$ over y = 20–55 m. The grey bands are the 3 judged areas; the large values at both
ends are wall effects. (d) The 3 quantities of criterion 5 and their ratios.

![Results: bed change with the drift to the right and to the left](figs/result_mirror.webp)

**Figure 4** Check of the symmetry in the direction of the drift (morphological 1.25 h). Bed change $`\Delta Z`$ of (a)
right and (b) left. The black line is the initial shoreline, the dashed line the offshore edge of the initial surf zone
(depth $`h_b`$), and the arrows are the wave direction (blue) and the direction of the drift (green). (c) $`\Delta Z`$
along the row y = 41.25 m, with left mirrored back and laid over right. The large values at both ends are wall effects.

![Results: exposure at the time of saving and at the end, bed error of a restart without the exposure](figs/result_restart.webp)

**Figure 5** Check of a run saved and restarted on the way (turn). The black line is the initial shoreline, and the boxes are the
submerged bar and the island. (a) Exposure E at 66 s, when the state is saved. The arrows are the directions of the waves
(grey until 60 s, orange from 60 s). The shadows follow the new direction near the obstacles and still the former one near the
shore. (b) Exposure of the straight run at 120 s. (c) Bed at 120 s: the run restarted from the saved state without E, minus
the straight run (colours saturate beyond ±15 mm). When E is read back, the difference is 0 in every cell.

| Item | Quantity | Computed | Theory or bound | Verdict |
|---|---|---|---|---|
| 1 low | Amplitude a (0, 2.5, 5 h) | 6.00, 3.10, 1.51 m | Theory 6.00, 3.07, 1.57 m (derived) | Decreasing |
| 1 low | Decay rate r | 7.676e-5 /s | $`Dk^2`$ = 7.456e-5 /s | Ratio 1.03 (0.65–1.35), pass |
| 2 high | Amplitude a | 6.00, 10.24, 13.67 m | Theory 6.00, 10.07, 16.90 m (derived) | Increasing |
| 2 high | Growth rate −r | 4.575e-5 /s | $`\lvert D\rvert k^2`$ = 5.752e-5 /s | Ratio 0.80 (0.5–1.5), pass |
| 2 high | $`P_{<10}`$ | 5 % | Below 15 % | Pass |
| 2b high0 | $`P_{<10}`$ | 27 % | 20 % or more | Pass |
| 3 low, high | Volume sum | −0.01, −0.01 m³ | Absolute value below 9.6 m³ | Pass |
| 4 off | state.dat | Byte-identical to nowave | `cmp` | Pass |
| 5 lee centre | $`V_c`$ | bar 17, bar0 75 m³ | Ratio below 0.5 | Ratio 0.23, pass |
| 5 updrift edge | $`V_u`$ | bar 227, bar0 101 m³ | Positive, ratio above 1.5 | Ratio 2.3, pass |
| 5 downdrift | $`V_d`$ | bar −267, bar0 −109 m³ | Negative, ratio above 1.5 | Ratio 2.5, pass |
| 6 right, left | Largest difference from the mirror image | 0 (equal to the last output digit) | Below 1e-3 m | Pass |
| 6 right | Largest bed change | 0.456 m | Above 0.1 m | Pass |
| 7 turn | The 3 files saved at 120 s | Byte-identical to the straight run | `cmp` | Pass |
| 8 turn | Largest bed difference of the restart without E | 19.1 mm (the message appears) | Above 5 mm | Pass |
| 9 turn | `geomorph_wave.dat` of an earlier run | Disappears (the message appears) | Does not remain | Pass |

- The low-angle perturbation shrinks without moving (the phase of the L = 200 m component shifts by 0.3° or less). The
  rate over the first 2.5 h is 0.98 times the theory and over the second 1.08 times (derived).
- The effect of the walls at both ends appears mainly outside the measurement section. At morphological 5 h of low, the
  westward longshore transport piles sand against the west wall (the 0.5 m contour at x < 50 m moves 13.2 m offshore
  on average) and erodes along the east wall (12.0 m shoreward on average at x > 750 m). Inside the measurement section
  the displacement stays within −1.4 to +2.0 m (Figure 2 (a); derived).
- High-angle growth slows in the second half. The rate is 1.03 times the theory over the first 2.5 h and 0.56 times over
  the second, and the amplitude at morphological 5 h, 13.67 m, is 0.81 times the theoretical 16.90 m (derived).
  - At morphological 5 h, the 0.5 m contour in the measurement section has a standard deviation of 15.4 m and a
    displacement range of −29.6 to +34.9 m. Of its power, the L = 200 m component holds 39 %, the 33 m component 26 %,
    and wavelengths of 10–50 m together 45 % (Figure 2 (b), (d); derived).
  - The linear theory describes a small perturbation of a single wavelength, and the growth of this roughness departs
    from it. The cause of the slowdown in the second half and of the 33 m component has not been isolated (this
    configuration has `f_wave_shadow` = 0). The tolerance of criterion 2 (0.5–1.5 times) is wide enough to pass with
    this slowdown included.
- In high0 (cell-radius kernel), the power below 10 m reaches 27 %, and bumps close to the grid spacing line the contour
  (Figure 2 (d)). The amplitude of the L = 200 m component is 6.00 → 8.53 → 8.71 m, hardly growing in the second half
  (derived).
- The volume sum is 0.03 m³ or less in absolute value for all 10 configurations, including those not judged (high0, bar,
  bar0, right, left, turn) (derived).
- At the breakwater, the change in the centre of the lee with shadowing falls to 0.23 times that without, sand collects
  on the updrift edge of the lee (near the east end of the breakwater), and the downdrift side (west) erodes
  more widely than without shadowing (Figure 3).
  - The largest bed changes are +0.78 m and −0.81 m for bar and +0.60 m and −0.57 m for bar0, concentrated at both ends
    of the breakwater (derived). Even without shadowing the bed around the breakwater changes; the only difference
    between bar0 and a straight beach is the breakwater's bathymetry (the depth field and the non-erodible crest).
  - The margins of criterion 5 are 2.2 times for the lee centre (0.23 against 0.5), 1.5 times for the edge (2.3 against
    1.5) and 1.6 times for downdrift (2.5 against 1.5).
  - The wall effects at both ends (accretion at x < 100 m, erosion at x > 650 m) are of the same size in bar and bar0
    and lie outside the judged areas (Figure 3 (c)).
- With the direction of the drift swapped, the result agrees with the mirror image to the last output digit (Figure 4). If
  the local slope term is made proportional to the signed $`Q_s`$ instead of its magnitude $`\lvert Q_s\rvert`$, it makes
  bumps grow when the drift goes to the left. In a computation with that formula (not in Run.sh), the largest bed change
  of left is 0.87 m and the largest difference from the mirror image 0.42 m, so criterion 6 fails.
- At 66 s, when the state is saved, the exposure is changing over to the new direction (Figure 5 (a)). In a restart without
  this E, the transport near the shore is missing for about 17 updates (the width of the surf zone in cells). The bed at
  120 s then differs by up to 19.1 mm (at the east wall), or up to 9.0 mm without the outer 20 m on both sides. The sum of
  the absolute differences is 16 % of that of the bed change after the restart (derived).
  - A program that does not read the exposure back fails criteria 7 and 8, one that does not carry over the values at the
    seam between MPI bands fails criterion 7 with 2 ranks, and one that does not delete the file of an earlier run fails
    criterion 9 (computations not in Run.sh).
- The log warning "moved … m3 (solid) through edges" is the sum of the absolute solid volumes passed through edges
  (before the supply limiter). The 7.69e4 m³ of low counts the uniform alongshore stream once per column, so it is much
  larger than the net change of the bed. The "supply limiter … fired" of bar and bar0 is the flux stopped on the
  breakwater of soil depth 0 (the other cells have 10 m of soil), where the bed cannot be eroded.
- Computations not in Run.sh (records in developer.md §84.15): at high angle with σ = 10 m and β = 5, refining Δx from
  2.5 to 1.25 m changes the growth rate from 0.95 to 1.00 times the theory, and the dominant wavelength is 200 m in both,
  not following the grid. Applying `f_wave_shadow` = 1 to the low and high configurations gives 0.99 times the theory
  at low angle and 0.64 times at high angle (at high angle the growth slows after 2.5 h and a 33 m component appears).
  The same section also has a table with σ and β varied. The recorded values do not match the present Run.sh results
  (the row for the same σ = 5 m and β = 5 reads 1.05, 0.86 and 6 %; Run.sh gives 1.03, 0.80 and 5 %).

## Limitations

- The linear theory is for a small perturbation ($`a_0/L`$ = 0.03) of a single wavelength. The rate is fitted to 3
  outputs, and the time history between them is not judged. The tolerances are wide (±35 % at low angle, 0.5–1.5 times
  at high angle), and the slowdown of high-angle growth in the second half is not caught.
- The high-angle configuration, in which the undulations grow, is sensitive to how rounding enters. With an `-Ofast` build
  (`OPT = fast` in `make.inc`), the amplitude at morphological 5 h is 13.40 m (13.67 m with the default build) and the
  growth rate 4.465e-5 /s (4.575e-5 /s). The high-angle criteria pass with both builds.
- The domain is closed, and the walls at both ends trap and erode sand. The measurement section leaves out one
  wavelength at each end, but the wall effects (residual from the sine above 0.5 m) reach x ≈ 100 m and 700 m by
  morphological 5 h, and the residual inside the measurement section is at most 0.39 m (Figure 2 (a); derived).
- The decay rate depends on the smoothing length σ (with σ = 10 m the low-angle rate is 0.40–0.59 times the theory; a
  table in developer.md §84.15, computations not in Run.sh). The guideline for σ is 2Δx to a quarter of the surf-zone
  width, and only one setting, σ = 2Δx, is checked.
- Waves are not solved. Breaking uses the offshore-wave formula, the flux is uniform over the surf zone, the upwave
  direction of the exposure is rounded to 8 directions, and diffraction, cross-shore transport, setup, rip currents and
  directional spreading are not represented. What the breakwater check confirms is the pattern of a one-line model
  without diffraction (the lee rests, the updrift edge accretes, the downdrift side erodes); the formation of a salient
  in the centre of the lee is not reproduced.
- For a drift to the left, only the symmetry is checked, on the small low-angle beach (right, left) at morphological
  1.25 h. In the configurations compared with the theoretical rates and in the breakwater configurations, the drift
  always goes to the right as seen facing the sea (west with this terrain).
- The restart is checked with one 120 s computation on the small beach, in which the direction of the waves changes once. It
  only confirms the agreement with the straight run. The effect of the shadow of the former direction that remains after the
  change is not judged (an estimate of its size is in the
  [chapter on landform change](../../../docs/en/users_guide/geomorph.md#wave-driven-longshore-transport-fn_wave)).
- Shadowing works only when the lee of the bar lies within the surf zone (a trough deeper than the surf zone becomes a
  wave source again; developer.md §84.15). The beach slope, wave height, period and `morfac` are one set.
- The river-mouth rule is in [test/wave_river](../../wave_river/en/README.md), the application to a delta in
  [examples/delta](../../../examples/delta/en/README.md), and the choice between this and the longshore transport that
  solves waves (`f_wfsed`) in the
  [chapter on the coastal wave field](../../../docs/en/users_guide/wavefield.md#wave-field-or-wave-driven-longshore-transport-fn_wave).

## How to run

```
make
./Run.sh            # serial: generate inputs -> low, high, high0, bar, bar0, off, nowave, right, left -> checks -> restart of turn (about 140 min of CPU on 1 thread)
./Run_MPI.sh 2      # MPI (N ranks, default 2): compares the saved states of the 10 configurations with the serial results kept by Run.sh using cmp
./restart_check.sh ./encflow    # only the check of the restart (criteria 7-9; about 15 s on 1 thread)
python3 Fig.py      # draws Figures 1-5 into figs/ (English versions into en/figs/ with python3 Fig.py en)
```

Pass or fail is decided by `Check_wave_shore.py` (criteria 1–3, 5 and 6), the `cmp` in `Run.sh` (criterion 4) and
`restart_check.sh` (criteria 7–9).

| File | Contents |
|---|---|
| `make_init.py` | Generates the bed (zinit.txt, zinit_bar.txt, zinit_right.txt, zinit_left.txt, zinit_turn.txt) and the soil depth (sdinit.txt, sdinit_bar.txt, sdinit_turn.txt). Its constants are shared with `Check_wave_shore.py` and `Fig.py` |
| `param_low.txt`, `param_high.txt`, `param_high0.txt`, `param_bar.txt`, `param_bar0.txt`, `param_off.txt`, `param_nowave.txt`, `param_right.txt`, `param_left.txt`, `param_turn.txt` | Parameters of each configuration |
| `Run.sh`, `Run_MPI.sh` | Input generation, the 9 runs, the checks and the check of the restart (`Run_MPI.sh` also compares with the serial results) |
| `Check_wave_shore.py` | Checks (criteria 1–3, 5 and 6) |
| `restart_check.sh` | Runs turn in 5 ways (straight, the first part, its continuation, the continuation without E, without waves) and judges criteria 7–9. Called by `Run.sh` and `Run_MPI.sh` |
| `Fig.py` | Figures 1–5 |
| `result_<configuration>/` | Results. The checks use the 3 outputs of Z (2 for right and left) |
| `save_<configuration>/`, `save_<configuration>_serial/` | Final state (state.dat, swflow_enc.dat and, with the longshore transport, geomorph_wave.dat). `_serial` is the serial result copied by Run.sh |

## Related documents

- [Wave-driven longshore transport](../../../docs/en/users_guide/geomorph.md#wave-driven-longshore-transport-fn_wave) — procedure, parameters, limitations
- [Wave-driven longshore transport, explanation](../../../docs/en/users_guide/sediment.md#wave-driven-longshore-transport-fn_wave) — why to use `wave_lsm` and `f_wave_shadow`
- [Coastal wave field](../../../docs/en/users_guide/wavefield.md#wave-field-or-wave-driven-longshore-transport-fn_wave) — choosing between this and the longshore transport that solves waves
- [Save and restart](../../../docs/en/users_guide/restart.md#agreement-with-an-uninterrupted-run) — where a restarted run agrees with an uninterrupted run
- developer.md §84.15 (design and verification of the longshore transport, the smoothing length and partial shadowing; the σ and β table), §264 (the local slope term and the direction of the drift) and §84.27 (saving the exposure)
- [test/wave_river](../../wave_river/en/README.md), [examples/delta](../../../examples/delta/en/README.md)

## References

[^kg72]: Komar, P. D. & Gaughan, M. K. (1972) Airy wave theory and breaker height prediction. Proc. 13th Coastal Eng. Conf. (breaker height written with deep-water waves)
[^am06]: Ashton, A. D. and Murray, A. B. (2006): High-angle wave instability and emergent shoreline shapes: 1. Modeling of sand waves, flying spits, and capes. *J. Geophys. Res.*, 111, F04011. doi:10.1029/2005JF000422 (the CERC formula written with deep-water waves (eq. (2)) and the linear theory of perturbations of a straight shoreline. developer.md §84.15)
