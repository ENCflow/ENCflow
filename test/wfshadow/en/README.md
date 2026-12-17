# test/wfshadow — two-dimensional coastal wave field: the shadow of a breakwater and an enclosure of corner-touching diagonal walls

> English mirror of test/wfshadow/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A breakwater extending from the west side and a diamond enclosed by one-cell-thick diagonal walls whose cells touch only at corners are
placed in a sea of 100 × 100 cells with a uniform depth of 10 m, and waves travelling north enter through the south side; the case checks
two-dimensional propagation in the wave field (`fn_wavefield`). The wave height of random waves with a directional spreading of 20° is
compared with an independent solution (the sweep solution) that `Check_wfshadow.py` obtains by solving the same discrete steady equations
directly with a sweep in the order of propagation; the case also checks that waves do not slip through the diagonal walls and that the
shadows of unidirectional waves aligned with a lattice axis are exactly sharp. The method is described in the chapter
[Coastal wave field](../../../docs/en/users_guide/wavefield.md) and in the [explanation](../../../docs/en/users_guide/wavefield_models.md) §2.4, §3 and §4.4.

The difference from the sweep solution is at most 2.8e-5 m over all 9918 wave cells (tolerance 2e-4 m, offshore wave height 1 m), and the
113 cells inside the diamond are exactly 0. The waves aligned with a lattice axis give H = 1 m in the 6426 cells outside the shadows and 0 in
the 3492 cells inside, with a difference of 0. The shadow edges of the waves with directional spreading are blurred by the spreading and by
crosswind numerical diffusion, and the difference from the geometric-optics solution (printed only) is at most 0.074 m on the row 20 cells
north of the breakwater.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, close-up of the diamond enclosure, offshore energy per directional bin, south-north sections](figs/setup.webp)

**Figure 1** Setup. (a) Plan. Waves travelling north (90°) enter through the south side; the east and west sides are lateral Neumann and the
north side is absorbing. The hatching is the geometric shadow of the waves aligned with a lattice axis (aligned), where the check requires
H = 0, and H = 1 m everywhere else. The dotted lines are the rows of the sections in Figure 3. The breakwater touches the west side, so it is
treated as continuing beyond the side (lateral Neumann treats the same sea as continuing outside). (b) Close-up of the diamond enclosure. The
walls (|i − 75| + |j − 30| = 8) touch only at corners, and a diagonal link with land on both sides is closed (×). The 113 yellow cells are the
inside where the check requires H = 0. (c) Offshore energy per directional bin (the value held by the virtual senders outside the incident
side). The base configuration has a cos^s distribution over 19 bins, and aligned has only the 90° bin. (d)(e) South-north sections. The depth
is a uniform 10 m and the land is +3 m.

| Item | Value |
|---|---|
| Domain | 1000 m × 1000 m (100 × 100 cells, Δx = Δy = 10 m). Rows j count from the north, columns i from the west |
| Topography | Uniform depth 10 m (z = −10 m). Land (z = +3 m) is the breakwater (row 60, columns 1–50; tip at (50, 60)) and the diamond walls (the 32 cells with $`\lvert i - 75\rvert + \lvert j - 30\rvert = 8`$). `make_z.py` writes `z.txt` |
| Water and flow | At rest with water level 0 (`f_htype = 2`). The wave field does not act on the flow (`wf_flow` at its default 0) |
| Wave boundaries | `wf_bc_side = 2, 2, 0, 1` (west and east lateral Neumann, north absorbing, south incident) |
| Offshore waves | Random waves $`H_{m0}`$ = 1 m, T = 8 s, travelling north (`wf_dir = 90`). Directional spreading per configuration |
| Wave-field coefficients | $`N_\theta`$ = 40 directional bins (default; Δθ = 9°), quasi-steady (`wf_mode = 2`; default), `wf_tol` = 1e-6, iteration limit `wf_itmax` = 400 (default = 4 max(nx, ny)), Baldock et al. breaking (default), no bottom friction ($`f_w`$ = 0; default), `wf_hmin` = 0.1 m (default) |
| Time | dt = 0.5 s for 1 s. The quasi-steady wave field is solved once at the start (`dt_wave` at its default 3600 s) |
| Output | Text and bil (single precision). The checks use `Wh0001.bil` (significant wave height), the regression comparison `Log.txt`, `wavefield.csv` and `Wh0001.txt` |

There are 2 configurations (parameter files), which differ only in the directional spreading (the item numbers refer to the pass criteria).

| Configuration | File | Content | Items |
|---|---|---|---|
| Base | `param.txt` | Random waves with directional spreading σθ = 20°. Compared with the reference | 1, 2, 3 |
| aligned | `param_aligned.txt` | Directional spreading 0 (unidirectional; 90° is the centre of bin 11). No reference | 4 |

## Theory

**Energy balance.** The steady balance of the energy density $`E_m`$ of directional bin m (centre direction $`\theta_m`$, counterclockwise from
east) is solved. The depth is uniform, so the group velocity $`c_g`$ is constant and there is no refraction term (it is proportional to the
depth gradient).

```math
\nabla\cdot\left(c_g\,\hat{\mathbf e}_m E_m\right) = -D\,\frac{E_m}{E},\qquad
\hat{\mathbf e}_m = (\cos\theta_m,\ \sin\theta_m),\qquad \theta_m = (m - 1)\,\Delta\theta,\qquad \Delta\theta = \frac{2\pi}{N_\theta}
```

The dissipation D does not act. There is no bottom friction, and in the breaking of Baldock et al.[^baldock98] the breaking wave height
$`H_b = (0.88/k)\tanh(\gamma kh/0.88)`$ = 6.5 m against $`H_{rms}`$ = 0.71 m makes the fraction of breaking waves $`Q_b = e^{-(H_b/H_{rms})^2}`$
of the order of 1e-37 (the breaking in the ledger is 1.0e-27 W).

**Two-link decomposition (ENCflow's own).** The propagation velocity of bin m is split non-negatively into the two lattice directions that
bracket its direction (axis a and diagonal b), and each link carries the upwind value (of the sender cell). It is the same idea as the D∞
flow direction (Tarboton 1997[^tarboton97]), which shares a flow direction between 2 cells. Axis a is east-west if
$`\lvert p_x\rvert \ge \lvert p_y\rvert`$ and north-south otherwise, and diagonal b is the diagonal of the quadrant of the direction. In the
steady discrete equation of receiver c, $`c_g`$ cancels because it is uniform, and the value is the weighted mean of the values of senders a and b.

```math
q_a = \Bigl\lvert \lvert p_x\rvert - \lvert p_y\rvert \Bigr\rvert,\qquad q_b = \min\bigl(\lvert p_x\rvert,\ \lvert p_y\rvert\bigr),\qquad
p_x = \frac{\cos\theta_m}{\Delta x},\quad p_y = \frac{\sin\theta_m}{\Delta y},\qquad
(q_a + q_b)\,E_{m,c} = q_a\,E_{m,a} + q_b\,E_{m,b}
```

When the direction is aligned with an axis or a diagonal, only one link is used, so there is no crosswind numerical diffusion. The leading
term of the modified equation of first-order upwinding with a square grid and uniform velocity (derived for ENCflow; explanation §3) is, for
the angle φ from the nearest axis (0 ≤ φ ≤ 45°), as follows: it is 0 at φ = 0° and 45° and has its maximum $`0.096\,c_g\Delta`$ at φ ≈ 21°.
For waves with directional spreading, the bins in between blur the shadow edges with this diffusion.

```math
D_\perp = \frac{c_g\,\Delta}{2}\,(\cos\varphi - \sin\varphi)\sin\varphi\cos\varphi
```

**Virtual senders outside the grid and closed diagonals (ENCflow's own).** When a sender is outside the grid, its value is 0 if the cell
moved inside is a non-wave cell, and otherwise it is set by the side type: the offshore energy per bin $`E_m^0`$ for the incident side, the
value of the moved cell for a lateral Neumann side (if the moved cell is the receiver itself, the term is moved to the left side as
$`(q_a + q_b - q_{\mathrm{self}})E_{m,c}`$), and 0 for an absorbing side. Corners (outside in both x and y) take their side type with the
priority incident > lateral Neumann > absorbing. A diagonal link is closed when the 2 cells that share its corner are both in-grid non-wave
cells. This rule keeps waves from slipping through a one-cell-thick diagonal breakwater, and it intentionally differs from the ENC of shallow
water flow, which lets water through a one-cell-wide diagonal channel. Lateral Neumann treats the same sea as continuing outside, the same
idea as the lateral boundaries of XBeach[^xbeach].

**Offshore directional distribution.** The energy per bin outside the incident side is a cos^s distribution normalised discretely over the
bins, and the exponent s is obtained from the directional spreading σθ through the definition of Kuik et al. (1988)[^kuik88]. With σθ = 20°,
s = 6.93 and the energy falls into the 19 bins from 9° to 171°. σθ = 0 is shared linearly between the 2 bins bracketing $`\theta_0`$, and 90° is
the centre of bin 11, so all of it goes into bin 11. The wave height is $`H_{m0} = 4\sqrt{E/\rho g}`$.

```math
E_m^0 = E_0\,\frac{\cos^s(\theta_m - \theta_0)}{\sum_n \cos^s(\theta_n - \theta_0)\,\Delta\theta},\qquad
E_0 = \frac{\rho g H_{m0}^2}{16},\qquad
\sigma_\theta^2 = 2\,(1 - m_1),\qquad m_1 = \frac{\Gamma(s/2 + 1)^2}{\Gamma\bigl((s + 1)/2\bigr)\,\Gamma\bigl((s + 3)/2\bigr)}
```

(The sum runs over the bins with $`\cos(\theta_n - \theta_0) > 0`$.)

**Sweep solution (implemented independently in `Check_wfshadow.py`).** If the cells of each bin are processed in an order in which the
senders are determined first (from the southern rows for northward bins, from the western columns for eastward bins), the discrete equation
above is solved directly without iteration. The rules of the two-link decomposition, the virtual senders and the closed diagonals are the
rules of m_wavefield rewritten in the script, and the offshore energy per bin is also built independently from the cos^s distribution and the
definition of Kuik et al. The model approaches the same solution by iterating with a pseudo time step per cell (Jacobi type) and stops when
the largest change of wave height in one iteration falls below `wf_tol` × the offshore wave height. Agreement with the sweep solution checks
that the rules are coded correctly, not the physical accuracy of the rules themselves.

**Exact solution for waves aligned with a lattice axis (aligned).** For θ = 90°, $`p_x = 0`$, so only the northward axis link is used and the
sender is the neighbour to the south. In each column the offshore value passes unchanged from the south side up to the first land cell, and
north of the land it is 0 because the sender is a non-wave cell. With $`j_w(i)`$ the row of the southernmost land cell of column i (a column
without land is $`H_0`$ throughout),

```math
E_{m,(i,j)} = E_{m,(i,j+1)}\quad\Longrightarrow\quad
H_{i,j} = \begin{cases} H_0, & j > j_w(i)\\ 0, & j < j_w(i) \end{cases}
```

The absorbed amount in the ledger (lost toward land) is therefore the inflow times the fraction of columns that have land.

**Geometric-optics solution (printed only).** For each cell, the energy of the set $`V_{ij}`$ of bins whose straight line traced backward
from the cell centre reaches the south side without hitting land is summed (beyond the east and west sides, the boundary column is taken to
continue).

```math
H_{i,j}^{\mathrm{go}} = 4\sqrt{\frac{1}{\rho g}\sum_{m \in V_{ij}} E_m^0\,\Delta\theta}
```

`Check_wfshadow.py` advances the rays by 0.05 cells and tests for hits, so the 45° and 135° rays pass exactly through cell corners and slip
through walls that touch only at corners (the rule of closed diagonals is not applied).

| Symbol | Meaning | Unit |
|---|---|---|
| $`E_m`$, E | Energy density of bin m, total energy density $`\sum_m E_m\Delta\theta`$ | J/m²/rad, J/m² |
| $`E_m^0`$, $`E_0`$ | Offshore energy per bin, offshore wave energy | J/m²/rad, J/m² |
| θ, $`\theta_m`$, $`\theta_0`$ | Direction of travel (counterclockwise from east), centre of bin m, offshore direction (90°) | rad (° in figures and tables) |
| $`N_\theta`$, Δθ | Number of directional bins (40), bin width (9°) | —, rad |
| σθ, s, $`m_1`$ | Directional spreading, exponent of the cos^s distribution, first moment of the directional distribution | rad, —, — |
| $`c_g`$ | Group velocity (7.17 m/s for depth 10 m and period 8 s) | m/s |
| $`p_x`$, $`p_y`$, $`q_a`$, $`q_b`$ | Components of the direction normalised by the grid, rates of the axis and diagonal links (without $`c_g`$) | 1/m |
| $`H_{m0}`$, $`H_0`$, $`H_{rms}`$ | Significant wave height, offshore significant wave height (1 m), root-mean-square wave height $`H_{m0}/\sqrt2`$ | m |
| $`H^{\mathrm{sw}}`$, $`H^{\mathrm{go}}`$ | Significant wave height of the sweep solution, of the geometric-optics solution | m |
| $`j_w(i)`$ | Row of the southernmost land cell of column i | — |
| D, $`D_\perp`$, φ | Dissipation, crosswind numerical diffusion coefficient, angle from the nearest axis | W/m², m²/s, rad |
| ρ, g, Δx, Δy, Δ | Density of sea water 1025, gravitational acceleration 9.8, grid spacing (Δ for a square grid) | kg/m³, m/s², m |

## Pass criteria

`Run.sh` checks the following 4 items and passes when all hold. Items 2–4 are checked by `Check_wfshadow.py` on the output at 1 s,
`Wh0001.bil` (all 100 rows). It also stops when the aligned run fails.

**1. Agreement with the reference** (base; `../Scripts/Run_case.sh`, `Compare_ref.sh`). The numbers in `Log.txt`, `wavefield.csv` and
`Wh0001.txt` of `result/` are compared with the numbers at the same positions in `reference/` (all columns, including column 4 of
`Log.txt`, Runge). $`a`$ is the model, $`b`$ the reference and $`q`$ the last printed digit; every printed digit must agree (ULP = 0).
If `param.txt` differs from `reference/param.txt`, the comparison stops as impossible.

```math
\mathrm{round}\!\left(\frac{\lvert a - b\rvert}{q}\right) = 0
```

**2. Agreement with the sweep solution** (base; `Check_wfshadow.py base`). Over all cells that are not land (9918),

```math
\max_{i,j}\ \bigl\lvert H_{i,j} - H_{i,j}^{\mathrm{sw}}\bigr\rvert < 2\times10^{-4}\ \mathrm{m}
```

**3. Waves do not slip through the diagonal walls** (base). The wave height is exactly 0 (floating-point equality) in the 113 cells inside the
diamond, and it is also 0 on land cells.

```math
H_{i,j} = 0\qquad \bigl(\lvert i - 75\rvert + \lvert j - 30\rvert < 8\bigr)
```

**4. The shadows of waves aligned with a lattice axis are exactly sharp** (aligned; `Check_wfshadow.py aligned`). The difference from 1 m is
below 1e-6 m outside the shadows (6426 cells), and no cell inside the shadows (3492 cells) is nonzero. The shadows are north of the breakwater
(i ≤ 50, j < 60) and north of the southern walls of the diamond (|i − 75| ≤ 8, j < 30 + (8 − |i − 75|); the inside included), the same as
$`j < j_w(i)`$ above.

```math
\max_{j > j_w(i)}\ \lvert H_{i,j} - 1\ \mathrm{m}\rvert < 10^{-6}\ \mathrm{m},\qquad
H_{i,j} = 0\qquad \bigl(j < j_w(i)\bigr)
```

The difference from the geometric-optics solution (maximum and rms over 420 points: rows 20–58 every 2 rows, columns 10–90 every 4 columns) is
only printed, not checked.

## Results

![Results: wave height of base and aligned, and the difference from the sweep solution](figs/result_map.webp)

**Figure 2** Wave height. (a) Base (directional spreading 20°). The energy of the bins in between enters the shadow of the breakwater
obliquely. (b) aligned. The dashed lines are the geometric shadows; inside them H is 0 and outside 1 m. (c) Difference of base from the sweep
solution (logarithmic colours; the top of the colour scale is the tolerance 2e-4 m). The difference grows deeper in the shadow of the
breakwater, and the circle marks the largest cell.

![Results: wave height on 2 rows, and the distribution of the difference from the sweep solution](figs/result_profile.webp)

**Figure 3** Sections and the distribution of the difference. (a) Row j = 40, 20 cells north of the breakwater. The base model (line) and the
sweep solution (circles) coincide, and they depart from the geometric-optics solution (dashed) at the shadow edge. aligned coincides with the
exact solution (dotted). (b) Row j = 30, through the inside of the diamond. The inside is 0 for both base and aligned; only the
geometric-optics solution is nonzero there because its rays slip through. (c) Distribution of the difference from the sweep solution over all
wave cells of base (grey is the tolerance range).

| Item | Configuration | Quantity checked | Model | Tolerance |
|---|---|---|---|---|
| 1 | Base | Comparison with the reference (3 files) | identical | all digits |
| 2 | Base | Maximum difference from the sweep solution | 2.8e-5 m (i = 1, j = 51; 0.00082 m against 0.00085 m) | < 2e-4 m |
| 3 | Base | Wave height in the 113 cells inside the diamond and on land cells | all 0 | 0 |
| 4 | aligned | Maximum of $`\lvert H - 1\rvert`$ over the 6426 cells outside the shadows | 0 | < 1e-6 m |
| 4 | aligned | Number of nonzero cells among the 3492 cells inside the shadows | 0 | 0 |
| — | Base | Maximum and rms of the difference from geometric optics (420 points) | 0.176 m (inside the diamond, i = 82, j = 30), 0.037 m | not checked |
| — | Base / aligned | Iterations of the quasi-steady solve, last residual | 367, 9.91e-7 / 101, 0 | `wf_tol` 1e-6 |
| — | Base / aligned | Ledger residual (imbalance) / inflow | 7.8e-7 / −1.7e-15 | not checked |

- **The difference from the sweep solution is largest deep in the shadow.** The median difference is 2.1e-8 m (the size of the
  single-precision rounding of the output), and 4124 of the 9918 cells are at 1e-10 m or less (including the 113 cells inside the diamond with
  a difference of 0). The 208 cells above 1e-5 m all lie deep in the western part of the breakwater's shadow (rows 35–55, columns 1–15, wave
  heights 0.0002–0.019 m). The quasi-steady iteration stops after 367 iterations when `wf_tol` = 1e-6 is met. Convergence is presumably
  slowest where energy arrives only by crosswind diffusion from the shadow edge, but this is not isolated by runs with another `wf_tol`.
  Relative to the local wave height the difference is larger, at most 0.14 % in cells with wave heights above 0.01 m (i = 1, j = 39)
  (the check is absolute).
- **The diagonal walls let no waves through.** The 113 cells inside the diamond are exactly 0. In the geometric-optics solution of
  `Check_wfshadow.py`, however, the 45° and 135° rays (1.55 % of the energy each) slip through the corner points of the walls, so 64 of the 113
  inner cells get 0.124 m or 0.176 m. The printed maximum difference from geometric optics, 0.176 m, is this value at i = 82, j = 30 inside the
  diamond, not numerical diffusion at a shadow edge.
- **Waves aligned with a lattice axis have sharp shadow edges.** Outside the shadows the single-precision output is exactly 1 m, and inside
  exactly 0. The quasi-steady iteration reached a change of 0 after 101 iterations (with the pseudo time step Δτ = 1/(largest outflow rate), an
  axis-aligned bin advances exactly one cell per iteration, so 100 iterations fill the 100 rows and iteration 101 sees no change). The absorbed
  amount in the ledger is exactly 67.00 % of the inflow 4.504e6 W (= $`E_0 c_g`$ × 1000 m), and the outflow is 33.00 %, matching the fraction of
  columns with land (the 50 columns of the breakwater and the 17 of the diamond, 67 of 100 columns).
- **Shadow edges of the waves with directional spreading.** On row j = 40 the maximum difference from geometric optics is 0.074 m
  (x = 435 m). The width of the shadow edge over which the wave height goes from 0.1 m to 0.9 m is nearly the same in the model (columns
  30.4–57.2) and in geometric optics (columns 30.4–57.6): at this distance the directional spreading sets the width. The geometric-optics
  solution has as many steps as there are bins, and in the model the steps are smoothed (presumably by numerical diffusion; not
  isolated).
- **Ledger (base).** Of the inflow of 5.068e6 W (including the inflow through the lateral Neumann sides), 44.6 % flows out and 55.4 % is
  absorbed by the land and the diamond. The residual is 7.8e-7 of the inflow, the quasi-steady residual of stopping at `wf_tol`
  (aligned, which runs until the change is 0, gives −1.7e-15; not checked).

## Limitations

- The depth is uniform, so refraction, shoaling, breaking and bottom friction do not act. They are checked in
  [test/wfshoal](../../wfshoal/en/README.md).
- The sweep solution rewrites the same rules as the model, so what is checked is the implementation, not the physical validity of the rules.
  This phase-averaged model does not represent diffraction, so the blurring of the shadow edges comes from the directional spreading and from
  numerical diffusion, not from diffraction (there is no comparison with half-plane diffraction; for how the widths compare with diffraction,
  see explanation §3 and developer.md §90.2).
- Exactly sharp shadows are checked only for the axis direction (90°); the sharpness for the diagonal direction (45°), where the numerical
  diffusion is also 0 in theory, is not checked.
- The difference from geometric optics is only printed and, as above, includes the rays that slip through the corner points of the walls. To
  judge the size of the numerical diffusion at shadow edges, look at the row with only the breakwater (Figure 3 (a)).
- There is only one grid, Δx = 10 m, and only 40 directional bins. The quasi-steady solution is the value at which the iteration stops with
  `wf_tol` = 1e-6, and deep in the shadow it differs from the sweep solution by about 0.1 % relative. The unsteady mode (`wf_mode = 1`) is not
  checked here (see unst of test/wfshoal).
- The breakwater touches the western lateral Neumann side, so it is treated as continuing beyond the side. Note that a structure touching a
  lateral Neumann side in a real computation is treated this way ("Scope and restrictions on combinations" in
  [Coastal wave field](../../../docs/en/users_guide/wavefield.md)).

## How to run

```
make
./Run.sh            # serial + reference comparison + 4 checks (about 10 s or less on 1 thread)
./Run_MPI.sh 2      # MPI (2 ranks; the breakwater shadow, the diamond walls and the lateral Neumann sides cross rank boundaries)
python3 Fig.py      # draws Figures 1–3 into figs/ (English: python3 Fig.py en into en/figs/)
```

Pass or fail is decided by the reference comparison (item 1) and `Check_wfshadow.py` (items 2–4). `Run_MPI.sh` checks, with N ranks, base
(items 1–3; ULP = 0 against the serial reference) and aligned (item 4). The reference is regenerated with `./Run.sh -u` only after a human has
checked the results (absolute rule 1 of CLAUDE.md). CI runs the case on every push serially and with MPI (np = 2), and nightly serially, with
MPI (np = 1, 2, 4) and with a `-fcheck=all` build.

| File | Content |
|---|---|
| `make_z.py` | Generates the topography `z.txt` (the input is committed) |
| `param.txt`, `param_aligned.txt` | Parameters per configuration |
| `Run.sh`, `Run_MPI.sh` | Runs and checks (items 1–4) |
| `Check_wfshadow.py` | Checks (items 2–4; standard library only) and the printed geometric-optics comparison |
| `reference/` | `Log.txt`, `wavefield.csv`, `Wh0001.txt` and `param.txt` to compare with, and the build record (`env/`) |
| `Fig.py` | Figures 1–3 (uses the offshore waves, the sweep solution and the wave height functions of `Check_wfshadow.py`) |
| `result/`, `result_aligned/` | Model results |

## Related documents

- [Coastal wave field](../../../docs/en/users_guide/wavefield.md) — side types, cells waves pass and do not pass, number of directional bins, ledger, scope
- [Explanation of the coastal wave field](../../../docs/en/users_guide/wavefield_models.md) §2.4, §3, §4.4 — offshore directional distribution, two-link decomposition and the width of shadow edges, boundaries and wave cells
- [Numerical diffusion by diagonal-edge fluxes](../../../docs/en/users_guide/diagonal_diffusion.md) §5 — crosswind numerical diffusion of the two-link decomposition
- developer.md §90.2 (implementation of stage W1; choice of the two-link decomposition and comparison of shadow-edge widths), §90.3 (verification of stage W1)
- [test/wfshoal](../../wfshoal/en/README.md) (shoaling, refraction and breaking on a beach profile)

## References

[^baldock98]: Baldock, T. E., Holmes, P., Bunker, S. & Van Weert, P. (1998) Cross-shore hydrodynamics within an unsaturated surf zone. Coastal Engineering 34, 173–196.
[^tarboton97]: Tarboton, D. G. (1997) A new method for the determination of flow directions and upslope areas in grid digital elevation models. Water Resour. Res. 33(2), 309–319.
[^xbeach]: Roelvink, D., Reniers, A., van Dongeren, A., van Thiel de Vries, J., McCall, R. & Lescinski, J. (2009) Modelling storm impacts on beaches, dunes and barrier islands. Coastal Engineering 56, 1133–1152. Formulations and defaults are from the XBeach manual (xbeach.readthedocs.io) and the public source code (params.F90).
[^kuik88]: Kuik, A. J., van Vledder, G. Ph. & Holthuijsen, L. H. (1988) A method for the routine analysis of pitch-and-roll buoy wave data. J. Phys. Oceanogr. 18, 1020–1034.
