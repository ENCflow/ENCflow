# test/wallpond — a pond behind the virtual walls of channel levees and seawalls, and the channel level in front of the walls

> English mirror of test/wallpond/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This test checks that, when channel levees are represented by virtual wall faces (`fn_bank` in `&list_channel`) and
seawalls by virtual walls (`seawall0` in `&list_geoinfo`), a still pond on the landside behind the wall does not change
the level of the channel in front of the wall. The channel level of the ponded configurations is compared with the
configurations whose landside is dry, whose land is not computed and whose levee is resolved, and agreement within
1 mm is judged ([Channels explained](../../../docs/en/users_guide/channel_models.md) §1,
[Advection schemes](../../../docs/en/users_guide/advection.md) §4.4, seawalls in
[Geographic information](../../../docs/en/users_guide/geoinfo.md)). A short-wave configuration `nh` with Δx = 1 m also
checks that the projection of the non-hydrostatic correction (`f_nonhydrostatic = 1`) does not cross the walls
([Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md) §4).

In all 14 pairs compared, the channel levels agree to the digits of the output (0.1 mm; difference 0). The pond levels
also stay at their initial values to the digits of the output, and no water leaks through the walls (the same with the
non-hydrostatic `nh`). The channel depth with a dry landside is within 0.1 % of the Manning normal depth.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan of the channel along the grid and cross-sections of the ways to represent the landside](figs/setup.webp)

**Figure 1** Setup (straight channel along the grid). (a) Plan of `ax2`. A landside 300 m wide lies on both sides of the
two channel rows, and the edges between them are virtual wall faces (thick lines). The discharge is given by the inflow
section at the west end, and the level of the normal depth is prescribed at the east end. (b)–(g) Cross-sections at
mid-reach (heights from the bed). Landside not computed (b), dry (c), a pond 1.5 m deep (d), a resolved one-cell levee
instead of the virtual wall face (e), a one-cell subgrid channel (f), seawalls (g).

![Setup: plans of the oblique channels and close-ups of the steps](figs/setup_shapes.webp)

**Figure 2** Oblique channels. (a) `dg1`: a 45° straight line represented by a four-connected one-cell staircase. (b)
`ob2`: a 26.6° straight line 200 m wide represented by a band thickened so that adjacent columns share two rows at each
step. (c), (d) Close-ups of the steps. The advection term of the face marked by the orange arrow reads the upstream
neighbour on the line of the face (○×), and that cell is on the landside behind the wall.

![Setup: plan, long profile and cross-section of the short-wave configuration nh with the non-hydrostatic correction](figs/setup_nh.webp)

**Figure 3** The short-wave configuration `nh` with the non-hydrostatic correction. (a) Plan. Land of 5 cells lies on
both sides of a strip of 2 cells along the grid with Δx = 1 m, and the edges between them are walls (thick lines). The
frame is closed. (b) Initial level of the strip: a Gaussian hump 0.3 m high on a depth of 1 m. (c) Cross-section at the
centre of the hump. The pond is 0.5 m deep and the wall crest is at 5 m.

The following table gives the settings other than `nh` (`nh` is described below the table of shapes).

| Item | Value |
|---|---|
| Grid | Δx = Δy = 100 m |
| Channel | slope 1/1000, roughness 0.03. Inflow section at the upstream end, level of the normal depth prescribed at the downstream end |
| Landside | 300 m wide on both sides of the channel. Level ground (bed at mid-reach + 1 m). The ponded configurations have a still pond 1.5 m deep |
| Levees | channel levees are virtual wall faces (`fn_bank`, `f_bank_datum = 2`) with the crest at the bed + 10 m. Seawalls are virtual walls (`seawall0` = 35 m absolute elevation; bed at mid-reach + 17 m). Neither is overtopped |
| Initial state | channel: Manning normal depth for discharge ÷ width. Pond: 1.5 m deep |
| Time step, duration | Δt = 2 s, 3 hours |
| Output | water level E and depth H every hour. The checks read the levels at 2 and 3 hours (E0002, E0003) |

| Shape | Channel | Discharge | Cases |
|---|---|---|---|
| `ax2` | straight along a grid axis, a resolved channel of 2 cells (200 m wide). 4 km long | 1,000 m³/s (normal depth 2.54 m) | `mask` (landside not computed), `dry`, `wet`, `levee` (ponded behind a resolved one-cell levee) |
| `ax1` | the same channel represented by a one-cell subgrid channel (80 m wide; `fn_width`) | 1,000 m³/s (normal depth 4.41 m) | `dry`, `wet` |
| `dg1` | a 45° straight line represented by a four-connected one-cell staircase (resolved; the same type as the channel mask of tutorials/chichibu). 40 columns from the west end to the east end | 300 m³/s | `dry` and `wet` for each configuration `o4`, `o3l0`, `o0`, `s1` |
| `ob2` | a 26.6° (gradient 1:2) straight line 200 m wide represented by the band of the 4 columns of cells whose distance from the centre line fits within the channel width, with the 2 rows nearest the centre line at each boundary between adjacent columns made channel cells of both columns (resolved; the same as "sharing 2 rows at each step" of examples/coarse_channel). 40 columns | 1,000 m³/s | `dry` and `wet` with configuration `o4` |
| seawalls | the channels of `ax2` and `dg1` (configuration `o4`) made strips of the sea-side mask (`fn_seaside`; ordinary cells, not `sw`), with seawalls on the land on both sides. `&list_channel` is not used | same as `ax2` and `dg1` | `ax2_sdry`, `ax2_swet`, `dg1_o4_sdry`, `dg1_o4_swet` |
| `nh` | non-hydrostatic correction (`f_nonhydrostatic = 1`). A strip of 2 cells along the grid with Δx = 1 m (60 m long), with land of 5 cells on both sides. The strip is a channel (virtual walls) or the sea-side mask (seawalls). Ground 0 m everywhere | none (a strip with a closed frame; a Gaussian hump 0.3 m high on a depth of 1 m) | `nh_dry`, `nh_wet` (virtual walls), `nh_sdry`, `nh_swet` (seawalls); configuration `o4` |

`nh` is a configuration that checks that the projection of the non-hydrostatic correction does not correct the edges of
the walls. The hump is a short wave whose width (2 m) is about the depth (1 m), so the non-hydrostatic correction acts.
The roughness is 0.01, Δt = 0.02 s, the duration 30 s, and the output every 10 s (the checks read the levels E0002 and
E0003 at 20 and 30 s). There are no inflow or stage boundaries. The wall crest is at 5 m (absolute elevation: virtual
walls with `f_bank_datum = 2`, seawalls with `seawall0` and `f_seawall_datum = 2`) and is never overtopped. The ponded
configurations (`nh_wet`, `nh_swet`) have a pond 0.5 m deep.

There are 24 cases. Every advection configuration states the five switches of `&list_enc` (none depends on the
defaults). The values are given in the order `f_advection_scheme`, `f_advection_donor`, `f_advection_bend`,
`f_advection_lateral`, `f_dry_head_cap`.

| Configuration | Values | Rules exercised |
|---|---|---|
| `o4` | 3, 4, 2, 2, 4 (default) | upwind donor and per-stream weights of the streamwise face, `lateral_u_j` of the lateral face, `open_rep` of the opening ratio, the bend rule |
| `o3l0` | 3, 3, 1, 0, 3 | `lateral_u_w` of the lateral face, the branch of the continuous weight of the opening ratio |
| `o0` | 3, 0, 1, 0, 3 | `lateral_u` of the lateral face, the wet/dry branch of the opening ratio |
| `s1` | 1, 4, 2, 2, 4 | the cell-centre gradient of scheme 1 |

`ob2` is a shape in which the lateral-face rule reads the cell behind the wall as the upstream neighbour on the line
when it judges a merge (developer.md §134.10).

## Theory

**The pond behind the wall passes nothing to the channel.** The levee crest is higher than the levels on both sides, so
the discharge across the edge of the wall is 0 (the discharge of an edge with a virtual wall face is set by the weir
formula and does not flow while the level is below the crest). The pond is still and its level does not change. The
channel receives neither water nor momentum from the pond, so the channel solution is the same as when the landside is
dry, when the land is not computed and when the levee is resolved.

```math
\eta < z_{\mathrm{crest}} \ \Rightarrow\ q_{\mathrm{wall}} = 0,
\qquad
u_{\mathrm{pond}} = 0
\quad\Longrightarrow\quad
\eta_{\mathrm{ch}}^{\mathrm{wet}} = \eta_{\mathrm{ch}}^{\mathrm{dry}} = \eta_{\mathrm{ch}}^{\mathrm{mask}}
```

**Where the advection term reads a neighbouring cell.** The momentum-conservative advection term reads the state of a
neighbouring cell to decide whether to count it as a donor of momentum, a parallel link or an opening. It reads at five
places: the upwind donor of a streamwise face (the cell upstream on the line of the edge), the parallel link of a
lateral face, the opening ratio of a diagonal edge, the donor of the rule for the edge just after a bend, and the
cell-centre gradient of scheme 1. On the grid, a cell behind a virtual wall face is a neighbour of a channel cell.
ENCflow counts a cell behind a wall like a dry cell even when it is wet (whether there is a wall does not depend on the
level; a treatment of ENCflow's own; developer.md §134). If it were counted, the pond velocity of 0 would enter the
upwind value. In the advection term $`A_e`$ of edge e, the term of the water entering through the streamwise face c turns
into a term that decelerates the edge at a rate of about $`u_e^2/L_k`$ when the upwind value $`\bar u_c`$ becomes 0 (the
same mechanism as banks wetted by rain; [test/wetbank](../../wetbank/en/README.md)). This deceleration exists only in the
computation.

```math
\frac{\ell_m}{\bar h_e}\,\frac{q_c\,(\bar u_c - u_e)}{L_k}
\ \xrightarrow{\ \bar u_c\, =\, u_{\mathrm{pond}}\, =\, 0\ }\
-\,\frac{\ell_m\,q_c\,u_e}{\bar h_e\,L_k} \approx -\,\frac{u_e^2}{L_k}
```

**Seawalls and the reassignment of openings.** The dynamic reassignment of openings (`f_opening_dynamic`) returns the
passage width of a blocked diagonal opening to the axis edges. With seawalls, the far side of an edge between a cell of
the sea-side mask and a land cell with a crest is counted as blocked, the same as outside the computational domain
([Passage-width adjustment](../../../docs/en/users_guide/passage_width.md) §4.3; developer.md §134.9). The configuration
with seawalls and dry land should therefore give the same conveyance as the configuration that does not compute the land.

**The projection of the non-hydrostatic correction does not cross the walls either.** The non-hydrostatic correction adds
to the edge velocity $`u_e^{*}`$ from the hydrostatic momentum equation an acceleration from the difference in the
non-hydrostatic potential $`\phi`$ of the cells on the two sides of the edge
([Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md) §2, §3). The momentum equation overwrites
the velocity and discharge of a wall edge (0 for a closed wall), so adding the difference in $`\phi`$ to that edge too
would carry water across a closed wall. ENCflow removes the wall edges of channel levees and seawalls from the edges of
the non-hydrostatic correction (NH edges) and does not correct them (developer.md §186.1). On the pond side the right-hand
side of the projection (the divergence of the hydrostatic predicted acceleration) is 0, so $`\phi`$ stays 0 and the pond
stays still. The equation for $`\phi`$ on the strip side is also the same as when the far side of the wall is dry.

```math
u_e^{n+1} = u_e^{*} + \Delta t\,\frac{\phi_n - \phi_c}{d_e}\quad (e \notin \mathrm{wall}),
\qquad
u_e^{n+1} = u_e^{*}\quad (e \in \mathrm{wall})
```

**Normal depth.** With a dry landside, the middle of the reach of the channel along the grid is Manning uniform
flow[^chow59]. In the two-dimensional shallow water equations friction acts only at the bed, so it is counted with the
depth ($`q`$ is the discharge per channel width: 1,000 / 200 m²/s for `ax2` and 1,000 / 80 m²/s for `ax1`).

```math
h_n = \left(\frac{n\,q}{\sqrt{S}}\right)^{3/5}
```

| Symbol | Meaning | Unit |
|---|---|---|
| $`\eta_{\mathrm{ch}}`$ | level of the channel cells (3 hours) | m |
| $`z_{\mathrm{crest}}`$ | levee crest | m |
| $`q_{\mathrm{wall}}`$ | unit-width discharge across the edge of the wall | m²/s |
| $`u_{\mathrm{pond}}`$ | pond velocity | m/s |
| $`A_e`$, $`u_e`$ | advection term and velocity of edge e | m/s², m/s |
| $`q_c`$, $`\bar u_c`$ | unit-width discharge and upwind value of the streamwise face c | m²/s, m/s |
| $`\bar h_e`$, $`L_k`$, $`\ell_m`$ | depth and length of the control volume, effective inertia coefficient ([Advection schemes](../../../docs/en/users_guide/advection.md) §4.2) | m, m, — |
| $`h_n`$ | Manning normal depth | m |
| $`n`$, $`S`$ | roughness coefficient (0.03), bed slope (1/1000) | s/m^(1/3), — |
| $`u_e^{*}`$, $`u_e^{n+1}`$ | velocity of edge e from the hydrostatic momentum equation (the overwritten value for a wall edge), velocity after the non-hydrostatic correction | m/s |
| $`\phi_c`$, $`\phi_n`$ | non-hydrostatic potential of the cells on the two sides of the edge (−1/2 times the non-hydrostatic pressure at the bottom) | m²/s² |
| $`d_e`$, $`\Delta t`$ | distance between the centres of the cells on the two sides of the edge, time step | m, s |

## Pass criteria

`Check_wallpond.py` reads the level E0003 of the 3rd output (3 hours; 30 s for `nh`), the level E0002 of the 2nd output
(2 hours; 20 s for `nh`), and the input ground and initial pond depth, and judges with the following inequalities (depth
is level − ground). "Channel cells" are all cells of the channel kind (arranged in row order and column order, and
compared position by position). There is no comparison with a reference.

**1. Ponding does not change the channel level** (`ax2`, `ax1`, the 4 configurations of `dg1`, `ob2`, the seawall
`ax2` and `dg1_o4`, and `nh` with virtual walls and with seawalls: 11 pairs; in `nh` the strip counts as the channel).

```math
\max_{\mathrm{ch}}\left|\eta^{\mathrm{wet}} - \eta^{\mathrm{dry}}\right| \le 0.001\ \mathrm{m}
```

**2. Independent of how the landside is represented** (`ax2`). The dry landside (`ax2_dry`) is compared with the
configuration that does not compute the landside (`ax2_mask`), the resolved levee with a pond (`ax2_levee`) and seawalls
with dry land (`ax2_sdry`). The seawall pair also checks that the reassignment of openings counts the far side of the
wall as blocked.

```math
\max_{\mathrm{ch}}\left|\eta^{\mathrm{other}} - \eta^{\mathrm{ax2\_dry}}\right| \le 0.001\ \mathrm{m}
```

**3. No water leaks through the walls** (the 12 ponded cases: the 11 cases whose names end in `wet` and `ax2_levee`). The
level of the pond cells is compared with the initial level (input ground + pond depth: 0.5 m in `nh`, 1.5 m otherwise)
and with the level of the 2nd output (the superscripts (2) and (3) are the 2nd and 3rd outputs). In `nh` this also
watches that the projection of the non-hydrostatic correction does not correct the wall edges.

```math
\max_{\mathrm{pond}}\left|\eta^{(3)} - (z + h_0)\right| \le 0.001\ \mathrm{m},
\qquad
\max_{\mathrm{pond}}\left|\eta^{(3)} - \eta^{(2)}\right| \le 0.001\ \mathrm{m}
```

**4. Steady** (the 20 cases other than `nh`; in `nh` the wave keeps running up and down).

```math
\max_{\mathrm{ch}}\left|\eta^{(3\,\mathrm{h})} - \eta^{(2\,\mathrm{h})}\right| \le 0.002\ \mathrm{m}
```

**5. Normal depth** (`ax2_dry`, `ax1_dry`). The mean $`\bar h`$ of the depth of the channel cells in the middle of the
reach (40–60 % of the columns).

```math
\left|\frac{\bar h - h_n}{h_n}\right| \le 0.01
```

## Results

![Results: differences of the channel level, pond levels, steadiness and normal depth](figs/result.webp)

**Figure 4** (a) Largest difference in level over the channel cells, items 1 and 2. (b) Item 3: largest difference of
the level of the pond cells from the initial level (circles) and largest change from the 2nd to the 3rd output
(squares). (c) Item 4: largest change in channel level from 2 to 3 hours. (d) Item 5: channel depth (column mean)
divided by the Manning normal depth. Solid lines are a dry landside and dashed lines a pond; the two overlap. The
judgement uses the mean over the yellow range (40–60 %). (e) Long profile of the strip level (mean of the 2 rows) of `nh`
with seawalls. The coloured solid lines at 10, 20 and 30 s are `nh_sdry` with dry land, and the black dashed lines are
`nh_swet` with ponds; they overlap. (f) Pond level of `nh` at 30 s (mean of the 5 northern land rows). The grey bands
are the tolerances.

| Item | Pairs, cases | Value | Tolerance |
|---|---|---|---|
| 1. Pond − dry landside (largest difference in channel level) | 11 pairs | 0 in every pair | 1 mm |
| 2. Representation of the landside (largest difference in channel level from `ax2_dry`) | `ax2_mask`, `ax2_levee`, `ax2_sdry` | 0, 0, 0 | 1 mm |
| 3. Pond level (largest difference from the initial level, change from the 2nd to the 3rd output) | the 12 ponded cases | 0, 0 in every case | 1 mm |
| 4. Steady (largest change in channel level from 2 to 3 hours) | the 20 cases other than `nh` | 0–0.2 mm | 2 mm |
| 5. Difference from the normal depth | `ax2_dry`, `ax1_dry` | −0.05 % (2.543 m / 2.545 m), −0.10 % (4.406 m / 4.410 m) | ±1 % |

- **A pond does not change the channel level** (item 1). In the 11 pairs (the resolved channel along the grid, the
  subgrid channel, the 45° staircase with the 4 configurations of the advection term, the band that shares 2 rows at
  each step, the seawall versions of `ax2` and `dg1`, and the 2 pairs of `nh`), the levels of all channel cells are the
  same to the digits of the output.
- **Nor does the representation of the landside** (item 2). The configuration whose landside is not computed, the
  resolved levee + pond and the seawalls + dry land have the same level as virtual walls + dry landside.
- **The ponds do not move** (item 3). In the 12 ponded cases, the pond level equals both the initial level (ground +
  pond depth) and the level of the 2nd output to the digits of the output.
- **The projection of the non-hydrostatic correction does not cross the walls either** (`nh`; Figure 4 (e), (f)). While
  the short wave runs up and down the strip, the pond level stays at 0.5000 m, and the strip level is the same to the
  digits of the output as in the configuration whose far side of the wall is dry (with virtual walls and with seawalls
  alike). The strip level is also the same between `nh_dry` with virtual walls and `nh_sdry` with seawalls.
- **Every case is steady** (item 4). The change in channel level from 2 to 3 hours is 0 in the channels along the grid,
  0.1 mm in the oblique channels and 0.2 mm in `dg1_s1` with scheme 1.
- **The depth in the middle of the reach matches the normal depth** (item 5). In the column one above the east end, it
  is shallower than the normal depth (by 0.85 % in `ax2_dry` and 0.54 % in `ax1_dry`; not judged).

## Limitations

- Levees being overtopped and deeply submerged levees. Not counting the cells behind a wall does not depend on the level,
  so for a deeply submerged levee it is an approximation that does not count the lateral transfer of momentum across the
  wall (the shear between the channel flow and the landside flow; the exchange of water is counted by the weir formula;
  developer.md §134.6).
- Levee breaches. A breach site is judged by its effective crest, and an open breach is not counted as a wall. A comparison
  of a breach of a virtual wall face with a resolved levee is in the supplement of examples/levee_breach.
- A flowing pond behind the wall. The cell further upwind used by MUSCL is counted even behind a wall (it only enters the
  ratio of the second-order slope limiter and is not used to switch to first order).
- Comparing a 45° staircase of seawalls with the same shape of channel levees. The seawalls handle the openings blocked by
  the wall with the dynamic reassignment of openings and the channel levees with the static opening correction, so the
  rules differ slightly and the channel level differs by 1.5 mm (`dg1_o4_sdry` and `dg1_o4_dry`; 2.6 mm with scheme 1;
  developer.md §134.9). This is not judged.
- A fine grid (Δx = 20 m, a channel of 10 cells) is not run in this test. Without the treatment of not counting the far
  side of the wall, the conveyance width drops to 0.936 times the channel width on that grid too (1.000 with the
  treatment; developer.md §134.4).
- Non-hydrostatic effects over an overtopped wall. The non-hydrostatic correction does not correct the wall edges of
  channel levees and seawalls whatever the level (they are removed from the NH edges even when overtopped). Flow over a
  wall is handled only by the hydrostatic weir formula.
- The tolerances of the checks (1 mm, 2 mm) are the digits of the output (0.1 mm for the level) with a margin.

## How to run

```
make
./Run.sh            # serial (about 45 seconds for the 24 cases)
./Run_MPI.sh 2      # MPI (N ranks, default 2; the 9 ponded cases are byte-compared with 1 rank)
python3 Fig.py      # draws Figures 1–4 in figs/ (python3 Fig.py en draws the English version in en/figs/)
```

There is no comparison with a reference. `Check_wallpond.py` judges pass or fail (the exit code of `Run.sh`). `Run_MPI.sh`
runs all cases with N ranks (N ≤ 4; up to 2 ranks for `ax2_mask`, which computes only 2 rows) and checks them, and
compares the 9 ponded cases (`ax2_wet`, `ax1_wet`, `dg1_o4_wet`, `dg1_s1_wet`, `ax2_swet`, `dg1_o4_swet`, `ob2_wet`,
`nh_wet`, `nh_swet`) with 1 rank (the same executable) (byte comparison of `Log.txt`, E0003 and H0003; the band
boundaries cross the channel and the levees).

| File | Contents |
|---|---|
| `make_wallpond.py` | makes the inputs (ground, roughness, mask, initial depth, channel mask, channel width, crest, sea-side mask, boundary table) and the settings `p_<case>.txt` |
| `Run.sh`, `Run_MPI.sh` | input generation, runs of the 24 cases, checks |
| `Check_wallpond.py` | checks (items 1–5) |
| `Fig.py` | Figures 1–4 |
| `d_<case>/` | inputs (made by `Run.sh`) |
| `result_<case>/` | results |

## Related documents

- [Channels explained](../../../docs/en/users_guide/channel_models.md) §1 — virtual wall faces and the advection term
- [Advection schemes](../../../docs/en/users_guide/advection.md) §4.4 — the treatment of walls, dry cells and cells behind virtual wall faces
- [Passage-width adjustment](../../../docs/en/users_guide/passage_width.md) §4.3 — the blocking ratio of the dynamic reassignment of openings (seawalls)
- [Geographic information](../../../docs/en/users_guide/geoinfo.md) — seawalls (`seawall0`, `fn_seawall`)
- [Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md) §4 — where the non-hydrostatic equations are solved (wall edges are not corrected)
- developer.md §134 (not counting the cells behind a virtual wall face), §134.4 (verification and the fine grid), §134.6 (limits), §134.9 (seawalls), §134.10 (the merge judgment of the lateral-face rule), §186.1 (removing seawall edges from the NH edges of the non-hydrostatic correction)
- [test/wetbank](../../wetbank/en/README.md) (deceleration by wet banks), [test/sliver](../../sliver/en/README.md) (subgrid channel cells of extremely narrow width)

## References

[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York. (Manning uniform flow)
