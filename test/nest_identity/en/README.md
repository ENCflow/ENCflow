# test/nest_identity — With 1:1 self-nesting the child interior agrees with the parent

> English mirror of test/nest_identity/README.md. The Japanese file is the master copy.

[日本語](../README.md)

If the child grid is the same grid as a part of the parent (space ratio r = 1, time ratio r_t = 1), the interpolation to
the band becomes the identity map that puts the value of the overlapping parent cell as it is, and the child interior (the
band excluded) should be bit-identical to the same parent cells. The driver `nestcheck` (`nestcheck.f90`) checks this at
every step on every cell. With two-way nesting the replacement is also the identity, so the test also checks that the
final state of the root is byte-identical to a stand-alone run without nesting. Mix-ups of grids, row order, halos, time
interpolation or replacement appear here as mismatches at ULP 0. The mechanism is in
[Nesting](../../../docs/en/users_guide/nest.md) and the [nesting models](../../../docs/en/users_guide/nest_models.md).

In 11 runs on a wave in wet water (wave) and a basin wetted by rain (chichibu 500 m), one-way, restart, two-way,
conservative correction, groundwater and salt water, and in the wave with the time centering (`f_time_center = 1`) in parent and
child (wave_tc), the difference between the child interior and the parent is 0 at every step.
Non-hydrostatic pressure (nh) is not bit-identical because the CG iteration sequence depends on the domain; the largest
difference is 1.452e-13 m (tolerance 1e-10), and 2.374e-13 m with the time centering added (nhtc). The contrast with a hydrostatic band (nh0) differs by 1.372e-2 m. For Flather
radiation with a still parent, the Log.txt of the child is byte-identical to a stand-alone run with the radiation boundary
only.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: parent and child layout, cells at the child corner, the Flather setup, and the order within one step](figs/setup.webp)

**Figure 1** Setup and comparison. (a) wave: a mound of water at the centre of a closed tank of 100 m square; the central
121 × 121 cells are the child (orange frame). (b) The north-west corner of the child. With ratio 1:1 each child cell lies on
one parent cell; the outer nb cells are the band (yellow) and the rest is the interior that is compared (blue). The dashed
line is the band of the scheme-1 runs (nb = 2). (c) chichibu: a window of 60 × 40 cells including the basin is the child;
the outer 3 cells are the band. (d) flather: the parent is still and only the child of 201 × 201 has its own mound, which
leaves through the radiation boundaries on its four sides. There is no band. (e) The order within one parent step. After
the parent advances, the band of the child receives the parent values at $`t^n`$ and then the child advances; with two-way
nesting the child interior replaces the parent footprint. After each step `nestcheck` compares the child interior with the
parent footprint.

| Item | wave runs | chichibu runs |
|---|---|---|
| Parent | 100 m × 100 m, 385 × 385 cells (Δx = 0.2597 m), flat, n = 0, walls on all four sides | Chichibu 500 m, 112 × 60 cells, 2,870 basin cells, the edge is a wall |
| Child | 121 × 121 (parent cells 133..253). The initial depth is cut from that of the stand-alone run with 17 digits (`nestcheck cut`) | 60 × 40 (parent cells 20..79 × 10..49, 1,884 basin cells). Elevation, river and basin mask are cut verbatim by `cut_chichibu.py` |
| Ratio | r = 1, r_t = 1 (the same Δt for parent and child) | Same |
| Initial state, forcing | Still water 1 m + a mound of radius 15 m and height 1 m (`wave_hump`) | Dry surface, uniform rain 0 → 200 → 0 mm/h (0, 30, 60 min) |
| Δt, duration | 0.05 s × 160 steps = 8 s | 12.5 s × 288 steps = 1 hour |
| Band | `nest_bc = 2` (water level, velocity, edge discharge). nb automatic (3 with scheme 3, 2 with scheme 1) | Same (3 with scheme 3) |
| Output | H every 1 s, Log.txt every 0.5 s | H and Log.txt every 10 min |

| Run | Difference | What is compared |
|---|---|---|
| wave_s1 | Advection scheme 1 (nb = 2); one-way (`nest_fb = 0`) | nestcheck (difference 0) |
| wave | Default scheme 3 (nb = 3); one-way | nestcheck (difference 0) |
| restart | wave_s1 saved and stopped at t = 4 s (rsA), restarted and run to 8 s (rsB); `dir_save` per grid | nestcheck of each leg, rows of Log.txt after the restart |
| chichibu | One-way | nestcheck (difference 0) |
| wave_tw, chichibu_tw | Two-way (`nest_fb = 2`); wave_tw uses the wave_s1 settings | nestcheck, save files of the root |
| wave_fb3, chichibu_fb3 | Two-way + conservative correction (`nest_fb = 3`); wave_fb3 uses the wave_s1 settings | nestcheck, save files of the root |
| chichibu_gw | Two-way + groundwater bucket (`f_gwvertical = 1`) in parent and child; the groundwater storage hg passes through band and replacement | nestcheck, save files of the root |
| wave_salt | Two-way + a surface salt layer (`fn_salt`, initially 0.5 m thick) in parent and child; otherwise the wave_s1 settings. The thickness of the salt water and the remembered discharge of the salt water creeping along the bottom pass through the band, which is 5 wide (automatic) | nestcheck, save files of the root (also `saltwater.dat`) |
| flather | Parent 385 × 385 still; child 201 × 201 (parent cells 93..293) with its own mound, radiation on four sides (`f_bc_* = 2`), `nest_bc = 3`, one-way | Log.txt of the child against a stand-alone run |
| nh | Non-hydrostatic in parent and child (CG, `nh_tol = 1e-12`, whole domain), band φ = parent φ (`nest_nh = 1`) | nestcheck (tolerance 1e-10) |
| nh0 | The child of nh with `nest_nh = 0` (band and margin hydrostatic) | nestcheck values printed only (contrast) |
| nha | Only the child of nh uses the active set (`f_nh_adaptive = 1`); the parent solves the whole domain | nestcheck values printed only |
| wave_tc | The time centering (`f_time_center = 1`) in parent and child of wave; one-way | nestcheck (difference 0) |
| nhtc | The time centering in parent and child of nh | nestcheck (tolerance 1e-10) |

## Theory

**Identity of the band.** With ratio 1:1, child cell $`(i_c, j_c)`$ lies on parent cell $`(i_0 + i_c - 1,\ j_0 + j_c - 1)`$.
The spatial interpolation to the band puts the value of the overlapping parent cell as it is, and the weight of the time
interpolation for r_t = 1 is 0 at the start of the child step, so the band receives the parent values at $`t^n`$. Writing
the set of band cells as $`\mathcal{B}`$, the interior as $`\mathcal{I}`$, and the parent and child states as $`P`$ and
$`C`$,

```math
C^{\,n}_{i_c, j_c} = P^{\,n}_{i_0 + i_c - 1,\ j_0 + j_c - 1}, \qquad (i_c, j_c) \in \mathcal{B}
```

**Induction in the interior.** The initial state is cut from the stand-alone run, so $`C^0 = P^0`$ on the whole footprint.
If $`C^n = P^n`$ on the whole footprint at the start of step n (the band by the assignment above, the interior by the
induction hypothesis), the update of an interior cell reads only values within s cells of itself, so with $`n_b \ge s`$
every value it reads lies in the footprint and equals the parent's. The same operations run in the same order, so

```math
C^{\,n+1}_{\mathcal{I}} = \Phi\left(C^{\,n}\right)_{\mathcal{I}} = \Phi\left(P^{\,n}\right)_{\mathcal{I}} = P^{\,n+1}_{\mathcal{I}}
\qquad \text{if} \quad C^{\,n} = P^{\,n} \ \text{on} \ \mathcal{I} \cup \mathcal{B}, \quad n_b \ge s
```

holds and the interior agrees at every step. s is the stencil width of the advection term: 2 for scheme 1, 3 for schemes 2
and 3. In wave_salt, which carries a salt layer, 1 is added for the rearrangement of the carrying discharge and 2 for the
salt water creeping along the bottom, 5 in all. The automatic band width (`nest_nb = 0`) is set to match (nesting models §7). With one-way nesting the parent is not
affected by the child, so the agreement of the interior is evidence that the interpolation and the band are complete. The
band cells themselves read outside the child (its outer edge) in their update, so they do not equal the parent and are
overwritten by the band assignment of the next step. Only the interior is compared.

**Two-way and conservative correction.** The two-way replacement replaces the parent footprint (band excluded) by the
average of the overlapping r × r child cells. With r = 1 the average is the value of one cell, and by the induction above
the child interior equals the parent, so the replacement does not change the parent. The final state of the root is
therefore byte-identical to the stand-alone run, and the accumulated volume change by replacement is 0. The conservative
correction (`nest_fb = 3`) returns the difference between the parent and child interface discharges along the outer edge
of the replaced area to the parent depth[^berger98][^berger11]; with ratio 1:1 the interface discharges are equal, so the
correction is exactly 0. Field-table quantities such as the groundwater storage hg are also identical through the same
band assignment and replacement. In the two-way configurations the parent footprint (band excluded) is replaced with the
values of the child interior at the end of each parent step, so the agreement checked afterwards by nestcheck holds by
construction (it confirms that the grids are not mixed up). The evidence that the child interior computed the same values as
the parent in a two-way run is the byte identity of the root save files with the stand-alone run (items 4 and 5 of the
criteria).

**Degeneration of Flather.** `nest_bc = 3` places the long-wave characteristic condition[^flather76] on the boundary faces of
the open sides of the child.

```math
u_n = u_{n,e} + \sqrt{\frac{g}{h}}\,\left(\eta - \eta_e\right)
```

With a still parent $`\eta_e = 1`$ m and $`u_{n,e} = 0`$, which is the formula of the existing radiation boundary
(`f_bc_* = 2`; $`\eta_e`$ = reference level, $`u_e = 0`$).

**Non-hydrostatic pressure.** The non-hydrostatic correction solves an elliptic equation for φ over the whole child domain
with CG, so φ in the child interior is set by the boundary conditions of the child. With `nest_nh = 1` the band cells
become known cells (Dirichlet) that hold the parent φ, the linear system of the child interior becomes the restriction of
the parent system to the interior plus known values, and the solution agrees with the restricted parent solution to the
accuracy of the CG residual tolerance. The CG iteration sequence depends on the domain, so the agreement is not bitwise.
`nest_nh = 0` makes the band and a margin inside it (automatically 2H/Δx = 8 cells; developer.md §75) hydrostatic, so φ in
the child interior differs from the parent. Using the active set only in the child adds the truncation error of not solving
the cells outside the active set.

**Time centering.** The time centering (`f_time_center = 1`; [The ENC grid](../../../docs/en/users_guide/encgrid.md)
§6) keeps, for each grid, the values of the advection term of the momentum equation and of the cell depth at the
previous step, and extrapolates them with the present values to the half step ahead. The previous values read by an
interior cell were made one step earlier from the same stencil, when child and parent also agreed over the whole
footprint, so the induction above holds with the same band width. Together with non-hydrostatic pressure the values of
parent and child differ by the rounding of CG. If the choice of whether to extrapolate depended on rounding, that
difference would become a finite one (the bug recorded in developer.md §166.5), and nhtc checks that there is no such
branch.

| Symbol | Meaning | Unit |
|---|---|---|
| $`P^n`$, $`C^n`$ | States of parent and child at step n (depth, velocity, edge discharge) | — |
| $`\mathcal{B}`$, $`\mathcal{I}`$ | Band of the child (outer $`n_b`$ cells) and interior (the remaining cells) | — |
| $`i_0`$, $`j_0`$ | Parent cell on which child cell (1, 1) lies | — |
| $`n_b`$ | Band width | cells |
| $`s`$ | Range of cells read by one step (stencil width of advection) | cells |
| $`\Phi`$ | Update of one step | — |
| $`V`$ | Speed $`\sqrt{u^2 + v^2}`$ (`vv`) | m/s |
| $`u_n`$, $`u_{n,e}`$ | Outward normal velocity at the boundary face of the child, and its parent value | m/s |
| $`\eta`$, $`\eta_e`$ | Water level of the child boundary cell, and its parent value | m |
| $`h`$, $`g`$ | Depth of the child boundary cell, gravitational acceleration | m, m/s² |

There is no comparison with an analytical solution. The baselines are the parent of the same computation (one-way) and a
stand-alone run of the same build; there is no reference.

## Pass criteria

Run.sh (`Run_nest.sh serial`) examines the following 9 items and prints
`nest_identity (serial): verification PASS` when all eight items other than item 8 pass (item 8 only prints values). If a stand-alone run or
a nested run ends with a non-zero exit code, that item fails.

**Definition of agreement in nestcheck.** At each step n (the initial step 0 and after every update), it compares, in the
child interior $`\mathcal{I} = \{ n_b + 1, \dots, n_x - n_b \} \times \{ n_b + 1, \dots, n_y - n_b \}`$, the depth h and the
speed $`V = \sqrt{u^2 + v^2}`$ (`vv`) as held in memory.

```math
\delta_h^{\,n} = \max_{(i_c, j_c) \in \mathcal{I}} \left\lvert h^{C}_{i_c, j_c} - h^{P}_{i_0 + i_c - 1,\ j_0 + j_c - 1} \right\rvert, \qquad
\delta_V^{\,n} = \max_{(i_c, j_c) \in \mathcal{I}} \left\lvert V^{C}_{i_c, j_c} - V^{P}_{i_0 + i_c - 1,\ j_0 + j_c - 1} \right\rvert
```

It passes if $`\delta_h^{\,n} \le \tau`$ and $`\delta_V^{\,n} \le \tau`$ at every step after an update; a step that exceeds
either counts as a mismatched step and `nestcheck` ends with exit code 1. The tolerance τ is 1e-10 for the non-hydrostatic
runs and 0 otherwise.

1. wave_s1, wave: nestcheck (τ = 0).
2. restart: nestcheck (τ = 0) passes for both rsA and rsB, and in each Log.txt of parent and child every row of rsB after
   the restart row (t > 4 s) appears verbatim in the Log.txt of the uninterrupted wave_s1 (with at least 2 such rows). The
   row at the restart time is not compared because its interval statistics (Runge, maxima) have not accumulated.
3. chichibu: nestcheck (τ = 0).
4. Two-way (wave_tw, chichibu_tw): nestcheck (τ = 0) passes, and the save files `state.dat` and `swflow_enc.dat` of the
   root are byte-identical (`cmp`) to the same files of the stand-alone run.
5. Conservative correction and field table (wave_fb3, chichibu_fb3, chichibu_gw, wave_salt): the same as item 4.
   wave_salt also compares `saltwater.dat`, which holds the thickness of the salt water and the discharge of the bottom
   current.
6. flather: the `Log.txt` of the child is byte-identical (`cmp`) to the `Log.txt` of the stand-alone run with the
   radiation boundary only.
7. nh: nestcheck (τ = 1e-10).
8. nh0, nha: nestcheck runs with τ = 1e-10 and its values are printed only; they do not enter the verdict.
9. Time centering: nestcheck of wave_tc (τ = 0) and nestcheck of nhtc (τ = 1e-10).

## Results

![Results: differences in the band and the interior, per-step difference of the non-hydrostatic runs, Logs of restart and Flather](figs/result.webp)

**Figure 2** What was compared. (a) The depth along the centre row of the child at t = 5 s for wave. The line is the parent
footprint cells and the open circles the child. The child departs from the parent only in the band (yellow). (b)
Differences at the outputs of wave (every 1 s). The interior max|child − parent| (blue) is 0 at every time; the band
max|child − parent| (orange, not judged) reaches 0.2076 m. Green is the parent max|h − h₀| in the band: waves reach the band
from 1 s. (c) The same for chichibu (every 10 min); green is the largest parent depth in the band. (d) The interior max|dh|
of nestcheck at every step for the non-hydrostatic runs (log scale). Grey is the tolerance, ≤ 1e-10. (e) Restart. The
largest depth in Log.txt of wave_s1, uninterrupted (lines) and restarted at t = 4 s (markers). (f) The domain-mean depth S
of the flather child. The stand-alone run (line) and the nested child (markers) coincide, and the parent stays at 1 m. The
depths in the output files have 4 decimals, so the differences in (b) and (c) have a resolution of 1e-4 m (nestcheck judges
the values in memory).

| Run | Steps | Mismatched steps | Largest h difference (m) | Largest vv difference (m/s) | Other checks and output |
|---|---|---|---|---|---|
| wave_s1 | 160 | 0 | 0 | 0 | — |
| wave | 160 | 0 | 0 | 0 | — |
| restart | 80 + 80 | 0 | 0 | 0 | Rows of Log.txt after the restart (8 rows, 4.5–8.0 s, for parent and child) verbatim in the uninterrupted run |
| chichibu | 288 | 0 | 0 | 0 | — |
| wave_tw | 160 | 0 | 0 | 0 | Both root save files identical to the stand-alone run; volume change over 160 replacements 0 m³ |
| chichibu_tw | 288 | 0 | 0 | 0 | Same; volume change over 288 replacements 0 m³ |
| wave_fb3 | 160 | 0 | 0 | 0 | Same; conservative correction 0 m³, cells clamped to zero 0 |
| chichibu_fb3 | 288 | 0 | 0 | 0 | Same |
| chichibu_gw | 288 | 0 | 0 | 0 | Both root save files identical to the stand-alone run; volume change 0 m³ |
| wave_salt | 160 | 0 | 0 | 0 | All three root save files (also `saltwater.dat`) identical to the stand-alone run; volume change 0 m³ |
| flather | 160 | — | — | — | Log.txt of the child identical to the stand-alone run (804 Flather cells) |
| nh | 160 | 0 (τ = 1e-10) | 1.452e-13 | 1.345e-13 | — |
| nh0 (contrast) | 160 | 160 | 1.372e-2 | 4.360e-2 | Not judged |
| nha | 160 | 92 | 3.006e-4 | 7.883e-4 | Not judged |
| wave_tc | 160 | 0 | 0 | 0 | — |
| nhtc | 160 | 0 (τ = 1e-10) | 2.374e-13 | 1.954e-13 | — |

- All eight items pass, and Run.sh prints `nest_identity (serial): verification PASS`.
- Waves reach the band from the first output. The edge of the mound (15 m from the centre) lies just inside the edge of the
  child (15.7 m from the centre); the parent max|h − h₀| in the band of wave is 0.0000 m (4 decimals) at t = 0, 0.0507 m at
  1 s and at most 0.2395 m at 3 s (Figure 2b).
- In the output files the band values of the child differ from the parent (at most 0.2076 m at 5 s for wave and 0.0145 m
  at 60 min for chichibu). The output is written after the child step, when the band holds the values the child updated
  itself. The interior difference is 0 at every output.
- The accumulated volume added to the child by overwriting the band (band replacement volume in the screen output) is
  −309.73 m³ (sum of absolute values 315.41 m³) for wave, −308.78 m³ (314.73 m³) for wave_s1 and its two-way,
  conservative-correction and salt runs, 9.0808e5 m³ (2.3171e6 m³) for chichibu and its two-way and conservative-correction runs,
  and 7.8952e5 m³ (1.9778e6 m³) for chichibu_gw. Because the band values after the child step differ from the parent (the
  item above), it is not 0 even with ratio 1:1. On land the rain falling on the band is also overwritten by the parent
  values, so the water budget of the child is reconciled by adding this volume (nesting models §6).
- The nh difference stays between 3.553e-15 and 1.452e-13 m over all steps; the largest (step 126) is about 1/700 of the
  tolerance 1e-10.
- The nhtc difference stays between 3.553e-15 and 2.374e-13 m over all steps (the largest at step 142), the same order
  as for nh (the largest is 1.6 times that of nh): the extrapolation of the time centering does not turn the rounding
  differences of CG into a finite difference. wave_tc is 0 at every step, like wave without the time centering.
- nha stays at or below 1e-10 up to step 68; from step 69 (t = 3.45 s) the truncation error of the active set appears, at
  most 3.006e-4 m (step 75). The value 3.4e-4 m without the seeds from the band (cells adjacent to the band added to the
  active set) is a computation not in Run.sh (developer.md §75).
- nh0 disagrees from step 1, at most 1.372e-2 m (step 69). It shows that without the parent φ in the band the child
  interior does not match the parent.
- S of the flather child stays at 1.07711535455695 m until 2 s; from 2.5 s the mound leaves through the radiation
  boundaries on the four sides, and S is 0.98020423778815 m at 8 s (S of the parent stays at 1 m). Why it falls below the
  still level of 1 m by 8 s is not isolated in this test (the nested child and the stand-alone run give the same values).

## Limitations

- Only ratio 1:1 is checked. The interpolation weights for r > 1, the time interpolation for r_t > 1, the average over r × r
  cells and a non-zero conservative correction all degenerate to the identity here and are not exercised. Their accuracy is
  shown in [examples/nest_reflect](../../../examples/nest_reflect/en/README.md), which compares two-way nesting with
  ratios 3 and 5 against a uniform fine grid.
- The values of the band cells are not compared (as the results show, they differ from the parent by design).
- The Flather identity holds only with a still parent. With a flowing parent $`u_{n,e} \ne 0`$, and differing from the
  existing radiation boundary is the correct behaviour.
- Non-hydrostatic pressure is judged with a tolerance of 1e-10, not bitwise. The output does not depend on the number
  of OpenMP threads (bit-identical with 1, 2 and 4 threads). The nh and nhtc differences are of the size of rounding,
  so their values can vary with the build (compiler, optimization options, machine).
- The time centering is checked only one-way on the wave in wet water (wave_tc, nhtc). Run.sh has no run with the time
  centering on chichibu, which wets and dries, or with two-way nesting or a restart.
- There is one child; multiple levels, several children and operation from BMI are not checked. The same identity through
  BMI is checked by [test/bmi_nest](../../bmi_nest/en/README.md).
- `nestcheck` links `libencflow.a` through the test-side Makefile with the settings of `make.inc`. Rebuilding only src
  with a command-line setting (for example `make OPT=fast`) leaves `nestcheck` at the settings of `make.inc`, and the
  floating-point handling (such as the FTZ/DAZ = flushing denormals to zero that the `-ffast-math` of `-Ofast` sets) can
  differ from the main program, so the results may no longer agree. To check with other optimization, change `make.inc`
  and rebuild both (the pitfall in developer.md §72).

## How to run

```
make                # build nestcheck and link encflow (Run.sh also calls make)
./Run.sh            # serial (16 nestcheck runs and 8 encflow runs; about 13 minutes or less)
./Run_MPI.sh 2      # MPI (N ranks; default 2)
python3 Fig.py      # draw Figures 1 and 2 into figs/ (English: python3 Fig.py en, into en/figs/)
```

There is no comparison with a reference. The exit codes of nestcheck, `cmp` and the matching of Log.txt rows in Run.sh (the
body is `Run_nest.sh`) decide pass or fail. `./Run_MPI.sh N` runs the same configurations with the same criteria on N ranks
(the stand-alone runs also use the same N ranks; it does not compare with the serial results).
The nightly CI (rest-serial in `nightly.yml`) runs `Run.sh` (not `Run_MPI.sh`).

| File | Contents |
|---|---|
| `nestcheck.f90` | Verification driver: `cut` (writes a window of the initial depth of a stand-alone grid with 17 digits) and `run <root param> <i0> <j0> <nb> [tolerance]` (compares at every step) |
| `cut_chichibu.py` | Cuts windows of elevation, river and basin mask of chichibu verbatim (`data_chichibu_child/`) |
| `Makefile` | Builds `nestcheck` (`nestcheck_mpi` with MPI) from `libencflow.a` and links `../../bin/encflow` |
| `nest_<run>.txt` | List of nested grids (the root and one child, and the parent cell on which child cell (1, 1) lies). In wave (without quotes) and wave_s1 (with quotes) the path of the child starts with `./`, which also confirms that a path containing `/` is read |
| `param_<run>_root.txt`, `_child.txt`, `_single.txt` | Parameters of parent, child and stand-alone run |
| `Run.sh`, `Run_MPI.sh`, `Run_nest.sh` | Runs and criteria (the body is `Run_nest.sh`) |
| `Fig.py` | Figures 1 and 2 |
| `result_<run>_root/`, `_child/`, `_single/` | Results of parent, child and stand-alone run |
| `save_<run>_root/`, `_single/` | Save files of the root and the stand-alone run for two-way and similar runs (compared by `cmp`) |
| `Screen_<run>.log` | Screen output (including the per-step values of nestcheck and the nesting summary) |

## Related documents

- [Nesting](../../../docs/en/users_guide/nest.md) — placing child grids, band, replacement, restart
- [Nesting models](../../../docs/en/users_guide/nest_models.md) §3 (non-hydrostatic child grids), §4 (Flather radiation),
  §6 (replacement and conservative correction), §7 (basis of the default band width)
- developer.md §72 (one-way band Dirichlet, two-way, r_t > 1, field tables, with verification and pitfalls), §74 (Flather
  radiation), §75 (the φ band for non-hydrostatic pressure), §166 (time centering)
- [The ENC grid](../../../docs/en/users_guide/encgrid.md) §6 — time integration and the time centering (`f_time_center`)
- [test/bmi_nest](../../bmi_nest/en/README.md), [test/nest_twin](../../nest_twin/en/README.md),
  [examples/nest_reflect](../../../examples/nest_reflect/en/README.md)

## References

[^flather76]: Flather, R. A. (1976): A tidal model of the north-west European continental shelf. *Mém. Soc. R. Sci. Liège*, 6(10), 141–164.
[^berger98]: Berger, M. J. and LeVeque, R. J. (1998): Adaptive mesh refinement using wave-propagation algorithms for hyperbolic systems. *SIAM J. Numer. Anal.*, 35(6), 2298–2316.
[^berger11]: Berger, M. J., George, D. L., LeVeque, R. J. and Mandli, K. T. (2011): The GeoClaw software for depth-averaged flows with adaptive refinement. *Adv. Water Resour.*, 34, 1195–1206.
