# test/nhcurrent — dispersion relation of linear waves on a uniform current (one-layer non-hydrostatic correction)

> English mirror of test/nhcurrent/README.md. The Japanese file is the master copy.

[日本語](../README.md)

The wavenumber of small-amplitude waves travelling in the direction of the uniform flow (velocity U₀ = 0.5 m/s) of a
sloping channel is measured and compared with the dispersion relation of the one-layer non-hydrostatic correction
(`f_nonhydrostatic = 1`) shifted by the current (the Doppler effect). Stage cell groups at both ends keep the uniform
flow, the prescribed level at the west end oscillates with a period of 2.24 s to emit waves, and the wavenumber is
obtained from the slope of the phase at 41 points in the measuring reach. `./Run.sh` compares `Log.txt` of this
following-current non-hydrostatic run with the reference; the comparison of the wavenumber with the theory is not part
of the judgement. The model equations are in
[Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md) §2 and §3, and the stage cell groups in
[Boundary conditions](../../../docs/en/users_guide/boundary.md).

The serial run matches the reference in the 111 rows of `Log.txt` within 1 unit of the last digit, apart from the Runge
column, which is not compared (only one row of the S column differs). The measured wavenumber is 0.8376 /m: 1.2 %
larger than the theory of the one-layer model discretized on the ENC grid (0.8279 /m), 8.3 % larger than the
hydrostatic theory (0.7737 /m), and 0.7 % smaller than the exact dispersion relation of surface waves (0.8432 /m). In
the configurations outside `Run.sh`, the non-hydrostatic run in still water matches its theory within +0.1 %, and the
hydrostatic runs on the following and opposing currents match the hydrostatic theory within −0.1 % and −0.2 %. The
non-hydrostatic run on the opposing current (−6.5 %) is not verified by this configuration, because the wave train does
not fill the measuring reach during the analysis window (see Results).

## Setup

![Setup: plan, longitudinal section, prescribed level at the west end, corner cells at the west end](figs/setup.png)

**Figure 1** Setup. (a) Plan (stretched across the width). The column at each end is a stage cell group, the hatching
is the margin solved hydrostatically, and the black dots are the 41 probes. (b) Longitudinal section. The bed has a
uniform slope, higher in the west, and the surface of the uniform flow is parallel to the bed. The yellow band is the
measuring reach. (c) The prescribed level at the west end (`stage_w.txt`). The amplitude is raised from 0 to 1 cm over
the first 2 periods. (d) The north corner of the west end. The 8 columns east of the stage column (i = 1) stay
hydrostatic, and the cells east of them are solved non-hydrostatically.

| Item | Value |
|---|---|
| Channel | 200 m × 8 m (800 × 32 cells, Δx = Δy = 0.25 m = H/4). Walls on the north and south |
| Bed, roughness | uniform slope S = 2.25×10⁻⁴, higher in the west (z = S(L − x); `f_user_routine = "channel_slope"`, `src/user_geoinfo.f90`). Manning's n = 0.03 |
| Uniform flow, initial state | depth H = 1 m and velocity U₀ = 0.5 m/s (Fr = 0.16) over the whole domain |
| Boundaries | the west column (i = 1) and the east column (i = 800) are stage cell groups (32 cells each), given the levels of the uniform flow (west 1.0450 m, east 1.0000 m) |
| Waves | the prescribed level at the emitting end oscillates as a sine of amplitude a = 1 cm and period T = 2.24 s (kH ≈ 1 in still water). Given in `stage_w.txt` and `stage_e.txt` (times in minutes, every 0.1 s); the amplitude is ramped up over the first 2 periods |
| Non-hydrostatic correction | one layer, CG (`nh_solver = 2`), `nh_tol = 1e-6`. The stage cells and the cells within 8 cells of them (the default of `nh_bc_margin`, ⌈2H/Δx⌉) stay hydrostatic (576 cells at the two ends; 25024 cells are solved non-hydrostatically) |
| Computation | Δt = 0.02 s (Courant number about 0.3), 110 s. Adaptive Runge–Kutta |
| Output | depth at the 41 probes (every 1 m over x = 60.125–100.125 m, row 16 from the north = y 4.125 m) every Δt. `Log.txt` every 1 s. Depth distributions every 10 s |

`Run.sh` runs only the one configuration of `param.txt`. The other configurations are run with
`./encflow param_c.txt` and so on, and `Current.py` tabulates their wavenumbers (not judged).

| Configuration | File | Current | Emitting end | Wave direction |
|---|---|---|---|---|
| following current, non-hydrostatic (regression) | `param.txt` | U₀ = 0.5 m/s | west | +x (with the current) |
| opposing current, non-hydrostatic | `param_c.txt` | U₀ = 0.5 m/s | east | −x (against the current) |
| still water, non-hydrostatic | `param_0.txt` | 0 (flat bed, n = 0.01) | east | −x |
| following current, hydrostatic | `param_h.txt` | U₀ = 0.5 m/s | west | +x |
| opposing current, hydrostatic | `param_hc.txt` | U₀ = 0.5 m/s | east | −x |
| diagnosis of the uniform flow (hydrostatic, 40 s) | `param_osc.txt` (stage at both ends, no waves), `param_osc_inflow.txt` (reach inflow 4 m³/s and downstream stage, flat and frictionless) | U₀ = 0.5 m/s | — | — |

The 2 diagnostic configurations checked a real bug in which a uniform flow through prescribed boundaries oscillated
(the MUSCL face values; developer.md §69.9), and the corner cells at the end of a reach inflow (countermeasure (a) of
the same §69.9). They are not used in the tables and figures of this README.

## Theory

**Uniform flow.** In a wide channel with a uniform slope $`S`$ and Manning's roughness $`n`$, the velocity of the uniform
flow, in which friction balances gravity, is given below[^chow59]. With a depth of 1 m, S = 2.25×10⁻⁴ and n = 0.03 it is
0.50 m/s.

```math
U_0 = \frac{1}{n}\,H^{2/3} S^{1/2} = 0.50\ \mathrm{m/s},
\qquad
\mathrm{Fr} = \frac{U_0}{\sqrt{gH}} = 0.16
```

**Dispersion relation on a uniform current.** In a frame moving with the current, the waves follow the still-water
dispersion relation. The angular frequency $`\omega`$ in the frame fixed to the ground is the intrinsic angular frequency
$`\sigma`$ carried by the current plus the Doppler part $`U_0 k`$[^bg68]. With the one-layer non-hydrostatic correction
discretized on the ENC grid, the relation is the still-water dispersion relation
($`\omega^2 = gH\Lambda/(1+\beta\Lambda)`$; the Theory section of [test/nhwave_nh](../../nhwave_nh/en/README.md)) with
$`\omega`$ replaced by $`\sigma`$, as below. For a wave travelling in x, $`\Lambda`$ is the eigenvalue of the ENC discrete
Laplacian (the Theory section of [test/nhwave](../../nhwave/en/README.md)).

```math
\sigma^2 = (\omega - U_0 k)^2 = \frac{gH\,\Lambda(k)}{1 + \beta\,\Lambda(k)},
\qquad
\Lambda(k) = \frac{2}{\Delta x^2}\bigl(1 - \cos k\Delta x\bigr),
\qquad
\beta = \frac{H^2}{4}
```

In the hydrostatic computation the denominator $`1 + \beta\Lambda`$ is absent ($`\sigma^2 = gH\Lambda`$), and the exact
dispersion relation of surface waves is $`\sigma^2 = g\lvert k\rvert\tanh(\lvert k\rvert H)`$[^dd91]. The oscillation of
the prescribed level sets $`\omega = 2\pi/T`$, and the wavenumber $`k`$ is the root of these equations. A wave travelling
toward +x has $`k > 0`$ and one toward −x has $`k < 0`$; both have $`\sigma > 0`$. On a following current $`\sigma`$
becomes smaller and the waves longer; on an opposing current they become shorter.

| Configuration | U₀ | Wave direction | one layer, ENC | hydrostatic, ENC | exact |
|---|---:|:-:|---:|---:|---:|
| following current | 0.5 m/s | +x | 0.8279 /m | 0.7737 /m | 0.8432 /m |
| still water | 0 | −x | 1.0049 /m | 0.8979 /m | 1.0348 /m |
| opposing current | 0.5 m/s | −x | 1.3410 /m | 1.0701 /m | 1.4170 /m |

On the following current the one-layer wavelength is 7.59 m (30 cells), and $`\Lambda/k^2 = 0.9964`$.

**Measuring the wavenumber.** From the water level $`\eta`$ at each probe (the deviation from the mean over the window),
`Current.py` takes the complex amplitude $`A(x)`$ over a whole number of periods in the window, and obtains the
wavenumber by a linear regression of the phase at the 41 points. The window is 22 periods from 45 s (45–94.3 s) on the
following current, and 15 periods from 65 s (65–98.6 s) on the opposing current and in still water.

```math
A(x) = \frac{2}{N}\sum_{n=1}^{N} \eta(x, t_n)\,e^{-i\omega t_n},
\qquad
k_{\mathrm{meas}} = \left\lvert \frac{d\,\arg A}{dx} \right\rvert
```

**Group velocity and the arrival of the wave train.** The front of the wave train started by the oscillation travels at
the group velocity $`c_g = U_0 + d\sigma/dk`$. Whether the wave train fills all points of the measuring reach during the
window is estimated with the group velocity of the discrete dispersion relation.

| Configuration | Group velocity | Arrival at x = 100 m | Arrival at x = 60 m | Analysis window |
|---|---:|---:|---:|---:|
| following current, non-hydrostatic | 2.96 m/s (+x) | 34 s | 20 s | 45–94.3 s |
| still water, non-hydrostatic | 2.22 m/s (−x) | 45 s | 63 s | 65–98.6 s |
| opposing current, non-hydrostatic | 1.28 m/s (−x) | 78 s | 110 s | 65–98.6 s |
| following current, hydrostatic | 3.62 m/s (+x) | 28 s | 17 s | 45–94.3 s |
| opposing current, hydrostatic | 2.60 m/s (−x) | 38 s | 54 s | 65–98.6 s |

Only for the non-hydrostatic run on the opposing current is the front of the wave train still in the middle of the
measuring reach (x ≈ 74 m) at 98.6 s, when the window ends.

| Symbol | Meaning | Unit |
|---|---|---|
| $`U_0`$, $`\mathrm{Fr}`$ | velocity of the uniform flow, and the Froude number | m/s, — |
| $`H`$, $`S`$, $`n`$ | depth of the uniform flow (1), bed slope, Manning's roughness | m, —, s/m^(1/3) |
| $`\omega`$, $`\sigma`$, $`T`$ | angular frequency in the ground frame, intrinsic angular frequency carried by the current, period (2.24) | 1/s, 1/s, s |
| $`k`$, $`k_{\mathrm{meas}}`$ | wavenumber, and the measured wavenumber | 1/m |
| $`\Lambda`$, $`\beta`$ | eigenvalue of the ENC discrete Laplacian, and $`H^2/4`$ | 1/m², m² |
| $`\eta`$, $`A`$ | deviation of the water level, and its complex amplitude | m |
| $`N`$, $`t_n`$ | number of times in the window, and those times | —, s |
| $`c_g`$ | group velocity | m/s |
| $`g`$, $`\Delta x`$ | gravitational acceleration (9.8), cell width (0.25) | m/s², m |

## Pass criteria

`Run.sh` compares the numbers in `result/Log.txt` with the numbers at the same positions in `reference/Log.txt`.
$`a`$ is the computed value, $`b`$ the reference value and $`q`$ the last printed digit of that number. The test passes
when every compared number satisfies the inequality below, and the non-numeric items such as the times and the
numbers of rows and columns agree.

```math
\mathrm{round}\!\left(\frac{|a - b|}{q}\right) \le 1
```

The tolerance of 1 digit (`ULP=1`) is set by `Run.sh` even for the serial run. Column 4, Runge, is not compared
(`SKIPCOLS=4`). If `param.txt` differs from `reference/param.txt` (apart from comments and blanks), the comparison stops
as not comparable. `Run_MPI.sh N` compares a run with N ranks (default 2) with the same serial reference under the same
conditions. The CG inner products are summed in a fixed order, so with a single thread the result does not depend on
the number of ranks. With several OpenMP threads the last digit can fluctuate, so set `OMP_NUM_THREADS=1` when
comparing ([Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md) §3). The comparison of the
wavenumber and amplitude with the theory is not part of the judgement.

## Results

![Results: water level at 70 s, dispersion relations and the Doppler line, phase departure, water levels at both ends of the measuring reach, difference from the reference](figs/nhcurrent.png)

**Figure 2** Following current, non-hydrostatic (the run of `Run.sh`). (a) The x profile of the water level at 70 s
(41 points) and the theoretical waves drawn from the amplitude and phase at x = 60.1 m. The dashed line uses the
wavenumber of the one-layer non-hydrostatic theory, the dotted line that of the hydrostatic theory. (b) The intrinsic
angular frequency $`\sigma = \omega - U_0 k`$ against the wavenumber. The black curves are the dispersion relations
(solid one layer, ENC; dashed hydrostatic, ENC; dotted exact), and the grey straight line is $`\omega - U_0 k`$. The
intersection of a curve and the line gives the wavenumber on that current. The blue circle is this run. (c) Departure
of the phase from the one-layer theory. The lines are the phases travelling at the wavenumber of each theory.
(d) Water levels at the probes at both ends of the measuring reach, and the analysis window. The dashed lines are the
arrivals of the wave train estimated with the group velocity. (e) The judged values: the largest difference from the
reference in each column of `Log.txt` (in last printed digits). The grey band is the tolerance; open circles are
columns not compared.

| Quantity | This run | Compared with | Difference |
|---|---:|---:|---:|
| Difference of `Log.txt` from the reference | 1 digit in one row of the S column, 0 digits elsewhere (111 rows; the Runge column, not compared, differs by 1 digit in 51 rows) | tolerance 1 digit | pass (`PASS: result/Log.txt (within tolerance)`) |
| Wavenumber $`k_{\mathrm{meas}}`$ | 0.8376 /m | one-layer theory, ENC 0.8279 /m | +1.2 % |
| (same) | | hydrostatic theory, ENC 0.7737 /m | +8.3 % |
| (same) | | exact dispersion relation 0.8432 /m | −0.7 % |
| Amplitude $`\lvert A\rvert`$ (41 points) | 1.11–1.15 cm | amplitude of the prescribed level 1 cm | +11 to 15 % |
| Change of the amplitude from x = 60 m to 100 m | +2.5 % | 0 | |
| CG iterations | mean 27, max 29 per step | limit 500 | 0 steps not converged |

- The phases at the 41 points lie near the line of the one-layer theory, departing by +0.37 rad at x = 100 m
  (Figure 2 (c)). They are 2.5 rad away from the line of the hydrostatic theory. Also on a current, the non-hydrostatic
  correction makes the waves shorter than hydrostatic ones and brings them to the side of the one-layer dispersion
  relation.
- The departure of +1.2 % is an order of magnitude larger than in the configuration without a current (+0.1 %; the table
  below). What matters in the configuration with a current has not been investigated (an estimate of the phase error
  due to the treatment of advection and projection in the time integration is an open task in item 3 of §12 of
  [the plan of the non-hydrostatic correction](../../../docs/nonhydrostatic_plan.md) (in Japanese)).
- The amplitude is 11–15 % larger than the prescribed 1 cm, and grows by 2.5 % with x within the measuring reach. In the
  still-water configuration it is 1.00–1.04 cm; why it is larger on the following current has not been investigated.
  The 2ω component is 0.02–0.10 cm, and the waves keep a sinusoidal shape (derived quantity).
- In the rows next to the walls, a short disturbance of the depth with a wavelength of about 1 m (4–5 cells) grows. The
  cross-channel difference of the depth (the largest over x of the maximum minus the minimum over the rows of each
  column) is 0.0018 m at 30 s, 0.0060 m at 90 s and 0.0272 m at 110 s, located 14–47 m from the west end (110 s;
  derived quantity). In the hydrostatic run on the following current it is 0.0026 m even at 110 s. It has not reached
  the probes (x = 60–100 m, row 16), but h_max in `Log.txt` rises from 1.0248 m at 100 s to 1.0372 m at 110 s, and the
  deepest cell in the depth distribution at 110 s is the wall-row cell at x = 28 m. This disturbance is being
  investigated in [open item 00aa](../../../docs/handoff/00aa.md).
- The CPU time is 4 min 41 s.

**Other configurations (not judged).** The table was produced by running `./encflow param_c.txt` and so on, and
`python3 Current.py`. "Change of the amplitude" is the change of $`\lvert A\rvert`$ from x = 60 m to 100 m (decay/40m of
`Current.py`); for waves travelling toward −x, a positive value means a decrease in the direction of travel.

| Configuration | $`k_{\mathrm{meas}}`$ | one layer, ENC | hydrostatic, ENC | exact | difference from the matching theory | amplitude (x = 60 m) | change of the amplitude | CPU |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| following, non-hydrostatic (`param.txt`) | 0.8376 /m | 0.8279 /m | 0.7737 /m | 0.8432 /m | +1.2 % (one layer) | 1.13 cm | +2.5 % | 4 min 41 s |
| still water, non-hydrostatic (`param_0.txt`) | 1.0059 /m | 1.0049 /m | 0.8979 /m | 1.0348 /m | +0.1 % (one layer) | 1.00 cm | +2.5 % | 5 min 4 s |
| opposing, non-hydrostatic (`param_c.txt`) | 1.2542 /m | 1.3410 /m | 1.0701 /m | 1.4170 /m | −6.5 % (one layer) | 0.02 cm | +703 % | 4 min 36 s |
| following, hydrostatic (`param_h.txt`) | 0.7729 /m | 0.8279 /m | 0.7737 /m | 0.8432 /m | −0.1 % (hydrostatic) | 0.96 cm | −7.9 % | 3 min 42 s |
| opposing, hydrostatic (`param_hc.txt`) | 1.0682 /m | 1.3410 /m | 1.0701 /m | 1.4170 /m | −0.2 % (hydrostatic) | 0.18 cm | +62 % | 3 min 38 s |

- The non-hydrostatic run in still water matches the one-layer theory within +0.1 %, and the hydrostatic runs on the
  following and opposing currents match the hydrostatic theory within −0.1 % and −0.2 %. Also on a uniform current, the
  discrete dispersion relation holds in the form $`(\omega - U_0 k)^2`$.
- The −6.5 % of the non-hydrostatic run on the opposing current is a value for which the measurement does not hold. The
  window ends before the front of the wave train fills the measuring reach (see Theory), and the amplitude is 0.02 cm at
  x = 60 m and 0.16 cm at 100 m. Moreover, at the interface between the hydrostatic margin and the non-hydrostatic region
  at the emitting east end (i = 790–791), a disturbance of the depth grows from the rows along the walls (the
  cross-channel difference of the depth is 0.017 m at 60 s and 0.100 m at 110 s; derived quantity). The non-hydrostatic
  dispersion relation on an opposing current is not verified by this configuration.
- On the opposing current the waves are small even when hydrostatic (0.28 cm at x = 100 m, 0.18 cm at 60 m) and decrease
  by 38 % over 40 m in the direction of travel. This is stronger than the decrease estimated with linearized Manning
  friction (7 % over 40 m; derived quantity), and the cause has not been investigated.
- In the hydrostatic run on the following current, without dispersion, the front of the waves steepens and the 2ω and 3ω
  components grow (0.45 and 0.38 cm at x = 100 m; derived quantity). The amplitude of the fundamental decreases by 8 %
  over 40 m. In the non-hydrostatic run on the following current the 2ω component is 0.1 cm or less.

## Limitations

- Only small-amplitude waves (a/H = 0.01) travelling in x on a uniform current with Fr = 0.16 are tested. The dispersion
  relation for other speeds and directions of the current, waves crossing a current, and waves where the current varies
  in space (refraction, blocking) are not tested. The effect of currents on the coastal wave field is tested in
  [test/wfdoppler](../../wfdoppler/en/README.md).
- The judgement uses only the domain values in `Log.txt` every second (mean depth, and the maxima of depth and
  velocity); the wavenumber itself is not judged.
- The non-hydrostatic run on the opposing current is not verified, because with the length of this channel and a 110 s
  computation the wave train does not fill the measuring reach (see Results). A longer channel, or a longer computation
  and window, is needed.
- The departure from the one-layer theory is +1.2 % on the following current against +0.1 % without a current, and there
  is no estimate yet of the phase error on a current (see Results).
- The disturbance in the rows next to the walls (see Results; [open item 00aa](../../../docs/handoff/00aa.md)) may reach
  the judged quantities if the computation is made longer. Beyond 110 s it has not been checked.
- The 8 cells from the stage boundaries stay hydrostatic, and the waves enter the non-hydrostatic region through that
  margin. The effect of changing the width of the margin has not been checked.

## How to run

```
make
./Run.sh            # serial (CPU about 5 min with 1 thread); compares Log.txt with the reference (ULP = 1, Runge column excluded)
./Run_MPI.sh 2      # MPI (2 ranks)
python3 Fig.py      # draws Figures 1 and 2 into figs/ (English labels: python3 Fig.py en, into en/figs/)
for p in param_0 param_c param_h param_hc; do ./encflow $p.txt; done   # other configurations (CPU about 4–5 min each; not judged)
python3 Current.py  # table of the wavenumbers of the 5 configurations
```

The reference is rebuilt with `./Run.sh -u` only after a person has checked the results (absolute rule 1 of
CLAUDE.md). This case is not run in CI. Figure 2 is drawn only from the run of `Run.sh` (`result/`); the other
configurations are not drawn.

| File | Contents |
|---|---|
| `param.txt` | the regression configuration (following current, non-hydrostatic) |
| `param_0.txt`, `param_c.txt`, `param_h.txt`, `param_hc.txt` | the other configurations (the table above) |
| `param_osc.txt`, `param_osc_inflow.txt` | configurations for diagnosing the uniform flow (developer.md §69.9) |
| `stage_w.txt`, `stage_e.txt` | time series of the prescribed levels at the west and east ends (times in minutes) |
| `Run.sh`, `Run_MPI.sh` | run and compare with the reference |
| `reference/` | `Log.txt` and `param.txt` to compare with, and the build record (`env/`) |
| `Current.py` | analysis of the complex amplitudes and wavenumbers, and the theoretical wavenumbers (bisection) |
| `Fig.py` | Figures 1 and 2 |
| `result/` | results (`Log.txt`, probes `probes/probe*.csv`, depth distributions `H*.txt`); the number of CG iterations is at the end of `Screen.log` |

## Related documents

- [Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md) §2 (one-layer dispersion relation and its form on a uniform current), §3 (projection, solvers), §4 (the margin kept hydrostatic near forced boundaries)
- [Boundary conditions](../../../docs/en/users_guide/boundary.md) (stage cell groups and the format of the time series)
- developer.md §69.8 (record of this test), §69.9 (cause and fix of the oscillation of a uniform flow through prescribed boundaries)
- [test/nhwave](../../nhwave/en/README.md), [test/nhwave_nh](../../nhwave_nh/en/README.md) (dispersion relation of standing waves in still water),
  [test/nhsolitary](../../nhsolitary/en/README.md), [test/wfdoppler](../../wfdoppler/en/README.md) (waves on a current in the coastal wave field)

## References

[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York. (the Manning formula and uniform flow)
[^bg68]: Bretherton, F. P. and Garrett, C. J. R. (1968): Wavetrains in inhomogeneous moving media. *Proc. R. Soc. Lond. A*, 302, 529–554. (the dispersion relation on a current)
[^dd91]: Dean, R. G. and Dalrymple, R. A. (1991): *Water Wave Mechanics for Engineers and Scientists*. World Scientific, Singapore. (the dispersion relation of surface waves, and the shallow- and deep-water classification)
