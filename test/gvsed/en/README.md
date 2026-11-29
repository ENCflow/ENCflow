# test/gvsed — Conservation of sediment and water in cells with building porosity (fn_gv)

> English mirror of test/gvsed/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This case verifies that, in cells given a building porosity `fn_gv`, the exchange of sediment between the flow
and the bed conserves the totals of solids and water (developer.md §148.4). The sediment carried by the flow h_s
and the surface water h are columns in the voids between the buildings (thicknesses per unit void area), so the
volumes in a cell are h_s·gv·A and h·gv·A. The ground elevation z is the cell mean. The solids moved by an exchange,
Δh_s·gv·A, change z and the soil depth sd by the thickness Δh_s·gv/(1 − λ) spread over the whole cell, including
under the buildings. The edge discharge of bed load is multiplied by the same edge passage ratio as the water (the
harmonic mean of the porosities of the two cells). Both factors are 1 in a run without porosity.

The terrain is the transposed slope with a break in gradient used in [test/dbmix](../../dbmix/en/README.md)
(20 × 60 cells, Δx = 1 m; gradient 0.4 for y < 40 m, flat downstream). The flow runs south and crosses the
boundaries between the MPI bands. The soil depth is a uniform 0.3 m, the bed porosity λ = 0.4, the domain is
closed, and each run lasts 30 s. The building porosity (`gv.txt`) has scattered house cells on the slope and on the
flat (one cell in five, 0.5) and a block of houses on the flat (9 × 9 cells, 0.3): 305 of the 1200 cells.
`make_init.py` writes the inputs.

## Configurations

| Configuration | File | Processes |
|---|---|---|
| su | `param_su.txt` | Rain of 200 mm/h. Suspended sediment (`f_suspend`) + slope erosion (`f_wash`; raindrop and sheet erosion) + bed load (`f_fluvial`; a single grain size of 2 mm) |
| db | `param_db.txt` | Rain of 200 mm/h. Debris flow (`f_debris`; the Takahashi–Nakagawa laws `f_dbed = 3`, `f_dbres = 3`) + entrainment of pore water (`f_dbwet = 1`, s_b = 1) + low-speed coagulation + bed load. The 0.3 m soil layer of a landslide patch on the slope (12 × 12 cells, including house cells) is fluidised at the start (`fn_dbinit`, `db_relsat = 1`) |
| mix | `param_mix.txt` | db without the pore-water entrainment and with mixed grain sizes (`f_bedmix`; 0.5, 2 and 8 mm; exchange layer 0.2, 0.5, 0.3; substrate 0.5, 0.3, 0.2; exchange-layer thickness 4 mm) |
| msu | `param_msu.txt` | Rain of 200 mm/h. Bed load of mixed grain sizes (0.3, 2 and 8 mm; 0.3, 0.4, 0.3) + suspended sediment (class 1) |

## Checks (`Check_gvsed.py <configuration>`)

From `save_<configuration>/state.dat` and the inputs (`z_slope.txt`, `gv.txt`):

| Item | Criterion |
|---|---|
| Total solids | \|Σ h_s·gv + (1 − λ) Σ(z − z₀)\| < 1e-9 m·cell (the sum without the gv weight is printed for reference) |
| z and sd move together | max\|(sd − sd₀) − (z − z₀)\| < 1e-10 m (also in the landslide patch) |
| Activity | max\|z − z₀\| > 1e-4 m in the house cells (gv < 1): the exchange happens in house cells |
| Total water (db) | \|Σ h·gv + λ s_b Σ(z − z₀) − total rain\| < 1e-9 m·cell (pore-water entrainment and the pore water of the fluidised soil; one formula because relsat = s_b = 1) |
| Class ledgers (mix, msu) | In the ledgers printed at the end of the run, the residuals of the bed and of the flow (debris-flow columns, suspended load) are below 1e-9 m³, and the exchange counted on the bed side and on the flow side agree to a relative 1e-9 |

Results (serial, -Ofast): the residual of the total solids is 1e-14 to 5e-13 m·cell, that of the total water
1.5e-13 m·cell, and those of the ledgers at most 1e-13 m³; the exchanges counted on the two sides agree to all
digits. The largest change of the bed in the house cells is 0.7 mm (msu) to 0.5 m (db). The sum without the gv
weight, Σ h_s + (1 − λ) Σ(z − z₀), departs from 0 by the sediment still in the flow at the end (1.6 m·cell in db).

`Run_MPI.sh N` runs the same four configurations on N ranks, applies the same checks and confirms that
`state.dat` is byte-identical to the serial run (identical for np = 1, 2 and 4).

## Running

```bash
make
./Run.sh          # runs the four configurations in turn, each followed by its check (tens of seconds)
./Run_MPI.sh 4    # MPI; state.dat byte-identical to the serial run
```

## Limits

The ground under the buildings is eroded and buried at the same height as the voids (a cell-mean ground). Buildings
being buried or undermined, and the resulting damage, are not represented. The pore-water exchange coupled with the
groundwater model (`f_dbwet = 2` and `3`) is not part of this check: like the exchange between the groundwater
model and the surface, it does not count the building porosity (handoff 00at).
