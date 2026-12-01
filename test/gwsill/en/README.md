# test/gwsill — salt water below the crest of a cutoff wall does not cross the wall

English mirror of [test/gwsill/README.md](../README.md)

This is the check of the **sill at a step in the aquifer base**, `f_salt_sill` (developer.md §154), of the
subsurface salt zone of the fresh/salt two-layer model (`fn_salt`,
[the salt chapter of the users guide](../../../docs/en/users_guide/salt.md)). The cutoff wall of a subsurface dam is
represented by raising the aquifer base of the wall cells to the crest (example
[tidal_aquifer](../../../examples/tidal_aquifer/en/README.md)). Salt water below the crest should then be unable to
cross the wall.

It has no reference; pass or fail is decided by the check `Check_gwsill.py`.

## What happens

Consider salt water left on the inland side of a cutoff wall, with fresh water above it flowing over the crest
toward the sea.

- **The salt surface is higher closer to the wall**: in static salt water, Φs = η + εζ is the same everywhere (η:
  freshwater head, ζ: salt surface, ε = 0.025). When fresh water flows toward the wall, η is lower closer to the
  wall, so ζ is higher by 1/ε = 40 times that amount.
- **Salt water rising above the crest crosses the wall**: when the salt surface in the cell next to the wall rises
  above the crest, that salt water crosses the wall together with the fresh water (carried with a sharp interface).
- **Salt water below the crest does not cross**: once the salt surface has come down to the crest, the remaining
  salt water is at rest.

With `f_salt_sill = 0` (default), water entering the wall cell is carried with the composition (the proportions of
fresh and salt water) of the inland cell. As long as Φs in the cell next to the wall is higher than in the wall cell,
salt water below the crest therefore keeps crossing the wall. With `f_salt_sill = 1`, at an edge with a step in the
aquifer base, salt water is carried with the composition of the water above the higher base. The total groundwater
flow (fresh plus salt water) is not changed.

## Setup

| Item | Value |
|---|---|
| Grid | a north-south strip three columns wide, Δx = 20 m. The northern two rows are sea; south of them, 5 rows of seaward aquifer, 1 row of cutoff wall and 10 rows of inland aquifer |
| Aquifer | base −20 m, ground +5 m, effective porosity 0.2, K = 1×10⁻² m/s, ρs/ρf = 1.025 |
| Cutoff wall | the aquifer base of the wall row is raised to the crest at −1.0 m (soil depth = ground − crest = 6 m) |
| Initial state | saline up to sea level (0 m) over the whole land |
| Recharge, tide | recharge 2000 mm/yr (constant), tide 0 m (fixed) |
| Duration | 1.5 years (dt = 36 s, output every 3 months; the salt water is nearly at rest by 1.25 years) |

Case sill uses `f_salt_sill = 1`, case nosill the default 0; everything else is the same.

| File | Contents |
|---|---|
| `make_input.py` | writes the sea mask, ground elevation, soil depth and initial salt water to `data_gwsill/`. Called at the start of Run.sh and Run_MPI.sh |
| `param_sill.txt`, `param_nosill.txt` | the two cases |
| `Run.sh` | runs the two cases serially and checks them (about 1 minute with one thread) |
| `Run_MPI.sh N` | runs the same check with N ranks; case sill is byte-compared (distributed output Hg, Hgs and Log.txt except the Runge column) with np = 1 of the same binary. The grid has 18 rows, so N ≤ 9 |
| `Check_gwsill.py` | the check ("Criteria" below) |
| `Fig.py` | the figure below, `figs/gwsill.png` (with the argument `en`, the English version in `en/figs/`) |

## Criteria

Case sill (`f_salt_sill = 1`):

1. At the last output, the salt surface of the inland cell next to the wall is within ±0.02 m of the crest. Salt
   water above the crest crosses and salt water below it does not.
2. At every output, the salt surface of that cell is above the crest − 0.02 m. Salt water below the crest never
   leaves.
3. At the last output, the span (maximum − minimum) of Φs over the inland cells with salt water is 0.002 m or less.
   The remaining salt water is at rest.

Case nosill (`f_salt_sill = 0`):

4. At the last output, the salt surface of the inland cell next to the wall is 0.2 m or more below the crest. This
   confirms that the check tells the rule apart.

Both:

5. `lost_gw_m3`, the amount removed by the subsurface consistency clamp in the salt ledger `salt.csv`, is 0.

## Running

```bash
make
./Run.sh
./Run_MPI.sh 4
python3 Fig.py en     # en/figs/gwsill.png
```

## Figure

![Salt water remaining on the inland side of the cutoff wall](figs/gwsill.png)

Cross-sections after 1.5 years. (a) With `f_salt_sill = 1`, the surface of the salt water remaining on the inland side
tilts upward toward the wall and stops at the crest in the cell next to the wall. (b) With the default 0, the salt
surface in the cell next to the wall goes down to 0.9 m below the crest, because salt water below the crest crossed
the wall together with the fresh water.

## Findings

| Check | Value | Result |
|---|---|---|
| sill: salt surface next to the wall − crest (last) | +0.0010 m | PASS (tolerance ±0.02 m) |
| sill: same (minimum over all outputs) | +0.0010 m | PASS (above −0.02 m) |
| sill: span of Φs of the inland salt water | 0.00001 m (10 cells) | PASS (tolerance 0.002 m) |
| nosill: drop of the salt surface next to the wall below the crest | 0.928 m | PASS (0.2 m or more) |
| both: lost_gw_m3 | 0 | PASS |

- **Amount of remaining salt water**: after 1.5 years the inland salt water is 88.3 % of the initial amount with
  `f_salt_sill = 1` and 85.3 % with 0. In both, more than a tenth of the initial amount crosses the wall. This is the
  salt water that lay above the crest and the salt water pushed above the crest by the tilt of the interface under
  the freshwater flow, a physical result independent of the rule. What the rule changes is whether salt water below
  the crest crosses (3.0 % of the initial inland salt water in this check).
- **The freshwater flow is not changed**: the rule changes only the composition of the salt water; the total
  groundwater flow keeps the default formula. The water table in the cell next to the wall is +0.1397 m with 0 and
  +0.1189 m with 1; the difference comes from the buoyancy term of the different salt distribution. Treating the step
  in the aquifer base as a step also for the total flow (only water above the higher base passes an edge) would
  double the resistance to flow over a cutoff wall one cell wide, departing from the estimate by the harmonic mean
  over half cells (developer.md §154).
- **Vertical flow and mixing are not represented**: the model is planar 2D with the Dupuit approximation and does
  not represent the vertical convergence of flow near the crest or the mixing of salt and fresh water by dispersion.
  The remaining salt water below the crest is not diluted by mixing and stays indefinitely (the example
  [tidal_aquifer](../../../examples/tidal_aquifer/en/README.md) looks at 10 years after a wall is built in a salinized
  aquifer and at the relation to the observed push-up of residual salt water).

## Related documents

- [docs/en/users_guide/salt.md](../../../docs/en/users_guide/salt.md) and the [models](../../../docs/en/users_guide/salt_models.md) — fresh/salt two-layer model
- [examples/tidal_aquifer](../../../examples/tidal_aquifer/en/README.md) — example of the tidal response of a coastal aquifer and a subsurface dam
- developer.md §154 (record of this rule and check; in Japanese)
