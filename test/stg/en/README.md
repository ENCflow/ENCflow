# test/stg — Conservation of rain on a closed slope with the STG grid (legacy), and stops for unsupported settings

> English mirror of test/stg/README.md. The Japanese file is the master copy.

[日本語](../README.md)

The STG grid (`f_gridsystem = 1`) is a legacy implementation kept for comparison with the ENC grid; as a rule it
does not support new features (frozen; developer.md §7). This case compares the volume of rain that fell on a closed
slope with the volume of rain on the computed cells, to check that the STG continuity equation conserves water. It
also checks that STG stops at initialization for settings it does not support (a domain mask, seawalls, ponds, the
ENC settings file, the channel settings file, the fresh/salt two-layer model, and MPI with 2 or more processes). The
grid is described in the chapter [Shallow water flow computation](../../../docs/en/users_guide/swflow.md).

The volume at the end matches the rain, 2508 m³, within a relative error of 1.2 × 10⁻⁸ (tolerance 10⁻⁵; the size
of the rounding of the float32 output). There is no reference; `Check_stg.py`, `Run.sh` and `Run_MPI.sh` judge
the results.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, long section and where STG stores its variables](figs/setup.webp)

**Figure 1** Setup. (a) Plan. A slope of 40 × 24 cells falls to the east at a gradient of 0.02. The outer ring of
cells (black) is a wall 20 m high, which STG does not compute. The 38 × 22 cells inside the dashed line are the
computed cells. The hatched cells are those that the domain mask of `p_stgmask.txt` leaves out (the 5 × 5 cells in
the south-east corner). The light-blue column is the one that `p_stgwall.txt` makes the seaside (i = 39); a seawall
with a crest of 1.0 m stands on the land cells next to it. The light-blue square on the west side is the pond of
`p_stgpond.txt` (3 × 3 cells). (b) Long section. Every row is the same, and the slope is dry at the start. The rain
enters the computed cells uniformly. (c) Where STG stores its variables. The depth is at the cell centre and the unit
discharges M and N are on the cell sides; the cells are connected in the four directions east, west, north and south.

| Item | Value |
|---|---|
| Domain | 400 m × 240 m (40 × 24 cells, Δx = Δy = 10 m). Rows j are counted from north to south |
| Terrain | A slope falling to the east at 0.02 (elevation 7.6 m to 0.2 m). The outer ring is a wall 20 m high |
| Boundaries | All edges closed (default). The wall ring makes a closed basin |
| Initial state | Dry (h = 0) |
| Rain | 60 mm/h, constant throughout, uniform over all cells |
| Computation | [Dynamic wave](../../../docs/en/users_guide/shallow_water.md) (`f_govequation = 0`), roughness n = 0.03, dt = 0.5 s |
| Run time | 1800 s (30 min); judged on the last output |
| Output | Depth H as text and as float32 bil (`f_output_mode = 3`), at t = 0 and 1800 s |

`make_init.py` writes the input and the parameter files. The configurations are:

| Configuration | Difference | Items judged |
|---|---|---|
| `p_stg.txt` (`./Run.sh`) | no domain mask | 1–5 |
| `p_stgmask.txt` (`./Run.sh`) | domain mask (`f_masktype = 1`) leaving out the 5 × 5 cells in the south-east corner | 6 |
| `p_stgwall.txt` (`./Run.sh`) | seawall: the east column of computed cells (i = 39) is the seaside (`fn_seaside`), with a uniform crest of 1.0 m (`seawall0`) | 6 |
| `p_stgpond.txt` (`./Run.sh`) | pond: a pond capacity of 0.05 m (`fn_rscap`) on 3 × 3 cells on the west side (i = 4–6, j = 17–19) | 6 |
| `p_stgenc.txt` (`./Run.sh`) | ENC settings: `fn_enc = '-'` with the non-hydrostatic correction (`f_nonhydrostatic = 1`) in `&list_enc` | 6 |
| `p_stgchan.txt` (`./Run.sh`) | channel settings: `fn_channel = '-'` with the cross-section shape (`p_sect_m = 1.0`) in `&list_channel` | 6 |
| `p_stgsalt.txt` (`./Run.sh`) | fresh/salt two-layer model: `fn_salt = '-'` with only the surface salt layer (`f_salt_gw = 0`) in `&list_salt` | 6 |
| `p_stg.txt` (`./Run_MPI.sh N`, N ≥ 2) | MPI with 2 or more processes | 7 |
| all seven (`./Run_MPI.sh 1`) | MPI with one process | 1–6, 8 |

## Theory

**The continuity equation is in conservative form.** STG updates the depth with the inflows and outflows through the
four sides of a cell and the rain only (the building-occupancy factor is 1 in this case and is left out).

```math
h_{i,j}^{n+1} = h_{i,j}^{n}
- \frac{\Delta t}{\Delta x}\left(M_{i,j} - M_{i-1,j}\right)
- \frac{\Delta t}{\Delta y}\left(N_{i,j} - N_{i,j-1}\right)
+ r\,\Delta t
```

$`M_{i,j}`$ is the discharge through the side between cell $`(i,j)`$ and its east neighbour, and $`N_{i,j}`$ that
through the side to its south neighbour; the two neighbouring cells use the same value. When the outflow would exceed
the water in a cell, the discharges on its sides are reduced before the depth is updated. The reduced values are also
shared by the cells on both sides, so the cancellation in the sum below still holds.

**Sum of the volume.** Summed over the set $`C`$ of computed cells (i = 2–39, j = 2–23), the discharge of every
inner side appears twice with opposite signs and cancels, and only the sides on the border of $`C`$ remain. They face
the dry wall 20 m high, and their discharge is 0. Only the rain remains, so the volume grows in proportion to time.

```math
V(t) = \Delta x\,\Delta y \sum_{(i,j)\in C} h_{i,j}(t) = r\,t\,\Delta x\,\Delta y\,(n_x-2)(n_y-2)
```

In this case the rain of 30 minutes is 0.03 m deep and there are 38 × 22 = 836 computed cells (83600 m²), so
$`V_{\mathrm{rain}} = 2508`$ m³. STG does not compute the outer ring, so no rain enters there (with rain on all 960
cells, the volume would be 2880 m³).

**How exact the conservation should be.** The cancellation in the sum is exact in the equations; only floating-point
rounding remains. The check reads the depths from the float32 bil, so the rounding of the output (relative
$`2^{-24} \approx 6 \times 10^{-8}`$) sets the size of the error. Losing the rain of one cell would give a relative
error of $`1/836 \approx 1.2 \times 10^{-3}`$, so the tolerance $`10^{-5}`$ is less than 1/100 of that.

**Settings that stop.** STG decides where to compute from the land cells of the sea mask (`fn_sw`) and never reads the
domain mask. It would compute outside the mask, so it stops at initialization if there is even one cell outside the
domain. Seawalls and ponds are features of the ENC grid: the STG momentum equations do not see the crest of a seawall,
and STG has no pond storage (taking surface water in up to the pond capacity). Without the stop, the result is the
same as without the seawall or the pond (in this case the depth output is identical to that of `p_stg.txt`;
developer.md §7.2). The ENC settings (`&list_enc` of `fn_enc`) are read only by the initialization of the ENC grid, so
with STG the non-hydrostatic correction and the other settings written there have no effect (again the output is
identical to that of `p_stg.txt`; developer.md §7.3). The channel settings (`fn_channel`) are also a feature of the
ENC grid: the STG computation reads none of the levee, the channel width, the cross-section shape, the breach or the
channel advection term (with only the cross-section shape given, the output is identical to that of `p_stg.txt`;
developer.md §7.5). The step that carries the surface salt layer of the fresh/salt two-layer model (`fn_salt`) with
the flow exists only in the flow computation of the ENC grid, not in STG (without the stop, the run crashed in the
first step of the gravity current of the surface salt layer; developer.md §7.6). STG also does not exchange halos at
the boundaries of the MPI bands, so with 2 or more processes water is lost there (without the stop, the volume of
this case drops by 24 % and 43 % with np = 2 and 4; developer.md §7). Following the freeze policy, none of these is
supported; each stops at initialization with a message.

| Symbol | Meaning | Unit |
|---|---|---|
| $`h_{i,j}`$ | depth of cell (i, j) | m |
| $`M_{i,j}`$, $`N_{i,j}`$ | unit discharges on the east and south sides | m²/s |
| $`r`$ | rain intensity (60 mm/h) | m/s |
| $`\Delta x`$, $`\Delta y`$ | grid spacing (10) | m |
| $`\Delta t`$ | time step (0.5) | s |
| $`n_x`$, $`n_y`$ | number of cells (40, 24) | — |
| $`C`$ | set of computed cells (836, all but the outer ring) | — |
| $`V`$ | volume of water in the computed cells | m³ |
| $`V_{\mathrm{rain}}`$ | volume of rain on the computed cells (2508) | m³ |

## Pass criteria

`Check_stg.py` reads the depths $`h_{i,j}`$ as float32 from the last regular output (the last `H????.bil` numbered
below 9000) and judges items 1–5. `Run.sh` and `Run_MPI.sh` judge items 6–8. There is no comparison with a reference.

**1. The last output is at the end time.** The time $`t_{\mathrm{last}}`$ of that output in `FILENUMBER.csv`:

```math
\left| t_{\mathrm{last}} - 1800 \right| < 10^{-6}\ \mathrm{s}
```

**2. The volume of the computed cells matches the rain.** $`V`$ is the sum of the bil depths times
$`\Delta x\,\Delta y`$.

```math
\frac{\left| V - V_{\mathrm{rain}} \right|}{V_{\mathrm{rain}}} \le 10^{-5},
\qquad
V_{\mathrm{rain}} = \frac{60}{1000 \times 3600} \times 1800 \times 10^2 \times 38 \times 22
```

**3, 4. The outer ring is dry, and the depths are finite and non-negative.** Every depth on the outer ring is exactly
0, and every depth is finite and at least 0.

```math
h_{i,j} = 0 \quad ((i,j) \notin C),
\qquad
0 \le h_{i,j} < \infty
```

**5. The water collects on the low east side.** The mean depth over the computed rows of the east column (i = 39) and
of the west column (i = 2) are compared. This is a rough check that the water flows.

```math
\frac{1}{22}\sum_{j=2}^{23} h_{39,j} > \frac{1}{22}\sum_{j=2}^{23} h_{2,j}
```

**6. Unsupported settings stop the run** (`Run.sh`, `p_stgmask.txt`, `p_stgwall.txt`, `p_stgpond.txt`, `p_stgenc.txt`,
`p_stgchan.txt`, `p_stgsalt.txt`). For each of the six configurations, `encflow` must end with a non-zero exit code,
and the screen output of that configuration (`Screen_stgmask.log` and so on) must contain a line with the reason for the stop
(`list_geoinfo: a domain mask`, `list_geoinfo: seawalls`, `list_geoinfo: ponds`, `list_sysparam: ENC settings`,
`list_channel: the channel hydraulics model`, `list_salt: the two-layer fresh/salt model`) followed by
`not supported with STG`. A run that reaches the end fails.

**7. Two or more processes stop the run** (`./Run_MPI.sh N`, N ≥ 2, `p_stg.txt`). The run must end with a non-zero
exit code, and `Screen_stg.log` must contain `runs with one MPI process only`.

**8. MPI with one process is byte-identical to the serial run** (`./Run_MPI.sh 1`). In addition to items 1–6,
`result_stg/Log.txt` must be identical under `cmp` to the serial `result_serial/Log_stg.txt` (left by `Run.sh`).
Without a serial result, this item is skipped.

## Results

![Results: depth along x, water at the east wall, relative error of the volume](figs/result.webp)

**Figure 2** Results at the end (t = 1800 s). (a) Mean depth of each column of computed cells (log scale). The water
flows east and collects in the east column. (b) Section in front of the east wall (middle row). (c) Relative error of
item 2. The dashed line is the tolerance; for scale, the error from losing the rain of one cell and the size of
float32 rounding are shown too.

The table gives the values of `./Run.sh` (serial).

| Item | Value | Verdict |
|---|---|---|
| 1. Last output | `H0001.bil`, t = 1800 s | pass |
| 2. Volume | 2508.000029 m³ (rain 2508.000000 m³), relative error 1.18 × 10⁻⁸ | pass |
| 3. Outer ring | largest depth 0 m | pass |
| 4. Depth | smallest 0 m, all finite | pass |
| 5. East and west | east column 0.4444 m > west column 0.0021 m | pass |
| 6. Domain mask, seawall, pond, ENC settings, channel settings, fresh/salt two-layer model | all six stop at initialization | pass |

- The relative error of the volume, 1.18 × 10⁻⁸, is below the size of float32 rounding (6 × 10⁻⁸) and 3 orders of
  magnitude below the tolerance.
- S in `Log.txt` (the mean depth over all 960 cells) grows in proportion to time: 0.0087, 0.0174 and 0.0261 m at
  600, 1200 and 1800 s. These are 836/960 of the values with rain on all cells, 0.0100, 0.0200 and 0.0300 m, which
  also shows that no rain enters the outer ring.
- The depth on the high west side thins to 0.0021 m, and a pond with a water level of 0.644 m forms in front of the
  east wall (depth 0.4444 m in the east column).
- The problem is uniform in y, so every row has the same depths (the difference between rows is 0). The rows next to
  the north and south walls have the same values as the inner rows.
- The six configurations that stop do so at initialization with these messages:
  - domain mask: `list_geoinfo: a domain mask with cells outside the domain (f_masktype > 0) is not supported with
    STG (f_gridsystem=1)`
  - seawall: `list_geoinfo: seawalls (fn_seawall / seawall0) are not supported with STG (f_gridsystem=1)`
  - pond: `list_geoinfo: ponds (fn_rscap) are not supported with STG (f_gridsystem=1)`
  - ENC settings: `list_sysparam: ENC settings (fn_enc / &list_enc) are not supported with STG (f_gridsystem=1);
    remove fn_enc to run STG`
  - channel settings: `list_channel: the channel hydraulics model (fn_channel) is not supported with STG
    (f_gridsystem=1); remove fn_channel to run STG`
  - fresh/salt two-layer model: `list_salt: the two-layer fresh/salt model (fn_salt) is not supported with STG
    (f_gridsystem=1); remove fn_salt to run STG`

## Limitations

- Only the conservation of the continuity equation and the stops are checked. The accuracy of the STG momentum
  equations (advection, friction, the 4-stage Runge–Kutta) is not tested. This is the only case that uses STG, and
  no case compares the flow of STG with that of the ENC grid.
- The conservation is checked only for a closed basin with uniform rain. Boundaries with inflow or outflow cannot be
  used with STG.
- The other unsupported settings (restart, edge boundary conditions, prescribed water-level cells, segment inflow,
  internal structures) also stop at initialization, but this case does not check them.
- The channel settings are checked with a configuration that gives only the cross-section shape. Whether the run
  stops depends only on whether `fn_channel` is given, so a levee, a channel width, a breach or the channel advection
  term stops it with the same message (these configurations are not run; an error in the settings, for example
  `fn_width` without `fn_rw`, is stopped earlier by the reading of the geographic information with another message).
- The accuracy of rainfall runoff is checked with the ENC grid in [test/vshaped](../../vshaped/en/README.md).

## How to run

```
make
./Run.sh            # serial (with pass/fail; about 1 s)
./Run_MPI.sh 2      # MPI (N processes, default 2); 2 or more checks the stop, 1 also checks the match with serial
python3 Fig.py      # draws Figures 1 and 2 in figs/ (python3 Fig.py en draws the English ones in en/figs/)
```

There is no comparison with a reference. `Check_stg.py`, `Run.sh` and `Run_MPI.sh` decide pass or fail.

| File | Contents |
|---|---|
| `make_init.py` | writes the terrain, the domain mask, the seaside and the pond (`d_stg/`) and the seven parameter files (`p_stg*.txt`); its constants pair with `Check_stg.py` |
| `Run.sh`, `Run_MPI.sh` | input generation, runs, checks (items 6–8) |
| `Check_stg.py` | checks (items 1–5) |
| `Fig.py` | Figures 1 and 2; reads the constants from `make_init.py` |
| `result_stg/` | results; the checks use `H0001.bil` and `FILENUMBER.csv` |
| `result_serial/Log_stg.txt` | copy of the serial `Log.txt` (compared in item 8) |
| `Screen_stg*.log` | screen output of each configuration (searched for the messages of items 6 and 7) |

## Related documents

- [Shallow water flow computation](../../../docs/en/users_guide/swflow.md) — the ENC and STG grids, `f_gridsystem`, the ENC settings (`fn_enc`)
- [Eight and four neighbours](../../../docs/en/users_guide/connectivity.md) — properties of a grid connected in four directions only
- [The shallow water equations and the dynamic, diffusion and kinematic waves](../../../docs/en/users_guide/shallow_water.md) — the dynamic wave (`f_govequation = 0`)
- [Geographic information](../../../docs/en/users_guide/geoinfo.md) — how to give a domain mask, ponds and seawalls
- [Channels](../../../docs/en/users_guide/channel.md) — the channel settings (`fn_channel`), a feature of the ENC grid only
- [Fresh and salt water layers](../../../docs/en/users_guide/salt.md) — the fresh/salt two-layer model (`fn_salt`), a feature of the ENC grid only
- developer.md §7 (the freeze policy of STG, and why a domain mask and 2 or more processes stop; §7.2 covers seawalls
  and ponds, §7.3 the ENC settings, §7.5 the channel settings, §7.6 the fresh/salt two-layer model) and §15 (STG does
  not support edge boundary conditions)
- [test/vshaped](../../vshaped/en/README.md), [test/wave](../../wave/en/README.md)
