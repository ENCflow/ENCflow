# test/tide — drainage and inflow at a tide boundary, equivalence of the defaults and of the ways to give maps

> English mirror of test/tide/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This is the smallest case of the tide boundary, which imposes a tide level on the cells of the sea mask
([Tide level and sea surface](../../../docs/en/users_guide/tide.md)). The west column of a flat land is the sea, and the tide
rises from 0 to 2 m. The computation of both directions, land water flowing out to the sea and sea water flowing into
the land, is compared with the reference. The case also checks that an empty `&list_tide` (the defaults) agrees with
the explicit defaults, that a configuration giving the same tide as a list of map files (`titype = 4`) agrees, and that
three ways of writing the interval of the list agree. It also checks that a configuration giving the same tide as one
map times a factor time series (`titype = 3`) is identical byte for byte in every file, and that a map whose values vary
in space, times the factor, is placed on the sea cells in the right orientation.

The mean land depth S falls from 0.500 m to 0.376 m at 90 s in the 10-second output and is 1.419 m at 240 s. At 240 s
the land surface is up to 0.54 m above the 2 m tide (a bore reflected at the east wall; see Results). There is no
comparison with an analytical solution.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, longitudinal section, the imposed tide](figs/setup.webp)

**Figure 1** Setup. (a) Plan. The west column (the 21 cells of the sea mask `sw.txt`) of a flat land 210 m square is
the sea, and walls surround all four sides. (b) Longitudinal section. A sea cell is an apparent water column (of
thickness `hsea0`) whose surface is the tide level η. At t = 0, η = 0 m, the surface of the sea cell is below the
initial land surface of 1.5 m, and the land water flows out to the sea. The dashed lines show the sea cell at
η = 2 m. (c) The tide imposed on the sea cells. Configuration 1 gives the polyline of `tival` as steps every 6 s,
configuration 3 as three maps 1 minute apart, and configuration 4 as a uniform 2 m map times a factor rising from 0 to 1
(× marks the factor points × 2 m); all three give the same tide. The band of configuration 5 is the range of its map,
from 1.8 m at the north end to 2.2 m at the south end of the sea column, times the same factor. Configuration 2 is the
default fixed level of 0 m.

| Item | Value |
|---|---|
| Domain and grid | 210 m × 210 m, 21 × 21 cells (Δx = Δy = 10 m) |
| Terrain and roughness | uniform land ground z = 1 m, Manning n = 0.02 |
| Sea | the west column (x < 10 m). `f_masktype = 2` builds the domain mask from the sea mask (`sw.txt`) |
| Boundaries | walls on all four sides. Water enters and leaves only across the boundary between sea and land (210 m long) |
| Initial | land depth 0.5 m (surface 1.5 m), velocity 0 |
| Tide (configuration 1) | `titype = 2`. Points of `tival` (0 min, 0 m), (2 min, 2 m), (4 min, 2 m), update interval `dt_tiupdate = 0.1` min |
| Sea cells | apparent water-column thickness `hsea0 = 1` m |
| Time | Δt = 0.2 s, 240 s. `Log.txt` every 10 s, maps of depth H and water level E every 60 s |
| S | the mean depth of `Log.txt`: the mean over the 420 land cells, sea cells excluded |

There are eight configurations. The numbers of the criteria refer to the items of Pass criteria.

| Configuration | File | How the tide is given | Criteria |
|---|---|---|---|
| 1 | `param.txt` | `titype = 2` (uniform time series `tival`) | 1 |
| 2 | `param_min.txt` | empty `&list_tide` (defaults = fixed level 0 m, `hsea0 = 1` m) | 2 |
| 2' | `param_minx.txt` | explicit defaults (`titype = 1`, `ti0 = 0`, `hsea0 = 1`) | 2 |
| 3 | `param_map.txt` | `titype = 4` (a list of three uniform maps 0, 1, 2 m, `data_map/timaplist.txt`), `dt_timaplist = 1` (min) | 3, 4 |
| 3' | `param_mapc.txt` | as configuration 3, with the interval as a string without a unit, `dt_timaplist_c = '1'` (min) | 3 |
| 3'' | `param_maps.txt` | as configuration 3, with the interval as a string with a unit, `dt_timaplist_c = '60s'` | 3 |
| 4 | `param_fac.txt` | `titype = 3` (uniform 2 m map `data_map/t2.txt` × factor time series `tival` with the points (0 min, 0), (2 min, 1), (4 min, 1)) | 5 |
| 5 | `param_facv.txt` | `titype = 3` (map `data_map/tv.txt` whose sea column rises from 1.80 m in the north to 2.20 m in the south in steps of 0.02 m × the factor of configuration 4) | 6 |

Configuration 2 guarantees the simplest use, "writing `&list_tide` alone makes a sea at a fixed level of 0 m" (a
drainage outlet at low tide, the outlet of a catchment to the sea) (developer.md §67).

## Theory

**Tide time series and the update interval.** The points $`(t_k, \eta_k)`$ of `tival` are interpolated linearly, and
the end values are held outside their range. The tide of the sea cells is updated at the start of a step every $`T_u`$
and keeps its value until the next update (the phase is set by the step number).

```math
\eta(t) = \eta_k + \frac{t - t_k}{t_{k+1} - t_k}\,(\eta_{k+1} - \eta_k)\quad (t_k \le t < t_{k+1}),
\qquad
\eta_{\mathrm{sea}}(t) = \eta\!\left(T_u \left\lfloor t / T_u \right\rfloor\right),
\qquad
T_u = \max\!\left(\mathrm{nint}\!\left(\frac{60\,\Delta t_{\mathrm{ti}}}{\Delta t}\right),\ 1\right)\Delta t
```

In this case $`T_u = 30 \times 0.2 = 6`$ s, and the tide rises in 20 steps of 0.1 m over 0–120 s and stays at 2 m
afterwards (Figure 1 (c)).

**A list of map files.** `titype = 4` places the $`i`$-th map $`\eta^{(i)}`$ of the list at time
$`(i - 1)\,\Delta t_m`$ and interpolates linearly between two neighbouring maps. After the last map, that map is held.

```math
\eta(t) = (1 - f)\,\eta^{(i)} + f\,\eta^{(i+1)},
\qquad
f = \frac{t - (i - 1)\,\Delta t_m}{\Delta t_m}
\quad \bigl((i - 1)\,\Delta t_m \le t < i\,\Delta t_m\bigr)
```

Three uniform maps of 0, 1 and 2 m placed $`\Delta t_m = 1`$ minute apart give the same tide as the polyline of
configuration 1. The interval is given as the number `dt_timaplist` (min) or as the string `dt_timaplist_c`, and a
number in the string without a unit is read as minutes (developer.md §88.5).

**One map times a factor.** `titype = 3` multiplies a map $`\eta_{\mathrm{map}}(i, j)`$ by the polyline of factors
$`\phi(t)`$ given by `tival` (interpolated and held outside its range like the tide time series). The update interval
and phase are also the same.

```math
\eta(i, j, t) = \eta_{\mathrm{map}}(i, j)\, \phi(t)
```

The factor points of configuration 4 are the tide points of configuration 1 divided by 2 (0, 1, 1), and its map is a
uniform 2 m. Configuration 1 multiplies the interpolation weight $`(t - t_k)/(t_{k+1} - t_k)`$ by 2 m; configuration 4
multiplies the same weight by 1 and then by 2 m. Multiplying by 2 involves no rounding even in floating point, so the
tide of the sea cells has the same bits as in configuration 1 and the whole computation agrees. The map of
configuration 5 rises along the sea column (the west edge) from 1.80 m in the north to 2.20 m in the south in steps of
0.02 m (mean 2.0 m), and the other columns are 0. The tide is placed on the sea-mask cells only, so the values of the
land cells are not used.

**How a sea cell is represented.** The flow in a sea-mask cell is not solved; at every update of the tide its ground
level and depth are replaced by the following values.

```math
z_s = \eta_{\mathrm{sea}} - h_{\mathrm{sea0}},
\qquad
h_s = h_{\mathrm{sea0}},
\qquad
z_s + h_s = \eta_{\mathrm{sea}}
```

The discharge of the edges between sea and land is computed from the difference of the water surfaces by the usual
momentum equation. $`h_{\mathrm{sea0}}`$ is not the real depth of the sea but an apparent water column that supplies the
depth when water flows from the sea to the land. This treatment is a simplification specific to ENCflow
([Tide level and sea surface](../../../docs/en/users_guide/tide.md), developer.md §23).

**Change of the land storage.** Since all four sides are walls, the land water volume changes only by the discharge
across the boundary between sea and land. $`q`$ is the unit discharge across the boundary (positive towards the land).

```math
\frac{dS}{dt} = \frac{W}{A}\,q,
\qquad
A = 420 \times (10\ \mathrm{m})^2 = 42\,000\ \mathrm{m^2},
\qquad
W = 210\ \mathrm{m}
```

While the tide is below the land surface next to the boundary, $`q < 0`$ (drainage) and S decreases; once the tide is
above it, $`q > 0`$ (inflow) and S increases.

**Reflection of a bore.** Sea water enters the land, made shallow by the drainage, as a bore and reflects at the east
wall. The reflected bore travels west; behind it (to the east) the water stops and the depth rises from $`h_1`$ to
$`h_2`$. Conserving mass and momentum across the bore, its speed $`c`$ (westward) and the velocity $`u_1`$ in front of
it (eastward) satisfy the following relations[^stoker57].

```math
c\,(h_2 - h_1) = u_1 h_1,
\qquad
u_1 = (h_2 - h_1)\sqrt{\frac{g\,(h_1 + h_2)}{2\,h_1 h_2}}
```

The surface of the stopped water is above the tide level, and the inflow to the land continues until the bore
reaches the sea. These relations explain how to read the results and are not used in the criteria.

| Symbol | Meaning | Unit |
|---|---|---|
| $`\eta(t)`$, $`\eta_{\mathrm{sea}}(t)`$ | the interpolated tide and the tide placed on the sea cells | m |
| $`t_k`$, $`\eta_k`$ | time and level of a point of `tival` | s, m |
| $`\Delta t`$ | time step (0.2) | s |
| $`\Delta t_{\mathrm{ti}}`$ | update interval of the tide `dt_tiupdate` (0.1) | min |
| $`T_u`$ | interval of the updates (6) | s |
| $`\eta^{(i)}`$, $`\Delta t_m`$ | the $`i`$-th map of the list and the interval of the maps (1 min) | m, s |
| $`\eta_{\mathrm{map}}(i, j)`$, $`\phi(t)`$ | the map of `titype = 3` and the polyline of factors of `tival` | m, — |
| $`f`$ | interpolation weight | — |
| $`h_{\mathrm{sea0}}`$ | apparent water-column thickness of the sea cells `hsea0` (1) | m |
| $`z_s`$, $`h_s`$ | ground level and depth of a sea cell | m |
| $`S`$ | mean land depth (S of `Log.txt`) | m |
| $`A`$, $`W`$ | land area and length of the boundary between sea and land | m², m |
| $`q`$ | unit discharge across the boundary (positive towards the land) | m²/s |
| $`h_1`$, $`u_1`$ | depth and velocity in front of (west of) the reflected bore | m, m/s |
| $`h_2`$ | depth behind (east of) the reflected bore (velocity 0) | m |
| $`c`$ | speed of the bore (westward) | m/s |
| $`g`$ | gravitational acceleration (9.8) | m/s² |

## Pass criteria

`Run.sh` applies six criteria; when all hold it prints `=== tide verification PASS ===` and the case passes.

**1. Configuration 1 agrees with the reference** (`../Scripts/Run_case.sh`, `Compare_ref.sh`). Each number of
`result/Log.txt` is compared with the number at the same position in `reference/Log.txt`. All columns are compared,
including column 4 (Runge). $`a`$ is the computed value, $`b`$ the reference value and $`q`$ the last printed digit of
that number ($`10^{-14}`$ m for S, $`10^{-4}`$ m for h_max, and so on). The case passes when every number satisfies the
following (agreement in every printed digit) and the non-numeric items such as the time and the numbers of rows and
columns agree (`ULP=0`).

```math
\mathrm{round}\!\left(\frac{|a - b|}{q}\right) = 0
```

When `param.txt` differs from `reference/param.txt`, the comparison stops as impossible.

**2. The empty input of the defaults agrees with the explicit defaults** (configurations 2 and 2').
`diff -r -x 'param_*.txt' result_min result_minx` finds no difference (`Log.txt` and all output maps are identical
byte for byte), and the screen output of configuration 2, `Screen_min.log`, shows `titype = 1 (default`.

**3. The three ways of writing the interval agree** (configurations 3, 3' and 3''). The three screen outputs show
`tide: dt_timaplist = 1.00000 min`, and `result_mapc` and `result_maps` are identical byte for byte to `result_map`
(`diff -r`, excluding the copies of the parameters).

**4. The map list gives the same tide as configuration 1** (configuration 3). In every row $`k`$ after the header of
`result/Log.txt` and `result_map/Log.txt`, S ($`S_1`$, $`S_3`$) satisfies the following, and the number of rows
$`N`$ is at least 20.

```math
\left| S_3(t_k) - S_1(t_k) \right| \le 10^{-9}\,\left| S_3(t_k) \right|
```

**5. One map times a factor gives the same tide as configuration 1** (configuration 4).
`diff -r -x 'param*.txt' result result_fac` shows no difference (`Log.txt` and all output maps are identical byte for
byte).

**6. A map whose values vary in space is placed on the sea cells** (configuration 5, `Check_tide.py`). In the map of the
water level E of output number $`k`$ (step $`n_k`$), all 21 sea-mask cells $`c`$ satisfy the following, and there are at
least 5 outputs. $`n_u = 30`$ is the number of steps between tide updates and $`\Delta t`$ the time step; the argument of
$`\phi`$ is the time of the last update.

```math
\left| E_k(c) - \eta_{\mathrm{map}}(c)\, \phi\bigl((n_k - \mathrm{mod}(n_k, n_u))\,\Delta t\bigr) \right| \le 5 \times 10^{-5}\ \mathrm{m}
```

The tolerance is half the last printed digit of E (4 decimals). The map rises from north to south and is 0 outside the
sea column, so a map read upside down, mirrored east–west, or with rows and columns swapped fails at every output with a
nonzero factor.

`Run_MPI.sh N` computes configuration 1 on N ranks (default 2) and compares it with the serial reference under the
same conditions as criterion 1. It also computes configurations 3, 4 and 5, which use map files, on N ranks and applies
criteria 4–6 against configuration 1 on the same N ranks. This checks in parallel the procedure in which every rank
reads the whole map and cuts out its own band.

## Results

![Results: time series of the mean land surface and the tide, difference of configurations 3 and 4 from configuration 1](figs/storage.webp)

**Figure 2** (a) Mean land surface z + S (S plus 1 m, since z = 1 m) and the tide level. The points of configurations 3
and 4 lie on the line of configuration 1. S of configuration 5 stays within 0.01 m of configuration 1 until 160 s and
runs above it afterwards. Configuration 2 (fixed level 0 m) only drains. (b) Relative difference of S of configurations
3 and 4 from configuration 1. The grey band is the tolerance of criterion 4.

![Results: maps of the water level and the profile averaged over y](figs/map.webp)

**Figure 3** Water level e = z + h of configuration 1. (a)–(d) Maps every 60 s. (e) Profile averaged over y. The light
band is the minimum to maximum over y, and ◆ is the water level of the sea cell (the imposed tide).

| Criterion | Compared | Result | Tolerance | Verdict |
|---|---|---|---|---|
| 1 | `Log.txt` of configuration 1 and the reference | all numbers agree (difference 0) | agreement in every printed digit | pass |
| 2 | `result_min` and `result_minx` | all files identical byte for byte, the default is shown | identical | pass |
| 3 | `result_mapc`, `result_maps` and `result_map` | all files identical byte for byte, the interval shown three times | identical | pass |
| 4 | S of configurations 3 and 1 | difference 0 in all 25 rows | relative $`10^{-9}`$ | pass |
| 5 | `result_fac` and `result` | all files identical byte for byte | identical | pass |
| 6 | E of the sea cells of configuration 5 and map × factor | difference 0 in the 21 cells of 5 outputs | $`5 \times 10^{-5}`$ m | pass |

| Quantity | Configurations 1, 3 and 4 | Configuration 2 | Configuration 5 |
|---|---|---|---|
| S(0) | 0.500 m | 0.500 m | 0.500 m |
| minimum of S (output every 10 s) | 0.376 m (90 s) | keeps decreasing until 240 s | 0.378 m (90 s) |
| S(240 s) | 1.419 m | 0.224 m | 1.451 m |
| land surface at 240 s | 2.03–2.54 m (mean 2.42 m) | 1.04–1.25 m (mean 1.22 m) | 1.81–2.62 m (mean 2.45 m) |

- **From drainage to inflow.** While the tide is below the land surface, the land water flows out to the sea and S
  decreases. In the 10-second output S is smallest at 90 s (tide 1.5 m); afterwards water enters from the sea and S
  increases. The surface of the column next to the boundary is 1.10 m at 60 s, and during the drainage the surface is
  lower towards the sea (Figure 3 (a), (e)).
- **The bore and its reflection.** At 120 s the inflow front is at x = 65–75 m, and the land east of it has drained to
  a depth of 0.36 m.
  - The front travels east as a bore and reaches the east wall at 170–180 s (h_max of `Log.txt` rises from 1.10 m to
    1.59 m).
  - The reflected bore travels back west and is at x = 25–35 m at 240 s. The surface behind it is 2.37–2.53 m on the
    average over y, up to 0.54 m above the tide.
  - With the depth in front of the bore $`h_1 = 1.04`$ m (x = 15 m) and behind it $`h_2 = 1.45`$ m (mean over
    x ≥ 65 m), the relations of Theory give $`u_1 h_1 = 1.23`$ m²/s. The inflow from the increase of S over the last
    10 s is 1.41 m²/s, of the same size.
  - The computation ends at 240 s, before the bore reaches the sea, and the land surface settling to the tide level is
    not checked.
- **Uniformity in y.** The deviation of the land water level from its average over y is at most 0.055 m at 240 s (the
  rows next to the north and south walls) and at most 0.02 m in the other rows.
- **A two-cell zigzag.** Behind the reflected bore the surface keeps a zigzag with a period of two cells in x
  (amplitude about 0.08 m on the average over y) (Figure 3 (e)). This test does not judge it.
- **Configurations 3 and 4.** In this run the computation with the map list (configuration 3) is identical byte for
  byte to configuration 1 in `Log.txt` and all output maps. The tolerance of criterion 4 (relative $`10^{-9}`$) leaves
  room for the last digit to change through a different order of the interpolation arithmetic. One map times a factor
  (configuration 4) differs from configuration 1 only by a multiplication by 2 (see Theory), so it is judged by byte
  identity without a tolerance.
- **Configuration 5.** E of the sea cells agrees with map × factor in every printed digit at all 5 outputs, and the
  order from 1.80 m in the north to 2.20 m in the south is kept (Figure 4 (a)).
  - The land surface at 240 s is 1.81–2.62 m (mean 2.45 m). It differs from configuration 1 by −0.46 to +0.45 m in the
    5 columns next to the sea (x = 10–60 m) and by at most 0.21 m further east (Figure 4 (c)).
  - The mean tide of the sea column is 2.0 m, as in configuration 1, but S at 240 s is 1.451 m, 0.032 m larger. The
    inflow discharge is not proportional to the difference of levels, so the same mean tide does not give the same total
    inflow.
  - Whether this flow (the alongshore flow and the pattern of the inflow) is right is not judged.

![Results: water level of the sea cells of configuration 5 and map × factor, the water level at 240 s and its difference from configuration 1](figs/timap.webp)

**Figure 4** Configuration 5 (a map whose values vary in space × the factor). (a) North–south profile of the water level
E of the sea cells (points) and map × factor (lines). The factor is 0.5 at 60 s and 1 from 120 s, so the points of
120, 180 and 240 s overlap. (b) Water level e at 240 s. (c) Difference of the water level from configuration 1 at
240 s. The dotted line is the boundary between sea and land.

## Limitations

- There is no comparison with an analytical solution. Criterion 1 is the agreement with the reference; it detects
  changes of the computation but does not check that the inflow discharge is right. The discharge from the sea to the
  land depends on the apparent water-column thickness `hsea0` (how to check the sensitivity is in
  [Tide level and sea surface](../../../docs/en/users_guide/tide.md)). This test uses `hsea0 = 1` m only.
- A tide that varies in space is checked by configuration 5 alone (a difference of 0.4 m along the coast, `titype = 3`),
  and only the values placed on the sea cells and their orientation are checked. Whether the alongshore flow and the
  pattern of the inflow that this tide causes are right is not checked. The map list (`titype = 4`) uses uniform maps
  only (reading a map and cutting out the bands is the same procedure as for `titype = 3`).
- The difference between the steps of the update interval (6 s) and an update at every step is not compared. The
  caution for water bodies with a short natural period is in [Tide level and sea surface](../../../docs/en/users_guide/tide.md).
- The computation ends at 240 s with the reflected bore still on the land, and the final equilibrium (land surface =
  tide) is not checked. The two-cell zigzag is not judged either.
- A coastal levee (crest height) on the tide boundary (land unchanged below the crest, inflow once the tide exceeds it,
  flap gates) has no automatic test; its record is in developer.md §17. The sea outfall of the conduit layer and the
  drainage pump station are checked in [test/coastal_drain](../../coastal_drain/en/README.md).

## How to run

```
make
./Run.sh            # serial (8 runs in under 1 minute; configuration 1 takes about 1 s of CPU on 1 thread). Criteria 1-6
./Run_MPI.sh 2      # MPI (configurations 1, 3, 4 and 5; 2 ranks; ./Run_MPI.sh 4 for 4 ranks)
python3 Fig.py      # draws Figures 1-4 in figs/ (python3 Fig.py en draws the English version in en/figs/)
```

Criterion 1 is a comparison with the reference, criteria 2–5 compare configurations with each other, and criterion 6
compares with the given map × factor. The reference is rebuilt with `./Run.sh -u` only after a person has checked the
results (absolute rule 1 of CLAUDE.md). The per-push CI does not run this case; the nightly CI runs it serially, with
MPI (np = 1, 2, 4) and with a `-fcheck=all` build.

| File | Contents |
|---|---|
| `param.txt` | configuration 1 (with a reference) |
| `param_min.txt`, `param_minx.txt` | configurations 2 and 2' (empty input of the defaults and the explicit defaults) |
| `param_map.txt`, `param_mapc.txt`, `param_maps.txt` | configurations 3, 3' and 3'' (list of map files and three ways of writing the interval) |
| `param_fac.txt`, `param_facv.txt` | configurations 4 and 5 (one map times a factor time series) |
| `sw.txt` | sea mask (1 in the west column) |
| `data_map/` | uniform maps of configuration 3 (`t0.txt` to `t2.txt`) and the list (`timaplist.txt`; paths in the list also start from `dir_data`), the map of configuration 5 (`tv.txt`). Configuration 4 uses `t2.txt` |
| `Run.sh`, `Run_MPI.sh` | runs and criteria |
| `Check_tide.py` | criterion 6 (E of the sea cells of configuration 5 and map × factor) |
| `reference/` | `Log.txt` and `param.txt` to compare with, and the build record (`env/`) |
| `Fig.py` | Figures 1–4 (the setup from `param*.txt`, `sw.txt` and `data_map/`; the results from `result/`, `result_min/`, `result_map/`, `result_fac/` and `result_facv/`) |
| `result*/` | results (`Log.txt`, H and E every 60 s) |

## Related documents

- [Tide level and sea surface](../../../docs/en/users_guide/tide.md) — how to give the tide (`titype` 1–4), `hsea0`, the update
  interval
- [Geographic information](../../../docs/en/users_guide/geoinfo.md) — the sea mask `fn_sw`, `f_masktype = 2`
- developer.md §23 (design of the sea mask and the tide boundary; §23.3 is the check of `titype = 3`), §67 (minimal
  input and defaults of the tide), §88.5 (unit of `dt_timaplist_c`), §17 (coastal levees and the sea area, records with
  a tide case)
- [test/coastal_drain](../../coastal_drain/en/README.md) — tide with the sea outfall and pump station of the conduit layer

## References

[^stoker57]: Stoker, J. J. (1957): *Water Waves*. Interscience, New York. (mass and momentum balance across a bore)
