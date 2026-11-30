# test/freshlens — steady freshwater lenses against the Dupuit–Ghyben–Herzberg solution

English mirror of [test/freshlens/README.md](../README.md)

This is the verification case for **freshwater lenses**: fresh water from rainfall recharge floating on
seawater beneath an island. With the subsurface salt zone (`f_salt_gw = 1`) and the sea boundary of the
fresh/salt two-layer model (`fn_salt`, [the salt chapter of the users guide](../../../docs/en/users_guide/salt.md),
developer.md §47 and §149), it computes the steady lens of an island with uniform recharge and compares it
with the solution based on the Dupuit approximation and the Ghyben–Herzberg relation (Fetter 1972, Strack 1976).
It has no reference; pass or fail is decided by the check `Check_freshlens.py` and by a byte comparison of a
restart round trip.

With the discharge potential Φ of Strack (1976), the fresh water beneath an island obeys the Poisson equation
K∇²Φ = −R (R: recharge, K: hydraulic conductivity), with Φ = 0 at the coast. Where the interface lies above the
aquifer base, Φ = (1+γ)(η−H)²/(2γ); where fresh water reaches the base, Φ = ((η−b)² − (1+γ)(H−b)²)/2 (η: water
table, H: sea level, b: aquifer base, γ = (ρs − ρf)/ρf). For an elliptical island with semi-axes A and B the exact
solution is

Φ = C (1 − x²/A² − y²/B²),  C = R / (2K (1/A² + 1/B²))

and where the interface is above the base it lies at ζ = H − (η − H)/γ (Ghyben–Herzberg). A circular island
(A = B = a) gives the solution of Fetter (1972); a strip island (A → ∞) gives the equations of Inouchi et al. (2000)
that Ishida et al. (2016) used in their §5.2.

## Setup

| Item | Case 1 (`param_circle.txt`) | Case 1b (`param_circle2.txt`) | Case 2 (`param_ellipse.txt`) |
|---|---|---|---|
| Island | circle, radius a = 1.1 m | same as case 1 | ellipse, semi-axes A = 2.2 m (east-west), B = 1.1 m (north-south) |
| Grid | Δx = 0.1 m, 27 × 27 (377 land cells) | Δx = 0.2 m, 15 × 15 (97 land cells) | Δx = 0.1 m, 49 × 27 (755 land cells) |
| Recharge R | 6.8 mm/h | 6.8 mm/h | 68 mm/h |
| Lens | the interface stays above the base | same | fresh water reaches the base in the middle of the island; salt water remains only in a wedge along the coast |
| Time | dt = 3 s, 600 hours | dt = 12 s, 600 hours | dt = 3 s, 60 hours |

Common: the aquifer has its surface at 1.05 m and its base at 0 m (soil depth 1.05 m), effective porosity 0.4,
K = 1.7×10⁻⁴ m/s, sea level H = 0.85 m (fixed tide level), ρs/ρf = 1.03 (γ = 0.03). Initially the whole aquifer
is salt water up to sea level (`salt_hgs0 = 0.34`), and Green-Ampt with a very large infiltration capacity puts the
rain into the ground within the same step. The aquifer, recharge and medium follow the laboratory experiment of
Ishida et al. (2016) (an artificial aquifer of Toyoura sand; [examples/freshlens_lab](../../../examples/freshlens_lab/en/README.md)):
the recharge of case 1 is 1/10 of the experiment's rainfall, which the paper found necessary for a steady
freshwater lens, and case 2 uses the experiment's rainfall.

Case 3 (`param_rt_full.txt`, `param_rt1.txt`, `param_rt2.txt`) runs the island of case 2 for 12 hours and compares
a continuous run with a run that saves its state at 6 hours and resumes on the same time axis with `salt_hgs0`
still in the parameter file (developer.md §149.1).

| File | Contents |
|---|---|
| `make_input.py` | writes the sea masks (sea outside the island) to `data_freshlens/`. Run.sh and Run_MPI.sh call it first |
| `Run.sh` | runs cases 1 to 3 serially and checks them (about 5 minutes with 1 thread; case 1 takes 3) |
| `Run_MPI.sh N` | runs the same checks with N ranks, and for cases 2 and 3 compares the map outputs (Hg, Hgs, H) and Log.txt (without the Runge column) byte by byte with np = 1 of the same binary. One grid has 15 rows, so N ≤ 7 |
| `Check_freshlens.py` | the checks (see "Criteria" below) |
| `Fig.py` | the figure below, `figs/freshlens.png` (with the argument `en`, the English version in `en/figs/`) |

## Criteria

From the computed η and ζ the check computes Φ in each cell and fits Φ = c0 − c1·ρ² in the elliptical coordinate
ρ² = x²/A² + y²/B². Land cells next to the sea (any of the 8 neighbours is sea) are left out of the fit, since the
discretization of the coast affects them directly.

1. **Slope** c1/C (the lateral fresh-water flux balances the recharge; this does not depend on where along the
   staircase coast the coastline is taken): |c1/C − 1| ≤ 4 % in case 1 and ≤ 2 % in case 2. The tolerance of
   case 1 is about 1.5 times the estimated first-order error of the rule that takes the fresh-water thickness at an
   interior edge from the fresh fraction of the upstream (landward) cell (developer.md §47.7): 2.5 % for island
   width / Δx = 22 in a one-dimensional discrete calculation (§149.3). The interior of case 2, where fresh water
   reaches the base, does not have this error
2. **Residual** RMS of the fit residual / C ≤ 1 % (independence of direction = isotropy of the 8-neighbour stencil)
3. **Position of the coast** the effective coast from the intercept, ρ_eff = √(c0/c1), lies between the centre of
   the outermost land cell and one cell beyond the centre of the nearest sea cell
4. **Ghyben–Herzberg** (case 1) |ζ − (H − (η − H)/γ)| ≤ 5 mm in the cells where the interface is above the base
   (the salt water is at rest)
5. **Extent of fresh water down to the base** (case 2) the number of cells whose interface is within 2 mm of the
   base agrees within ±5 % with the number of cells in the exact ellipse (where Φ exceeds the toe value
   (1+γ)γH²/2)
6. **Order of convergence** (order) the ratio of the slope errors of case 1b (Δx = 0.2 m) and case 1 (0.1 m) lies
   between 1.4 and 3 (2 for first order)
7. **Restart round trip** (case 3) the maps of Hg, Hgs and H after 12 hours and the last line of the Log are
   byte-identical to the continuous run, and the restart reports that it does not use `salt_hgs0`

The difference of the central water table and interface from the exact solution, and the deviation of the wedge
along the coast from Ghyben–Herzberg in case 2, are shown as values but not used for pass or fail (the central value
depends on both the slope and the position of the coast, and includes the discretization of the coast).

## Running

```bash
make
./Run.sh
./Run_MPI.sh 4
python3 Fig.py en     # en/figs/freshlens.png
```

## Figure

![Verification of freshwater lenses](figs/freshlens.png)

Left: the discharge potential Φ of case 1 (divided by the exact central value C) against (r/a)². The computed
points lie almost parallel to the exact line and slightly above it (the effective coast is outside the outermost
land cells; the slope is −2.75 %). Middle: the east-west section of case 1. The computed water table η and interface
ζ lie on the boundaries of the exact fresh water (light blue) and salt water (dark blue). Right: the north-south
section of case 2. In the middle of the island fresh water reaches the aquifer base, and salt water remains in a
wedge one or two cells wide along the coast.

## Findings

| Check | Computed | Result |
|---|---|---|
| Case 1: slope c1/C | 0.9725 (−2.75 %; 293 cells) | PASS (tolerance 4 %) |
| Case 1: residual / C | 3.7×10⁻³ | PASS |
| Case 1: effective coast ρ_eff | 1.023 (outermost land 1.000, sea 1.004) | PASS |
| Case 1: Ghyben–Herzberg | max 2.0 mm (mean −1.8 mm; the interface is slightly deeper) | PASS |
| Case 1: central η − H and ζ | 0.01414 m (exact 0.01399 m, +1.1 %) and 0.377 m (exact 0.384 m) | value only |
| Case 1b: slope c1/C | 0.9424 (−5.76 %) | value only (judged by the order) |
| Order of convergence | error ratio 2.10 | PASS |
| Case 2: slope c1/C | 1.0037 | PASS (tolerance 2 %) |
| Case 2: cells with fresh water down to the base | 621 (exact ellipse 597, +4.0 %) | PASS |
| Case 2: central η − H | 0.0748 m (exact 0.0729 m, +2.6 %) | value only |
| Case 2: wedge along the coast | the interface is on average 1.2 cm below Ghyben–Herzberg (14 cells) | value only |
| Case 3: restart round trip | Hg, Hgs, H and the last line of the Log byte-identical | PASS |

- **The lens approaches the exact solution at first order**: in case 1, where the interface stays above the base,
  the slope error is proportional to Δx (−5.8 % at Δx = 0.2 m, −2.75 % at 0.1 m). The cause is the rule that takes
  the fresh-water thickness at an interior edge from the fresh fraction of the upstream (landward) cell (a rule that
  keeps the salt volume at intrusion fronts and seepage faces; developer.md §47.7): the fresh-water transmissivity
  comes out slightly large and the curvature of the middle of the lens slightly small. On a grid with island
  width / Δx of about 20, allow an error of a few percent in the lens thickness.
- **Fresh-water thickness at the sea boundary**: the thickness for fresh water flowing out to the sea is the mean of
  the landward fresh-water thickness and the seaward one (no fresh water) (from 2026-11-30. Before that it was the
  landward thickness itself, which doubles the boundary transmissivity against a solution whose fresh-water
  thickness vanishes at the coast, and the effective coast came inside the outermost land cells. Run with the code before the change, this check gives a slope of 0.967, ρ_eff 0.978 (criterion 3 fails) and a central η − H of −3.6 % for case 1, and a slope of 0.979 (criterion 1 fails), ρ_eff 0.977 and a central η − H of −5.2 % for case 2; developer.md §149.2).
- **Time to reach the steady state**: the salt volume settles within 0.1 % in about 450–500 hours in case 1 and about
  45 hours in case 2. Even in the steady state, salt water keeps entering and leaving within the same time step at
  the sea boundary (in case 1 about 0.019 m³ each way in 50 hours, some 1.5 % of the 1.3 m³ of fresh water flowing
  out in the same time). This is because the sea boundary and the lateral flow of the salt zone evaluate the head of
  a boundary cell at different moments (the state after the lateral flow and the copy taken just before it;
  developer.md sec. 149.6); the net flow is zero in the steady state.
- **Corners where a side wall of the domain meets the sea**: the exchange at the sea boundary does not transfer the
  shares of blocked diagonals to the axis edges (the `f_gw_opening` of the lateral flow applies only to edges between
  land cells), so in corner cells where a side wall of the domain meets the sea the transmissivity of the exchange
  with the sea is 5/6. The islands of this check are surrounded by sea and have no such corners. A strip island with
  walls on both sides (3 columns) with the interface on the base gives a central η − H 3.6 % above the exact
  solution, and 1.0 % above it with 12 columns (developer.md §149.3).
- Being a sharp-interface approximation, the model does not represent a transition zone by mixing. When comparing
  with real islands or laboratory experiments, the result depends on which part of the salinity distribution (such
  as the isochlor of about 50 % seawater) is taken as the interface
  ([examples/freshlens_island](../../../examples/freshlens_island/en/README.md),
  [examples/freshlens_lab](../../../examples/freshlens_lab/en/README.md)).

## Related documents

- [docs/en/users_guide/salt.md](../../../docs/en/users_guide/salt.md) — settings and accuracy limits of the fresh/salt two-layer model
- developer.md §47 (design of the fresh/salt two-layer model), §149 (this check, the fresh-water thickness at the sea boundary, the fix of the initial salt on restart)

## References

- Fetter, C. W. (1972): Position of the saline water interface beneath oceanic islands. *Water Resources Research*, 8(5), 1307–1315.
- Strack, O. D. L. (1976): A single-potential solution for regional interface problems in coastal aquifers. *Water Resources Research*, 12(6), 1165–1174.
- Inouchi, K., Sakamoto, H. and Kakinuma, T. (2000): Steady behavior of coastal and island groundwater in sand model experiments. *Japanese Journal of Limnology*, 61, 1–10 (in Japanese).
- Ishida, S., Arita, T., Cao, Y., Tang, C., Shirahata, K., Tsuchihara, T. and Yoshimoto, S. (2016): Laboratory experiment for reproducing freshwater lens in artificial aquifers. *Technical Report of the National Institute for Rural Engineering*, 218, 89–97 (in Japanese).
