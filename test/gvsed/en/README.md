# test/gvsed — Conservation of sediment and water in cells with building porosity (fn_gv)

> English mirror of test/gvsed/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This case verifies that, in cells given a building porosity `fn_gv`, the exchange of sediment between the flow
and the bed and the exchange of water between the surface and the subsurface conserve the totals of solids and
water (developer.md §148.4, §148.7). The sediment carried by the flow h_s and the surface water h are columns in
the voids between the buildings (thicknesses per unit void area), so the volumes in a cell are h_s·gv·A and
h·gv·A. The ground elevation z is the cell mean. The solids moved by an exchange, Δh_s·gv·A, change z and the soil
depth sd by the thickness Δh_s·gv/(1 − λ) spread over the whole cell, including under the buildings. The edge discharge of bed load is multiplied by the same edge passage ratio as the water (the
harmonic mean of the porosities of the two cells). The subsurface storage hg is a depth per unit cell area
(volume hg·A), and the exchange with the surface is converted to match the volumes (infiltration divides the
volume removed from the surface by the cell area; exfiltration becomes a surface depth 1/gv times as large). All
these factors are 1 in a run without porosity.

The terrain is the transposed slope with a break in gradient used in [test/dbmix](../../dbmix/en/README.md)
(20 × 60 cells, Δx = 1 m; gradient 0.4 for y < 40 m, flat downstream). The flow runs south and crosses the
boundaries between the MPI bands. The soil depth is a uniform 0.3 m, the bed porosity λ = 0.4, the domain is
closed, and each run lasts 30 s (600 s for gw). The building porosity (`gv.txt`) has scattered house cells on
the slope and on the flat (one cell in five, 0.5) and a block of houses on the flat (9 × 9 cells, 0.3): 305 of the
1200 cells. `make_init.py` writes the inputs.

## Configurations

| Configuration | File | Processes |
|---|---|---|
| su | `param_su.txt` | Rain of 200 mm/h. Suspended sediment (`f_suspend`) + slope erosion (`f_wash`; raindrop and sheet erosion) + bed load (`f_fluvial`; a single grain size of 2 mm) |
| db | `param_db.txt` | Rain of 200 mm/h. Debris flow (`f_debris`; the Takahashi–Nakagawa laws `f_dbed = 3`, `f_dbres = 3`) + entrainment of pore water (`f_dbwet = 1`, s_b = 1) + low-speed coagulation + bed load. The 0.3 m soil layer of a landslide patch on the slope (12 × 12 cells, including house cells) is fluidised at the start (`fn_dbinit`, `db_relsat = 1`) |
| mix | `param_mix.txt` | db without the pore-water entrainment and with mixed grain sizes (`f_bedmix`; 0.5, 2 and 8 mm; exchange layer 0.2, 0.5, 0.3; substrate 0.5, 0.3, 0.2; exchange-layer thickness 4 mm) |
| msu | `param_msu.txt` | Rain of 200 mm/h. Bed load of mixed grain sizes (0.3, 2 and 8 mm; 0.3, 0.4, 0.3) + suspended sediment (class 1) |
| gw | `param_gw.txt` | No landform change. Rain of 200 mm/h, groundwater (Green-Ampt infiltration with Ks = 100 mm/h + lateral flow with Ks = 3600 mm/h, initial saturation 0.5), a constant evapotranspiration of 400 mm/h (larger than the rain, so that cells whose surface water runs out draw from the subsurface), 600 s. The groundwater runs down the slope and exfiltrates below the break in gradient |
| dbgw | `param_dbgw.txt` | db with the pore water exchanged with the groundwater model (`f_dbwet = 3`: drainable part sy0·Δz and retained water (λ − sy0)·Δz). Groundwater as in gw |

## Checks (`Check_gvsed.py <configuration>`)

From `save_<configuration>/state.dat` and the inputs (`z_slope.txt`, `gv.txt`):

| Item | Criterion |
|---|---|
| Total solids | \|Σ h_s·gv + (1 − λ) Σ(z − z₀)\| < 1e-9 m·cell (the sum without the gv weight is printed for reference) |
| z and sd move together | max\|(sd − sd₀) − (z − z₀)\| < 1e-10 m (also in the landslide patch) |
| Activity | max\|z − z₀\| > 1e-4 m in the house cells (gv < 1): the exchange happens in house cells |
| Total water (db) | \|Σ h·gv + λ s_b Σ(z − z₀) − total rain\| < 1e-9 m·cell (pore-water entrainment and the pore water of the fluidised soil; one formula because relsat = s_b = 1) |
| Total water (gw) | \|Σ h·gv + Σ hg + total evapotranspiration − total rain − initial subsurface storage\| < 1e-5 m·cell (the total evapotranspiration is taken from `result_gw/evap.csv`, printed with 8 significant digits, hence the wider tolerance); the subsurface storage of the house cells moves by more than 1e-3 m and the evapotranspiration from the groundwater is positive (z and sd do not move, so the solids are not checked) |
| Total water (dbgw) | \|Σ h·gv + Σ hg + w_r Σ(z − z₀) − total rain − initial subsurface storage − retained-water shortfall\| < 1e-9 m·cell (w_r = λ − sy0 = 0.2; the shortfall is read from the end-of-run screen output) |
| Class ledgers (mix, msu) | In the ledgers printed at the end of the run, the residuals of the bed and of the flow (debris-flow columns, suspended load) are below 1e-9 m³, and the exchange counted on the bed side and on the flow side agree to a relative 1e-9 |

Results (serial, -Ofast): the residual of the total solids is 1e-14 to 5e-13 m·cell; that of the total water is
1.5e-13 in db, 1.3e-12 in dbgw and 3.9e-7 m·cell in gw (evapotranspiration of 68.0 m³, of which 45.3 m³ from the
groundwater); those of the ledgers are at most 1e-13 m³; the exchanges counted on the two sides agree to all
digits. The largest change of the bed in the house cells is 0.7 mm (msu) to 0.5 m (db). The sum without the gv
weight, Σ h_s + (1 − λ) Σ(z − z₀), departs from 0 by the sediment still in the flow at the end (1.6 m·cell in db).

`Run_MPI.sh N` runs the same six configurations on N ranks, applies the same checks and confirms that
`state.dat` is byte-identical to the serial run (identical for np = 1, 2 and 4).

## Running

```bash
make
./Run.sh          # runs the six configurations in turn, each followed by its check (about 30 seconds)
./Run_MPI.sh 4    # MPI; state.dat byte-identical to the serial run
```

## Limits

The ground under the buildings is eroded and buried at the same height as the voids (a cell-mean ground). Buildings
being buried or undermined, and the resulting damage, are not represented. The soil layer under the buildings also
holds groundwater, which flows laterally (evapotranspiration only from the ground between the buildings).
