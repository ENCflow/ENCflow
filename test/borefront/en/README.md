# test/borefront — regression and checks of the artificial viscosity that acts only at the front of bores, `f_bore_visc = 1`

> English mirror of test/borefront/README.md. The Japanese file is the master copy.

[日本語](../README.md)

At the front of a bore (a travelling step in the depth, such as the head of a tsunami going up a river or a dam-break wave), the
computation produces a spike 1–3 cells wide that stands above the water level behind it. `f_bore_visc = 1` (`&list_enc`) places a
viscosity only in the cells at the front of the bore and lowers this spike. Use it together with `f_adaptive_runge = 0` (the
default). This case checks, with four configurations, that the setting does its work and does not change other flows.

- **`line`**: bores carried by a uniform flow (29 cases). The height of the spike, the position of the front and the depth behind it
  are compared with the Stoker solution.
- **`steady`**: a steady flow over a hump. The settled depth must not depend on the viscosity.
- **`wave`**: a small standing wave. The damping by the viscosity is compared with a theoretical estimate.
- **`tank`**: a partial dam break in a tank with a dry hill and a dry slope. It checks the match with the reference, between restarted
  and uninterrupted runs, and between serial and parallel runs, and the conservation of the water volume.

**With the viscosity, the spike drops to 4–14 % of the jump.** It is 33–81 % without the viscosity (the default settings). The
position of the front after 160 s agrees with the solution within 2.6 m (0.3 cells). With `f_adaptive_runge = 1`, which recomputes
places where the discharge has changed abruptly in four stages (no viscosity), the spike is 35–71 %, and bores that travel into still
water or against a flow run 23–48 m (2–4 %) ahead of the solution.

The remaining spike is higher when the flow is faster in the direction of the bore, and the front spreads over 2.4–2.9 cells
([Limitations](#limitations)).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Layout: plan of the tank configuration and sections of the line and steady configurations](figs/setup.webp)

**Figure 1** Layout. (a) Plan of `tank`. Water leaves the reservoir in the west through the gap in the dam and enters water 1 m deep.
The light brown areas are the hill and the slope that are dry at the start, the dotted lines are the band boundaries of four MPI
ranks, and P1–P6 are the probes. (b) Section of `line`: the initial depth and the solution after 160 s. (c) Section of `steady`, with
the computed water surface after the flow has settled.

| Item | `line` | `steady` | `wave` | `tank` |
|---|---|---|---|---|
| Cells | 528 × 8, Δx = 10 m | 125 × 8, Δx = 5 m | 20 × 8, Δx = 10 m | 60 × 40, Δx = 5 m |
| Bed | Flat | A parabolic hump 5 m high | Flat | A flat floor, a conical hill (6 m high), a slope in the east (0.05) and a dam (8 m high) |
| Friction (Manning) | None | 0.02 | None | 0.02 |
| Boundaries | Lateral Neumann on the two sides along the flow (the same flow continues outside); walls at the two ends | 22.5 m²/s from the west, level 8.25 m at the east end | Walls | Walls |
| Start | A step in the depth and a uniform velocity u₀ | Still water at the level 8.25 m | Depth 10 m with a cosine surface of one wavelength | Reservoir at 5 m, the level 1 m outside |
| Time | 160 s, Δt = 0.5 s | 1200 s, Δt = 0.25 s | 5 periods (101 s), Δt = 0.5 s | 60 s, Δt = 0.15 s |

There are two bores in `line`. The weak bore is as strong as the tsunami that goes up the river in the example
[estuary_compound](../../../examples/estuary_compound/en/README.md), and the strong bore travels into shallow water 0.5 m deep.

| Bore | Initial depth (west, east) | Depth behind | Jump | Speed (relative to the water ahead) | Flow behind (relative to the water ahead) | Froude number |
|---|---|---:|---:|---:|---:|---:|
| Weak | 5.697 m, 2.86 m | 4.148 m | 1.288 m | 7.058 m/s | 2.192 m/s | 1.33 |
| Strong | 5 m, 0.5 m | 1.981 m | 1.481 m | 6.940 m/s | 5.188 m/s | 3.14 |

The cases of `line` are as follows. The end of each name gives u₀ (`m16` is −1.6 m/s and `p20` is +2.0 m/s). When u₀ is negative, the
bore goes up against the flow.

| Name | Settings | Bore | u₀ (m/s) |
|---|---|---|---|
| `on` | `f_bore_visc = 1`, `f_adaptive_runge = 0` | Weak | −2, −1.6, −0.8, 0, +2, +4 |
| `no` | Default (no viscosity, `f_adaptive_runge = 0`) | Weak | Same |
| `rk` | Four-stage recomputation, `f_adaptive_runge = 1` (no viscosity) | Weak | Same |
| `tc` | `on` with the time centering `f_time_center = 1` | Weak | −1.6, 0, +2 |
| `dt` | `on` with half the time step | Weak | +4 |
| `st`, `sn` | The settings of `on` and `no` | Strong | −1.6, 0, +2 |
| `ty` | The settings of `on`, with the bore travelling north | Weak | −1.6 |

`steady` and `wave` are run once with the settings of `on` and once with those of `no` (`wave` for two amplitudes, 1 % and 5 % of the
depth).

## Theory

**A bore carried by a uniform flow.** In the solution of a dam break into still water (Stoker 1957[^stoker57]), the step in the depth
travels at the speed $`s`$, and the depth $`h_m`$ and the velocity $`u_m`$ behind it are constant. On a flat, frictionless bed,
adding the same velocity $`u_0`$ everywhere only shifts the solution by $`u_0 t`$ without changing its shape. The depth behind and the
jump $`J = h_m - h_r`$ ($`h_r`$ is the depth ahead) do not depend on $`u_0`$, and the front is at $`x_0 + (s + u_0)\,t`$ ($`x_0`$ is
the position of the initial step). If the spike in the computation changes with $`u_0`$, the numerical method made it.

**Causes of the spike.** On a grid, the depth at the front of the bore rises above the level behind it. There are two causes.

- The numerical viscosity that comes from taking the advection term from the upstream side is proportional to the speed of the flow.
  When the bore goes up against a flow, the flow turns around across the front and the velocity is zero somewhere in between, so the
  viscosity vanishes at the front.
- The amount of water that passes between cells is computed from the mean of the two depths. The outflow from a deep cell to a shallow
  cell is therefore underestimated, and water piles up just behind the front.

**A viscosity that acts only at the front of the bore.** With `f_bore_visc = 1`, every cell where the depth is rising and the flow is
converging receives a quantity $`Q`$ (m³/s²) of the same form as a pressure, and its differences push the flow on the edges.

```math
Q = h\,\nu\,(-\nabla\cdot\mathbf{u}),
\qquad
\nu = \min\!\left(c\,\Delta x\,\Delta y\,\frac{1}{h}\frac{\partial h}{\partial t},\ \nu_{\max}\right),
\qquad
\left.\frac{\partial u_n}{\partial t}\right|_{Q} = -\frac{1}{\bar h}\frac{\partial Q}{\partial s}
```

$`h`$ is the depth of the cell, $`u_n`$ the velocity along the edge, $`\bar h`$ the mean of the two depths and $`c`$ the coefficient
`p_bore_visc` (default 2). The idea is that of the artificial viscosity used in shock computations[^ma21][^ml22]. Combining it with
the rise of the depth to choose where it acts, and the upper limit $`\nu_{\max}`$ set by the time step, are specific to ENCflow. In a
steady flow, where the depth does not change, $`Q = 0`$. Because the flow is pushed by differences of a quantity held in the cells,
the total momentum does not change ([ENC grid](../../../docs/en/users_guide/encgrid.md) §6.5).

**Damping of a small standing wave.** The viscosity acts wherever the surface rises, smooth waves included, so it damps waves a
little. Applying the formula to a linear standing wave of amplitude $`a`$, wavenumber $`k`$ and angular frequency $`\omega`$ in a tank
of depth $`H`$, and computing the energy lost in one period, gives

```math
\frac{da}{dt} = -\frac{16}{9\pi^2}\,c\,\Delta x\,\Delta y\,k^2\,\omega\,\frac{a^2}{H}
\quad\Rightarrow\quad
\frac{a(t)}{a_0} = \frac{1}{1 + \dfrac{16}{9\pi^2}\,c\,\Delta x\,\Delta y\,k^2\,\omega t\,\dfrac{a_0}{H}}
```

(our own derivation). The rate is proportional to the square of the amplitude, so smaller waves are damped less.

**Restart.** The rate of rise of the depth is computed from the difference from the depth of the previous step. When the viscosity is
on, that depth is added to the saved files, so a restarted run gives the same values as an uninterrupted one. When a run is restarted
from a state saved without the viscosity, the depth of the previous step is missing. The viscosity is then left out of the first step
only, and a message says so.

## Pass criteria

`Run.sh` passes when all of the following hold (it stops at the first failure).

**Regression.** All numbers in `Log.txt` and the six probes of `tank` match `reference/` in every printed digit.

**(1) Configuration and water volume of tank** (`Check_borefront.py tank`). The largest Courant number is below 0.5, and the mean depth
$`S`$ of the domain does not change from its first value. To confirm that the configuration exercises both fronts on a dry bed and
bores, the number of dry cells that become wet, and the number of cells whose highest depth differs by more than 5 cm with and without
the viscosity, must be large enough.

```math
\max C_n < 0.5,
\qquad
\frac{\max\lvert S - S_0\rvert}{S_0} \le 10^{-12},
\qquad
N_{\mathrm{wet}} \ge 50,
\qquad
N_{\mathrm{visc}} \ge 100
```

**(2) Restart** (`restart`). Between a run saved at 30 s and restarted and an uninterrupted run, the final fields of depth and velocity,
the lines of `Log.txt` after 30 s and the probe lines after the restart match byte for byte. This is also checked with the time
centering `f_time_center = 1` (the two settings share the depth of the previous step).

**(3) Restart from a state saved without the viscosity** (`nohist`). A run restarted with the viscosity prints the message, reaches the
end and conserves the water volume.

**(4) Bores carried by a uniform flow** (`line`). The height of the spike $`P`$ is the mean of the highest depth over all steps, taken
where the bore of the solution passes between one third of the computing time and the end, minus $`h_m`$. The position of the front
$`x_f`$ is where the depth is the mean of the depths ahead of and behind the bore, and the depth behind $`\bar h_b`$ is the mean from 5
to 25 cells behind the front.

(a) The spike of `on` is low. The limit is 0.08 for u₀ ≤ 0, 0.12 for u₀ = +2 m/s and 0.18 for +4 m/s.

```math
\frac{P_{\mathrm{on}}}{J} \le \varepsilon(u_0)
```

(b) The spike of `no` is at least four times that of `on` (this check can tell whether the viscosity works):
$`P_{\mathrm{no}} \ge 4\,P_{\mathrm{on}}`$.

(c) The position of the front and the depth behind it in `on` agree with the solution.

```math
\lvert x_f - x_0 - (s + u_0)\,T\rvert \le 5\ \mathrm{m},
\qquad
\frac{\lvert \bar h_b - h_m\rvert}{J} \le 0.005
```

(d) The spike of `tc`, with the time centering, satisfies $`P/J \le 0.05`$. The spike of `dt`, with half the time step, is lower than
that of `on`.

(e) The runs with the viscosity are uniform across the flow (within 60 cells of the bore, the depths of the rows differ by 2 mm or
less). The depth of the bore `ty`, which travels north, is the same as that of `on`, which travels east, within 0.1 mm.

**(5) Steady flow** (`steady`). The flow over the hump is supercritical (the largest Froude number is 1.2 or more), and the settled
depth is the same with and without the viscosity within 1 mm.

**(6) Small standing wave** (`wave`). For the wave whose amplitude is 1 % of the depth, the ratio $`R`$ of the amplitude in the fifth
period to that in the first, divided between the runs with and without the viscosity, agrees with the theoretical estimate (for the
amplitude of 5 %, the values are only printed).

```math
\left|\frac{R_{\mathrm{on}}}{R_{\mathrm{no}}} - \frac{a(4T_w)}{a_0}\right| \le 0.002
```

**Settings that cannot be used.** `f_advection_scheme = 1`, `f_govequation = 1`, `p_bore_visc = 0` and `f_bore_visc = 2` each stop at
start-up with their own message. When `f_adaptive_runge = 1` is set with it, a line recommends 0.

`Run_MPI.sh N` applies the same criteria on N ranks (2 by default, up to 4; the unusable settings are left out). It also checks that
the fields of `tank`, of `ty_m16`, whose bore crosses the band boundaries, and of the strong bore `st_p00` match byte for byte between
N ranks and one rank of the same executable.

The values of `rk`, `st` and `sn` are only listed and, except for (e), not judged. The tolerances were set by adding a margin to the
values of `on` and `tc`.

## Results

![Results: depth around the bore, height of the spike and position of the front](figs/result.svg)

**Figure 2** (a)(b) Depth around the bore after 160 s (each point is a cell). The horizontal axis is the distance from the bore of the
solution. (c) Height of the spike. The short grey lines are the limits of the criteria. (d) Difference of the position of the front
from the solution after 160 s; positive values are ahead of the solution.

### Weak bore

| Quantity | Setting | u₀ = −2 | −1.6 | −0.8 | 0 | +2 | +4 m/s |
|---|---|---:|---:|---:|---:|---:|---:|
| Height of the spike (% of the jump) | `on` (with the viscosity) | 4.4 | 4.5 | 5.2 | 6.1 | 9.1 | 13.7 |
| | `no` (without the viscosity; default) | 32.8 | 38.3 | 42.6 | 44.4 | 56.1 | 80.6 |
| | `rk` (four-stage recomputation) | 48.4 | 41.1 | 35.3 | 36.0 | 52.9 | 71.1 |
| Difference of the front after 160 s (m) | `on` | +0.8 | +0.6 | +0.8 | +0.1 | −1.1 | −2.6 |
| | `no` | +1.4 | +0.3 | −0.6 | −4.1 | −7.4 | −13.3 |
| | `rk` | +25.9 | +23.2 | +36.1 | +47.7 | 0.0 | −0.5 |
| Difference of the depth behind (% of the jump) | `on` | +0.01 | −0.01 | −0.04 | −0.04 | −0.06 | +0.03 |
| | `no` | +0.14 | +0.26 | +0.04 | −0.04 | −0.09 | +0.05 |
| | `rk` | −2.12 | −1.79 | −2.30 | −2.98 | −0.59 | −0.70 |
| Width of the front (cells) | `on` | 2.7 | 2.7 | 2.4 | 2.5 | 2.5 | 2.4 |
| | `no` | 1.7 | 1.5 | 1.3 | 1.3 | 1.4 | 1.2 |
| | `rk` | 1.4 | 1.4 | 1.3 | 1.6 | 1.3 | 1.1 |

- **The spike with the viscosity is 1/6 to 1/8 of that without it.** It is 0.06–0.18 m high and grows with u₀.
- **Without the viscosity, the depth behind the front keeps going up and down from cell to cell** (Figure 2 (a)). With the viscosity,
  it cannot be told apart from the solution from 2–3 cells behind the front.
- **With the four-stage recomputation, `f_adaptive_runge = 1`, bores that travel into still water or against a flow are too fast.**
  The error is 2.1–4.2 % of the 1,129 m that the bore has travelled relative to the water ahead. Only the edges where the discharge has
  changed abruptly are recomputed, which adds momentum to the bore, and the depth behind also drops by 2–3 % of the jump. This does
  not happen in the runs without the recomputation (`no` and `on`).
- **For u₀ = +2 and +4 m/s the front of `rk` agrees with the solution, but not because the computation is right.** The effect of the
  recomputation (too fast) and that of the spike (too slow, −7.4 and −13.3 m in `no`) cancel out.

### Bores with other settings and strengths

| Case | u₀ (m/s) | Height of the spike (% of the jump) | Difference of the front (m) | Difference of the depth behind (% of the jump) | Width of the front (cells) |
|---|---:|---:|---:|---:|---:|
| `tc` (viscosity and time centering) | −1.6, 0, +2 | 3.6, 2.4, 0.8 | +1.2, −0.6, −3.5 | −0.05, +0.06, +0.16 | 2.6, 2.7, 3.4 |
| `dt` (half the time step) | +4 | 8.9 | −2.7 | −0.13 | 3.1 |
| `st` (strong bore, with the viscosity) | −1.6, 0, +2 | 4.5, 5.9, 10.1 | +0.7, −1.4, −2.7 | −0.18, −0.27, −0.43 | 2.9, 2.8, 2.6 |
| `sn` (strong bore, without the viscosity) | −1.6, 0, +2 | 35.6, 38.3, 47.2 | −7.5, −6.3, −8.8 | −0.03, −0.15, −0.29 | 1.3, 1.3, 1.3 |

- **Adding the time centering lowers the spike further.** For u₀ = +2 m/s it drops from 9.1 % to 0.8 %, and the front spreads over 3.4
  cells.
- **Halving the time step lowers the spike for u₀ = +4 m/s from 13.7 % to 8.9 %.** The viscosity has an upper limit that keeps the
  computation stable, and the limit is lower for faster flows and longer time steps.
- **The spike of the strong bore is about the same share of the jump.** The difference of the depth behind is larger than for the weak
  bore, 0.2–0.4 % of the jump.
- The bore that travels north has the same values as the one that travels east in every cell around the bore. In the runs with the
  viscosity, the rows differ by at most 1.6 mm.

### Steady flow, standing wave and tank

| Criterion | Value | Tolerance |
|---|---|---|
| (5) Difference of the steady depth with and without the viscosity | 0.30 mm (largest Froude number 2.08, smallest depth 2.24 m) | 1 mm |
| (6) Wave of amplitude 1 %: ratio with and without the viscosity (estimate) | 0.9910 (0.9911) | Difference 0.002 |
| (6) Wave of amplitude 5 %: ratio with and without the viscosity (estimate) | 0.9644 (0.9572) | Not judged |
| (1) Largest Courant number and change of the water volume in `tank` | 0.352, 0 | 0.5, 10⁻¹² |
| (1) Cells that became wet; cells whose highest depth differs by more than 5 cm | 395, 981 (of 2,400 cells) | 50, 100 or more |
| (2)(3) Restart | Byte-for-byte match with and without the time centering. Change of the water volume 0 | Match, 10⁻¹² |

- In `steady`, the depth still changes by 4.4 mm in the last 120 s. The difference with and without the viscosity is smaller than this
  change.
- In `tank`, the viscosity lowers the highest depth by up to 0.55 m where bores pass, and raises it by up to 0.10 m elsewhere. There is
  no solution for this configuration, so it does not tell which is right.

## Limitations

- **The spike remains.** It is 4–14 % of the jump, and higher when the flow is faster in the direction of the bore.
- **The front spreads over 2.4–2.9 cells** (1.1–1.7 cells without the viscosity). The width is set by the number of cells, so it narrows
  on a finer grid.
- **On coarse grids, short waves are damped too much.** A standing wave with 20 cells per wavelength and an amplitude of 5 % of the
  depth loses 3.6 % in four periods.
- **The waves at the head of real weak bores are not represented.** In reality, a bore with a Froude number below about 1.3 breaks up
  into several waves, and the first one is higher than the level behind. The shallow water equations do not contain these waves, so they
  are not part of the highest level of a computation without the spike either ([test/nhbore](../../nhbore/en/README.md) computes them
  with the non-hydrostatic correction).
- **Only bores that travel along the grid axes are checked.** Oblique bores have another error that depends on the direction
  ([test/obliquebore](../../obliquebore/en/README.md)).
- **The runs without the viscosity differ between rows**, by up to 1.7 cm near the lateral Neumann sides. Some of the rules of the
  advection term do not act on the lateral Neumann faces
  ([advection schemes](../../../docs/en/users_guide/advection.md#445-limits-of-the-default-rules) §4.4.5). This is not judged.
- `tank` is not compared with a solution. It checks only the match with the reference, after a restart and in parallel, and the
  conservation of the water volume.
- The grids have 8 rows, so `Run_MPI.sh` runs on up to 4 ranks.

## How to run

```bash
cd test/borefront
make
./Run.sh            # serial: regression, (1)–(6) and the settings that stop (about 2 min on one thread)
./Run_MPI.sh 2      # MPI (2 ranks; ./Run_MPI.sh 4 for 4 ranks)
python3 Fig.py      # draws Figures 1 and 2 in figs/ (python3 Fig.py en for the English version in en/figs/)
```

A person checks the results before the reference is rebuilt with `./Run.sh -u`. The nightly CI runs the serial and the MPI (np = 2)
versions.

| File | Contents |
|---|---|
| `param.txt` | Settings of the `tank` configuration (with a reference) |
| `make_init.py` | Writes the bed elevations and initial depths (`d_*/`) of the four configurations and the settings `p_<case>.txt` of `line`, `steady` and `wave` (the argument `list` prints the case names) |
| `Check_borefront.py` | Criteria (1)–(6). `line table` also prints the values of all cases |
| `Run.sh`, `Run_MPI.sh` | Generate the input, run, compare with the reference and judge |
| `reference/` | `Log.txt`, the six probes and `param.txt` to compare with, and the record of the build |
| `Fig.py` | Figures 1 and 2 |

## Related documents

- [ENC grid](../../../docs/en/users_guide/encgrid.md) §6.5 (the spike at the front of a bore and the viscosity that acts only there;
  how to use it and its limits)
- [Shallow water flow](../../../docs/en/users_guide/swflow.md) (table of the settings) and [restart](../../../docs/en/users_guide/restart.md)
- developer.md §283 (how the causes of the spike were separated, comparison of the possible remedies, implementation; Japanese)
- [examples/estuary_compound](../../../examples/estuary_compound/en/README.md) — the example that uses this setting (a tsunami going up
  a river in flood)
- [test/dambreak](../../dambreak/en/README.md) — comparison with the Stoker bore under the default settings
- [test/obliquebore](../../obliquebore/en/README.md) — bores oblique to the grid
- [test/timecenter](../../timecenter/en/README.md) — the time centering

## References

[^stoker57]: Stoker, J. J. (1957): *Water Waves*. Interscience, New York. (Solution of a dam break on a wet bed)
[^ma21]: Morgan, N. R. and Archer, B. J. (2021): On the origins of Lagrangian hydrodynamic methods. arXiv:2103.06249. (the origin of the idea and the formula of artificial viscosity; the paper that published it in 1950, von Neumann and Richtmyer, *J. Appl. Phys.*, 21, 232–237, has not been checked)
[^ml22]: Margolin, L. G. and Lloyd-Ronning, N. M. (2022): Artificial viscosity — then and now. arXiv:2202.11084. (Review of artificial viscosity: values of the coefficient and the width over which shocks spread)
