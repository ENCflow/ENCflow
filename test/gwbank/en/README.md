# test/gwbank — bank storage during a flood against analytical solutions

English mirror of [test/gwbank/README.md](../README.md)

When a flood raises the river stage, river water enters the aquifer of the banks, and it returns to the river when
the stage falls. This temporary storage is called **bank storage**. This case raises and lowers the stage of the
river cell (a prescribed-stage cell) with a one-day flood wave, and compares the volume of water that enters and
leaves the bank aquifer, and the water table, with two analytical solutions:

- With no resistance of the streambed and banks (Cooper & Rorabaugh 1963). The streambed exchange is not used
  (`f_gwbed = 0`).
- Through a semipervious bank (Hall & Moench 1972). The leakance form of the streambed exchange (`f_gwbed = 2`,
  [the groundwater chapter of the users guide](../../../docs/en/users_guide/gwflow.md#streambed-exchange-f_gwbed1-2-list_gwflow_bed))
  is used.

It checks, for both the rising and the falling stage, the path by which the river stage enters the lateral
groundwater flow (in a saturated channel cell the surface water depth is part of the total head) and the path by
which the water returning from the banks seeps out in the channel cell. There is no reference; pass or fail is
decided by the verification `Check_gwbank.py` (developer.md §157).

## Analytical solutions

The rise h of the water table of a uniform unconfined aquifer (hydraulic conductivity K, saturated thickness b,
specific yield Sy) follows the linear diffusion equation ∂h/∂t = D ∂²h/∂x² (D = K b / Sy) when the change of the
level is small compared with b. With the rise of the river stage s(t) = (h0/2)(1 − cos 2πt/τ) (0 ≤ t ≤ τ, then 0),
the responses to a unit step are superposed by the Duhamel integral.

| Bank | Boundary condition (x = 0) | Response to a unit step h1(x, t) |
|---|---|---|
| no resistance | h = s(t) | erfc(ξ), ξ = x / (2√(Dt)) |
| semipervious | −T ∂h/∂x = (T/a)(s − h) | erfc(ξ) − exp(−ξ²)·erfcx(ξ + β), β = √(Dt)/a |

a = K/λ is the resistance of the bank expressed as a length of aquifer (λ: streambed leakance; the streambank
leakance of Hall & Moench). The bank storage per metre of river V is Sy ∫ h dx; for a unit step it is
2 Sy √(Dt/π) with no resistance and Sy·a·(erfcx(β) − 1 + 2β/√π) with a semipervious bank. The solutions were
checked to agree, at times up to 24 hours, with the storage obtained by numerically integrating the water-table
profile to a relative 1e-7.

Cooper & Rorabaugh showed that in a semi-infinite aquifer the storage declines only slowly after the flood has
passed: 14 % of the maximum is still there at ten times the duration of the flood, and 4 % at a hundred times.

## Configurations

The common settings are:

- A strip of one column across the river (Δx = Δy = 5 m). The northernmost row is the river (a prescribed-stage
  cell, bed at 38.5 m), and the 200 rows south of it (1000 m) are the bank aquifer. With one column, the case is
  uniform along the river.
- The aquifer has its base at 0 m and its ground surface at 40.0 m (soil thickness 40 m), K = 1×10⁻³ m/s and
  Sy = 0.2. The initial water table is at 39.0 m, the same as the normal river stage (b = 39 m, D = 0.195 m²/s), and
  is given by `gw_sat0 = 0.975`.
- The aquifer of the channel cell has its base at −0.5 m, so that its thickness is 39 m = b when saturated. This
  corresponds to the idealization of Cooper & Rorabaugh: a river fully penetrating the aquifer, with vertical banks.
- The flood wave is a cosine with h0 = 0.5 m and τ = 1 day, given as a polyline with a point every 10 minutes.
  Five days are computed. dt = 15 s, and the distributions are written every 30 minutes.
- The ground surface of the banks is 0.5 m above the highest stage, so the river does not spill. Surface water
  flows only within the channel cell.

| Configuration | Streambed exchange | Solution |
|---|---|---|
| open | none (`f_gwbed = 0`). The Green-Ampt infiltration capacity of the channel cell is set to 1×10⁻¹ m/s, so that what flows out laterally is refilled from the surface water at the next step | Cooper & Rorabaugh |
| leak | leakance form (`f_gwbed = 2`). K_b = 1×10⁻⁴ m/s (360 mm/h), λ = 5×10⁻⁵ 1/s (4.32 1/day). M = K_b/λ = 2 m, a = K/λ = 20 m | Hall & Moench (a = 20 m) |

The initial water table of the channel cell is at 38.025 m, with the same degree of saturation as the banks, and
the cell is filled from the surface water at the first step (in leak the water table is 0.975 m < M below the
bed, so the cell is treated as a connected river and filled without being limited by the infiltration capacity).
At this step water of the banks is drawn into the channel cell (about 0.02 m³ per metre of river), and after
30 minutes the difference is back to 0.04 % of the maximum storage.

| File | Content |
|---|---|
| `make_input.py` | writes the elevation, soil thickness, channel mask and the time series of the river stage into `data_gwbank/`. Called at the start of Run.sh and Run_MPI.sh |
| `param_open.txt`, `param_leak.txt` | the two configurations |
| `Run.sh` | runs the two configurations serially and verifies them (about 10 s with one thread) |
| `Run_MPI.sh N` | runs the same verification with N ranks and byte-compares the distributed output (Hg) and Log.txt (except the Runge column) with np = 1 of the same binary. With 201 rows, N ≤ 100 |
| `Check_gwbank.py` | the verification (see "Criteria" below). Written with the standard library only, because it runs in CI |
| `Fig.py` | the figure below, `figs/gwbank.png` (with the argument `en`, the English version in `en/figs/`) |

## Criteria

The distance x is measured from the centre of the channel cell. Water is exchanged by the difference between the
head at the centre of the prescribed-stage channel cell and the head of the bank cell, so the effective bank is at
the centre of the channel cell. The computed storage is the sum of (Hg − initial Hg) over the bank cells × Δy;
x < Δy/2 is inside the channel cell and is not included. The storage of the solution is likewise integrated
outward from the edge of the channel cell (x = Δy/2).

1. **Bank storage**: at every output time, the difference between model and solution is within 1 % of the maximum
   of the solution.
2. **Water table**: at 25 points (x = 5, 25, 50, 100, 200 m; t = 6, 12, 24, 48, 120 hours), the difference of the
   water-table rise is within 0.005 m (1 % of h0).

The tolerances were set from the estimates of the nonlinear effect of the transmissivity (h0/(2b) ≈ 0.6 %), the
spatial discretization ((Δy/ℓ)² ≈ 0.3 %, ℓ = √(Dτ/2) = 92 m) and the time step and the stage polyline (0.1 % or
less). For reference, the difference when the solution is integrated from the centre of the channel cell, the
maximum storage and its time, and the fraction left at the end (5τ) are printed (not judged).

## Running

```bash
make
./Run.sh
./Run_MPI.sh 4
python3 Fig.py en     # en/figs/gwbank.png (without en, the Japanese version)
```

## Figure

![Verification of bank storage during a flood](figs/gwbank.png)

(a) Bank storage in time (dots = model, lines = solution; the dashed line is the rise of the river stage). The
storage peaks 4–5 hours after the highest stage and declines slowly after the flood has passed. With the
semipervious bank, the maximum storage is 16 % smaller and comes about an hour later. (b) Difference from the
solution (solid lines). The dotted lines are for the solution integrated from the centre of the channel cell, which
looks up to 2.8 % smaller during the rise. (c)(d) Profiles of the water-table rise. After the flood, the crest of
the water table spreads while moving away from the river. With the semipervious bank, the water table near the bank
stays below the river stage.

## Findings

| Check | Value | Result |
|---|---|---|
| open: bank storage | at most 0.19 % larger (t = 16.5 hours; maximum of the solution 8.367 m²/m) | PASS (tolerance 1 %) |
| open: water table | at most 0.0007 m (x = 5 m, t = 12 hours) | PASS (tolerance 0.005 m) |
| leak: bank storage | at most 0.60 % larger (t = 11 hours; maximum of the solution 7.068 m²/m) | PASS (tolerance 1 %) |
| leak: water table | at most 0.0023 m (x = 5 m, t = 6 hours) | PASS (tolerance 0.005 m) |

- **The effective bank is at the centre of the channel cell**: when the bank is placed at the edge of the channel
  cell (the solution integrated from the centre of the channel cell), the computed storage looks up to 2.8 % smaller
  during the rise. The difference is the stage rise s(t) entering half the channel cell (Δy/2), Sy·s(t)·Δy/2, and it
  disappears when the stage returns. When the water table is compared with observations, measure the distance from
  the centre of the channel cell (the same as "the effective coast is at the centre of the sea cell" of the coastal
  aquifer verification [test/gwtide](../../gwtide/en/README.md)).
- **Slow return**: the storage left after five days (5τ) is 20.7 % of the maximum in open (solution 20.6 %) and
  24.3 % in leak (solution 24.4 %). The flood stage returns within a day, but the groundwater of the banks keeps
  returning to the river for days.
- **The difference of open is a nonlinear effect**: the largest difference of open is 0.20, 0.19 and 0.26 % for
  Δy = 10, 5 and 2.5 m, and it does not decrease with a finer grid. With twice the aquifer thickness (b = 78 m) it
  drops to 0.07 %, so it appears to be the nonlinear effect of the transmissivity increasing with the rising water
  table (the analytical solution is linear).
- **The difference of leak is set by the grid size**: the largest difference of leak is 1.20, 0.60 and 0.36 % for
  Δy = 10, 5 and 2.5 m, decreasing roughly in proportion to Δy. At Δy = 10 m (half of a = 20 m) it exceeds the 1 %
  tolerance. This is the error of the discrete form that connects the centre of the channel cell and the centre of
  the first bank cell by a single conductance, with the aquifer Δy and the bank resistance a in series; it grows as
  the grid becomes coarse compared with the resistance length a of the bank.
- **Parallel runs**: the distributed output (Hg) and Log.txt of np = 1, 2 and 4 are byte-identical to the serial
  results (the band boundaries cross the groundwater flow of the bank storage).

## Outside the scope of this verification

- **Bank slope and the unsaturated zone**: the river is a vertical wall penetrating the aquifer, and infiltrated
  water enters the saturated zone at once (the unsaturated zone is not solved). Numerical experiments on cross
  sections have shown that a sloping bank widens the infiltrating face and increases the storage, and that
  including the unsaturated zone makes the return peak smaller (Doble et al. 2012). Vertical flow below the channel
  (partial penetration) is not represented either.
- **Overbank flow**: river water does not go over the banks. Recharge by vertical infiltration of water spread
  over the floodplain is not part of this verification (it can be computed with surface flow and Green-Ampt
  infiltration).
- **Regional groundwater flow**: the initial water table is uniform, and there is no groundwater flow towards the
  river (a gaining river).
- **Intrusion of the river water itself**: a change of the water table travels far into the aquifer, but the
  river water itself enters only near the bank (Welch et al. 2013). This verification looks only at the water table
  and the storage. Where the river water goes can be traced with a water-quality substance
  ([water quality](../../../docs/en/users_guide/wq.md); layer 1 only).
- **The limit form (`f_gwbed = 1`)**: not part of this verification. For the behaviour of the limit form on the
  losing side, see [streambed exchange](../../../docs/en/users_guide/gwflow.md#streambed-exchange-f_gwbed1-2-list_gwflow_bed)
  in the users guide.

## Related documents

- [docs/en/users_guide/gwflow.md](../../../docs/en/users_guide/gwflow.md) and the [models](../../../docs/en/users_guide/gwflow_models.md) — lateral groundwater flow and the streambed exchange
- [test/gwbed](../../gwbed/en/README.md) — verification of the discrete forms of the limit and leakance forms of the streambed exchange
- [test/gwtide](../../gwtide/en/README.md) — the periodic response of the same diffusion equation (tides in a coastal aquifer)
- developer.md §157 (the record of this verification and the leakance form; in Japanese)

## References

- Cooper, H. H., Jr., Rorabaugh, M. I. (1963): Ground-water movements and bank storage due to flood stages in surface streams. U.S. Geological Survey Water-Supply Paper 1536-J, 343–366. https://pubs.usgs.gov/publication/wsp1536J (abstract and introduction (pp. 343–344) checked)
- Hall, F. R., Moench, A. F. (1972): Application of the convolution equation to stream-aquifer relationships. *Water Resources Research*, 8(2), 487–493. (bibliography and abstract checked only)
- Carslaw, H. S., Jaeger, J. C. (1959): *Conduction of Heat in Solids*, 2nd ed. Oxford University Press. (the solution for a semi-infinite solid with a radiation boundary; text not checked. The formula was checked by the response of the semipervious bank returning to the solution with no resistance as a → 0, and by the agreement with the storage integrated from the water-table profile)
- Doble, R., Brunner, P., McCallum, J., Cook, P. G. (2012): An analysis of river bank slope and unsaturated flow effects on bank storage. *Ground Water*, 50(1), 77–86. (abstract checked only)
- Welch, C., Cook, P. G., Harrington, G. A., Robinson, N. I. (2013): Propagation of solutes and pressure into aquifers following river stage rise. *Water Resources Research*, 49(9), 5246–5259. (abstract checked only)
