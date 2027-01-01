# test/gwbank — Bank storage during a flood against the analytical solutions of Cooper & Rorabaugh and Hall & Moench

> English mirror of test/gwbank/README.md. The Japanese file is the master copy.

[日本語](../README.md)

When a flood raises the river stage, river water enters the aquifer of the banks, and it returns to the river when the
stage falls. This temporary storage is called **bank storage**. This test raises and lowers the stage of the channel cell (a
prescribed-stage cell) with a one-day flood wave and compares the volume of water that enters and leaves the banks, and
the water table, with the solution of Cooper & Rorabaugh[^cooper63] without resistance of the streambed and banks and the
solution of Hall & Moench[^hall72] for a semipervious bank. The storage differs from the solutions by 0.19 % and 0.60 % of
their maximum, and the water table by 0.0007 m and 0.0023 m. The equations of the leakance form are in
[groundwater models §9](../../../docs/en/users_guide/gwflow_models.md#9-streambed-exchange-f_gwbed--1-2) and the
parameters in the [groundwater chapter](../../../docs/en/users_guide/gwflow.md#streambed-exchange-f_gwbed1-2-list_gwflow_bed).

It checks, for both the rising and the falling stage, the path by which the river stage enters the lateral groundwater
flow (in a saturated channel cell the surface water depth is part of the total head) and the path by which the water
returning from the banks seeps out in the channel cell. There is no reference; pass or fail is decided by the check
`Check_gwbank.py`.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Set-up: plan and long section of the one-column strip, close-up near the river, flood wave](figs/setup.webp)

**Figure 1** Set-up. (a) Plan. A strip of one column normal to the river: the northernmost cell is the river (a
prescribed-stage cell) and the 200 cells south of it (1000 m) are the bank aquifer. Dots are the 5 points of the
water-table check. (b) Long section. The aquifer is 40 m thick, its initial water table is at 39.0 m, the same as the
normal stage, and the aquifer of the channel cell has its base 0.5 m lower, so the river penetrates the aquifer. (c)
Close-up near the river. The two shades of blue are the normal depth and the range of the flood rise. The distance x is
measured from the centre of the channel cell (the effective bank), and the computed storage is counted in the cells outside
the edge of the channel cell. (d) The flood wave and the times of the water-table check (dotted lines).

| Item | Value |
|---|---|
| Domain, grid | 1 column × 201 rows, Δx = Δy = 5 m. The northernmost row is the river (`rw = 1`), the 200 rows south of it the banks. Uniform along the river |
| Topography, soil | Banks: surface 40.0 m, soil depth 40 m (base 0 m). Channel cell: bed 38.5 m, soil depth 39 m (base −0.5 m; saturated thickness 39 m = b) |
| Aquifer | Hydraulic conductivity K = 1e-3 m/s (`gw_ksh_mmh = 3600`), specific yield Sy = 0.2. Initial water table 39.0 m (`gw_sat0 = 0.975`; saturated thickness b = 39 m, D = K b/Sy = 0.195 m²/s) |
| Boundaries | The channel cell is a prescribed-stage cell (`&list_bound_stage`, data_gwbank/stage.txt). The south end and the sides are no-flux |
| Flood wave | River stage 39.0 m + s(t), a cosine with rise h0 = 0.5 m and duration τ = 1 day, given as a polyline with a point every 10 minutes. The bank surface is 0.5 m above the peak stage, so the river does not spill |
| Vertical infiltration | Green-Ampt (`gw_psif = 0`, `gw_ksv_mmh = 360000` = 0.1 m/s). Surface water exists only in the channel cell |
| Time step, duration | dt = 15 s (below the lateral-flow stability limit of 18.75 s; comment in the parameter file), 5 days |
| Output | Maps of groundwater storage Hg (bil, float32) every 30 minutes (241 maps), Log.txt |

| Configuration | Parameters → results | Streambed exchange | Solution | Criteria |
|---|---|---|---|---|
| open | `param_open.txt` → result_open | none (`f_gwbed = 0`). The infiltration capacity of the channel cell is 0.1 m/s, so what flows out laterally is refilled from the surface water at the next step | Cooper & Rorabaugh | 1, 2 |
| leak | `param_leak.txt` → result_leak | leakance form (`f_gwbed = 2`). K_b = 1e-4 m/s (360 mm/h), λ = 5e-5 1/s (4.32 1/day), M = K_b/λ = 2 m, a = K/λ = 20 m | Hall & Moench (a = 20 m) | 1, 2 |

The initial water table of the channel cell is at 38.025 m, with the same degree of saturation as the banks, and the cell is
filled from the surface water at the first step (in leak the water table is 0.975 m < M below the bed, so the cell is a
connected stream and is filled without being limited by the infiltration capacity). At this step water of the banks is
drawn into the channel cell (about 0.02 m³ per metre of river; developer.md §157.2). The river is a single cell so that no
surface flow occurs between channel cells (in a three-column strip the Courant number is 6–9 and the slightest difference
diverges; developer.md §157.2).

## Theory

**Linear diffusion.** The rise $`h`$ of the water table of a uniform unconfined aquifer follows the linear diffusion
equation when the change of level is small compared with the saturated thickness $`b`$ (the transmissivity $`T = Kb`$ is
taken as constant).

```math
\frac{\partial h}{\partial t} = D\,\frac{\partial^2 h}{\partial x^2},
\qquad
D = \frac{K\,b}{S_y} = \frac{10^{-3} \times 39}{0.2} = 0.195\ \mathrm{m^2/s}
```

**Flood wave and Duhamel integral.** The response to the rise of the river stage $`s(t)`$ is obtained by superposing the
response $`h_1`$ to a unit step.

```math
s(t) = \frac{h_0}{2}\left(1 - \cos\frac{2\pi t}{\tau}\right)\ \ (0 \le t \le \tau),
\qquad
s(t) = 0\ \ (t > \tau),
\qquad
h(x, t) = \int_0^{t} s'(u)\,h_1(x,\ t - u)\,du
```

**Bank boundary and step responses.** At a bank without resistance (open) the bank level equals the river stage; at a
semipervious bank (leak) the discharge through the bank is proportional to the difference between river and bank levels.
$`a = K/\lambda`$ is the resistance of the bank expressed as a length of aquifer (the streambank leakance of Hall &
Moench). The step response of leak has the same form as the solution for a semi-infinite body with a radiation
boundary[^carslaw59].

```math
\text{open}:\ h(0, t) = s(t),\ \ h_1 = \mathrm{erfc}\,\xi,
\qquad
\text{leak}:\ -T\,\frac{\partial h}{\partial x}\Big|_{x=0} = \frac{T}{a}\,(s - h),\ \ h_1 = \mathrm{erfc}\,\xi - e^{-\xi^2}\,\mathrm{erfcx}(\xi + \beta)
```

Here $`\xi = x/(2\sqrt{Dt})`$, $`\beta = \sqrt{Dt}/a`$ and $`\mathrm{erfcx}(z) = e^{z^2}\,\mathrm{erfc}\,z`$.

**Bank storage.** The storage per metre of river is $`V = S_y \int h\,dx`$. The storage for a unit step has a closed form.

```math
V_1^{\mathrm{open}} = 2\,S_y\sqrt{\frac{Dt}{\pi}},
\qquad
V_1^{\mathrm{leak}} = S_y\,a\left(\mathrm{erfcx}\,\beta - 1 + \frac{2\beta}{\sqrt\pi}\right)
```

At times up to 24 hours the solutions agree with the storage obtained by numerically integrating the water-table profile
to a relative 1e-7, and approach the solution without resistance as $`a \to 0`$ (a check not included in Run.sh;
developer.md §157.2). Cooper & Rorabaugh showed that in a semi-infinite aquifer the storage declines only slowly after the
flood has passed: 14 % of the maximum is still there at 10 times the duration of the flood, and 4 % at 100 times.

**Effective bank.** Water is exchanged by the difference between the head at the centre of the prescribed-stage channel cell
and the head of the bank cell, so the effective bank is at the centre of the channel cell ($`x = 0`$). The computed storage is
the increase of groundwater storage in the bank cells ($`x \ge \Delta y/2`$), so the storage of the solution is likewise
integrated outward from the edge of the channel cell.

```math
V^{\mathrm{an}}(t) = S_y \int_{\Delta y/2}^{\infty} h(x, t)\,dx
```

**Discrete leakance form.** The Darcy discharge of the edge between river and bank is multiplied by the series-resistance
factor $`\lambda d_\perp/(\lambda d_\perp + K)`$, so the conductance between the centre of the channel cell and the centre of
the first bank cell is $`K b/(\Delta y + a)`$ = $`K b`$/25 m (this allocation is specific to ENCflow; models §9).

**Tolerance estimate.** The tolerances (1 % of the maximum of the solution for the storage, 1 % of $`h_0`$ = 0.005 m for the
water table) are set from estimates of the nonlinear effect of the transmissivity, the spatial discretization (the grid
spacing relative to the diffusion length $`\ell`$ of the flood wave), and the time step and stage polyline (0.1 % or less).

```math
\frac{h_0}{2b} = 0.0064,
\qquad
\left(\frac{\Delta y}{\ell}\right)^2 = 0.0030,
\qquad
\ell = \sqrt{\frac{D\,\tau}{2}} = 92\ \mathrm{m}
```

| Symbol | Meaning | Unit |
|---|---|---|
| $`h`$ | Rise of the water table (from the initial 39.0 m) | m |
| $`x`$ | Distance from the centre of the channel cell | m |
| $`K`$, $`S_y`$, $`b`$, $`T`$ | Hydraulic conductivity (1e-3), specific yield (0.2), saturated thickness (39), transmissivity $`Kb`$ | m/s, —, m, m²/s |
| $`D`$ | Diffusivity (0.195) | m²/s |
| $`s`$, $`h_0`$, $`\tau`$ | Rise of the river stage, its amplitude (0.5) and duration (86400) | m, m, s |
| $`h_1`$, $`V_1`$ | Water-table response and storage for a unit step | —, m |
| $`K_b`$, $`\lambda`$, $`M`$ | Bed-layer conductivity (1e-4), leakance (5e-5), $`K_b/\lambda`$ (2) | m/s, 1/s, m |
| $`a`$ | Bank resistance expressed as a length of aquifer, $`K/\lambda`$ (20) | m |
| $`\xi`$, $`\beta`$ | $`x/(2\sqrt{Dt})`$ and $`\sqrt{Dt}/a`$ | — |
| $`V`$ | Bank storage per metre of river | m² (m³/m) |
| $`d_\perp`$ | Grid spacing normal to the interface (5) | m |
| $`\ell`$ | Diffusion length of the flood wave | m |
| $`\Delta y`$ | Grid spacing (5) | m |

## Pass criteria

`Check_gwbank.py` reads the maps of groundwater storage Hg*.bil (float32) at each output listed in FILENUMBER.csv (every
30 minutes) and uses the output at t = 0, Hg0000.bil, as the base. $`h_{g,j}`$ is the groundwater storage of the $`j`$-th
cell from the north end (river = 0).

**1. Bank storage** (open, leak). At every output time $`t_n`$ from 0 to 120 h, the difference between the computed storage
and the solution is within 1 % of the maximum of the solution.

```math
V^{\mathrm{num}}(t_n) = \Delta y \sum_{j=1}^{200} \left(h_{g,j}(t_n) - h_{g,j}(0)\right),
\qquad
\max_n \left\lvert V^{\mathrm{num}}(t_n) - V^{\mathrm{an}}(t_n) \right\rvert \le 0.01\,\max_n V^{\mathrm{an}}(t_n)
```

**2. Water table** (open, leak). At 25 points, $`x`$ = 5, 25, 50, 100, 200 m (the centre of cell $`j = x/\Delta y`$) and
$`t`$ = 6, 12, 24, 48, 120 h, the difference of the water-table rise is within 0.005 m.

```math
h^{\mathrm{num}}(x, t) = \frac{h_{g,j}(t) - h_{g,j}(0)}{S_y},
\qquad
\left\lvert h^{\mathrm{num}}(x, t) - h(x, t) \right\rvert \le 0.005\ \mathrm{m}
```

For reference, the difference when the solution is integrated from the centre of the channel cell, the maximum storage and
its time, and the fraction left at the end (5τ) are printed (not judged). There is no comparison with a reference
(regression).

## Results

![Results: bank storage, storage error, water-table error, profiles of the water-table rise](figs/gwbank.webp)

**Figure 2** (a) Bank storage in time (dots = computed, lines = solution). The dotted lines mark the peak stage (12 h) and
the end of the flood (24 h). (b) Storage error of criterion 1 (solid lines) and the tolerance (grey band). The dotted
lines are for the solution integrated from the centre of the channel cell (info). (c) Water-table error of criterion 2 (the
largest of the 5 points at each time) and the tolerance. (d)(e) Profiles of the water-table rise (dots = computed,
lines = solution). Open diamonds are the rise of the river stage at $`x = 0`$; in leak the water table near the bank stays
below the river stage.

| Configuration | Quantity judged | Computed | Solution | Tolerance | Result |
|---|---|---:|---:|---:|---|
| open | 1. Largest storage error (relative to the maximum of the solution) | +0.186 % (16.5 h) | maximum 8.3667 m²/m | 1 % | pass |
| open | 2. Largest water-table error | −0.0007 m (x = 5 m, 12 h) | — | 0.005 m | pass |
| leak | 1. Largest storage error | +0.596 % (11.0 h) | maximum 7.0679 m²/m | 1 % | pass |
| leak | 2. Largest water-table error | +0.0023 m (x = 5 m, 6 h) | — | 0.005 m | pass |
| open | Maximum storage (info) | 8.3821 m²/m (16.0 h) | 8.3667 m²/m (16.0 h) | — | — |
| leak | Maximum storage (info) | 7.0838 m²/m (17.0 h) | 7.0679 m²/m (17.5 h) | — | — |
| open | Fraction left at 5τ (info) | 20.7 % | 20.6 % | — | — |
| leak | Fraction left at 5τ (info) | 24.3 % | 24.4 % | — | — |

- The storage peaks 4–5.5 hours after the peak stage (12 h) and declines slowly after the flood has passed. With the
  semipervious bank the maximum storage of the solution is 15.5 % smaller, and its time is 1.5 hours later in the solution
  (1 hour in the computation). The flood stage returns within a day, but the groundwater of the banks keeps returning to
  the river for days.
- **The effective bank is at the centre of the channel cell**: when the solution is integrated from the centre of the channel
  cell, the computed storage looks up to 2.8 % (open, 12 h) and 2.4 % (leak, 13.5 h) smaller during the rise. The difference
  is the stage rise entering half the channel cell, $`S_y s(t) \Delta y/2`$, and it disappears when the stage returns. When the
  water table is compared with observations, measure the distance from the centre of the channel cell (the same as "the
  effective coast is at the centre of the sea cell" in [test/gwtide](../../gwtide/en/README.md)).
- **The difference of open is a nonlinear effect**: the computed storage of open stays larger than the solution throughout
  the 5 days (+0.056 % even at 120 h), and the largest difference is 0.20, 0.19 and 0.26 % for Δy = 10, 5 and 2.5 m; it does
  not decrease with a finer grid. With twice the aquifer thickness (b = 78 m) it drops to 0.07 %, so it appears to be the
  nonlinear effect of the transmissivity increasing with the rising water table (the analytical solution is linear; the
  runs with other Δy and b are trial runs not included in Run.sh, developer.md §157.2).
- **The difference of leak is set by the grid spacing**: the largest difference of leak is 1.20, 0.60 and 0.36 % for Δy = 10, 5
  and 2.5 m, decreasing roughly in proportion to Δy (also trial runs). This is the error of the discrete form that connects
  the centre of the channel cell and the centre of the first bank cell by a single conductance with the aquifer Δy and the
  bank resistance a in series; it grows as the grid becomes coarse compared with a.
- In both configurations the water-table error is largest near the bank (x = 5 m). In leak the computation is 0.0023 m
  higher than the solution at 6 h (0.47 of the tolerance), and from 48 h on the error is 0.0001 m or less.
- At the first output (30 minutes) the storage is smaller than the solution by 0.040 % (open) and 0.030 % (leak) of the
  maximum, because bank water was drawn into the channel cell while it was refilled at the first step (the computed storage of
  leak is −0.0008 m²/m).
- Unfavourable points: the storage error of leak is 0.6 of the tolerance, a small margin, and at Δy = 10 m (half of a) it
  exceeds the 1 % tolerance. The grid must be fine enough compared with a.

## Limitations

- **Bank slope and the unsaturated zone**: the river is a vertical wall penetrating the aquifer, and infiltrated water
  enters the saturated zone at once (the unsaturated zone is not solved). Numerical experiments on cross sections have
  shown that a sloping bank widens the infiltrating face and increases the storage, and that including the unsaturated
  zone makes the return peak smaller[^doble12]. Vertical flow below the river (partial penetration) is not represented
  either.
- **Overbank flow**: river water does not go over the banks. Recharge by vertical infiltration of water spread over the
  floodplain is not part of this test (it can be computed with surface flow and Green-Ampt infiltration).
- **Regional groundwater flow**: the initial water table is uniform, and there is no groundwater flow towards the river (a
  gaining river).
- **Intrusion of the river water itself**: a change of the water table travels far into the aquifer, but the river water
  itself enters only near the bank[^welch13]. This test looks only at the water table and the storage. Where the river
  water goes can be traced with a water-quality substance ([water quality](../../../docs/en/users_guide/wq.md); layer 1
  only).
- **Effect on the flood wave**: the river stage is prescribed, so the flattening of the flood wave by the water entering and
  leaving the banks is not computed.
- **The limit form (`f_gwbed = 1`) and rectangular cells**: the limit form is not part of this test (for its behaviour on
  the losing side, see [streambed exchange](../../../docs/en/users_guide/gwflow.md#streambed-exchange-f_gwbed1-2-list_gwflow_bed)
  in the users guide). The $`d_\perp`$ of the leakance form is an approximation for diagonal links in rectangular cells
  ($`\Delta x \ne \Delta y`$) and is not tested.

## How to run

```
make
./Run.sh            # serial (about 1 min or less for the 2 runs)
./Run_MPI.sh 2      # MPI (N ranks, default 2; N ≤ 100 because there are 201 rows)
python3 Fig.py      # draws Figures 1 and 2 in figs/ (python3 Fig.py en draws the English versions in en/figs/)
```

There is no reference; pass or fail is decided by the checks of `Check_gwbank.py` (the exit code of Run.sh). `Run_MPI.sh`
runs the same checks and also compares the maps (Hg*.bil) and Log.txt byte by byte with np = 1
of the same binary (the strip boundaries cross the groundwater flow of the bank storage). CI runs the serial and MPI
(np = 2) versions on every push. `Check_gwbank.py` runs on the CI runners, so it is written with the standard library only.

| File | Contents |
|---|---|
| `make_input.py` | Writes the elevation, soil depth, river mask and the time series of the river stage into data_gwbank/. Called at the start of Run.sh and Run_MPI.sh |
| `param_open.txt`, `param_leak.txt` | Parameters of the configurations open and leak |
| `Run.sh`, `Run_MPI.sh` | Input generation, the 2 runs, checks |
| `Check_gwbank.py` | Pass criteria (items 1, 2); also computes the analytical solutions (Duhamel integral) |
| `Fig.py` | Figures 1 and 2 (computed with the same reading and solutions as the checks) |
| `result_open/`, `result_leak/` | Results (maps such as Hg*.bil, FILENUMBER.csv, Log.txt) |

## Related documents

- [Groundwater models §9](../../../docs/en/users_guide/gwflow_models.md#9-streambed-exchange-f_gwbed--1-2) — equations of
  the leakance form and the streambank leakance of Hall & Moench
- [Groundwater chapter](../../../docs/en/users_guide/gwflow.md#streambed-exchange-f_gwbed1-2-list_gwflow_bed) — `f_gwbed`,
  `gwbed_k_mmh`, `gwbed_leak_1d`
- developer.md §157 (record of this test and the leakance form), §155.1 (the effective coast at the centre of the sea cell)
- [test/gwbed](../../gwbed/en/README.md) (discrete forms of the streambed exchange), [test/gwtide](../../gwtide/en/README.md)
  (periodic response of the same diffusion equation),
  [example river_bank_storage](../../../examples/river_bank_storage/en/README.md) (an example of bank storage)

## References

[^cooper63]: Cooper, H. H., Jr., Rorabaugh, M. I. (1963): Ground-water movements and bank storage due to flood stages in surface streams. U.S. Geological Survey Water-Supply Paper 1536-J, 343–366. https://pubs.usgs.gov/publication/wsp1536J (abstract and introduction (pp. 343–344) checked)
[^hall72]: Hall, F. R., Moench, A. F. (1972): Application of the convolution equation to stream-aquifer relationships. *Water Resources Research*, 8(2), 487–493. (bibliography and abstract checked only)
[^carslaw59]: Carslaw, H. S., Jaeger, J. C. (1959): *Conduction of Heat in Solids*, 2nd ed. Oxford University Press. (the solution for a semi-infinite solid with a radiation boundary; text not checked. The formula was checked by the response of the semipervious bank returning to the solution with no resistance as a → 0, and by the agreement with the storage integrated from the water-table profile)
[^doble12]: Doble, R., Brunner, P., McCallum, J., Cook, P. G. (2012): An analysis of river bank slope and unsaturated flow effects on bank storage. *Ground Water*, 50(1), 77–86. (abstract checked only)
[^welch13]: Welch, C., Cook, P. G., Harrington, G. A., Robinson, N. I. (2013): Propagation of solutes and pressure into aquifers following river stage rise. *Water Resources Research*, 49(9), 5246–5259. (abstract checked only)
