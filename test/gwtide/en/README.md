# test/gwtide — tidal response of a coastal aquifer against analytical solutions

English mirror of [test/gwtide/README.md](../README.md)

This case verifies the **amplitude decay and phase lag** with which tidal fluctuations of the sea are passed into
the water table of an aquifer. The subsurface salt zone and sea boundary of the fresh/salt two-layer model
(`fn_salt`, [the salt chapter of the users guide](../../../docs/en/users_guide/salt.md)) use the tide directly as
the head on the seaward boundary of the aquifer. Groundwater and the sea are connected only through this sea
boundary.

A sinusoidal tide is applied to a uniform aquifer that is saline throughout, and the result is compared with three
analytical solutions.

- The solution for a semi-infinite aquifer (Jacob 1950, Ferris 1951).
- The solution for an aquifer closed at its inland end, including the reflection at the end. A configuration with
  the cutoff wall of a subsurface dam is compared with the same solution.
- The rise of the mean water table when the amplitude is large compared with the aquifer thickness (Philip 1973).

It has no reference; pass or fail is decided by the check `Check_gwtide.py` (developer.md §155).

## Analytical solutions

In an aquifer that is saline throughout, the lateral flow of the total and the flux of the salt zone together give
a discharge of K(1+ε)·b·∇η. Here ε = (ρs − ρf)/ρf accounts for converting the saltwater head into a freshwater
head. The diffusivity of the linearized Boussinesq equation is

D = K(1+ε)b / Sy

(b: mean saturated thickness, Sy: effective porosity). For a tide A·sin ωt, the water table at distance x from the
sea takes the following form.

| Aquifer | Solution |
|---|---|
| Semi-infinite | h = A·e^(−kx)·sin(ωt − kx), k = √(ω/(2D)) |
| Closed at x = L | h = A·Re[cosh(κ(L − x))/cosh(κL)·e^(iωt)], κ = (1+i)k |

In a semi-infinite aquifer, the amplitude decay and the phase lag advance with the same k. The tidal method uses
this relation to back-calculate D (= T/S) from the amplitude ratio and the phase difference at observation wells.

In a closed aquifer the amplitude grows at the closed end (doubling for L = 2.5/k in this check). The water table
on the seaward side of the cutoff wall of a subsurface dam takes the same form.

For a large tidal amplitude, the time-mean discharge of the nonlinear Boussinesq equation is zero in the periodic
steady state. The time mean of the squared saturated thickness is therefore the same everywhere as on the sea side,
b0² + A²/2, and the inland mean water table lies √(b0² + A²/2) − b0 above sea level (Philip 1973).

## Setup

Common settings:

- A north-south strip three columns wide. The northern two rows are sea (sea mask) and the land aquifer lies to the
  south.
- Effective porosity 0.2, K = 1×10⁻² m/s, ρs/ρf = 1.025.
- Saline up to sea level throughout from the start, with no recharge.
- The tide is the sinusoid of the M2 constituent (period 12.42 h), given as a polyline of 72 points per period and
  updated every step.
- dt = 9 s, distributed output every 1/72 period. The last 2 periods are analysed.

| Case | Aquifer base, ground | Amplitude | Δx | Land | Periods | What is checked |
|---|---|---|---|---|---|---|
| semi | −20 m, +5 m | 0.5 m | 10 m | 145 rows (12 times 1/k) | 8 | amplitude decay and phase lag |
| wall | same | 0.5 m | 10 m | 30 rows (closed at the southern end) | 8 | reflection at the closed end |
| dam | same | 0.5 m | 10 m | 30 seaward rows, 1 wall row, 20 inland rows | 8 | response across the cutoff wall |
| nonlin | −5 m, +2 m | 1.0 m | 5 m | 60 rows (closed at the southern end) | 30 | rise of the mean water table |

For semi, wall and dam, D is 1.025 m²/s and the decay length 1/k is 121 m. For nonlin the amplitude/thickness is
0.2 and the decay length is 60 m.

The cutoff wall of case dam is represented by raising the aquifer base of the wall row to the crest at +1.0 m
(soil depth = ground − crest; the same representation as the example
[tidal_aquifer](../../../examples/tidal_aquifer/en/README.md)). The crest is higher than high tide, so the wall row
stays dry and passes no water.

| File | Contents |
|---|---|
| `make_input.py` | writes the sea mask, ground elevation, soil depth, initial salt water and the `&list_tide` of the tide to `data_gwtide/`. Called at the start of Run.sh and Run_MPI.sh |
| `param_semi.txt`, `param_wall.txt`, `param_dam.txt`, `param_nonlin.txt` | the four cases |
| `Run.sh` | runs the four cases serially and checks them (about 30 s with one thread) |
| `Run_MPI.sh N` | runs the same check with N ranks and byte-compares the distributed output (Hg, Hgs) and Log.txt (except the Runge column) with np = 1 of the same binary. A grid has 32 rows, so N ≤ 16 |
| `Check_gwtide.py` | the check ("Criteria" below) |
| `Fig.py` | the figure below, `figs/gwtide.png` (with the argument `en`, the English version in `en/figs/`) |

## Criteria

To the water-table time series of each cell, a mean, a linear trend, and sinusoids of the fundamental period and
twice that period are fitted by least squares, giving the amplitude and phase lag of the fundamental period. The
linear trend absorbs the slow change of the mean water table that is still going on inland (the same as detrending
in tidal analysis).

The distance x from the sea is measured from the centre of the sea cell next to the land cell that touches the sea.
The sea boundary exchanges water by the head difference between the centre of the sea cell and the land cell, so
the effective coast lies at the centre of the sea cell (half a cell offshore of the outer edge of the land).

1. **Slopes in semi**: the slopes of the log amplitude and of the phase lag against x (fitted over x = 0.5/k to
   5/k) are within ±1 % of k. D back-calculated by the tidal method from the amplitude and from the phase is within
   ±2 % of the given value.
2. **Values in semi**: for each cell with x ≤ 5/k the amplitude is within ±1.5 % of the solution and the phase lag
   within ±0.02 rad.
3. **Values in wall and dam**: for each cell seaward of the closed face the amplitude is within ±1.5 % of the
   solution and the phase lag within ±0.02 rad. L is measured from the centre of the sea cell to the closed face
   (in wall the southern face of the land, in dam the northern face of the wall row).
4. **Mean water table in nonlin**: the mean water table at the inland end is within ±3 % of √(b0² + A²/2) − b0.
5. **Time mean of b² in nonlin**: the spread from the cell next to the sea to the inland end is within 3 % of
   A²/2.
6. **Inland side in dam**: the subsurface storage Hg of the wall row and the inland cells takes the same value
   (byte-identical) in all analysed outputs.

The tolerances are larger than the estimates of the spatial discretization error (leading term (kΔx)²/12 =
0.06 %) and the temporal discretization error (ωΔt/4 = 0.03 %), so that differences between compilers,
optimizations and numbers of ranks do not make the check fail.

## Running

```bash
make
./Run.sh
./Run_MPI.sh 4
python3 Fig.py en     # en/figs/gwtide.png (without en, the Japanese version)
```

## Figure

![Verification of the tidal response of a coastal aquifer](figs/gwtide.png)

(a)(b) Amplitude and phase lag in the semi-infinite aquifer. The model points lie on the solution lines over
three orders of magnitude of the amplitude. (c) Aquifer closed at its inland end. Toward the end the amplitude
becomes larger than in the open aquifer (dashed) and doubles at the end. (d) Mean water table for
amplitude/thickness = 0.2. It rises away from the sea and approaches √(b0² + A²/2) − b0 = 5.0 cm inland. The solid
line is the mean water table obtained from the model amplitude through the relation of a uniform time mean of b².

## Findings

| Check | Value | Result |
|---|---|---|
| semi: amplitude slope / k | −0.01 % (D by the tidal method +0.02 %) | PASS (tolerance 1 %) |
| semi: phase-lag slope / k | −0.02 % (D by the tidal method +0.05 %) | PASS (tolerance 1 %) |
| semi: amplitude for x ≤ 5/k | at most 0.58 % smaller | PASS (tolerance 1.5 %) |
| semi: phase lag for x ≤ 5/k | at most 0.0038 rad larger | PASS (tolerance 0.02 rad) |
| wall: amplitude, phase lag | at most 0.57 %, 0.0037 rad. Amplitude at the closed end 0.0794 m against 0.0799 m of the solution | PASS |
| dam: seaward of the cutoff wall | same as wall (at most 0.57 %, 0.0037 rad) | PASS |
| dam: wall and inland side | Hg byte-identical in all 144 analysed outputs | PASS |
| nonlin: mean water table at the inland end | 0.0502 m (solution 0.0498 m, +0.87 %) | PASS (tolerance 3 %) |
| nonlin: spread of the time mean of b² | 0.08 % of A²/2 | PASS (tolerance 3 %) |

- **The effective coast is the centre of the sea cell**: measured from the outer edge of the land, the amplitude
  is 4 % smaller than the solution; measured from the centre of the sea cell, it agrees within 0.6 %. The same
  holds for the phase lag. When comparing the amplitude or phase lag at a point with observations, read the
  distance with the coastline placed half a cell offshore of the outer edge of the land.
- **The rates of decay and of phase lag are the same**: in a semi-infinite aquifer both slopes give the same D.
  When the two estimates of the tidal method disagree in observations, suspect factors outside the assumptions of
  this solution, such as heterogeneity, confinement, reflection at an inland boundary or a sloping beach (the example
  [tidal_aquifer](../../../examples/tidal_aquifer/en/README.md) looks at an inland boundary and the reflection at a
  cutoff wall).
- **The diffusivity of a saline aquifer includes (1+ε)**: written with the freshwater hydraulic conductivity K, the
  D of an aquifer saline throughout is K(1+ε)b/Sy, 2.5 % larger than K·b/Sy for fresh water only. Salt water is
  heavier than fresh water and flows slightly more for the same difference of freshwater head.
- **The rise of the mean water table follows from the conservative form**: the edge discharge of the lateral flow is
  the arithmetic mean of the saturated thicknesses on both sides times the head difference. With bases at the same
  elevation it is proportional to (b_c² − b_n²)/2, so in the periodic steady state with zero time-mean discharge the
  time mean of b² is exactly uniform also in the discrete equations. The lateral flow of the total, the salt zone and
  the exchange at the sea boundary have the same form. The 0.08 % spread comes from the polyline interpolation of
  the tide and from averaging at the output interval.
- **Time for the inland mean water table to settle**: the rise of the mean water table spreads inland from the sea
  by diffusion. Its time constant is (2L/π)²/D, about 3 periods in the domain of nonlin (5/k), so it settles in 30
  periods. In the domain of semi (12/k) it is about 19 periods, and in the 8-period run the mean water table at the
  inland end is still changing. This is why the fit of the criteria includes a linear trend.

## Outside the scope of this check

- **Confined and semi-confined aquifers**: groundwater is a single unconfined layer (storage by effective
  porosity). The tidal response propagating far inland through the elastic storage (specific storage) of a confined
  aquifer is not represented.
- **Shape of the coast**: the coast is a vertical cliff, and the sea is a prescribed head that is saline down to the
  base of the land aquifer. The rise of the mean water table due to a sloping beach (Nielsen 1990) and the seepage
  face at ebb tide are not represented.
- **Aquifers containing fresh water**: fresh water only leaves to the sea, and only salt water enters from the sea
  (the treatment of fresh and salt water at the sea boundary). The response of aquifers with a freshwater lens or a
  saltwater wedge is looked at in the example [tidal_aquifer](../../../examples/tidal_aquifer/en/README.md) (in an
  aquifer with a saltwater wedge, the amplitude near the coast is 3 % smaller than the solution, and the D obtained from
  the decay and the lag agrees to about 1 %).

## Related documents

- [docs/en/users_guide/salt.md](../../../docs/en/users_guide/salt.md) and the [models](../../../docs/en/users_guide/salt_models.md) — fresh/salt two-layer model and the sea boundary
- [docs/en/users_guide/gwflow.md](../../../docs/en/users_guide/gwflow.md) — lateral groundwater flow
- [examples/tidal_aquifer](../../../examples/tidal_aquifer/en/README.md) — example of the tidal response of a coastal aquifer and a subsurface dam
- developer.md §155 (record of this check and the example; in Japanese)

## References

- Jacob, C. E. (1950): Flow of ground water. Chapter 5 in Rouse, H. (ed.), *Engineering Hydraulics*. John Wiley and Sons, New York. (Not consulted; cited from Ferris 1951. The tidal solution is on p. 365.)
- Ferris, J. G. (1951): Cyclic fluctuations of water level as a basis for determining aquifer transmissibility. Paper for the Brussels Assembly of the International Union of Geodesy and Geophysics, August 1951 (in the proceedings published by the International Association of Hydrology). Checked against the version released in advance by the U.S. Geological Survey in April 1952 (16 p., https://pubs.usgs.gov/publication/70133368).
- Philip, J. R. (1973): Periodic nonlinear diffusion: an integral relation and its physical consequences. *Australian Journal of Physics*, 26(4), 513–520. (Abstract only.)
- Nielsen, P. (1990): Tidal dynamics of the water table in beaches. *Water Resources Research*, 26(9), 2127–2134. (Bibliographic data only.)
