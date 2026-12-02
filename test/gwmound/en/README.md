# test/gwmound — groundwater mound beneath a rectangular recharge area against Hantush (1967)

English mirror of [test/gwmound/README.md](../README.md)

When water infiltrates in a concentrated way from a limited area, as from stormwater infiltration facilities or
infiltration basins, the water table beneath it rises locally (a groundwater mound). When the mound approaches the
ground surface or the bottom of the facility, less water can infiltrate. This case lets rain fall only on a
rectangle in the middle of a flat ground surface, infiltrates all of it, and compares the growth of the mound and
its decay after the rain stops with the analytical solution of Hantush (1967).

It checks the path by which water that enters the saturated zone through the vertical Green-Ampt infiltration
spreads by the lateral flow of the soil layer (nonlinear Boussinesq, `f_gwlateral = 1`). The case has no reference;
the verdict is given by the check `Check_gwmound.py` (developer.md §161). It underlies the process in the example
[detention_infiltration](../../../examples/detention_infiltration/en/README.md) by which infiltration facilities stop
working in ground with a shallow water table.

## Analytical solution

A constant recharge w is given from time 0 on a rectangle of 2l in x by 2a in y on an unconfined aquifer of
infinite extent (initial saturated thickness h_i, hydraulic conductivity K, specific yield Sy). Writing the
nonlinear Boussinesq equation Sy ∂h/∂t = ∇·(K h ∇h) + w for H = h² and linearizing it by replacing h in the storage
term with a weighted mean saturated thickness b̄ gives the following solution (Hantush 1967):

  h² − h_i² = (w v t / 2K) · Σ S*(α n, β n),  v = K b̄ / Sy,  n = 1/√(4 v t)

  S*(α, β) = ∫₀¹ erf(α/√τ) erf(β/√τ) dτ,  with (α, β) the four combinations of (l ± x, a ± y)

After the recharge stops at time t0, superposition gives F(t) − F(t − t0) (F is the right-hand side above). As
Hantush recommends, b̄ = (h_i + h_c(t))/2 (h_c is the water table at the center) is found by iteration.

## Configuration

- A flat ground surface (25 m), 1200 m square (120 × 120 cells, Δx = Δy = 10 m). The aquifer has its base at 0 m, a
  soil depth of 25 m, a specific yield of 0.2 and a lateral hydraulic conductivity K = 1e-4 m/s (360 mm/h); the
  initial water table is at 20 m (h_i = 20 m; `gw_sat0 = 0.8`).
- Rain of 2 mm/h falls for 5 days only on the central 60 m × 100 m (6 columns × 10 rows, aligned with the cell
  edges; a `prtype = 2` distribution). The constant Green-Ampt infiltration capacity (10 mm/h) exceeds the rain, so
  all of the rain infiltrates and enters the saturated zone at that time. This is a recharge w = 2 mm/h beneath the
  recharge area.
- The run lasts 15 days (growth 0–5 days, decay 5–15 days). The time step is 900 s (0.75 of the 1200 s stability
  limit of the lateral flow).
- The domain edges are no-flux. The 600 m to the edges is 2.6 times the diffusion length √(4vt) = 228 m at 15 days;
  a run on a 1600 m square gives the same results to the printed digits.

## Verdict

1. **Mound height**: at 9 points 5–205 m from the center of the recharge area in x and y, and at 6 times (days 1,
   2, 5, 7, 10 and 15), the difference between the model (Hg / Sy − h_i) and the solution is within 2 % of the
   maximum of the solution (0.342 m at the center at day 5).
2. **Infiltrated volume**: the increase of the subsurface storage of the domain (S_grnd in Log.txt) agrees with the
   accumulated recharge w × area × min(t, 5 days) to a relative 1e-9.

The tolerance was set from estimates of the linearization error (the difference between solutions with b̄ varied
from h_i to h_i + the maximum mound: 0.3 %), the spatial discretization (10 m cells for a 60 m × 100 m recharge area:
1 % or less) and the time step (1 % or less). For reference, the solution with b̄ = h_i (no iteration) is also
printed (not judged).

## How to run

```bash
make
./Run.sh
./Run_MPI.sh 4
python3 Fig.py en     # en/figs/gwmound.png (without the argument: the Japanese version)
```

## Figure

![Groundwater mound beneath a rectangular recharge area](figs/gwmound.png)

(a) Section in x through the center of the recharge area (line = solution, dots = model). The gray band is the
recharge area. The mound grows to 0.34 m at the center in 5 days, and after the rain stops it becomes lower and
wider and spreads outward. (b) Time series of the mound at the center. The solution with b̄ iterated and the one
with b̄ = h_i (dashed) cannot be told apart in this thick aquifer.

## Findings

| Check | Model | Verdict |
|---|---|---|
| Mound height | at most 0.00051 m = 0.15 % of the maximum of the solution (day 15, x = 55 m, y = 45 m) | PASS (tolerance 2 %) |
| Infiltrated volume | relative 2.3e-12 | PASS (tolerance 1e-9) |

- **Dependence on the time step**: with a time step of 300 s, the largest difference becomes 0.56 % (the model is
  0.0019 m higher at the center at day 5). The time error of the explicit scheme works opposite to the error of the
  spatial discretization and partly cancels it, so the difference is smaller with 900 s. Both are within the
  tolerance, but 0.15 % includes this cancellation between the time and space errors.
- **Range of the linearization**: the mound in this configuration (at most 0.34 m) is 1.7 % of the aquifer thickness
  of 20 m, and the choice of b̄ changes the solution by 0.3 % at the center. When the mound is large compared with
  the aquifer thickness (a thin aquifer), the error of the linearized solution itself grows and this comparison
  cannot be used (the lateral flow of ENCflow solves the nonlinear equation).
- **Parallel**: the distribution output (Hg) and Log.txt for np = 1, 2 and 4 are byte-identical to the serial
  results (the band boundaries cross the recharge area and the mound).

## Outside the scope of this check

- **Passage through the unsaturated zone**: infiltrated water enters the saturated zone at that time (the travel time
  through the unsaturated zone and water held there temporarily are not represented). Hantush (1967) also treats the
  reduction of the storage capacity by water in transit; this check compares only the case without transit.
- **When the mound reaches the ground surface**: when the mound reaches the top of the soil layer (the ground
  surface), the cell is full, infiltration stops and the excess seeps out to the surface. In this configuration the
  mound does not reach it (5 m to the surface). The behavior when it does is shown in the example
  [detention_infiltration](../../../examples/detention_infiltration/en/README.md).
- **Shape of facilities**: the recharge area is a rectangle of whole cells; the shape of small facilities such as
  infiltration inlets and trenches, and the local mound around them (on scales smaller than a cell), are not
  represented.
- **Regional groundwater flow, anisotropy and layering**: the initial water table is uniform, and the aquifer is a
  single uniform, isotropic layer.

## Related documents

- [docs/en/users_guide/gwflow.md](../../../docs/en/users_guide/gwflow.md) and [models](../../../docs/en/users_guide/gwflow_models.md) — Green-Ampt and the lateral flow
- [test/gwlateral](../../gwlateral/en/README.md) — spreading of a hump by the lateral flow (isotropy of 4 and 8 neighbors)
- [test/gwbank](../../gwbank/en/README.md) — bank storage by raising and lowering the river stage, with the same lateral flow
- developer.md §161 (record of this check, in Japanese)

## References

- Hantush, M. S. (1967): Growth and decay of groundwater-mounds in response to uniform percolation. *Water Resources Research*, 3(1), 227–234. doi:10.1029/WR003i001p00227 (bibliographic data and the presentation of the formula in secondary sources checked; the paper itself not checked. The formula was confirmed by deriving the solution of the linearized diffusion equation in H = h² for a uniform source on a rectangle)
- Carleton, G. B. (2010): Simulation of groundwater mounding beneath hypothetical stormwater infiltration basins. U.S. Geological Survey Scientific Investigations Report 2010–5102. https://pubs.usgs.gov/sir/2010/5102 (bibliographic data only. An example of using the Hantush solution for the mound beneath stormwater infiltration basins)
