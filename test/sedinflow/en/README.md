# test/sedinflow — Ledger closure of sediment in segment inflow (inflow_cs / inflow_qs)

> English mirror of test/sedinflow/README.md. The Japanese file is the master copy.

[日本語](../README.md)

When a segment inflow (`&list_bound_inflow`) is given a time series of sediment concentration `inflow_cs` or sediment
discharge `inflow_qs`, sediment enters together with the water. This case pours a constant discharge and concentration
for 8 seconds from the west edge into a dry, closed domain and checks that the total solids in the domain (suspended
sediment plus bed change) equal the total inflowing sediment, "discharge × concentration × time", to machine precision
(difference −2.1e-17 m³). The configuration given as sediment discharge is converted to the equivalent concentration and
gives the same result. Its use is described in the user's guide,
[boundary conditions: segment inflow](../../../docs/en/users_guide/boundary.md#segment-inflow-list_bound_inflow).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: closed flat domain, inflow segment on the west edge, and the solid ledger](figs/setup.webp)

**Figure 1** Setup. (a) Plan. Walls surround a flat, dry bed 101 m square, and a discharge Q = 5 m³/s enters through a
segment of 11 cells on the west edge. (b) The inflow segment, enlarged. The inflow is spread evenly over the outer faces
of the segment (unit discharge 0.455 m²/s). (c) The solid ledger. The inflowing sediment becomes suspended sediment in the
water column and exchanges pickup and settling with the bed. With walls all around, the sum of the two equals what came
in.

| Item | Value |
|---|---|
| Domain, grid | 101 m × 101 m, 101 × 101 cells (Δx = 1 m). Flat (z = 0), roughness n = 0.03, walls on all sides |
| Initial state | dry bed (h₀ = 0), soil sd₀ = 10 m |
| Inflow | 11 west-edge cells (1, 45)–(1, 55), total discharge Q = 5 m³/s constant, `inflow_dist = 0` (uniform) |
| Sediment inflow | configuration 1 `param.txt`: concentration `inflow_cs` = 0.001 (by volume). Configuration 2 `param_qs.txt`: sediment discharge `inflow_qs` = 0.005 m³/s (= C·Q; exclusive with the concentration) |
| Suspended sediment | `f_suspend = 1`, `f_esform = 1` (simple equilibrium-concentration formula), grain size 0.2 mm (Rubey settling velocity 2.528e-2 m/s), `susp_tausc = 0.05`, `susp_esa = 1e-4`, `susp_beta = 1`, porosity λ = 0.4 (default) |
| Time | dt = 0.1 s, 8 s. Landform update every step (`dt_geomorph = 0`, `morfac = 1`) |
| Output | `save/state.dat` (state at t = 8 s: h, z, sd, hs and so on). Run.sh copies the state of configuration 1 to `save_serial/` |

## Theory

**Inflowing sediment.** A segment inflow distributes the total discharge $`Q`$ over the open faces of the segment
(`inflow_dist = 0` makes the unit discharge uniform). With a concentration, the water volume entering through each inflow
face times the concentration $`C`$ is added to the suspended sediment $`h_s`$ as solids. With a sediment discharge, it is
converted every step to the equivalent concentration $`C = Q_s/Q`$ (nothing enters while $`Q = 0`$, and
$`Q_s/Q \ge 1`$ is clipped to 1 with a warning at the end). The distribution is the same as for the water, so the solids
entering the whole segment in one step are $`C\,Q\,\Delta t`$ whatever the distribution mode.

**Solid ledger.** Suspended sediment is advected with the same edge fluxes as the water (in flux form, so the total is
kept) and exchanges with the bed by

```math
\Delta h_s = w_f\left(C_{eq} - \beta\,C\right)\Delta t,
\qquad
\Delta z = -\frac{\texttt{morfac}}{1-\lambda}\,\Delta h_s
```

(`morfac = 1`). In a dry cell the suspended part returns to the bed. None of these processes changes
$`h_s + (1-\lambda)z`$ in a cell or its total, so in a domain closed by walls

```math
\sum_{cells}\left[h_s + (1-\lambda)(z - z_0)\right]\Delta x\,\Delta y = \sum_{n} C\,Q\,\Delta t = C\,Q\,t_t = 0.001 \times 5 \times 8 = 0.04\ \mathrm{m^3}
```

holds to round-off. Likewise for the water, $`\sum h\,\Delta x\,\Delta y = Q\,t_t`$ = 40 m³ (no rain, no infiltration).
With the sediment discharge, $`C = Q_s/Q`$ = 0.005/5 = 0.001, the same concentration as configuration 1.

| Symbol | Meaning | Unit |
|---|---|---|
| $`Q`$ | total discharge of the segment (`inflow_val`) | m³/s |
| $`C`$ | volume concentration of the inflow (`inflow_cs`, or $`Q_s/Q`$) | − |
| $`Q_s`$ | sediment discharge of the inflow (solid volume; `inflow_qs`) | m³/s |
| $`h_s`$ | suspended sediment (solid volume in the water column / area) | m |
| $`z,\ z_0`$ | ground elevation, initial ground elevation | m |
| $`\lambda`$ | porosity (`fluv_porosity`) | − |
| $`w_f,\ C_{eq},\ \beta`$ | settling velocity, equilibrium concentration, near-bed concentration factor (`susp_beta`) | m/s, −, − |
| $`t_t`$ | run time (8 s) | s |

## Pass criteria

1. **Solid ledger** (`Check_sedinflow.py save`; ./Run.sh runs it once after configuration 1 and once after
   configuration 2): PASS if, over all cells (1 m²) of `save/state.dat`,

   $`\lvert \sum h_s + (1-\lambda)\sum (z - z_0) - C\,Q\,t_t \rvert < 10^{-9}`$ m³, $`C\,Q\,t_t`$ = 0.04 m³, λ = 0.4

   If both pass, ./Run.sh prints PASS and exits with 0. The maximum suspended sediment and $`\sum h`$ printed alongside
   are for reference and are not judged.
2. **MPI** (./Run_MPI.sh N): runs configuration 1 alone on N ranks, applies the same ledger check, and also checks with
   `cmp` that `save/state.dat` is byte-identical to the serial `save_serial/state.dat`.

There is no comparison with a reference (Compare_ref.sh).

## Results

![Results: maps of depth, suspended sediment and bed change, and the solid ledger](figs/sedinflow.webp)

**Figure 2** t = 8 s. (a)–(c) Depth, suspended sediment and bed change of configuration 1 (the blue line on the west edge is
the inflow segment; configuration 2 is the same). (d) The parts of the solid ledger. (e) Absolute ledger difference and
the tolerance (grey, < 1e-9 m³). The water ledger is a reference value and is not judged.

| Quantity | Configuration 1 (concentration) | Configuration 2 (sediment discharge) | Expected |
|---|---:|---:|---:|
| Total solids $`\sum h_s + (1-\lambda)\sum(z - z_0)`$ | 0.03999999999999998 m³ | 0.03999999999999998 m³ | 0.04 m³ |
| Difference (`Check_sedinflow.py`) | −2.082e-17 m³ (PASS) | −2.082e-17 m³ (PASS) | < 1e-9 m³ |
| Suspended $`\sum h_s`$ | 0.4476 m³ | 0.4476 m³ | − |
| Bed $`(1-\lambda)\sum(z - z_0)`$ | −0.4076 m³ | −0.4076 m³ | − |
| Water $`\sum h`$ (reference) | 40.0000 m³ | 40.0000 m³ | 40 m³ |
| Maximum suspended sediment (reference) | 2.675e-3 m | 2.675e-3 m | − |

- In both configurations the solid ledger closes to machine precision. The `state.dat` files of the two configurations are
  byte-identical, which shows that the sediment discharge is converted to the equivalent concentration 0.001. The water
  ledger differs by 7.1e-15 m³ (computed by Fig.py).
- Most of the 0.448 m³ of suspended sediment in the water column at 8 s is not the inflowing sediment (0.04 m³) but
  sediment picked up from the bed. The flow just after entering is fast (V_max on screen is 2.61 m/s at 3 s), and the bed
  near the inflow segment loses a net 0.408 m³ (solid volume). The ledger closes with this included.
- The deepest scour is in the cells just inside both ends of the inflow segment, (2, 45) and (2, 55), at 13.3 mm; the
  inflow cells themselves scour by 4.8–11.2 mm. The largest deposition is 0.35 mm at (2, 40) and (2, 60), outside the
  segment. The maximum suspended sediment, 2.68 mm, is near the front of the flow at (14, 50), where the concentration
  $`h_s/h`$ is 0.024, 24 times the inflow concentration.
- At 8 s, 413 cells are wet (x ≤ 17 m, y = 36–64 m), and the maximum depth is 0.243 m at the centre of the inflow segment.
- Ground elevation and soil thickness move by the same amount; the maximum of $`s_d - (s_{d0} + z - z_0)`$ is 1.2e-14 m
  (computed from state.dat; the Check does not judge it).

## Limitations

- Only the ledger (conservation) is checked; the magnitudes of pickup and settling and the distribution of suspended
  sediment are not compared with anything. The exchange law of suspended sediment is verified in
  [test/suspend](../../suspend/en/README.md).
- Discharge and concentration are constant, and only the uniform distribution (`inflow_dist = 0`) is used. Time-varying
  series, the handling while $`Q = 0`$, the clipping at $`Q_s/Q \ge 1`$, equilibrium-concentration feed (`inflow_cs_eq`)
  and the depth or conveyance distributions (`inflow_dist = 1`, 2) are not run in this check. Bedload feed (`inflow_qb`,
  capacity feed) is checked in [test/sedfeed](../../sedfeed/en/README.md).
- The domain is closed by walls; sediment leaving through an open boundary is not part of this ledger.
- The MPI check (./Run_MPI.sh) runs configuration 1 only. developer.md §19.7 records that the state.dat of np = 1, 2 and 4
  was byte-identical to the serial run (the values in the table of this section do not depend on that record).

## How to run

```bash
make
./Run.sh          # about 1 s of elapsed time on one thread; configuration 1 → check → configuration 2 → check
./Run_MPI.sh 2    # configuration 1 on 2 ranks: check and byte comparison with the serial state.dat
python3 Fig.py    # figs/setup.webp, sedinflow.webp (argument en: English version in en/figs/)
```

`Check_sedinflow.py` decides pass/fail, and ./Run.sh exits with 0 when both configurations pass. Fig.py reads the state.dat
in `save_serial/` (configuration 1) and `save/` (configuration 2), so run it after ./Run.sh (after ./Run_MPI.sh, `save/`
holds the MPI result of configuration 1).

| File | Contents |
|---|---|
| `param.txt` / `param_qs.txt` | configuration 1 (concentration) / configuration 2 (sediment discharge) |
| `Run.sh` / `Run_MPI.sh` | run and check |
| `Check_sedinflow.py` | check of the solid ledger (argument: the directory holding state.dat) |
| `Fig.py` | draws Figures 1 and 2 |
| `save_serial/state.dat` | state of configuration 1 at t = 8 s (copied from `save/` by Run.sh) |
| `save/state.dat` | state at t = 8 s of the configuration run last (configuration 2 after Run.sh) |
| `result/` | distribution output and `Log.txt` (the same time series as the screen) |

## Related documents

- [Boundary conditions: segment inflow](../../../docs/en/users_guide/boundary.md#segment-inflow-list_bound_inflow)
  (`inflow_cs`, `inflow_qs`, `inflow_dist`),
  [sediment and landform change explained, §4 suspended sediment](../../../docs/en/users_guide/sediment.md#4-suspended-sediment-f_suspend)
- developer.md §19.7 (implementation of sediment inflow, direct sediment discharge, verification records) (in Japanese)
- [test/suspend](../../suspend/en/README.md) (conservation and exchange of suspended sediment),
  [test/sedfeed](../../sedfeed/en/README.md) (bedload feed),
  [test/inflowadv](../../inflowadv/en/README.md) (edges at the outer rim of a segment inflow)

## References

This is a verification by a conservation law (ledger), and the expression compared is the definition of the inflow
itself. The sources of the exchange law and the settling velocity of suspended sediment are in
[sediment and landform change explained, §4](../../../docs/en/users_guide/sediment.md#4-suspended-sediment-f_suspend).
