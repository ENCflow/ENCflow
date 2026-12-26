# test/scalarflux — the setting that suppresses the extra mixing of transported matter across the flow (f_scalar_flux), and the lateral mixing of suspended sand (susp_disp_t)

> English mirror of test/scalarflux/README.md. The Japanese file is the master copy.

[日本語](../README.md)

Even in a straight flow, the ENC grid exchanges part of the water with the neighbouring rows through the diagonal links, so that matter
carried by the water (suspended sand, water quality and so on) mixes too much across the flow
([explanation](../../../docs/en/users_guide/diagonal_diffusion.md)). `f_scalar_flux = 1` in `&list_enc` rearranges the discharge that
carries the matter between the links and suppresses this mixing. This test checks it in five settings: clouds of a substance in uniform
flow, the bed of a trench along the flow, suspended sand with a given lateral mixing, a uniform concentration in a complex flow, and a
stream between banks higher than its water surface. It also checks that nested grids and parallel runs do not change the results.

With the rearrangement, the spreading of the cloud across the flow is 0 in flows along the grid axis and at 45°, falls to 0.22–0.33 times
in the directions between them, and agrees with the theory to the fourth decimal. A trench that deepens by 0.08–0.12 m in 3 minutes
without the rearrangement stays unchanged within 0.03 mm with it. Suspended sand spreads sideways at the rate given by the coefficient
(0.9995 times the theory). Two points are unfavourable. In flows along neither the axis nor 45°, some of the extra mixing remains. And
the spreading along the flow falls in directions close to the axis but grows close to 45° (1.8 times with MUSCL at 45°).

**Contents**

- [Configurations](#configurations)
- [Theory](#theory)
- [Checks](#checks)
- [Results](#results)
- [Limitations](#limitations)
- [Run](#run)
- [Related documents](#related-documents)

## Configurations

![Layout: clouds in uniform flow and the directions of the flow, channel with a trench at 45°, cross-section of the trench, channel for the lateral mixing](figs/setup.svg)

**Figure 1** Layout. (a) The eight directions of the flow that carries the cloud. The water is 800 m square; only the middle is shown. Two
more configurations have rectangular cells. (b) The channel with a trench at 45°. Dark blue is the trench, yellow the judged part. The
trench along the grid axis (trench0) is the same channel laid along the axis. (c) Cross-section of the trench. (d) The channel for the
lateral mixing. Sand of twice the concentration enters only in the middle row (dark blue).

![Layout: water level of the pond at the start and after 300 seconds](figs/setup_pond.webp)

**Figure 2** The pond (pond). (a) Water level at the start and (b) after 300 seconds. Black frames: river one cell wide with levees; red
line: the levee that disappears at 2 minutes; orange frames: cells with buildings; gray: dry ground.

![Layout: plan and cross-section of the oblique stream between banks higher than its water surface](figs/setup_stream.svg)

**Figure 3** The stream between banks higher than its water surface (stream). (a) Plan. Dark blue: the stream; light blue: the thin water
on the banks; orange arrow: a diagonal link that connects the cells of the two banks across the stream. (b) Section across the stream
(after 10 minutes).

| Configuration | Input | What it checks | Grid | Duration |
|---|---|---|---|---|
| c01_000 to c01_045 | `param_cloud.txt` | A cloud carried by a uniform flow over a flat bed without friction (1 m deep, 1 m/s). No rearrangement, first-order upwind. Directions 0°, 10°, 22.5°, 35° and 45° | squares of 10 m, 80 × 80 | 100 s, Δt = 1 s |
| c11_000 to c11_045 | as above | The same clouds with the rearrangement, first-order upwind | as above | as above |
| c03, c13 | as above | The clouds of c01 and c11 with the default scheme, MUSCL | as above | as above |
| c11_112, c11_200, c11_305 | as above | Directions in the other quadrants (112.5°, 200°, 305°) with the rearrangement, first-order upwind | as above | as above |
| c11r_022, c11r_050 | as above | Rectangular cells (22.5°, 50°) with the rearrangement, first-order upwind | 10 m × 8 m, 80 × 80 | as above |
| trench0, trench45 | `param_trench0.txt`, `param_trench45.txt` | A trench 0.25 m deep and one cell wide in a channel of uniform flow (0.5 m deep, slope 0.004, roughness 0.04), along the grid axis and at 45°. The configurations with names ending in off have no rearrangement | squares of 10 m, 170 × 11 and 124 × 124 | 360 s, Δt = 0.8 s |
| mix, mix1 | `param_mix.txt` | A channel of uniform flow with a level cross-section (0.5 m deep). Sand of twice the equilibrium concentration enters only in the middle row (mix); in mix1 all rows have the equilibrium concentration. `susp_disp_t = 0.6`. mixoff and mixoff1 have no rearrangement | squares of 10 m, 60 × 21 | 20 min, Δt = 0.8 s |
| pond, pond4 | `param_pond.txt` | A river with levees crosses an uneven pond diagonally; with a levee breach, buildings and dry ground. The concentration is uniform from the start (100 mg/L). pond4 uses `f_opening_dynamic = 4` | 10 m × 8 m, 44 × 34 | 5 min, Δt = 0.4 s |
| stream | `param_stream.txt` | A stream one cell wide and 1 m below its banks flows at 45°, and thin water on one bank crosses the stream to the other. The water has 100 mg/L in the stream and 0 mg/L on the bank. streamoff has no rearrangement | squares of 10 m, 16 × 16 | 10 min, Δt = 0.4 s |
| nest | `param_nest.txt` | The terrain and the initial water of the pond with a different (random) concentration in every cell, and a child grid (22 × 22) of the same cell size inside it | 10 m × 8 m, 44 × 34 | 80 s, Δt = 0.4 s |
| outlet | `param_outlet.txt` | A river with a width leaves through the western edge. The outlet cell lies at the border between the bands of 2 and of 4 ranks. Used only to compare parallel runs | squares of 10 m, 6 × 8 | 1 s, Δt = 0.1 s |

- The cloud is a normal distribution with a standard deviation of 20 m and 100 mg/L at its centre. All four sides are side Neumann edges
  (type 3), so the flow stays uniform to the end, and all the spreading of the cloud is an error of the computed advection (numerical
  diffusion). The direction is measured from east towards south.
- The channels with a trench start in uniform flow everywhere. The water has no sand at first and reaches the equilibrium concentration by
  180 seconds. The beds at 180 and 360 seconds are compared. The changes of the bed are accelerated 10 times (`morfac = 10`). The judged
  part is where the disturbances from both ends of the channel do not arrive within 360 seconds.
- In mix the bed is kept from moving (`morfac = 1e-8`). The mixing coefficient of 0.6 is the upper end of the usual range for the lateral
  mixing in rivers (0.15–0.6).
- In stream, part of the water of the bank does not fall into the stream but crosses it through the diagonal links to the other bank.
  This is how the ENC grid computes the water where a stream one cell wide runs obliquely; it does not depend on the rearrangement.
- The child of nest receives the water level, the discharge of the links and the concentration of the parent in a band along its edges
  (its width is automatic: 4 cells with the rearrangement).

## Theory

**Spreading of the cloud.** With first-order upwind in uniform flow, a fixed fraction of the substance in each cell moves to the cells at
the other ends of its links in every step. With $`f_l`$ the water carried by link $`l`$ in one second as a fraction of the water in the
cell, and $`\boldsymbol{d}_l`$ the displacement to the other end of the link, the centre of the cloud moves with the flow velocity, and
the second central moment in a direction $`\boldsymbol{n}`$ grows by $`2D_n`$ per second. There is no error term in this formula.

```math
D_n = \frac{1}{2} \sum_l f_l\,(\boldsymbol{d}_l \cdot \boldsymbol{n})^2 - \frac{1}{2}\,(\boldsymbol{U} \cdot \boldsymbol{n})^2\,\Delta t
```

Only $`f_l`$ differs. Without the rearrangement, the water leaves through 4 links (two along the axes and two diagonal). With it, only one
axis link and one diagonal link remain. For square cells (side $`\Delta`$) and an angle $`\theta`$ (0–45°) between the grid axis and the
flow, the coefficient across the flow is as follows ($`p_d = 2/(2+\sqrt{2})`$ is the share of the diagonal links in the passage width).

```math
\frac{D_T}{U \Delta} =
\begin{cases}
\frac{1}{2}\left[(1 - p_d)\sin\theta\cos\theta\,(\sin\theta + \cos\theta) + p_d\cos\theta\cos 2\theta\right] & \text{(no rearrangement)}\\[4pt]
\frac{1}{2}\sin\theta\cos\theta\,(\cos\theta - \sin\theta) & \text{(with the rearrangement)}
\end{cases}
```

Without the rearrangement it is 0.293 at 0° and 0.146 at 45°. With it, it is 0 at 0° and 45° and at most 0.096, at 21°. The rearranged
distribution is the one called the N scheme in numerical analysis, which spreads least across the flow among the linear schemes that
create no new maxima or minima[^sidilkover].

**Trench.** In a trench along the flow, nothing changes along the flow in any row. If a row exchanges no sand with its neighbours, its
concentration becomes the equilibrium concentration of that row, entrainment and deposition balance, and the trench neither deepens nor
fills. If it does exchange sand, the sand-rich water of the faster flow in the trench is diluted and picks up more, and the neighbouring
rows receive too much and lose the excess by settling, so the trench deepens and sand piles up on both sides.

**Lateral mixing.** In a channel with velocity $`U`$ and depth $`h`$, the extra sand added to the middle row travels downstream while it
settles at the rate $`k = w_f/h`$ ($`w_f`$ is the settling velocity), and spreads with the lateral mixing coefficient $`D_T`$. With
first-order upwind, the variance $`\sigma^2`$ of the distribution across the flow grows by the following amount per cell ($`\Delta x`$)
along the flow. The coefficient $`D_T`$ follows from `susp_disp_t` ($`\alpha_T`$) and the friction velocity $`u_*`$.

```math
\Delta \sigma^2 = \frac{2 D_T\,\Delta x}{U + k\,\Delta x},
\qquad
D_T = \alpha_T\,h u_*,
\qquad
u_* = \sqrt{g}\,n\,U\,h^{-1/6}
```

**Uniform concentration.** The rearrangement does not change the water leaving minus the water entering in any cell. The matter carried in
and out changes in the same proportion as the water, so a uniform concentration stays uniform however complex the flow is.

**Banks higher than the water surface.** In the stream of Figure 3, the links of the stream's flow cross the links that connect the cells
of the two banks. The rearrangement moves the discharge of two crossing links to the links along the sides and so removes the crossing.
Here, however, that would carry the water of the stream up to banks higher than its surface. The rearrangement therefore acts only where,
on the links that receive the discharge, the water surface of the giving cell is higher than the ground of the receiving one. The matter
of the stream does not climb the banks, and their concentration stays 0. The water is computed before the rearrangement, so its state does
not depend on it.

**Nested grid.** If the child has the cell size and the time step of the parent, and the values of the parent are put in the band along its
edges, it computes exactly what the parent computes inside the band. If the band is too narrow, some links inside it would need
discharges from outside the child grid, and the concentration departs from that of the parent.

## Checks

The checks are made by `Check_scalarflux.py` (theory, range of the concentration), `restart_check.sh` (restart), `Run.sh` (wrong settings)
and `Run_MPI.sh` (parallel runs).

| | Configurations | Check |
|---|---|---|
| 1 | the 15 configurations c01, c11 and c11r | difference between the displacement of the centre and U t ≤ 10⁻⁶ cells; difference between the growth of the variance (across and along the flow) and the theory ≤ 10⁻⁵ cells² |
| 2 | the 25 clouds | concentration between 0 and 100 mg/L; the amount of the substance changes by ≤ 10⁻⁶ times |
| 3 | c13 | growth of the variance across the flow − (the smaller of c03 and c11) ≤ 10⁻⁵ cells² |
| 4 | trench0, trench45 | in every cell of the judged part, change of the bed from 180 to 360 s ≤ 10⁻⁴ m |
| | trench0off, trench45off | the trench deepens by 0.05 m or more (confirms that this layout detects the extra mixing) |
| 5 | mix | \|ratio − 1\| ≤ 10⁻³ for the ratio of the coefficient, obtained from the growth of the variance between the 30th and the 50th column, to D_T |
| 6 | pond, pond4 | in every wet cell, difference between the concentration and 100 mg/L ≤ 10⁻⁴ mg/L; the depth changes by 0.1 m or more in some cell |
| 7 | stream, streamoff | in every cell of the banks, concentration ≤ 10⁻⁶ mg/L; the surface of the stream is 0.2 m or more below the banks, and water has crossed to 20 or more cells of the far bank |
| | | the final state of the water (`state.dat`, `swflow_enc.dat`) is byte-identical in the two configurations |
| 8 | nest | in every cell inside the band, the depth and the concentration times the depth are bit-identical to those of the parent at the same place; 100 or more wet cells |
| 9 | pond, trench45 | the final state of a run saved and restarted midway (at 100 s and 180 s) is byte-identical to the straight run |
| 10 | 4 wrong settings | the run stops at the start and gives the reason (`f_scalar_flux = 2`, a grid without diagonal links `p_diagratio = 0`, a negative mixing coefficient, a coefficient along the flow smaller than the one across it) |
| 11 | all 39 configurations | the output and saved states of N ranks are byte-identical to the serial run (11 configurations are also compared with 1 rank) |

## Results

![Shape of the clouds, numerical diffusion across the flow against its direction, change of the bed of the trench, spreading of the extra sand](figs/result.svg)

**Figure 4** (a) The clouds after 100 seconds in the flow at 22.5°. The lines are the contours of the concentration at 1 and 2 standard
deviations; the dashed lines are the ellipses of normal distributions with the variances of the theory. (b) Coefficient of the numerical
diffusion across the flow against the direction of the flow. (c) Change of the bed from 180 to 360 seconds (distribution across the
flow). (d) Standard deviation of the distribution of the extra sand across the flow.

**Spreading of the clouds (checks 1 and 3).** The coefficients are in m²/s, and $`U\Delta`$ = 10 m²/s. The values of first-order upwind
equal the theory to the fourth decimal, without and with the rearrangement.

| Direction of the flow | Across, first-order upwind: without → with | Across, MUSCL: without → with | Along, first-order upwind: without → with | Along, MUSCL: without → with | Peak concentration (mg/L), MUSCL: without → with |
|---|---|---|---|---|---|
| 0° | 2.93 → 0.00 | 0.59 → 0.00 | 4.50 → 4.50 | 0.36 → 0.21 | 64.9 → 81.3 |
| 10° | 3.12 → 0.69 | 0.59 → 0.13 | 4.55 → 4.60 | 0.38 → 0.26 | 65.3 → 77.0 |
| 22.5° | 2.87 → 0.96 | 0.48 → 0.16 | 4.75 → 5.08 | 0.44 → 0.47 | 66.2 → 73.1 |
| 35° | 2.18 → 0.58 | 0.31 → 0.08 | 5.01 → 5.89 | 0.52 → 0.76 | 68.3 → 71.7 |
| 45° | 1.46 → 0.00 | 0.16 → 0.00 | 5.11 → 6.57 | 0.55 → 0.97 | 70.8 → 72.7 |

- The spreading along the flow grows at 35° and 45°, because a diagonal link carries the substance over a longer distance at once and its
  error along the flow is larger by that much. Even so, the peak concentration stays higher with the rearrangement in every direction
  (it starts at 100 mg/L and would stay at 100 without any error).
- The contours in Figure 4 (a) differ slightly from the dashed ellipses because the distribution after 100 seconds is not normal. The
  variances used in the check agree with the theory.

**The other checks.**

| Check | Quantity | Value | Tolerance |
|---|---|---|---|
| 1 | difference of the displacement of the centre: without, with | 5.9×10⁻⁹, 9.1×10⁻⁹ cells | 10⁻⁶ |
| | difference of the growth of the variance from the theory: without, with | 6.4×10⁻⁸, 8.5×10⁻⁸ cells² | 10⁻⁵ |
| 2 | range of the concentration, change of the amount of the substance | 0–81.3 mg/L, 3.0×10⁻⁸ | 0–100, 10⁻⁶ |
| 3 | largest excess of the spreading across the flow with MUSCL | 1.8×10⁻⁸ cells² | 10⁻⁵ |
| 4 | largest change of the bed in the judged part: along the axis, at 45° | 3.1×10⁻⁵ m, 1.1×10⁻⁵ m | 10⁻⁴ m |
| | trench and rows next to it without the rearrangement: along the axis | −0.117 m, +0.056 m | trench ≤ −0.05 m |
| | at 45° | −0.080 m, +0.039 m | trench ≤ −0.05 m |
| 5 | ratio of the lateral mixing coefficient to the theory (0.0405 m²/s) | 0.9995 | 1 ± 10⁻³ |
| 6 | difference of the concentration in the pond from 100 mg/L, largest change of the depth | 0 mg/L, 0.90 m | 10⁻⁴, at least 0.1 m |
| 7 | largest concentration on the banks: without, with | 0, 0 mg/L | 10⁻⁶ mg/L |
| | smallest height of the banks above the surface of the stream, wet cells on the far bank | 0.31 m, 35 | at least 0.2 m, at least 20 |
| 8 | largest difference between child and parent: depth, concentration times depth | 0, 0 | 0 |

- In mix without the rearrangement, the mixing coefficient is 2.0 m²/s, 49 times the given one. Without the rearrangement, the lateral
  mixing of a river is hidden by the numerical diffusion and does not show in the results.
- In stream, the water of the bank falls into the stream and dilutes it from 100 to 87 mg/L, equally without and with the rearrangement.
- The restart (check 9) and the wrong settings (check 10) behave as expected. The parallel runs (check 11) with 2 and 4 ranks are
  byte-identical to the serial run and to 1 rank.

## Limitations

- **In flows along neither the grid axis nor 45°, some of the extra mixing remains**: at most 0.096 UΔ with first-order upwind, and
  10–20 % of that with MUSCL.
- **The numerical diffusion along the flow is not suppressed.** In directions close to 45° it grows (table above).
- Only uniform flows are compared with a theory. At the water's edge, at banks higher than the water surface, and around the ends and
  corners of levees, buildings and structures, some links are left out of the rearrangement and part of the extra mixing remains. The pond
  only checks that a uniform concentration is kept.
- In outlet, the Runge-Kutta method that skips stages where it can is switched off (`f_adaptive_runge = 0`), because with the default the
  water itself depends on the number of ranks in this layout (by up to 2×10⁻⁴ of the depth). This is an error unrelated to the
  rearrangement; it can occur in a run that starts with moving water and has a river with a width leaving through the western or eastern
  edge.
- The trench test is a simple condition in which only settling and entrainment balance. Whether the width and depth of a scour channel in
  a real river agree with measurements is the subject of the
  [example breach_mississippi](../../../examples/breach_mississippi/en/README.md).
- With rectangular cells, a uniform flow oblique to the long side meets extra resistance, which is an error of the rules of the
  advection term ([explanation of the advection term, §4.4.5](../../../docs/en/users_guide/advection.md#445-limits-of-the-default-rules)).
  With cells of 10 m × 8 m, at 67.5° and 112.5°, the depth in the corners of the domain is off by 0.2 % after 100 s. It has nothing to
  do with the rearrangement. The two directions of c11r were chosen so that this error does not occur.

## Run

```bash
make                 # links to encflow / encflow_mpi
./Run.sh             # serial, about 40 seconds (4 cores)
./Run_MPI.sh 2       # MPI
python3 Fig.py       # figures (needs numpy and matplotlib; python3 Fig.py en for the English ones)
```

`Run.sh` makes the input fields (`data_scalarflux/`) and the settings of each configuration (`wrk_param_*.txt`) with
`make_scalarflux.py`. The runs are independent of each other, and as many run at once as there are cores.

## Related documents

- [Numerical diffusion by the fluxes of the diagonal edges](../../../docs/en/users_guide/diagonal_diffusion.md) (how the extra mixing
  arises, and how to use the rearrangement)
- [Suspended sediment in the explanation of sediment transport](../../../docs/en/users_guide/sediment.md#4-suspended-sediment-f_suspend)
  (entrainment, settling and lateral mixing)
- [test/tracer](../../tracer/en/README.md) (measurement of the numerical diffusion without the rearrangement),
  [test/wqdisp](../../wqdisp/en/README.md) (dispersion of water quality)
- [Example breach_mississippi](../../../examples/breach_mississippi/en/README.md) (scour beyond a levee breach)
- [Developer record §253, §254](../../../docs/developer/254.md)

## References

[^sidilkover]: Sidilkover, D. and Roe, P. L. (1995): Unification of some advection schemes in two dimensions. ICASE Report No. 95-10, NASA CR-195044. <https://ntrs.nasa.gov/citations/19950017045>
