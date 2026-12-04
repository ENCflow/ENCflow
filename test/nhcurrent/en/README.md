# test/nhcurrent — dispersion relation of linear waves on a uniform current (one-layer non-hydrostatic correction)

> English mirror of test/nhcurrent/README.md. The Japanese file is the master copy.

[日本語](../README.md)

The wavenumber of small-amplitude waves travelling on the uniform flow (velocity U₀ = 0.5 m/s) of a sloping channel is
measured and compared with the dispersion relation that the scheme of the one-layer non-hydrostatic correction
(`f_nonhydrostatic = 1`) has. Stage cell groups at both ends keep the uniform flow, the prescribed level at one end
oscillates with a period of 2.24 s to emit waves, and the wavenumber is obtained from the slope of the phase at 41 points
60–100 m from the emitting end. `./Run.sh` compares `Log.txt` of the non-hydrostatic run with waves travelling with the
current (following current) with the reference. `./Run_theory.sh` runs the 5 configurations — non-hydrostatic on the
following current, in still water and on the opposing current, and hydrostatic on the following and opposing currents —
plus 3 configurations with half the time step, and `Check_nhcurrent.py` compares the measured wavenumbers, and the change
of the amplitude with the time step, with the theory. The model equations are in
[Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md) §2 and §3, and the stage cell groups in
[Boundary conditions](../../../docs/en/users_guide/boundary.md).

The correction applies the pressure correction to the acceleration made by the hydrostatic predictor (the change of the
velocity in time at a fixed place, which includes advection), and omits the part of the vertical acceleration carried by
the flow (the advective part). The dispersion relation on a uniform current is therefore not the one-layer relation that
takes the still-water form in the frame moving with the flow, but a relation slightly shifted from it (see Theory). The
wavenumbers of the two relations differ by 1.3 % on the following current and by 5.2 % on the opposing current in this
configuration.

The measured wavenumbers differ from the scheme's relation by −0.10 % on the following current (0.8376 /m), +0.02 % in
still water (1.0050 /m) and −0.71 % on the opposing current (1.2622 /m), and depart from the one-layer relation in the
frame moving with the flow by +1.2 % on the following current and −5.9 % on the opposing current. The hydrostatic runs
match the hydrostatic relation within −0.09 % on the following current and −0.20 % on the opposing current. From the
exact dispersion relation of surface waves the differences are −0.7 % on the following current, −2.9 % in still water
and −10.9 % on the opposing current: the waves on the opposing current are 12 % longer than the real ones.

On the opposing current the amplitude decreases by 54 % over 40 m in the direction of travel (39 % even when
hydrostatic). Because the time integration is first-order accurate, the amplitude of waves on a current changes in
proportion to the time step (waves against the current decay, waves with the current grow; see Theory). With Δt = 0.02 s
in this configuration that part is −33 % for the non-hydrostatic run on the opposing current, −21 % for the hydrostatic
one, and +17 % for the non-hydrostatic run on the following current. With half the time step, the change over 40 m goes
from −54 % to −45 % (opposing, non-hydrostatic), from −39 % to −33 % (opposing, hydrostatic) and from +2.5 % to −5.0 %
(following, non-hydrostatic), and the way it changes matches the linear analysis within 2 %. The serial regression
matches the reference in the 111 rows of `Log.txt` within 1 unit of the last digit, apart from the Runge column, which
is not compared (only one row of the S column differs).

## Setup

![Setup: plan, longitudinal section, prescribed level at the west end, corner cells at the west end](figs/setup.png)

**Figure 1** Setup. (a) Plan (stretched across the width). The column at each end is a stage cell group, and the
hatching is the margin solved hydrostatically. The black dots are the 41 probes of the following-current configurations
and the open circles the 41 probes of the opposing-current and still-water configurations; both lie 60–100 m from the
emitting end. (b) Longitudinal section. The bed has a uniform slope, higher in the west, and the surface of the uniform
flow is parallel to the bed. The yellow band is the measuring reach. (c) The prescribed level at the west end
(`stage_w.txt`). The amplitude is raised from 0 to 1 cm over the first 2 periods. (d) The north corner of the west end.
The 8 columns east of the stage column (i = 1) stay hydrostatic, and the cells east of them are solved
non-hydrostatically.

| Item | Value |
|---|---|
| Channel | 200 m × 8 m (800 × 32 cells, Δx = Δy = 0.25 m = H/4). Walls on the north and south |
| Bed, roughness | uniform slope S = 2.25×10⁻⁴, higher in the west (z = S(L − x); `f_user_routine = "channel_slope"`, `src/user_geoinfo.f90`). Manning's n = 0.03 |
| Uniform flow, initial state | depth H = 1 m and velocity U₀ = 0.5 m/s (Fr = 0.16) over the whole domain |
| Boundaries | the west column (i = 1) and the east column (i = 800) are stage cell groups (32 cells each), given the levels of the uniform flow (west 1.0450 m, east 1.0000 m) |
| Waves | the prescribed level at the emitting end (west for the following current, east for the opposing current and still water) oscillates as a sine of amplitude a = 1 cm and period T = 2.24 s (kH ≈ 1 in still water). Given in `stage_w.txt` and `stage_e.txt` (times in minutes, every 0.1 s); the amplitude is ramped up over the first 2 periods |
| Non-hydrostatic correction | one layer, CG (`nh_solver = 2`), `nh_tol = 1e-6`. The stage cells and the cells within 8 cells of them (the default of `nh_bc_margin`, ⌈2H/Δx⌉) stay hydrostatic (576 cells at the two ends; 25024 cells are solved non-hydrostatically) |
| Computation | Δt = 0.02 s (Courant number about 0.3), 110 s. Adaptive Runge–Kutta. The 3 configurations with half the time step use Δt = 0.01 s |
| Output | depth at the 41 probes (every 1 m, row 16 from the north = y 4.125 m; x = 60.125–100.125 m for the following current, x = 99.875–139.875 m for the opposing current and still water) every Δt. `Log.txt` every 1 s. Depth distributions every 10 s |

`Run.sh` runs only the one configuration of `param.txt`. `Run_theory.sh` runs the upper 8 configurations of the table
below and checks them.

| Configuration | File | Current | Emitting end | Wave direction |
|---|---|---|---|---|
| following current, non-hydrostatic (regression) | `param.txt` | U₀ = 0.5 m/s | west | +x (with the current) |
| still water, non-hydrostatic | `param_0.txt` | 0 (flat bed, n = 0.01) | east | −x |
| opposing current, non-hydrostatic | `param_c.txt` | U₀ = 0.5 m/s | east | −x (against the current) |
| following current, hydrostatic | `param_h.txt` | U₀ = 0.5 m/s | west | +x |
| opposing current, hydrostatic | `param_hc.txt` | U₀ = 0.5 m/s | east | −x |
| following current, non-hydrostatic, Δt = 0.01 s | `param_dt.txt` | U₀ = 0.5 m/s | west | +x |
| opposing current, non-hydrostatic, Δt = 0.01 s | `param_c_dt.txt` | U₀ = 0.5 m/s | east | −x |
| opposing current, hydrostatic, Δt = 0.01 s | `param_hc_dt.txt` | U₀ = 0.5 m/s | east | −x |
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

**Dispersion relation of the scheme.** In every step the non-hydrostatic correction makes a predicted velocity
$`\mathbf{u}^{*}`$ with the hydrostatic equations, and adds the gradient of a pressure $`\phi`$ to the acceleration
$`\mathbf{a}^{*}`$ obtained from it ([Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md) §3).

```math
\mathbf{a}^{*} = \frac{\mathbf{u}^{*} - \mathbf{u}^{n}}{\Delta t},
\qquad
\phi - \beta\,\nabla^2\phi = \beta\,\nabla\cdot\mathbf{a}^{*},
\qquad
\frac{\mathbf{u}^{n+1} - \mathbf{u}^{n}}{\Delta t} = \mathbf{a}^{*} + \nabla\phi
```

For a small wave on a uniform current $`U_0`$ (velocity perturbation $`u`$ and level perturbation $`\eta`$ proportional to
$`e^{i(kx - \omega t)}`$), the acceleration of the predictor is the sum of advection and the surface gradient,
$`a^{*} = -U_0\,\partial u/\partial x - g\,\partial\eta/\partial x`$, and the correction multiplies it by
$`1/(1 + \beta\Lambda)`$. Together with the continuity equation $`(\omega - U_0 k)\,\eta = Hk\,u`$ this gives the dispersion
relation below. $`\Lambda`$ is the eigenvalue of the ENC discrete Laplacian (the Theory section of
[test/nhwave](../../nhwave/en/README.md)). The advection term is written in its continuous form $`U_0 k`$; the error of
the discretization of the advection term is not in the relation.

```math
(\omega - U_0 k)\,\bigl[\,\omega\,(1 + \beta\Lambda) - U_0 k\,\bigr] = gH\,\Lambda(k),
\qquad
\Lambda(k) = \frac{2}{\Delta x^2}\bigl(1 - \cos k\Delta x\bigr),
\qquad
\beta = \frac{H^2}{4}
```

**Difference from the one-layer relation in the frame moving with the flow.** In a frame moving with the current, the
waves follow the still-water dispersion relation, and the angular frequency $`\omega`$ in the frame fixed to the ground
is the angular frequency $`\sigma`$ in the moving frame plus the Doppler part $`U_0 k`$[^bg68]. If a one-layer model takes
the vertical acceleration as the derivative following the flow, the relation is the still-water one
($`\omega^2 (1 + \beta\Lambda) = gH\Lambda`$; the Theory section of [test/nhwave_nh](../../nhwave_nh/en/README.md)) with
$`\omega`$ replaced by $`\sigma = \omega - U_0 k`$.

```math
(\omega - U_0 k)^2\,(1 + \beta\Lambda) = gH\,\Lambda(k)
```

In the scheme's relation the factor $`1 + \beta\Lambda`$ in the second bracket multiplies only $`\omega`$ instead of the
whole of $`\omega - U_0 k`$. What is omitted is the part of the vertical acceleration carried by the flow
("The omitted advective part" in §2 of [Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md)). In
still water ($`U_0 = 0`$) the two relations coincide; on a current, the waves of the scheme's relation are shorter on a
following current and longer on an opposing current. In the hydrostatic computation $`1 + \beta\Lambda`$ is absent
($`(\omega - U_0 k)^2 = gH\Lambda`$), and the exact dispersion relation of surface waves is
$`(\omega - U_0 k)^2 = g\lvert k\rvert\tanh(\lvert k\rvert H)`$[^dd91]. The oscillation of the prescribed level sets
$`\omega = 2\pi/T`$, and the wavenumber $`k`$ is the root of these relations. A wave travelling toward +x has $`k > 0`$ and
one toward −x has $`k < 0`$; both have $`\omega - U_0 k > 0`$.

| Configuration | U₀ | Wave direction | scheme's relation | one-layer relation in the moving frame | hydrostatic relation | exact relation |
|---|---:|:-:|---:|---:|---:|---:|
| following current | 0.5 m/s | +x | 0.8384 /m | 0.8279 /m | 0.7737 /m | 0.8432 /m |
| still water | 0 | −x | 1.0049 /m | 1.0049 /m | 0.8979 /m | 1.0348 /m |
| opposing current | 0.5 m/s | −x | 1.2712 /m | 1.3410 /m | 1.0701 /m | 1.4170 /m |

The wavelength of the scheme's relation is 7.49 m (30 cells) on the following current, 6.25 m (25 cells) in still water
and 4.94 m (20 cells) on the opposing current.

**Change of the amplitude in proportion to the time step.** The time integration of ENCflow is first-order accurate: the
predictor takes the advection term explicitly at the beginning of the step, and treats the pressure term and the
continuity equation as a pair in which the velocity is advanced first and the depth is advanced with the new velocity
([The ENC grid](../../../docs/en/users_guide/encgrid.md) §6). Linearized for a small wave on a uniform current, one step
reads as below. $`F = 1/(1 + \beta\Lambda)`$ is the pressure correction; the hydrostatic computation has $`F = 1`$.

```math
u^{n+1} = u^{n} + \Delta t\,F\left(-U_0\,\frac{\partial u^{n}}{\partial x} - g\,\frac{\partial \eta^{n}}{\partial x}\right),
\qquad
\eta^{n+1} = \eta^{n} - \Delta t\left(H\,\frac{\partial u^{n+1}}{\partial x} + U_0\,\frac{\partial \eta^{n}}{\partial x}\right)
```

If the complex amplitude of the wave is multiplied by $`z`$ in one step, $`z`$ is a root of the quadratic below. To first
order in $`\Delta t`$, the amplitude changes at the rate $`r`$ per unit time (own derivation; developer.md §165.5).

```math
(z - 1 + iF\theta_a)(z - 1 + i\theta_a) = -F\,\theta_g^2\,z,
\qquad
\theta_a = U_0 k\,\Delta t,
\qquad
\theta_g^2 = gH\Lambda\,\Delta t^2
```

```math
r = \frac{\Delta t}{2}\;\omega\,U_0 k\;\frac{(1 + F)\,\omega - 2F\,U_0 k}{2\,\omega - (1 + F)\,U_0 k},
\qquad
\text{for } F = 1:\quad r = \frac{\Delta t}{2}\,\omega\,U_0 k
```

The sign of $`r`$ is the sign of $`U_0 k`$: waves travelling with the current are amplified and waves against the current
are damped. Without a current ($`U_0 = 0`$) it is 0. While the wave train travels 40 m at the group velocity, the
amplitude is multiplied by $`e^{\,r\cdot 40/\lvert c_g\rvert}`$, which gives the values of the table below in this
configuration. Friction, and the damping by the spatial discretization of the advection term, are not in this formula.

| Configuration | $`F`$ | $`r`$ (Δt = 0.02 s) | change over 40 m (Δt = 0.02 s) | change over 40 m (Δt = 0.01 s) |
|---|---:|---:|---:|---:|
| following current, non-hydrostatic | 0.851 | +0.0109 /s | +16.6 % | +8.0 % |
| opposing current, non-hydrostatic | 0.714 | −0.0152 /s | −32.6 % | −17.9 % |
| following current, hydrostatic | 1 | +0.0109 /s | +12.8 % | +6.2 % |
| opposing current, hydrostatic | 1 | −0.0150 /s | −20.6 % | −10.9 % |

**Measuring the wavenumber.** From the water level $`\eta`$ at each probe (the deviation from the mean over the window),
`Current.py` takes the complex amplitude $`A(x)`$ over a whole number of periods in the window, and obtains the
wavenumber by a linear regression of the phase at the 41 points. The change of the amplitude is obtained from the slope
of a linear regression of $`\ln\lvert A\rvert`$, as the change over 40 m in the direction of travel.

```math
A(x) = \frac{2}{N}\sum_{n=1}^{N} \eta(x, t_n)\,e^{-i\omega t_n},
\qquad
k_{\mathrm{meas}} = \left\lvert \frac{d\,\arg A}{dx} \right\rvert
```

**Group velocity and the analysis window.** The front of the wave train started by the oscillation travels at the group
velocity $`c_g = d\omega/dk`$. The window starts after the front has reached the far end of the measuring reach (100 m
from the emitting end) and ends before the wave reflected at the other end returns to the measuring reach. The group
velocity is obtained from the relation of each configuration (the scheme's relation for the non-hydrostatic runs, the
hydrostatic relation for the hydrostatic runs).

| Configuration | Group velocity | Arrival at 100 m | Time the reflected wave returns to the measuring reach | Analysis window |
|---|---:|---:|---:|---:|
| following current, non-hydrostatic | 2.85 m/s | 35 s | 135 s | 45–94.3 s (22 periods) |
| still water, non-hydrostatic | 2.22 m/s | 45 s | 135 s | 65–98.6 s (15 periods) |
| opposing current, non-hydrostatic | 1.54 m/s | 65 s | reaches the other end at 130 s | 75–108.6 s (15 periods) |
| following current, hydrostatic | 3.62 m/s | 28 s | 94 s | 45–87.6 s (19 periods) |
| opposing current, hydrostatic | 2.60 m/s | 38 s | 104 s | 65–98.6 s (15 periods) |

| Symbol | Meaning | Unit |
|---|---|---|
| $`U_0`$, $`\mathrm{Fr}`$ | velocity of the uniform flow, and the Froude number | m/s, — |
| $`H`$, $`S`$, $`n`$ | depth of the uniform flow (1), bed slope, Manning's roughness | m, —, s/m^(1/3) |
| $`\mathbf{u}^{n}`$, $`\mathbf{u}^{*}`$, $`\mathbf{a}^{*}`$ | velocity at the beginning of the step, the prediction made with the hydrostatic equations, and its acceleration | m/s, m/s, m/s² |
| $`\phi`$ | potential of the non-hydrostatic correction | m²/s² |
| $`\omega`$, $`\sigma`$, $`T`$ | angular frequency in the ground frame, angular frequency in the frame moving with the flow $`\omega - U_0 k`$, period (2.24) | 1/s, 1/s, s |
| $`k`$, $`k_{\mathrm{meas}}`$ | wavenumber, and the measured wavenumber | 1/m |
| $`\Lambda`$, $`\beta`$ | eigenvalue of the ENC discrete Laplacian, and $`H^2/4`$ | 1/m², m² |
| $`\eta`$, $`u`$, $`A`$ | perturbations of the water level and of the velocity, complex amplitude of the water level | m, m/s, m |
| $`N`$, $`t_n`$ | number of times in the window, and those times | —, s |
| $`c_g`$ | group velocity | m/s |
| $`F`$ | factor by which the pressure correction multiplies the acceleration, $`1/(1 + \beta\Lambda)`$ (1 when hydrostatic) | — |
| $`z`$, $`\theta_a`$, $`\theta_g`$ | factor of the complex amplitude in one step, $`U_0 k\,\Delta t`$, $`\sqrt{gH\Lambda}\,\Delta t`$ | — |
| $`r`$ | rate of change of the amplitude due to the time step (positive is growth) | 1/s |
| $`A_{40}(\Delta t)`$ | factor of the amplitude over 40 m in the direction of travel, measured in the run with the time step $`\Delta t`$ | — |
| $`g`$, $`\Delta x`$, $`\Delta t`$ | gravitational acceleration (9.8), cell width (0.25), time step (0.02) | m/s², m, s |

## Pass criteria

**Regression (`Run.sh`).** The numbers in `result/Log.txt` are compared with the numbers at the same positions in
`reference/Log.txt`. $`a`$ is the computed value, $`b`$ the reference value and $`q`$ the last printed digit of that number.
The test passes when every compared number satisfies the inequality below, and the non-numeric items such as the times
and the numbers of rows and columns agree.

```math
\mathrm{round}\!\left(\frac{|a - b|}{q}\right) \le 1
```

The tolerance of 1 digit (`ULP=1`) is set by `Run.sh` even for the serial run. Column 4, Runge, is not compared
(`SKIPCOLS=4`). If `param.txt` differs from `reference/param.txt` (apart from comments and blanks), the comparison stops
as not comparable. `Run_MPI.sh N` compares a run with N ranks (default 2) with the same serial reference under the same
conditions. The CG inner products are summed in a fixed order, so with the same executable the result does not depend
on the number of threads or ranks ([Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md) §3).

**Check against the theory (`Check_nhcurrent.py`).** Called by `Run_theory.sh` after it has run the 8 configurations.
$`k_{\mathrm{th}}`$ is the wavenumber of the relation of the configuration (the scheme's relation for the non-hydrostatic
runs, the hydrostatic relation for the hydrostatic runs), and $`k_{\mathrm{gal}}`$ that of the one-layer relation in the
frame moving with the flow. The check passes when all of the following 3 hold.

```math
\left\lvert \frac{k_{\mathrm{meas}}}{k_{\mathrm{th}}} - 1 \right\rvert \le
\begin{cases} 0.015 & \text{opposing current, non-hydrostatic} \\ 0.005 & \text{the other 4 configurations} \end{cases}
\qquad
0.75 \le \frac{k_{\mathrm{meas}} - k_{\mathrm{gal}}}{k_{\mathrm{th}} - k_{\mathrm{gal}}} \le 1.25
\quad \text{(non-hydrostatic on the following and opposing currents)}
```

```math
\left\lvert \frac{A_{40}(\Delta t/2)\,/\,A_{40}(\Delta t)}{e^{-r\cdot 40/(2\lvert c_g\rvert)}} - 1 \right\rvert \le 0.03
\quad \text{(non-hydrostatic on the following and opposing currents, hydrostatic on the opposing current)}
```

The first checks that the wavenumber matches the theory; the second that the departure from the relation in the moving
frame has the size the scheme's relation predicts (the ratio would be 0 if the advective part of the vertical
acceleration were included). The third checks that the ratio of the amplitude factors over 40 m, when the time step is
halved, matches the ratio of the linear analysis ($`r`$ is the value for Δt = 0.02 s; with half the time step it is
$`r/2`$). Friction and the damping by the discretization of the advection term enter the two runs equally, so only the
part due to the time step remains in the ratio. The tolerances are the measured differences (the tables below) plus a
margin. The first tolerance is wider only for the non-hydrostatic run on the opposing current because the wavelength is
as short as 20 cells and the amplitude falls to less than half while the waves travel. The change of the amplitude itself
is not part of the judgement.

## Results

![Results: water level at 70 s, difference from the reference, phase departure, water levels at both ends of the measuring reach](figs/nhcurrent.png)

**Figure 2** Following current, non-hydrostatic (the run of `Run.sh`). (a) The x profile of the water level at 70 s
(41 points) and the theoretical waves drawn from the amplitude and phase at x = 60.1 m. The solid line uses the
wavenumber of the scheme's relation, the dashed line that of the one-layer relation in the moving frame, and the
dash-dotted line that of the hydrostatic relation. (b) The judged values: the largest difference from the reference in
each column of `Log.txt` (in last printed digits). The grey band is the tolerance; open symbols are columns not
compared. (c) Departure of the phase from the scheme's relation. The lines are the phases travelling at the wavenumber
of each relation. (d) Water levels at the probes at both ends of the measuring reach, and the analysis window. The
dashed lines are the arrivals of the wave train estimated with the group velocity.

![Wavenumbers of the 5 configurations and the theory: dispersion relations and the Doppler lines, differences of the wavenumber, amplitudes](figs/dispersion.png)

**Figure 3** The 5 configurations with Δt = 0.02 s (the runs of `Run_theory.sh`) and the theory. (a) The angular
frequency in the moving frame, $`\omega - U_0 k`$, against the wavenumber. The curves are the dispersion relations: solid
for the scheme's relation (a different curve on the following and on the opposing current; in still water it coincides
with the dashed curve), dashed for the one-layer relation in the moving frame, dash-dotted for the hydrostatic relation
and dotted for the exact relation. The grey straight lines are $`\omega - U_0 k`$, and their intersections with the curves
give the wavenumbers on that current. Circles are the non-hydrostatic runs and squares the hydrostatic runs. (b)
Difference of the measured wavenumber from the wavenumber of each relation. Filled symbols are the differences from the
relation of the configuration (the scheme's relation for the non-hydrostatic runs, the hydrostatic relation for the
hydrostatic runs), open circles those from the one-layer relation in the moving frame, and crosses those from the exact
relation; the grey band is the tolerance of the check. (c) The amplitude $`\lvert A\rvert`$ against the distance from the
emitting end. The values in brackets are the changes over 40 m in the direction of travel.

| Quantity | This run | Compared with | Difference |
|---|---:|---:|---:|
| Difference of `Log.txt` from the reference (following current, non-hydrostatic) | 1 digit in one row of the S column, 0 digits elsewhere (111 rows; the Runge column, not compared, differs by 1 digit in 51 rows) | tolerance 1 digit | pass (`PASS: result/Log.txt (within tolerance)`) |
| Check against the theory | all 10 items pass | | `nhcurrent theory check: PASS` |
| CG iterations (the 5 non-hydrostatic configurations) | mean 27, max 29 per step | limit 500 | 0 steps not converged |

| Configuration | $`k_{\mathrm{meas}}`$ | scheme's relation | one-layer relation in the moving frame | hydrostatic relation | exact relation | ratio of the shifts | amplitude (60 m → 100 m) | change of the amplitude |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| following, non-hydrostatic (`param.txt`) | 0.8376 /m | **−0.10 %** | +1.17 % | +8.3 % | −0.66 % | 0.92 | 1.13 → 1.15 cm | +2.5 % |
| still water, non-hydrostatic (`param_0.txt`) | 1.0050 /m | **+0.02 %** | +0.02 % | +11.9 % | −2.88 % | — | 1.09 → 1.05 cm | −2.1 % |
| opposing, non-hydrostatic (`param_c.txt`) | 1.2622 /m | **−0.71 %** | −5.88 % | +17.9 % | −10.93 % | 1.13 | 0.37 → 0.16 cm | −54 % |
| following, hydrostatic (`param_h.txt`) | 0.7729 /m | −7.8 % | −6.6 % | **−0.09 %** | −8.3 % | — | 0.96 → 0.89 cm | −7.9 % |
| opposing, hydrostatic (`param_hc.txt`) | 1.0680 /m | −16.0 % | −20.4 % | **−0.20 %** | −24.6 % | — | 0.46 → 0.28 cm | −39 % |

Bold is the difference from the relation of the configuration (the first check). "Ratio of the shifts" is the ratio of
the second check, and "amplitude" is $`\lvert A\rvert`$ at the probes 60 m and 100 m from the emitting end.

| Configuration | $`k_{\mathrm{meas}}`$ (Δt = 0.01 s) | $`A_{40}`$ (Δt = 0.02 s) | $`A_{40}`$ (Δt = 0.01 s) | ratio | ratio of the linear analysis | difference |
|---|---:|---:|---:|---:|---:|---:|
| following, non-hydrostatic (`param_dt.txt`) | 0.8377 /m | 1.025 | 0.950 | 0.9267 | 0.9263 | **+0.04 %** |
| opposing, non-hydrostatic (`param_c_dt.txt`) | 1.2628 /m | 0.459 | 0.555 | 1.2092 | 1.2182 | **−0.74 %** |
| opposing, hydrostatic (`param_hc_dt.txt`) | 1.0681 /m | 0.609 | 0.673 | 1.1050 | 1.1223 | **−1.53 %** |

Bold is the value of the third check. Halving the time step does not change the wavenumber (the differences from the
scheme's relation and the hydrostatic relation are −0.09 %, −0.66 % and −0.19 %).

| Configuration | measured $`A_{40}`$ (Δt = 0.02 s) | part of the time step (linear analysis) | part of friction (estimate) | rest |
|---|---:|---:|---:|---:|
| following, non-hydrostatic | 1.025 | 1.166 | 0.940 | 0.936 |
| still water, non-hydrostatic | 0.979 | 1 | 1 | 0.979 |
| opposing, non-hydrostatic | 0.459 | 0.674 | 0.892 | 0.764 |
| following, hydrostatic | 0.921 | 1.128 | 0.952 | 0.858 |
| opposing, hydrostatic | 0.609 | 0.794 | 0.934 | 0.821 |

This is a breakdown of the measured factor into the part of the time step (the formula of the Theory section) and the
part of friction (derived quantities). The part of friction is an estimate of the decrease of the amplitude while the
wave train travels 40 m, with half the decay rate of the velocity of Manning friction linearized about the uniform flow,
$`2gn^2U_0/H^{4/3}`$ (0.0044 /s). "Rest" is the measured factor divided by the two.

- The non-hydrostatic wavenumbers match the scheme's relation on the following current, in still water and on the
  opposing current, and in the 2 configurations with a current they depart from the one-layer relation in the moving
  frame in the direction and by the amount the relation predicts (0.92 and 1.13 times). On a uniform current this
  correction follows the relation without the advective part of the vertical acceleration.
- The differences from the exact dispersion relation are −0.7 % on the following current, −2.9 % in still water and
  −10.9 % on the opposing current. Of the difference on the opposing current, −5.4 % is the difference of the one-layer
  model itself (between the one-layer relation in the moving frame and the exact relation) and −5.2 % is due to omitting
  the advective part. On the following current the two cancel (−1.8 % and +1.3 %). The shorter the waves travelling
  against the current, the longer (faster) they are computed than the real ones.
- The −0.71 % of the non-hydrostatic run on the opposing current is larger than in the other configurations. With half
  the time step it is still −0.66 %, and the change of the wavenumber predicted by the linear analysis of the time
  integration (0.04 % or less) does not explain it. For the hydrostatic run on the opposing current, replacing the
  advection scheme by first-order upwind turns −0.20 % into −0.41 % (the run of the next item), so the spatial
  discretization of the advection term moves the wavenumber. We regard the difference of the non-hydrostatic run on the
  opposing current as this error, with a wavelength as short as 20 cells, but have not separated it.
- On the opposing current the amplitude decreases strongly in the direction of travel (over 40 m, 54 % non-hydrostatic
  and 39 % hydrostatic). The largest part is that of the time step (33 % non-hydrostatic, 21 % hydrostatic), and the
  ratio to the run with half the time step matches the linear analysis (the table above). Apart from the estimate of
  friction (11 % and 7 %), the rest is 24 % non-hydrostatic and 18 % hydrostatic. We regard this rest as numerical
  damping by the spatial discretization of the advection term. In a run with `f_advection_scheme = 2` (first-order
  upwind) added to `&list_enc` of `param_hc.txt`, the factor over 40 m is 0.433, which matches 0.429, the product of the
  part of the time step 0.794, the part of friction 0.934 and the damping by the numerical diffusion of first-order
  upwind advection of momentum, $`\nu = U_0\Delta x/2`$ = 0.0625 m²/s (0.579 with the decay rate $`\nu k^2/2`$ of the
  amplitude) (derived quantity). The rest with the default MUSCL (0.821) is 36 % of first-order upwind as a decay rate.
- On the following current the part of the time step increases the amplitude and almost cancels friction and the rest
  of the damping. The amplitude of the non-hydrostatic run on the following current is 1.11–1.15 cm with Δt = 0.02 s,
  larger than the prescribed 1 cm, and grows by 2.5 % in the direction of travel; with Δt = 0.01 s it is 1.01 → 0.95 cm,
  decreasing by 5.0 % in the direction of travel. The ratio of the amplitudes at x = 60 m (1.118) matches the ratio of
  the part of the time step over the 60 m from the emitting end (1.122) (derived quantity). The factors over 40 m for a
  time step approaching 0 are estimated from the runs with the two time steps as 0.88 (following, non-hydrostatic), 0.67
  (opposing, non-hydrostatic) and 0.74 (opposing, hydrostatic) (the logarithm of the factor extrapolated linearly in
  Δt; derived quantity).
- In the still-water configuration the amplitude is 1.04–1.10 cm, larger than the prescribed 1 cm, and decreases by
  2.1 % in the direction of travel. The relation between the amplitude of the prescribed level and that of the emitted
  wave, and the breakdown of the decrease in still water, have not been investigated.
- The 2ω component of the non-hydrostatic run on the following current is 0.02–0.10 cm, and the waves keep a sinusoidal
  shape (derived quantity). In the hydrostatic run on the following current, without dispersion, the front of the waves
  steepens and the 2ω and 3ω components grow (0.45 and 0.38 cm at x = 100 m; derived quantity). The "rest" of the
  hydrostatic run on the following current (0.858) includes the transfer of the fundamental to these components.
- The wavenumber and the amplitude do not change when the window is shifted by 4 periods at a time (0.8375–0.8377 /m on
  the following current, 1.0047–1.0055 /m in still water, 1.2620–1.2624 /m on the opposing current; derived quantity).
  The wave train fills the measuring reach during the window.
- In the rows next to the walls, a short disturbance of the depth with a wavelength of about 1 m (4–5 cells) grows. In
  the non-hydrostatic run on the following current, the cross-channel difference of the depth (the largest over x of the
  maximum minus the minimum over the rows of each column) is 0.0018 m at 30 s, 0.0060 m at 90 s and 0.0272 m at 110 s,
  located 23–30 m from the west end (derived quantity). Inside the measuring reach the difference is 0.0037 m at 110 s.
  In the non-hydrostatic run on the opposing current it grows at the interface between the hydrostatic margin and the
  non-hydrostatic region at the emitting east end (x = 197.6 m), to 0.017 m at 60 s and 0.100 m at 110 s, but the
  difference inside the measuring reach stays below 0.001 m. In the hydrostatic runs it is 0.003 m or less. This
  disturbance is being investigated in [open item 00aa](../../../docs/handoff/00aa.md).
- The CPU time is 4–5 min per configuration with 1 thread (about 10 min for the configurations with Δt = 0.01 s).

## Limitations

- Only small-amplitude waves (a/H = 0.01) with a period of 2.24 s travelling in x on a uniform current with Fr = 0.16
  are tested. The dispersion relation for other speeds of the current and other periods, waves crossing a current, and
  waves where the current varies in space (refraction, blocking) are not tested. The effect of currents on the coastal
  wave field is tested in [test/wfdoppler](../../wfdoppler/en/README.md).
- The dispersion relation of this correction on a current does not take the still-water form in the frame moving with
  the flow (see Theory). The difference grows with the speed of the current and as the waves get shorter, and it makes
  waves against the current longer and faster than the real ones.
- The amplitude of waves on a current changes in proportion to the time step (waves against the current decay, waves
  with the current grow). In a computation that needs the height of waves on a current, compare with a run with half
  the time step to see the size of this part. The formula is a linear analysis for one dimension, a flat bed and a
  uniform current, and only the 3 pairs of this configuration have been checked.
- Even apart from the part of the time step, waves on the opposing current decrease while they travel on this grid
  (20 cells per wavelength): over 40 m by 32 % non-hydrostatic and 23 % hydrostatic, including the estimate of friction.
  How the decrease changes on a finer grid has not been checked.
- The regression judges only the domain values in `Log.txt` every second (mean depth, and the maxima of depth and
  velocity). The wavenumber is judged by the check of `Run_theory.sh`, which is not run in CI.
- The disturbance in the rows next to the walls (see Results; [open item 00aa](../../../docs/handoff/00aa.md)) may reach
  the judged quantities if the computation is made longer. Beyond 110 s it has not been checked.
- The 8 cells from the stage boundaries stay hydrostatic, and the waves enter the non-hydrostatic region through that
  margin. The effect of changing the width of the margin has not been checked.

## How to run

```
make
./Run.sh            # serial (CPU about 5 min with 1 thread); compares Log.txt with the reference (ULP = 1, Runge column excluded)
./Run_MPI.sh 2      # MPI (2 ranks)
./Run_theory.sh     # runs the 8 configurations (about 55 min with 1 thread) and compares the wavenumbers and the change of the amplitude with the time step with the theory
python3 Current.py  # table of the wavenumbers and amplitude changes of the 8 configurations
python3 Fig.py      # draws Figures 1 to 3 into figs/ (English labels: python3 Fig.py en, into en/figs/)
```

The reference is rebuilt with `./Run.sh -u` only after a person has checked the results (absolute rule 1 of
CLAUDE.md). This case is not run in CI. Figure 2 is drawn only from the run of `Run.sh` (`result/`), and Figure 3 from
the 5 configurations of `Run_theory.sh` with Δt = 0.02 s (Figure 3 is not drawn unless all 5 are present).

| File | Contents |
|---|---|
| `param.txt` | the regression configuration (following current, non-hydrostatic) |
| `param_0.txt`, `param_c.txt`, `param_h.txt`, `param_hc.txt` | the other configurations of the check (the table above) |
| `param_dt.txt`, `param_c_dt.txt`, `param_hc_dt.txt` | the configurations with half the time step (they differ from `param.txt`, `param_c.txt` and `param_hc.txt` only in `dt` and `dir_result`) |
| `param_osc.txt`, `param_osc_inflow.txt` | configurations for diagnosing the uniform flow (developer.md §69.9) |
| `stage_w.txt`, `stage_e.txt` | time series of the prescribed levels at the west and east ends (times in minutes) |
| `Run.sh`, `Run_MPI.sh` | run and compare with the reference |
| `Run_theory.sh`, `Check_nhcurrent.py` | run the 8 configurations and check them against the theory |
| `reference/` | `Log.txt` and `param.txt` to compare with, and the build record (`env/`) |
| `Current.py` | analysis of the complex amplitudes and wavenumbers, the wavenumbers of each relation (bisection) and the group velocities, and the formula of the change of the amplitude with the time step |
| `Fig.py` | Figures 1 to 3 |
| `result/`, `result_0/`, `result_c/`, `result_h/`, `result_hc/`, `result_dt/`, `result_c_dt/`, `result_hc_dt/` | results (`Log.txt`, probes `probes/probe*.csv`, depth distributions `H*.txt`); the numbers of CG iterations are at the end of `Screen.log` and `Screen_param_*.log` |

## Related documents

- [Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md) §2 (one-layer dispersion relation, and the omitted advective part), §3 (projection, solvers), §4 (the margin kept hydrostatic near forced boundaries)
- [The ENC grid](../../../docs/en/users_guide/encgrid.md) §6 (time integration, and how the first-order time accuracy shows up)
- [Boundary conditions](../../../docs/en/users_guide/boundary.md) (stage cell groups and the format of the time series)
- developer.md §69.8 (record of this test), §69.9 (cause and fix of the oscillation of a uniform flow through prescribed
  boundaries), §165 (derivation of the scheme's dispersion relation and of the change of the amplitude with the time
  step, and the re-reading of this test)
- [test/nhwave](../../nhwave/en/README.md), [test/nhwave_nh](../../nhwave_nh/en/README.md) (dispersion relation of standing waves in still water),
  [test/nhsolitary](../../nhsolitary/en/README.md), [test/wfdoppler](../../wfdoppler/en/README.md) (waves on a current in the coastal wave field)

## References

[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York. (the Manning formula and uniform flow)
[^bg68]: Bretherton, F. P. and Garrett, C. J. R. (1968): Wavetrains in inhomogeneous moving media. *Proc. R. Soc. Lond. A*, 302, 529–554. (the dispersion relation on a current)
[^dd91]: Dean, R. G. and Dalrymple, R. A. (1991): *Water Wave Mechanics for Engineers and Scientists*. World Scientific, Singapore. (the dispersion relation of surface waves, and the shallow- and deep-water classification)
