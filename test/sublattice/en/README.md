# test/sublattice — how fast the advection term removes the diagonal sub-lattice (checkerboard) mode, measured for each scheme in a frictionless closed tank

> English mirror of test/sublattice/README.md. The Japanese file is the master copy.

[日本語](../README.md)

The diagonal links of the ENC grid connect only cells with the same parity of $`i + j`$, so a vortex rotating in
opposite directions on the even and the odd cells (the diagonal sub-lattice mode) does not change the water level, and
the pressure term does not act on it. This case places a one-cell gyre and its sub-lattice mode in a frictionless
closed tank, and measures, for each scheme, how fast the advection term
([advection schemes](../../../docs/en/users_guide/advection.md)) removes the mode and whether it keeps the smooth gyre.
Pass or fail is decided by whether more than half of the smooth gyre remains after one hour; how the mode decays is
shown as a record (there is no comparison with a reference).

With the default scheme 3, the sub-lattice mode laid on the background gyre (mixed) falls to 0.033 of its initial
amplitude in the first 5 minutes (e-folding time 88 s), and after one hour 0.980 (smooth) and 0.915 (background of
mixed) of the smooth gyre remain. The sub-lattice mode without a background flow (alternating) decays slowly, and
0.027 of it remains after one hour.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: tank and gyre, sub-lattice mode, initial velocity on the middle column](figs/setup.webp)

**Figure 1** Setup. (a) Plan. The four sides of the 1 km square tank are walls, and the lines are contours of the
stream function ψ of the initial gyre (clockwise). (b) The sub-lattice mode (alternating) in 4 × 4 cells next to the
north wall. The diagonal links (thin lines) connect only cells of the same parity (same colour), and the axis links
(thick grey lines) connect cells of different parity. Neighbouring cells have opposite velocities, so the velocity
on an axis edge (the mean of the two cells) is 0. (c) Initial u on the middle column (x = 495 m). The three
configurations differ only in the factor $`a_\mathrm{sm} + a_\mathrm{alt}(-1)^{i+j}`$ applied to the gyre.

| Item | Value |
|---|---|
| Domain and grid | 1 km × 1 km, Δx = Δy = 10 m (100 × 100 cells) |
| Terrain and roughness | flat (z = 0), Manning roughness n = 0 (no friction) |
| Boundaries | default impermeable walls on all four sides |
| Initial state | still water h0 = 5 m with a one-cell gyre (`f_user_routine = "gyre_*"`). Largest velocity V0 = 0.2 m/s |
| Advection term | `f_advection_scheme = 3` (default; momentum-conservative + MUSCL). The other advection items are defaults too |
| Time | dt = 0.5 s (Cn = √(g h0) dt/Δx = 0.35), 1 hour |
| Output | distributions of u and v every 5 minutes (`f_out_u = 1`, `f_out_v = 1`) |

| Configuration | Initial factors (a_sm, a_alt) | Check |
|---|---|---|
| `param.txt` (alternating) | (0, 1): the sub-lattice mode only (`gyre_alternating`) | none (decay shown) |
| `param_smooth.txt` (smooth) | (1, 0): the gyre not split by parity (`gyre_smooth`). Control | what remains of the smooth gyre |
| `param_mixed.txt` (mixed) | (1, 0.5): the sub-lattice mode laid on the smooth gyre (`gyre_mixed`). The situation of real runs with a background flow | what remains of the background gyre (decay of the mode shown) |
| `param_s1.txt` and 5 more | the three above with schemes 1 and 2 (`f_advection_scheme = 1, 2`). Run by `./Run.sh -s` | shown only |

## Theory

**Initial gyre.** x is measured eastwards from the west wall and y southwards from the north wall (v is positive
southwards).

```math
\psi = A\sin\frac{\pi x}{L}\,\sin\frac{\pi y}{L},
\qquad
u_p = \frac{\partial\psi}{\partial y},\quad v_p = -\frac{\partial\psi}{\partial x},
\qquad
A = \frac{V_0 L}{\pi}
```

The initial velocity of cell (i, j) is this $`(u_p, v_p)`$ evaluated at the cell centre and multiplied by the factor
$`a_\mathrm{sm} + a_\mathrm{alt}(-1)^{i+j}`$ (`gyre` in `src/user_initial.f90`). The normal velocity is 0 at the walls,
and so is the divergence.

**The smooth gyre should be kept.** ψ is an eigenfunction of the Laplacian ($`\nabla^2\psi = -2(\pi/L)^2\psi`$), so the
vorticity is a function of the stream function, and the flow is a steady solution of inviscid two-dimensional flow
(with the water surface taken as flat). The Froude number is $`V_0/\sqrt{g h_0}`$ = 0.03, and the surface changes
little. Without friction the kinetic energy should be conserved; what is lost is numerical dissipation of the
advection term.

**Sub-lattice mode.** The initial velocity on an axis edge of the ENC grid [^tada26] is the mean of the two cells,
which have different parity, so the part of the sub-lattice mode on it is 0. The mode lives only on the diagonal edges
(two cells of the same parity). No water goes in or out (divergence 0), so the water level does not change and the
pressure term does not act. There is no friction either, so only the advection term can remove this mode.

**Amplitude written out.** The cell velocity written out is the mean of the normal velocities of the eight edges,
weighted by passage width, and the weights of the diagonal edges sum to $`p_d`$
([ENC grid](../../../docs/en/users_guide/encgrid.md) §4). The sub-lattice mode lives only on the diagonal edges, so
the amplitude written out becomes $`p_d`$ = 0.586 times as large once the computation starts (the output at t = 0 is
the initial value as given).

**Damping in schemes 2 and 3.** In the control volume of a diagonal edge of the momentum-conservative form (schemes
2 and 3) [^sd03], the upwind value on the inflow side of a lateral face is the mean of the two parallel links of
opposite parity before and after the face (advection.md §4.2). For the sub-lattice mode that value is $`-u_e`$, the
opposite sign of the edge's own velocity $`u_e`$, so the difference in momentum carried by the flow entering across the
lateral faces reduces the mode through the advection term. The flow across the lateral faces is mainly the background
gyre in mixed and the mode's own flow in alternating. MUSCL [^vanleer79] in scheme 3 is used only on the
flow-direction faces, and the lateral faces are first-order upwind as in scheme 2
([numerical diffusion by diagonal-edge fluxes](../../../docs/en/users_guide/diagonal_diffusion.md) §1).
`f_advection_lateral = 2` (default) does not lower a parallel link flowing against the edge. Lowering it would remove
the damping of the sub-lattice mode without a background flow (developer.md §113.9).

**Scheme 1.** It is a non-conservative form that takes cell-centred gradients from differences with the eight
neighbours and mixes cells of different parity, so it acts on this mode differently (advection.md §3).

| Symbol | Meaning | Unit |
|---|---|---|
| $`\psi`$, $`A`$ | stream function, its amplitude $`V_0 L/\pi`$ | m²/s |
| $`u`$, $`v`$ | eastward and southward velocity | m/s |
| $`u_p`$, $`v_p`$ | shape of the initial gyre | m/s |
| $`V_0`$ | largest velocity of the gyre (0.2) | m/s |
| $`L`$ | side of the tank (1000) | m |
| $`a_\mathrm{sm}`$, $`a_\mathrm{alt}`$ | initial factors, amplitudes projected from the output | − |
| $`p_d`$ | diagonal share `p_diagratio` (default 2/(2+√2)) | − |
| $`u_e`$ | velocity of a diagonal edge (part of the mode) | m/s |
| $`\tau`$ | e-folding time | s |

## Pass criteria

After checking the kind of build (`../Scripts/Check_mode.sh serial`), `./Run.sh` runs `param.txt`,
`param_smooth.txt` and `param_mixed.txt`, and `Check_sublattice.py` projects the u and v distributions of each result
onto the shape of the initial gyre. There is no comparison with a reference.

**Projected amplitudes.** From u and v at each output time, with sums over all cells,

```math
a_\mathrm{alt} = \frac{\sum s\,(u\,u_p + v\,v_p)}{\sum (u_p^2 + v_p^2)},
\qquad
a_\mathrm{sm} = \frac{\sum (u\,u_p + v\,v_p)}{\sum (u_p^2 + v_p^2)},
\qquad
s = (-1)^{i+j}
```

are computed and tabulated together with the kinetic energy ratio $`\sum(u^2 + v^2)/\sum(u_0^2 + v_0^2)`$.

**Check.** More than half of the smooth gyre of smooth and of the background gyre of mixed must remain after one hour.
The test passes (PASS) when both hold.

```math
\frac{a_\mathrm{sm}(3600\ \mathrm{s})}{a_\mathrm{sm}(0)} > 0.5
```

**Values shown only.** $`a_\mathrm{alt}(3600\ \mathrm{s})/a_\mathrm{alt}(0)`$ and the e-folding time τ of alternating and
mixed. If $`a_\mathrm{alt}`$ exceeds 5 % of its initial value at three or more output times, τ is obtained from the slope
of the least-squares line of $`\ln a_\mathrm{alt}`$ against time at those times (τ = −1/slope); otherwise from the
first interval as $`\tau = -\Delta t/\ln(a_1/a_0)`$ (Δt = 300 s). `Run.sh` does not pass `--require-decay`, so τ is not
part of the check. The results of schemes 1 and 2 by `./Run.sh -s` are also shown only and do not enter the exit code.

**MPI.** At the end, `./Run.sh` puts a copy of `result_mixed/Log.txt` in `result_serial/`. `./Run_MPI.sh N` runs
`param_mixed.txt` on N ranks and, besides the check of mixed, requires `Log.txt` to be byte-identical to the copy
(cmp).

## Results

![Results: amplitude of the sub-lattice mode, amplitude of the smooth gyre, kinetic energy](figs/result.webp)

**Figure 2** (a) Amplitude of the sub-lattice mode of alternating (relative to the initial value, logarithmic). The
dotted line is the share of the diagonal edges in the amplitude written out, $`p_d`$. (b) Sub-lattice mode of mixed.
Below 2e-5 of the initial value the output rounding (u and v with 4 decimals) dominates, and those values are not
drawn. (c) Amplitude of the smooth gyre (check). Solid lines are smooth, dashed lines the background gyre of mixed,
grey the pass range (> 0.5). (d) Kinetic energy of smooth. The τ in the legends is the value of the check's formula.
Schemes 1 and 2 are the results of `./Run.sh -s`.

| Configuration and quantity | Scheme 3 (default) | Scheme 2 | Scheme 1 |
|---|---:|---:|---:|
| alternating: $`a_\mathrm{alt}`$ relative to initial (5 min / 60 min) | 0.178 / 0.027 | 0.178 / 0.028 | 0.402 / 0.097 |
| alternating: τ | 1,116 s | 1,127 s | 1,941 s |
| mixed: $`a_\mathrm{alt}`$ relative to initial (5 min) | 0.033 | 0.032 | 0.284 |
| mixed: τ | 88 s | 87 s | 363 s |
| mixed: background gyre $`a_\mathrm{sm}`$ relative to initial (5 min / 60 min) | 0.936 / 0.915 | 0.935 / 0.910 | 0.944 / 0.920 |
| smooth: $`a_\mathrm{sm}`$ relative to initial (60 min) | 0.980 | 0.974 | 0.985 |
| smooth: kinetic energy ratio (60 min) | 0.961 | 0.950 | 1.019 |

- Check: smooth keeps 0.980 and the background gyre of mixed 0.915, both far above 0.5, so the test passes (schemes 1
  and 2 are above it too).
- mixed (scheme 3): the sub-lattice mode falls to 0.033 of its initial amplitude in the first 5 minutes. τ = 88 s is
  obtained from this single interval and includes the factor $`p_d`$ of the amplitude written out (without it, the
  decay over 5 minutes corresponds to τ ≈ 104 s).
- The decay then slows down (τ of each interval between 5 and 25 minutes is 183–211 s) and reaches the output rounding
  at 30 minutes.
- The background gyre of mixed loses 6.4 % in the first 5 minutes, while the sub-lattice mode decays (0.936; smooth
  0.998), and afterwards decays at about the same pace as smooth (0.978 times from 5 to 60 minutes, smooth 0.982
  times). When the mode dies out, it takes part of the background flow with it.
- alternating: without a background flow the decay is slow; 0.178 remains at 5 minutes (including the factor
  $`p_d`$) and 0.027 at 60 minutes. τ of each interval from 5 to 60 minutes is 1,619–1,919 s, and τ = 1,116 s of the
  check's formula comes out shorter because the fit includes the value at t = 0. A sub-lattice mode where the flow is
  at rest survives for tens of minutes with the advection term alone.
- Scheme 2 removes the sub-lattice mode in about the same way as scheme 3. Scheme 3 keeps the smooth gyre better
  (0.980 and 0.974 at 60 minutes, kinetic energy 0.961 and 0.950).
- Scheme 1 removes the sub-lattice mode of mixed 4 times more slowly (τ 363 s); τ of the intervals grows from 457 s to
  2,673 s, and 0.004 still remains at 60 minutes. In smooth, the kinetic energy grows to 1.019 times while
  $`a_\mathrm{sm}`$ falls to 0.985. Energy growing in a frictionless closed tank without forcing is a physically wrong
  result (scheme 1 is the non-conservative form kept to reproduce old versions; advection.md §3).

## Limitations

- The check only requires more than half of the smooth gyre to remain, so it detects only gross destruction. The
  decay rate of the sub-lattice mode is only shown and does not fail the test when it becomes slower (`Run.sh` does
  not pass `--require-decay`).
- Only a flat, frictionless, deep (5 m), slow (Froude number 0.03) flow with one grid spacing (10 m) and one gyre size is
  covered. Bed friction (another source of damping of the mode in real runs), wet–dry edges, and one-sided lateral
  faces facing walls or dry cells (advection.md §4.2) are not included.
- Output is every 5 minutes, so τ of mixed is obtained from the first single interval and includes the factor
  $`p_d`$ of the amplitude written out. The decay departs from an exponential and cannot be expressed by a single τ.
- alternating is a sub-lattice mode where there is no flow. How far a checkerboard pattern survives in a real run
  depends on the background flow and friction. The check in examples (tsunami_town, timberyard) is in
  [numerical diffusion by diagonal-edge fluxes](../../../docs/en/users_guide/diagonal_diffusion.md) §4.4 and is not
  repeated in this case.
- The results of schemes 1 and 2 are produced only by `./Run.sh -s`, and the MPI check covers mixed only.

## How to run

Run everything directly in `test/sublattice`.

```
make
./Run.sh            # serial; runs the three configurations and checks them (about 7 min)
./Run.sh -s         # also runs and shows the six configurations of schemes 1 and 2
./Run_MPI.sh 2      # MPI (N ranks, default 2); runs param_mixed.txt, checks it, byte-compares with result_serial/
python3 Fig.py      # draws Figures 1 and 2 into figs/ (python3 Fig.py en draws the English ones into en/figs/)
```

| File | Contents |
|---|---|
| `param.txt`, `param_smooth.txt`, `param_mixed.txt` | alternating, smooth, mixed (scheme 3) |
| `param_s1.txt`, `param_smooth_s1.txt`, `param_mixed_s1.txt`, `*_s2.txt` | the same three configurations with schemes 1 and 2 (`./Run.sh -s`) |
| `Check_sublattice.py` | table of projected amplitudes and kinetic energy, e-folding time, check (arguments: result directory and alternating, smooth or mixed) |
| `Run.sh`, `Run_MPI.sh` | run and check |
| `Fig.py` | Figures 1 and 2 |
| `result/`, `result_smooth/`, `result_mixed/` | results (distributions of u, v and H, `Log.txt`). `-s` adds `result_s1/` and the others |
| `result_serial/` | copy of `result_mixed/Log.txt` left by `Run.sh` (compared by `Run_MPI.sh`) |

## Related documents

- [Numerical diffusion by diagonal-edge fluxes](../../../docs/en/users_guide/diagonal_diffusion.md) §4.4 — how the
  sub-lattice mode arises and its effect in real runs
- [Advection schemes](../../../docs/en/users_guide/advection.md) §3, §4.2 — scheme 1, and the control volume and
  lateral faces of the momentum-conservative form
- [ENC grid](../../../docs/en/users_guide/encgrid.md) §4 — reconstruction of cell velocities
- [advection_design.md](../../../docs/advection_design.md) §6 (Japanese) — geometry of the lateral faces and the
  measurement with this case
- developer.md §68.36 (the sub-lattice mode and its measurement), §68.37 and §68.39 (one-sided lateral faces),
  §113.9 and §114 (the four advection items and parallel links flowing against the edge)
- [test/dambreak](../../dambreak/en/README.md) — the Stoker bore (check that the treatment of the lateral faces does
  not change the leading term for smooth fields)

## References

[^tada26]: Tada, T. (2026): An eight-neighborhood connected collocated grid scheme for overland flow simulation. *Hydrological Research Letters*, 20(2), 113–118. doi:10.3178/hrl.25-00052. (the original paper of the ENC grid: the eight-neighborhood connected collocated grid and the passage-width allocation)
[^sd03]: Stelling, G. S. and Duinmeijer, S. P. A. (2003): A staggered conservative scheme for every Froude number in rapidly varied shallow water flows. *Int. J. Numer. Meth. Fluids*, 43, 1329–1354. (momentum-conservative advection; adopted by SWASH, D-Flow FM and 3Di)
[^vanleer79]: van Leer, B. (1979): Towards the ultimate conservative difference scheme V. A second-order sequel to Godunov's method. *J. Comput. Phys.*, 32, 101–136. (MUSCL and the limiter)
