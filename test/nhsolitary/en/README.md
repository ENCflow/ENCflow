# test/nhsolitary — solitary wave in a flat channel (nonlinear verification of the one-layer non-hydrostatic correction)

> English mirror of test/nhsolitary/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A solitary wave of amplitude a/H = 0.1 on a depth H = 1 m is placed in a long channel (300 m × 8 m) with a flat,
frictionless bed and walls on all four sides, and propagated for 60 s with the one-layer non-hydrostatic correction
(`f_nonhydrostatic = 1`); `Log.txt` is compared with the reference: a regression test. The speed of the crest is also
compared with the speed of a solitary wave of the one-layer model (see Theory) and with the weakly nonlinear
$`c = \sqrt{g(H+a)}`$, and the profile after 60 s with the initial profile. The model equations are in
[Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md).

The serial run matches the reference in all 61 rows and all columns (the Runge column included), to every digit.
The speed of the crest is 3.2878 m/s, +0.08 % from the speed of a solitary wave of the one-layer model, 3.2852 m/s,
and +0.14 % from $`\sqrt{g(H+a_0)}`$ = 3.2831 m/s for the initial height. The difference between the profile after 60 s
and the initial profile is 3.3 % of the amplitude in RMS. The crest grows to 1.076 times and leaves behind it waves of
3.6 % of the amplitude, because the initial KdV-type profile is wider than a solitary wave of the one-layer model (see
Theory). Part of the growth of the crest comes from the time step: with half the time step the crest grows to 1.057
times (see Results). In the hydrostatic configuration (`param_h.txt`; not judged) the front steepens into a bore, and
the crest drops to 0.86 times by 60 s.

With the advective terms of the vertical acceleration (`f_nh_advection = 1`; not judged), the speed of the solitary
wave of large amplitude, a/H = 0.28, comes within −0.15 to −0.42 % of the fully nonlinear relation
$`\sqrt{g(H + \bar a)}`$ (−0.9 to −1.2 % without the terms). The part of the growth of the crest that comes from the
time step becomes 1.2–1.5 times that of the runs without the terms (see Results).

With the time centering (`f_time_center = 1`; not judged), the crest height no longer depends on the time step. At 60 s
the crest is, for Δt = 0.02 and 0.01 s, 1.039 and 1.038 times for a/H = 0.1 (1.076 and 1.057 times without it) and 0.944 and
0.947 times for a/H = 0.28 (1.101 and 1.020 times without it). In the runs of a/H = 0.28 with the advective terms of the
vertical acceleration as well it is 0.950 and 0.954 times (1.182 and 1.053 times with the advective terms alone), and
the speed agrees with $`\sqrt{g(H + \bar a)}`$ to −0.08 % (see Results).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: initial water level in plan, longitudinal section, close-up of the initial wave, cross-section](figs/setup.webp)

**Figure 1** Setup. (a) Plan (drawn stretched across the width). The initial water level $`\eta/a`$ is uniform in y;
the dashed lines are the positions of the crest at 20, 40 and 60 s when it moves at the theoretical speed. P1–P3 are
probes. (b) Longitudinal section (water surface at true scale). (c) Close-up of the initial wave. The cell values
(steps) and the formula overlap, and the width of the wave, $`2/k`$ = 7.3 m, spans 29 cells. (d) Cross-section. Of the
32 rows, the 2 rows next to the walls (orange) lack diagonal edges. The probes are in row 16 from the north and
`Solitary.py` reads row 17 (both are middle rows).

| Item | Value |
|---|---|
| Domain | 300 m × 8 m, Δx = Δy = 0.25 m = H/4 (1200 × 32 cells) |
| Topography, roughness | flat bed z = 0, frictionless |
| Boundaries | walls on all 4 sides (no boundary conditions specified) |
| Initial state | on a depth H = 1 m, a solitary wave at x₀ = 50 m, $`\eta = a\,\mathrm{sech}^2 k(x - x_0)`$ (a = 0.1 m, $`k = \sqrt{3a/(4H^3)}`$ = 0.274 /m), with velocity $`u = c\eta/(H + \eta)`$ (c = 3.283 m/s), v = 0. User routine `wave_solitary` (`solitary_profile` in `src/user_initial.f90`) |
| Computation | Δt = 0.02 s (largest Courant number 0.29), 60 s. Adaptive Runge–Kutta, `f_hcap_upwind = 0` |
| Non-hydrostatic correction | one layer (`f_nonhydrostatic = 1`, $`\beta = h^2/4`$), CG (`nh_solver = 2`), `nh_tol = 1e-6`. No active set; all cells are solved |
| Output | `Log.txt` every 1 s, depth distributions `H00NN.txt` every 5 s, probes P1–P3 (x = 99.875, 199.875, 249.875 m) every 0.02 s |

| Configuration | Difference | How to run | Judgement |
|---|---|---|---|
| `param.txt` | the table above | `./Run.sh` | `Log.txt` is compared with the reference |
| `param_h.txt` | hydrostatic (`f_nonhydrostatic = 0`), `f_hcap_upwind = 2`, output `result_h/` | `./encflow param_h.txt` | none (control) |
| `param_a.txt` | active set (`f_nh_adaptive = 1`, `nh_margin = 8`), output `result_a/` | `./encflow param_a.txt` | none |

`f_hcap_upwind = 2` in `param_h.txt` (the edge depth uses the upstream depth) avoids the one-cell-wide spike that
stands at the front of a hydrostatic bore, as in [test/nhbreak](../../nhbreak/en/README.md) (developer.md §68.7).
In the non-hydrostatic `param.txt`, dispersion keeps the front from steepening, so it stays at the default 0.

## Theory

**Solitary wave.** The KdV equation[^kdv95], which expresses the balance between weak nonlinearity and weak
dispersion, reads as follows for a wave travelling in the positive x direction over a flat bed; $`\gamma = 1/6`$ is the
dispersion coefficient of surface waves. Its solitary-wave solution travels at a constant speed without changing
shape.

```math
\eta_t + c_0\,\eta_x + \frac{3c_0}{2H}\,\eta\,\eta_x + \gamma\,c_0 H^2\,\eta_{xxx} = 0,
\qquad
\eta = a\,\mathrm{sech}^2 k(x - ct),
\quad
k^2 = \frac{a}{8\gamma H^3},
\quad
c = c_0\Bigl(1 + \frac{a}{2H}\Bigr)
```

Here $`c_0 = \sqrt{gH}`$. With $`\gamma = 1/6`$, $`k^2 = 3a/(4H^3)`$, and the initial profile uses this width. The speed is
compared with $`c = \sqrt{g(H+a)}`$ (equal to $`c_0(1 + a/(2H))`$ to first order in $`a/H`$; they differ by 0.11 % at
a/H = 0.1). The velocity $`u = c\eta/(H+\eta)`$ follows from the continuity equation of a wave of permanent form,
$`hu = c\eta`$.

**Solitary wave of the one-layer model.** Expanding the linear dispersion relation of the one-layer non-hydrostatic
correction, $`\omega^2 = gHk^2/(1 + (kH)^2/4)`$[^sz03], gives $`\omega \approx c_0 k\,(1 - (kH)^2/8)`$, so the dispersion
coefficient is $`\gamma = 1/8`$ (the exact $`\omega^2 = gk\tanh kH`$[^dd91] gives $`1 - (kH)^2/6`$). In the KdV
approximation, a solitary wave of the one-layer model of the same height has $`k^2 = a/H^3`$, narrower by a factor of
$`\sqrt{4/3}`$. The initial profile is therefore not a solitary wave of the one-layer model, and it changes shape as it
travels. The KdV initial-value problem can be solved by the inverse scattering method, and the heights of the solitary
waves finally left by the initial $`a\,\mathrm{sech}^2 kx`$ are set by $`s`$ below[^dj89].

```math
s(s+1) = \frac{1}{3\gamma} = \frac{8}{3},
\quad
s = 1.208,
\qquad
\frac{a_1}{a} = 6\gamma s^2 = 1.094,
\qquad
\frac{a_2}{a} = 6\gamma (s - 1)^2 = 0.032
```

The leading solitary wave grows higher and narrower, to a height of 1.094 a, and a second solitary wave of height
0.032 a and dispersive waves are left behind it. This estimate applies the classical KdV result to the dispersion
coefficient of the one-layer model; it is specific to ENCflow and does not solve the model equations themselves.

**Speed of a solitary wave of the one-layer model.** The KdV equation is an approximation to first order in the
amplitude. For the equations of the one-layer non-hydrostatic correction themselves, the speed $`c_{1L}`$ of a wave that
travels without changing shape is related to its height $`a`$ as follows ($`s = H/(H + a)`$; derived for ENCflow,
developer.md §165.4).

```math
\frac{c_{1L}^2}{gH} = \frac{5\,(1 + 2s)}{2 + 4s + 6s^2 + 3s^3}
\quad(\text{default}),
\qquad
\frac{c_{1L}^2}{gH} = \frac{5\,(1 + s)^2}{2\,(1 + 2s + 3s^2 + 4s^3)}
\quad(\text{with the bottom-slope terms})
```

For the default equations $`c_{1L}/\sqrt{gH}`$ is 1.0472 at a/H = 0.1, 0.15 % below $`\sqrt{1 + a/H}`$ = 1.0488, and the
difference widens with the height (1.15 % at a/H = 0.3, 2.7 % at 0.5). The correction leaves out the part of the
layer-averaged vertical acceleration that is carried by the flow
([Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md) §2), and a solitary wave of large amplitude
travels slower by that much. `Solitary.py` puts the mean crest height over 5–60 s, $`\bar a`$, into this relation and
prints the speed in the column `c_1L`.

With the advective terms of the vertical acceleration (`f_nh_advection = 1`; §7 of the same chapter), which put the
omitted part back, the speed follows the relations below ($`\varepsilon = a/H`$; derived for ENCflow; developer.md
§165.7).

```math
\frac{c_{1L}^2}{gH} = \frac{2\,\bigl[\varepsilon - \ln(1 + \varepsilon)\bigr]}{\ln(1 + \varepsilon) - (1 - s^2)/2}
\quad(\text{with the advective terms}),
\qquad
\frac{c_{1L}^2}{gH} = 1 + \varepsilon
\quad(\text{with the advective and bed-slope terms})
```

With the advective terms $`c_{1L}/\sqrt{gH}`$ is 1.0484 at a/H = 0.1 and 1.1286 at 0.28, 0.04 % and 0.25 % below
$`\sqrt{1 + a/H}`$ (0.15 % and 1.02 % for the default equations). With the bed-slope terms as well, the relation is the
speed $`\sqrt{g(H + a)}`$ of the solitary wave of the fully nonlinear, weakly dispersive equations (the Serre
equations[^serre53]). `python3 Solitary.py --adv` (`--slope --adv` for a run that also has the bed-slope terms) prints
`c_1L` from these relations.

**Hydrostatic case.** Without dispersion, the deeper crest travels faster ($`\sqrt{gh} + u`$), and the front steepens
into a bore. Energy is lost numerically at the front of the bore, and the crest drops.

**Quantities compared.** From row 17 of the depth distributions `H00NN.txt` every 5 s, `Solitary.py` finds the crest
position $`x_c`$ (parabolic interpolation through the largest cell $`i`$ and its two neighbours) and the height $`a(t)`$,
and takes the least-squares slope of $`x_c`$ over 5–60 s as the speed $`c_{\rm fit}`$. The profile at 60 s is compared,
within 15 m ahead of and behind the crest, with the initial profile shifted by the crest displacement $`s_x`$.

```math
x_c = x_i + \frac{\eta_{i-1} - \eta_{i+1}}{2(\eta_{i-1} - 2\eta_i + \eta_{i+1})}\,\Delta x,
\qquad
\frac{\mathrm{RMS}}{a_0} = \frac{1}{a_0}\sqrt{\frac{1}{N}\sum_{\lvert x_j - x_c\rvert < 15\,\mathrm{m}}\bigl(\eta(x_j, 60) - \eta(x_j - s_x, 0)\bigr)^2}
```

"The theoretical speed" and $`c_{\rm th}`$ in the figures and tables are the weakly nonlinear
$`\sqrt{g(H + a_0)}`$ = 3.2831 m/s.
The trailing wave is the largest $`\lvert\eta\rvert`$ 15–60 m behind the crest at 60 s, divided by $`a_0`$. $`a_0`$ is the
initial maximum in row 17 (0.0999 m; 0.1 % lower than a because the crest x₀ = 50 m lies on a cell boundary).

| Symbol | Meaning | Unit |
|---|---|---|
| $`\eta`$, $`h`$, $`u`$ | rise of the water level ($`h - H`$), depth, velocity in x | m, m, m/s |
| $`H`$, $`g`$ | still-water depth (1), gravitational acceleration (9.8) | m, m/s² |
| $`a`$, $`a_0`$, $`a(t)`$ | amplitude of the solitary wave (0.1), initial crest height in row 17, crest height at time t | m |
| $`k`$ | width coefficient of the solitary wave | 1/m |
| $`c`$, $`c_0`$, $`c_{\rm fit}`$ | speed of the solitary wave, $`\sqrt{gH}`$, computed speed of the crest | m/s |
| $`c_{1L}`$, $`s`$, $`\varepsilon`$, $`\bar a`$ | speed of a solitary wave of the one-layer model, $`H/(H + a)`$, $`a/H`$, mean crest height over 5–60 s | m/s, —, —, m |
| $`\gamma`$ | dispersion coefficient (surface waves 1/6, one-layer model 1/8) | — |
| $`s`$, $`a_1`$, $`a_2`$ | eigenvalue quantity of inverse scattering, heights of the leading and second solitary waves | —, m, m |
| $`\beta`$ | $`h^2/4`$ (coefficient of the one-layer model) | m² |
| $`x_c`$, $`s_x`$ | crest position, crest displacement over 0–60 s | m |

## Pass criteria

`Run.sh` compares the numbers in `result/Log.txt` with the numbers at the same positions in `reference/Log.txt`.
$`a`$ is the computed value, $`b`$ the reference value and $`q`$ the last printed digit of that number. The test passes
when every number satisfies the condition below (ULP = 0, RTOL = 0: all printed digits agree), and the non-numeric items
such as the times and the numbers of rows and columns agree.

```math
\mathrm{round}\!\left(\frac{|a - b|}{q}\right) = 0
```

If `param.txt` differs from `reference/param.txt` (apart from comments and blanks), the comparison stops as not comparable.
`Run_MPI.sh N` compares a run with N ranks (default 2) with the same serial reference under the same conditions. The
comparison of the speed, height and profile with the theory is not part of the judgement (it is seen with `Solitary.py`
and `Fig.py`).

## Results

![Results: evolution of the surface, profile at 60 s, crest height, crest position, difference from the reference](figs/profiles.webp)

**Figure 2** (a) The surface in row 17 divided by the initial height (0, 20, 40, 60 s), and the initial profile moved at
the theoretical speed (dashed). (b) Close-up of the profile at 60 s. The dashed line is the initial profile shifted by
the crest displacement, and the dotted line is a solitary wave of the one-layer model of the same height
($`k^2 = a/H^3`$). The yellow band is the interval of the RMS difference of the profile, the grey band the interval of
the trailing wave. (c) Crest height. The line is `h_max` of `Log.txt` (every 1 s), circles are row 17 and squares a
row next to the wall (every 5 s). (d) Departure of the crest position from the position travelling at the theoretical
speed. (e) The judged values: the largest difference from the reference in each column of `Log.txt`, Runge included
(in last printed digits). The grey band is the tolerance (a difference of 0 only).

| Quantity | This run | Compared with | Difference |
|---|---:|---:|---:|
| Difference of `Log.txt` from the reference | 0 digits (61 rows, all columns) | tolerance 0 digits | pass (`PASS: result/Log.txt (identical)`) |
| Crest speed $`c_{\rm fit}`$ | 3.2878 m/s | solitary wave of the one-layer model, $`c_{1L}`$ ($`\bar a`$ = 1.051 $`a_0`$) = 3.2852 m/s | +0.08 % |
| same | 3.2878 m/s | $`\sqrt{g(H + a_0)}`$ = 3.2831 m/s | +0.14 % |
| Crest height at 60 s $`a/a_0`$ | 1.076 (1.057 with half the time step) | leading solitary wave of the one-layer KdV 1.094 | −1.6 % (−3.4 %) |
| RMS difference of the profile at 60 s ÷ $`a_0`$ | 0.033 | 0 (permanent form) | |
| Trailing wave ÷ $`a_0`$ | 0.036 | second solitary wave of the one-layer KdV 0.032 | |
| Crest in the row next to the wall ÷ row 17 | 0.976 (60 s) | 1 (uniform in y) | −2.4 % |
| Mean depth of the domain S | 1.00243432247780 m in all 61 rows | constant | 0 |
| CG iterations | mean 29, max 30 per step | limit 500 | 0 steps not converged |

The configurations outside `Run.sh` are run with `./encflow param_h.txt` and so on, and `python3 Solitary.py` gives
the same quantities (not judged). Apart from `param_a.txt` and `param_h.txt`, they are `param.txt` with the line below
added or rewritten.

| Configuration | File, line changed | $`c_{\rm fit}/c_{\rm th}`$ | $`a/a_0`$ at 60 s | RMS difference ÷ $`a_0`$ | trailing wave ÷ $`a_0`$ | Iterations (mean, max) | CPU |
|---|---|---:|---:|---:|---:|---:|---:|
| non-hydrostatic (`Run.sh`) | `param.txt` | 1.0014 | 1.076 | 0.033 | 0.036 | 29, 30 | 4 min 11 s |
| active set | `param_a.txt` (`f_nh_adaptive = 1`) | 1.0014 | 1.076 | 0.034 | 0.036 | 29, 30 | 4 min 10 s |
| bed-slope terms (Version 2) | `f_nh_slope = 1` | 1.0017 | 1.070 | 0.032 | 0.034 | 54, 55 | 5 min 1 s |
| bed-slope terms with Jacobi | `f_nh_slope = 1`, `nh_solver = 1` | 1.0017 | 1.070 | 0.032 | 0.034 | 164, 177 sweeps | about 22 min |
| width 2 m (8 rows) | `ly = 2.0`, `ny = 8`, probe row 4 | 1.0029 | 1.118 | 0.047 | 0.054 | 26, 27 | 52 s |
| hydrostatic | `param_h.txt` (`f_nonhydrostatic = 0`) | 1.0281 | 0.864 | 0.324 | 0.225 | — | 3 min 17 s |

**Time step and amplitude.** Speed and crest height of runs with half and a quarter of the time step, and of a
solitary wave of large amplitude, a/H = 0.28 (set `f_user_routine` to `"wave_solitary28"` in `param.txt`;
$`a_0`$ = 0.2791 m) (not judged). $`\bar a`$ is the mean crest height over 5–60 s, and $`c_{1L}`$ is the speed given by
the formula of the Theory section for $`\bar a`$ (for the row with the bed-slope terms, the formula with the bed-slope
terms; `python3 Solitary.py --slope`). The rows with the advective terms are runs with `f_nh_advection = 1` added to
`&list_enc` of `param.txt`, and their $`c_{1L}`$ is the formula with the advective terms (`python3 Solitary.py --adv`).
The time-centered rows are runs with `f_time_center = 1` added to `&list_enc`
([ENC grid](../../../docs/en/users_guide/encgrid.md) §6; $`c_{1L}`$ of the rows that also have the advective terms is
the formula with the advective terms).

| Amplitude | Δt (s) | $`c_{\rm fit}`$ (m/s) | $`\bar a/a_0`$ | $`c_{\rm fit}/c_{1L}`$ | $`c_{\rm fit}/\sqrt{g(H + \bar a)}`$ | $`a/a_0`$ (20, 40, 60 s) |
|---|---:|---:|---:|---:|---:|---|
| a/H = 0.1 (`Run.sh`) | 0.02 | 3.2878 | 1.051 | 1.0008 | 0.9991 | 1.041, 1.062, 1.076 |
| same | 0.01 | 3.2876 | 1.040 | 1.0012 | 0.9996 | 1.033, 1.049, 1.057 |
| same | 0.005 | 3.2873 | 1.034 | 1.0014 | 0.9997 | 1.029, 1.042, 1.047 |
| a/H = 0.28 | 0.02 | 3.5177 | 1.055 | 0.9988 | 0.9877 | 1.034, 1.067, 1.101 |
| same | 0.01 | 3.5083 | 1.009 | 1.0002 | 0.9899 | 1.005, 1.010, 1.020 |
| same | 0.005 | 3.5039 | 0.989 | 1.0008 | 0.9908 | 0.991, 0.988, 0.984 |
| a/H = 0.28, bed-slope terms (`f_nh_slope = 1`) | 0.02 | 3.5206 | 1.042 | 0.9987 | 0.9898 | 1.022, 1.051, 1.088 |
| a/H = 0.1, advective terms (`f_nh_advection = 1`) | 0.02 | 3.2939 | 1.059 | 1.0010 | 1.0006 | 1.047, 1.072, 1.086 |
| a/H = 0.28, advective terms | 0.02 | 3.5656 | 1.105 | 0.9987 | 0.9958 | 1.072, 1.123, 1.182 |
| same | 0.01 | 3.5468 | 1.038 | 1.0003 | 0.9977 | 1.032, 1.042, 1.053 |
| same | 0.005 | 3.5388 | 1.009 | 1.0010 | 0.9985 | 1.014, 1.009, 1.004 |
| a/H = 0.28, advective and bed-slope terms | 0.02 | 3.5697 | 1.089 | 0.9986 | 0.9986 | 1.057, 1.108, 1.162 |
| a/H = 0.1, time-centered (`f_time_center = 1`) | 0.02 | 3.2873 | 1.029 | 1.0015 | 0.9999 | 1.026, 1.036, 1.039 |
| same | 0.01 | 3.2871 | 1.029 | 1.0015 | 0.9999 | 1.025, 1.036, 1.038 |
| a/H = 0.28, time-centered | 0.02 | 3.4981 | 0.965 | 1.0013 | 0.9918 | 0.975, 0.958, 0.944 |
| same | 0.01 | 3.4988 | 0.967 | 1.0014 | 0.9918 | 0.976, 0.961, 0.947 |
| a/H = 0.28, time-centered, advective terms | 0.02 | 3.5291 | 0.978 | 1.0015 | 0.9992 | 0.994, 0.971, 0.950 |
| same | 0.01 | 3.5301 | 0.980 | 1.0016 | 0.9992 | 0.994, 0.973, 0.954 |

- **Speed.** The crest travels 197.4 m in 60 s and is 0.40 m (1.6 cells) ahead of the speed $`\sqrt{g(H + a_0)}`$
  (Figure 2 (d)). Because the crest grows during the run, the comparison with a relation for the same height uses the
  mean height over that time, $`\bar a`$ = 1.051 $`a_0`$. The computed speed is +0.08 % from $`c_{1L}`$ of the one-layer
  model and −0.09 % from $`\sqrt{g(H + \bar a)}`$. At this amplitude the two relations differ little (0.16 %); the
  computed speed lies between them, and the run cannot tell which relation it follows. The run with the larger
  amplitude a/H = 0.28 agrees with $`c_{1L}`$ to −0.12 % and travels 1.2 % slower than $`\sqrt{g(H + \bar a)}`$ (table
  "Time step and amplitude" above).
- **Time step.** The crest height changes with the time step. For Δt = 0.02, 0.01 and 0.005 s the crest of
  a/H = 0.1 is 1.041, 1.033 and 1.029 times at 20 s and 1.076, 1.057 and 1.047 times at 60 s. The differences (0.008
  and 0.004 at 20 s, 0.019 and 0.010 at 60 s) are proportional to the time step, and the extrapolation to a zero time
  step is 1.025 times at 20 s and 1.037 times at 60 s (derived quantity). Of the 7.6 % by which the crest rises up to
  60 s, 3.9 % comes from the time step, and the rest from the initial profile changing into the solitary wave of the
  one-layer model. The crest of a/H = 0.28 at 60 s is 1.101, 1.020 and 0.984 times: it rises by 10 % with
  Δt = 0.02 s and drops by 1.6 % with 0.005 s. The reason is that the time integration is first-order accurate, and
  the velocity inside the wave (in the direction of the wave) acts like a current that increases the amplitude of a
  wave travelling with it ([test/nhcurrent](../../nhcurrent/en/README.md) compares this with a formula for linear
  waves on a uniform current; [ENC grid](../../../docs/en/users_guide/encgrid.md) §6). The speed agrees with
  $`c_{1L}`$ within 0.14 % for every time step ($`c_{\rm fit}`$ changes only as much as $`\bar a`$ changes with the
  time step), and for a/H = 0.28 it is 0.9–1.2 % slower than $`\sqrt{g(H + \bar a)}`$. The run with the bed-slope
  terms also agrees with the formula with the bed-slope terms, to −0.13 %.
- **Advective terms of the vertical acceleration.** The runs of a/H = 0.28 with `f_nh_advection = 1` agree with
  $`c_{1L}`$ of the formula with the advective terms to −0.13 %, +0.03 % and +0.10 % for Δt = 0.02, 0.01 and 0.005 s,
  and are 0.42 %, 0.23 % and 0.15 % slower than $`\sqrt{g(H + \bar a)}`$ (0.9–1.2 % without the terms). With the
  omitted part put back, the speed of a solitary wave of large amplitude comes close to the fully nonlinear relation.
  The run that also has the bed-slope terms is −0.14 % from $`\sqrt{g(H + \bar a)}`$. For a/H = 0.1 the speed is
  +0.10 % from the formula with the advective terms and +0.06 % from $`\sqrt{g(H + \bar a)}`$; at this amplitude the
  relations differ too little (0.04 %) to be told apart.
  - The part of the growth of the crest that comes from the time step is larger with the advective terms. The crest
    of a/H = 0.28 at 60 s is 1.182, 1.053 and 1.004 times for Δt = 0.02, 0.01 and 0.005 s, and the extrapolation to a
    zero time step with a quadratic in the time step through the three values is 0.965 times (without the terms:
    1.101, 1.020 and 0.984 times, extrapolation 0.951 times; derived quantities). The difference from the
    extrapolation is 0.217 for Δt = 0.02 s (0.150 without the terms) and 0.039 for 0.005 s (0.033), 1.2–1.5 times as
    large. For linear waves on a uniform current the growth of a wave travelling with the current hardly changes
    with the terms (Theory section of [test/nhcurrent](../../nhcurrent/en/README.md); +0.0108 /s against
    +0.0109 /s), so why the difference opens for waves of large amplitude is not understood
    ([open item 00bk](../../../docs/handoff/00bk.md)).
  - For a/H = 0.1 at 60 s the crest is 1.086 times, the RMS difference of the profile 0.040 and the trailing wave
    0.046, departing more from the initial profile than the run without the terms (1.076, 0.033, 0.036). No runs with
    other time steps were made at this amplitude, so the part caused by the time step has not been separated.
  - The CG iterations are 29–30 on average and at most 30–31, the same as without the terms (71 on average and at
    most 74 with the bed-slope terms as well). The limit on the advective terms (`nh_adv_gmax`) did not act on any
    cell in any of the runs.
- **Time centering.** In the runs with `f_time_center = 1` the crest height does not change with the time step.
  - The crest of a/H = 0.28 at 60 s is 0.944 and 0.947 times for Δt = 0.02 and 0.01 s (1.101 and 1.020 times without the
    time centering), within 0.4–0.7 % of the 0.951 times extrapolated to a zero time step from the three time steps
    of the runs without it (derived quantity). For a/H = 0.1 the crest is, for Δt = 0.02 and 0.01 s, 1.026 and 1.025 times at
    20 s and 1.039 and 1.038 times at 60 s, within 0.2 % of the extrapolation of the runs without the time centering
    (1.025 and 1.037 times). The crest of a/H = 0.28 drops by 5–6 % in 60 s whatever the time step.
  - The speed agrees with $`c_{1L}`$ to +0.13 to +0.15 %. For a/H = 0.1 at 60 s the RMS difference of the profile is
    0.030 and the trailing wave 0.037, about the same as without the time centering (0.033 and 0.036).
  - In the runs of a/H = 0.28 that also have the advective terms of the vertical acceleration, the crest at 60 s is
    0.950 and 0.954 times for Δt = 0.02 and 0.01 s: the growth caused by the time step in the runs with the advective
    terms alone (1.182 and 1.053 times) is gone. The values are 1.1–1.6 % below the 0.965 times extrapolated from the
    runs with the advective terms alone (derived quantity) and within 0.1–0.5 % of the 0.955 times extrapolated
    linearly from their two finest time steps (0.01 and 0.005 s). The speed agrees with $`c_{1L}`$ of the formula with the
    advective terms to +0.15 to +0.16 % and with $`\sqrt{g(H + \bar a)}`$ to −0.08 % (−0.15 to −0.42 % with the
    advective terms alone).
  - The CG iterations are 29–30 on average and at most 30–31, the same as without the time centering.
- **Shape.** The crest keeps growing (1.076 times at 60 s; `h_max` in `Log.txt` still rises by 0.0001 m per second at
  60 s). Without the part caused by the time step it is about 1.037 times at 60 s (a derived quantity, extrapolated
  from the three time steps of the table above; 1.039 times in the time-centered run), short of the one-layer KdV estimate of 1.094 times. The width coefficient of a sech² fitted to
  the profile at 60 s is 0.305 /m, between the KdV solitary wave of the same height (0.284 /m) and the solitary wave of
  the one-layer model (0.328 /m), so the wave is on its way to becoming narrower (derived quantity). The waves left
  behind (0.036 $`a_0`$) are of the same order as the estimated second solitary wave (0.032 a).
- **Row next to the wall.** The crest in the row next to the wall is 2.4 % lower than in row 17 (0.976–0.980 times over
  5–60 s), and row 2 is 0.996–0.998 times (Figure 2 (c)). In the hydrostatic configuration these are 1.000–1.004 times,
  so the non-hydrostatic correction lowers the wave in the wall row. `Solitary.py` and the probes read middle rows, so
  this does not enter the speed, height and profile in the table. The lower non-hydrostatic waves in the rows along a
  wall are being investigated in [open item 00af](../../../docs/handoff/00af.md).
- **Hydrostatic.** The surface slope at the front reaches 7 times its initial value (0.14) at 20 s, and the crest first
  rises to 1.16 $`a_0`$ around 18 s (`h_max` in `Log.txt`) and then drops to 0.86 $`a_0`$ at 60 s. The speed is +2.8 % and
  the RMS difference of the profile 32 %.
- **Active set.** On average 53 % of the cells are solved non-hydrostatically, and the difference from the run solving
  the whole domain is 1 unit of the last printed digit (0.0001) in `Log.txt` and within 5×10⁻⁵ m in the probe water
  levels. In a domain of this size the saving in iterations is offset by the cost of the selection, and the CPU time is
  the same.
- **Bed-slope terms (Version 2).** Even on a flat bed, the part of the pressure term $`(\phi/h)\nabla(h + 2z_b)`$ due to
  the surface slope remains, so the results differ slightly from Version 1 (crest 1.070 $`a_0`$ at 60 s, RMS
  difference 0.032; the equations are in [Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md) §7).
  CG moves the slope terms to the right-hand side by Picard iteration, so the iterations roughly double. Jacobi
  (`nh_solver = 1`) puts the slope terms into the sweeps as they are, and the quantities in the table are the same as
  in the CG run (`Log.txt` agrees in all columns except Runge, and the probe water levels differ by at most 1 unit of
  the last printed digit, $`10^{-5}`$ m). The sweeps are 164 on average and at most 177, and no step reaches the limit
  (500). Jacobi recomputes the coefficients of the slope terms at every sweep, so the CPU time is about 4.4 times that
  of CG. An optimized build that traps the division-by-zero exception (`-Ofast` with `-ffpe-trap`), built for an AVX2
  CPU, stops at the first step with this combination: the auto-vectorization also performs the divisions for the edges
  that are not part of the non-hydrostatic computation (whose results are discarded) (docs/developer.md §69.12).

## Limitations

- The regression tests only one solitary wave with a/H = 0.1 on a flat bed with Δx = H/4. Fission over a shoaling bed
  is tested in [test/nhshelf](../../nhshelf/en/README.md), the run-up of breaking waves in
  [test/nhbreak](../../nhbreak/en/README.md), and the wave train separating from a step in
  [test/nhbore](../../nhbore/en/README.md).
- The crest height changes with the time step ("Time step" in Results). The evolution of the crest height in the
  regression configuration (Courant number 0.29) includes the part caused by the time step. With the time centering
  (`f_time_center = 1`) this part is gone, but those runs only compare two amplitudes on this grid and are not
  judged. Convergence with the grid spacing is not tested here.
- The runs with the advective terms of the vertical acceleration (`f_nh_advection = 1`) only compare two amplitudes,
  a/H = 0.1 and 0.28, on this grid, and are not judged. The speed of a solitary wave of large amplitude comes close
  to the fully nonlinear relation, but the part of the growth of the crest that comes from the time step is larger
  than without the terms (it is gone when the time centering is used as well; see Results).
- The dispersion coefficient of the one-layer model is 1/8, smaller than the 1/6 of surface waves, so in the KdV
  approximation a solitary wave of the same height is narrower by a factor of $`\sqrt{4/3}`$. If a laboratory solitary
  wave (KdV-type profile) is given, its height changes by a few percent during the computation, and it leaves small
  waves behind.
- The wave in the row next to the wall is lower than in the middle rows (see Results). In a narrow channel, where the
  wall rows are a large share, this also affects the wave in the middle rows. In a channel 2 m wide (8 rows), the crest
  in the middle row at 60 s is 1.118 $`a_0`$, the speed +0.29 % and the RMS difference of the profile 0.047, departing
  more from the one-layer solitary wave than in the 8 m width (1.076, +0.14 %, 0.033) (the wall rows are 0.977–0.982
  times the middle row; the table in Results).
- The judgement uses only the domain values in `Log.txt` every second (mean depth, and the maxima of depth and
  velocity); the speed and shape are not judged.

## How to run

```
make
./Run.sh            # serial (CPU about 4 min with 1 thread); compares Log.txt with the reference (ULP = 0)
./Run_MPI.sh 2      # MPI (2 ranks)
python3 Fig.py      # draws Figures 1 and 2 into figs/ (English labels: python3 Fig.py en, into en/figs/)
./encflow param_h.txt && ./encflow param_a.txt   # configurations outside Run.sh (not judged; CPU about 3 and 4 min)
python3 Solitary.py # table of speed, height and profile for result, result_h and result_a
                    # other time steps and amplitudes: change dt and f_user_routine in param.txt and run (table in Results)
                    # advective terms of the vertical acceleration: add f_nh_advection = 1 to &list_enc of param.txt, run,
                    # and summarize with python3 Solitary.py --adv (--slope --adv for a run that also has the bed-slope terms)
                    # time centering: add f_time_center = 1 to &list_enc of param.txt and run
```

The reference is rebuilt with `./Run.sh -u` only after a person has checked the results (absolute rule 1 of
CLAUDE.md).
The nightly CI (rest-ref in `nightly.yml`) runs `Run.sh` and `Run_MPI.sh 2`.
`Fig.py` reads only the results of `Run.sh`, and uses `load` and `analyze` of `Solitary.py`.

| File | Contents |
|---|---|
| `param.txt` | the regression configuration (non-hydrostatic, 60 s) |
| `param_h.txt`, `param_a.txt` | hydrostatic and active-set configurations (not judged) |
| `Run.sh`, `Run_MPI.sh` | run and compare with the reference |
| `reference/` | `Log.txt` and `param.txt` to compare with, and the build record (`env/`) |
| `Solitary.py` | table of crest position and height, speed, the solitary-wave speed of the one-layer model `c_1L`, RMS difference of the profile and trailing wave (`--slope` uses the formula with the bed-slope terms, `--adv` the formula with the advective terms of the vertical acceleration) |
| `Fig.py` | Figures 1 and 2 |
| `result/` | results (`Log.txt`, depth distributions `H00NN.txt` and their times `FILENUMBER.csv`, probes `probes/`); the number of CG iterations is at the end of `Screen.log` |

## Related documents

- [Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md) §1 (frequency dispersion), §2 (equations and dispersion relation of the one-layer model), §5 (active set), §7 (bed-slope terms, advective terms of the vertical acceleration)
- [The shallow water equations](../../../docs/en/users_guide/shallow_water.md) §10 (limits of the hydrostatic approximation)
- developer.md §69.3 (record of this test), §69.2 (active set), §69.5 (bed-slope terms), §68.7 (`f_hcap_upwind = 2`),
  §165 (solitary-wave speed of the one-layer model, the change of amplitude caused by the time step, and the
  advective terms of the vertical acceleration), §166 (time centering)
- [ENC grid](../../../docs/en/users_guide/encgrid.md) §6 (how the first-order accuracy in time shows up, and the time
  centering)
- [test/nhwave_nh](../../nhwave_nh/en/README.md) (linear standing wave), [test/nhbore](../../nhbore/en/README.md), [test/nhshelf](../../nhshelf/en/README.md),
  [test/nhbreak](../../nhbreak/en/README.md), [test/nhcurrent](../../nhcurrent/en/README.md)
- [Open item 00af](../../../docs/handoff/00af.md) (lower non-hydrostatic waves in the rows along a wall),
  [00bk](../../../docs/handoff/00bk.md) (what remains for the advective terms of the vertical acceleration),
  [00bj](../../../docs/handoff/00bj.md) (what remains for the time centering)

## References

[^kdv95]: Korteweg, D. J. and de Vries, G. (1895): On the change of form of long waves advancing in a rectangular canal, and on a new type of long stationary waves. *Philosophical Magazine*, Series 5, 39, 422–443.
[^sz03]: Stelling, G. S. and Zijlema, M. (2003): An accurate and efficient finite-difference algorithm for non-hydrostatic free-surface flow with application to wave propagation. *Int. J. Numer. Meth. Fluids*, 43, 1–23.
[^dd91]: Dean, R. G. and Dalrymple, R. A. (1991): *Water Wave Mechanics for Engineers and Scientists*. World Scientific, Singapore. (the dispersion relation of surface waves, and the shallow- and deep-water classification)
[^dj89]: Drazin, P. G. and Johnson, R. S. (1989): *Solitons: An Introduction*. Cambridge University Press, Cambridge. (the inverse scattering method for the KdV equation, and the solitary waves left by a sech² initial condition)
[^serre53]: Serre, F. (1953): Contribution à l'étude des écoulements permanents et variables dans les canaux. *La Houille Blanche*, (3), 374–388; (6), 830–872. (The fully nonlinear, weakly dispersive one-layer equations and their solitary wave)
