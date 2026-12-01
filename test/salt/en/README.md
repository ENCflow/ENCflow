# test/salt — surface salt-water layer (f_salt_surf) and the equilibrium of seawater intrusion

> English mirror of test/salt/README.md. The Japanese file is the master copy.

[日本語](../README.md)

Checks of the salt-water module, which treats fresh water and salt water as
two layers of different density (`fn_salt`; [the salt-water chapter of the
users guide](../../../docs/en/users_guide/salt.md), developer.md §47). It
consists of nine schematic experiments.

1. **Schematic experiment A** (`param.txt`, with a reference): a "lock
   exchange" in which the 10 leftmost columns of a closed pool of uniform
   depth 1 m are made salt water (thickness 1 m) and the partition is
   removed. The exchange flow driven by the density difference spreads the
   salt water over the bottom, and the salt-layer thickness in the final
   state becomes uniform at the analytical value 10/21 m (salt-water volume
   / total area). The surface water depth H is exactly unchanged (the
   exchange flow only swaps water between the layers).
2. **Schematic experiment B** (`param_sea.txt`, `Run_sea.sh`): seawater
   intrudes into a dry land aquifer in contact with the sea (tide level
   0 m, seawater 1 m), and in static equilibrium the groundwater level
   converges to 0.5 m, the degenerate form of Ghyben-Herzberg.
3. **Schematic experiment C1** (`param_exch_in.txt`, `Run_exch.sh`): the
   infiltration part of the fresh/salt split of the surface–subsurface
   exchange (`f_salt_exch`; developer.md §47.5). A closed pool 1 m deep,
   whose bottom 0.4 m is salt water, infiltrates into an empty aquifer
   (capacity 0.3 m). Infiltration takes the bottom salt water touching the
   bed first, so the analytical final state is H 0.7, Hss 0.1, Hg 0.3,
   Hgs 0.3 (with f_salt_exch=0, Hss stays 0.4 and Hgs 0).
4. **Schematic experiment C2** (`param_exch_out.txt`, `Run_exch.sh`): the
   seepage part. An aquifer that is entirely salt (80 % of capacity) flows
   down a slope and overflows its capacity beneath an empty hollow. Seepage
   releases the upper fresh water of the aquifer first, but there is no fresh
   water, so what seeps out is salt water (with f_salt_exch=0 the water in the
   hollow becomes "fresh" with Hss = 0). The salt zone is evaluated on the
   state just before the lateral flow of layer 1 (§47.7), so the salt-water
   volume of the closed domain is conserved.
5. **Schematic experiment C3** (`param_exch_dtg.txt`, `Run_exch.sh`): C2 with
   the groundwater update interval `dt_gwflow = 2 s` (once every 4 steps). It
   checks that the subsurface salt processing is synchronised with the lateral
   flow at the same steps and with the same time step (§47.7).
6. **Schematic experiments C4a and C4b** (`param_exch_mix1.txt`,
   `param_exch_mix2.txt`, `Run_exch.sh`): the slope and hollow of C2, with
   only the lower 40 % of the aquifer salt (the upper part is filled by fresh
   surface water infiltrating). The fresh/salt split of the water seeping into
   the hollow is compared between f_salt_exch = 1 (upper fresh water first) and
   2 (mixed in the salt fraction before seepage; the lower-bound sensitivity
   case, §47.9). Both conserve the salt-water volume (relative 1e-9), and the
   salt fraction of the water in the hollow is larger with 2.
7. **Schematic experiments D1 and D2** (`param_wall_bank.txt`,
   `param_wall_sea.txt`, `Run_wall.sh`): the bottom gravity current of the
   surface salt layer and virtual walls. The water on the western land
   (z = 0) is entirely salt (interface +1.2 m), the eastern river / sea side
   (z = −3 m) is fresh, the water surface is level (1.2 m) and the wall crest
   is +2 m (D1 = levee bank0, D2 = seawall seawall0). Only the gravity current
   could move the salt water, and since the interface is below the crest it
   does not cross the wall (§47.8). Analytical final state: land Hss = 1.2,
   river / sea side Hss = 0, H unchanged (before 2026-10-29 the gravity current
   ignored the walls and about 98 % of the salt water crossed).

## Configuration

| Item | Schematic experiment A | Schematic experiment B |
|---|---|---|
| Domain and grid | 42 m × 42 m, 21 × 21 cells (Δx = 2 m), flat z = 0, walls on all four sides | 24 m × 16 m, 12 × 8 cells, land z = 1 m, the 1 western column is sea (`sw.txt`) |
| Water | Uniform h₀ = 1 m, zero velocity | Land is dry (h₀ = 0). Apparent water column of the sea cells 1 m, fixed tide level 0 m |
| Salt water | Surface salt layer `f_salt_surf = 1`, ρf = 1000, ρs = 1025, interface roughness 0.025, initial `hss0.txt` (10 leftmost columns = 1 m) | Subsurface salt layer. Aquifer sd₀ = 3 m (bottom −2 m), sy = 0.2, nonlinear Boussinesq lateral flow (every step) |
| Time | dt = 0.1 s, 600 s | dt = 0.25 s, 40,000 s |

| Item | Schematic experiment C1 | Schematic experiment C2 |
|---|---|---|
| Domain and grid | 80 m × 80 m, 8 × 8 cells, flat z = 0, walls on all four sides | 40 m × 16 m, 20 × 8 cells, slope z = 1 → 0 m (i = 1–17) and hollow z = −0.5 m (i = 18–20), walls on all four sides |
| Water and groundwater | h₀ = 1 m with the bottom 0.4 m salt water (`salt_hss0`). Aquifer sd₀ = 1.5 m, sy = 0.2 (capacity 0.3 m), initially empty | Surface dry. Aquifer bottom −1 m, sy = 0.2, initially entirely salt up to 80 % of capacity (`fn_salt_hgs0`) |
| Groundwater models | Green-Ampt (K_sv = 3600 mm/h, ψ_f = 0) + lateral flow (uniform, so no flow) | Green-Ampt (K_sv = 360 mm/h) + lateral flow (K_sh = 0.01 m/s) |
| Time | dt = 1 s, 600 s (full after 300 s) | dt = 0.5 s, 7,200 s (C3: the same configuration with dt_gwflow = 2 s) |

| File | Contents |
|---|---|
| `Run.sh` / `Run_MPI.sh N` | Regression test of A (Log.txt, ULP = 0). `Run.sh` then also runs `Run_exch.sh` (C1–C4) and `Run_wall.sh` (D1, D2) |
| `Run_sea.sh` | Run of B (result_sea/). Then a check that the same input with `salt_diagratio = 0` stops (the saltwater zone shares the passage widths with the soil lateral flow, so a value different from `gw_diagratio` is detected as a mismatch; before 2026-11-05 it was silently ignored; developer.md §98, in Japanese) |
| `Run_wall.sh` / `Check_wall.py` | Run and check of D1 and D2 (reads the double-precision saved states save_wall_*/) |
| `Run_exch.sh` / `Check_exch.py` | Run and check of C1–C4 (reads the double-precision saved states save_exch_*/) |
| `Fig.py` | The figure `en/figs/salt.png` below (`python3 Fig.py en`; `figs/salt.png` is the Japanese version) |

## Running

```bash
make
./Run.sh          # A: compare with the reference (then the C1–C4, D1 and D2 checks)
./Run_MPI.sh 4
./Run_sea.sh      # B (a few seconds)
./Run_exch.sh     # C1–C4 with the Check_exch.py check (a few seconds)
./Run_wall.sh     # D1 and D2 with the Check_wall.py check (a few seconds)
python3 Fig.py en # en/figs/salt.png
```

## Figures

![Exchange flow of the salt layer and seawater intrusion](figs/salt.png)

Left and center: the salt-layer thickness Hss of schematic experiment A.
The 1 m of salt water placed in the 10 leftmost columns spreads uniformly
over the whole domain in 600 s; the final state agrees with the analytical
value 10/21 = 0.4762 m to the output precision (4 digits), and the scatter
between cells is at machine precision (1.7e-16). During this time the
surface water depth H does not change in a single cell (as designed for
the exchange flow). Right: the groundwater level Hg of schematic
experiment B (row average, t = 40,000 s). Except for the column in contact
with the sea it is 0.5000 m in every cell, agreeing with the analytical value
0.5 m (the degenerate form seawater 1 m × ρf/ρs; the salt Hgs has the same value).

## Findings

| Check | Computed | Result |
|---|---|---|
| A: final Hss | 0.4762 m uniform (analytical 10/21 = 0.47619…), scatter 1.7e-16 | reference PASS |
| A: surface water depth H | Exactly unchanged at all times and in all cells (max\|ΔH\| = 0.0) | — |
| A: salt-water volume | Relative 2e-5 (within the rounding of the float32 output) | — |
| B: groundwater level Hg and salt Hgs | Hg = Hgs = 0.5000 m (all land cells; analytical 0.5) | — |
| C1: final H / Hss / Hg / Hgs | 0.7 / 0.1 / 0.3 / 0.3 (within relative 6e-16 in double precision; Hgs and Hg bit-identical) | Check_exch PASS |
| C1: salt-water volume Hss + Hgs | 0.4 conserved to all digits | Check_exch PASS |
| C2: Hss/H of the surface water in the hollow | 0.99998 (0 with f_salt_exch=0) | Check_exch PASS (≥ 0.99) |
| C2: salt-water volume | 0.0003 % decrease in 2 hours | Check_exch PASS (\|ratio − 1\| < 1e-3) |
| C3: the same (dt_gwflow = 2 s) | Hss/H 0.9999, salt-water volume 0.002 % decrease | Check_exch PASS |
| C4a, C4b: salt-water volume, Hss/H of the water in the hollow | both conserved to relative 4e-14 or better; Hss/H 0.025 (fresh first) < 0.114 (mixing ratio) | Check_exch PASS |
| D1, D2: Hss on land / river or sea side, H | 1.2 / 0 to all digits, H unchanged (before the fix: land 0.001–0.028, river 1.18) | Check_wall PASS |

- The dry-cell test and the excess-outflow reduction of the salt zone are
  written in the same saturated-thickness unit (b = hgs/sy) as the lateral
  flow (in column-quantity units they would be sy times more conservative,
  a systematic error in which only the salt transport is cut at the front;
  actually detected during implementation. §47.2).
- The head of the salt zone is evaluated on a copy of hg and h taken just
  before the lateral flow of layer 1 (§47.7; 2026-10-29). Before that it was
  evaluated on the state after the lateral flow had moved the water, so
  schematic experiment B had a first-order time-splitting error (with
  K = 0.01 m/s and dt = 0.25, hgs 1.5 % short), and in C2 salt water was
  removed by the consistency clamp at the seepage face (the boundary between a
  saturated cell with surface water and an unsaturated cell, where the head
  switches by the surface water depth), 16 % in 2 hours (reducing dt hardly
  helped). After the fix Hgs in B equals Hg = 0.5000 in every cell, and the
  decrease in C2 became 0.02 %. In addition, the interface thickness of the salt
  zone is aligned with the interface saturated thickness of the total times the
  salt fraction of the upwind cell (when flowing in the same direction as the
  total), which removes the inconsistency of fresh water leaving an entirely
  salt cell (C4a: 9.5 % → 7e-14).
- The values of C2–C4 in the table include the transfer of blocked diagonal
  shares of the lateral groundwater flow (`f_gw_opening`; the default became 1
  on 2026-10-30; developer.md §16.6). Without the transfer (0) they were
  Hss/H 0.999 and a 0.02 % decrease of the salt-water volume in C2, the same
  digits in C3, and Hss/H 0.051 and 0.075 in C4. The conductance of the
  aquifer along the walls (domain edges) becomes the same as the interior, so
  the composition of the water seeping out into the hollow changes.
- The values of C2–C4 in the table are those after the weight of the salt
  layer of ponded water was added to the groundwater head (2026-12-01;
  developer.md §151). The weight of the salt water collected in the hollow
  pushes back the groundwater, so the water depth of the hollow in C2 went
  from 0.2568 to 0.2549 m and Hss/H in C4 from 0.028 and 0.113 to 0.025 and
  0.114 (C1 is uniform with no flow and does not change).
- Hss/H of the hollow in C4 also moves with the defaults of the rules of the
  surface flow. The following comparison was computed when the four values of
  the advection term (`f_advection_donor = 4`, `f_advection_bend = 2`,
  `f_advection_lateral = 2`, `f_dry_head_cap = 4`) became the default
  (2026-11-21; developer.md §114; before §151 above, when the values in the
  table were 0.028 and 0.113). With the combination of the old values
  (3, 1, 1, 3) they are 0.026 and 0.081; restoring the old values one at a time
  gives 0.023 and 0.084 with `f_advection_donor`, 0.027 and 0.082 with
  `f_advection_lateral`, 0.060 and 0.111 with `f_advection_bend` and 0.059 and
  0.112 with `f_dry_head_cap`, so they change much with the combination of the
  values (0.025 and 0.108 with `f_dry_head_cap = 2` and
  `f_advection_lateral = 0`, the defaults until 2026-11-16; the part due to
  earlier changes of defaults has not been separated out). What the check
  looks at is the conservation of the salt-water volume and that the
  mixing-ratio split gives the higher salinity in the hollow.
- The Logs of MPI np = 1, 2, 4 are byte-identical, and the restart round
  trip (saltwater.dat) also agrees (§47.3). C1–C4, D1 and D2 at np = 1, 2, 4
  are also byte-identical to the serial run down to Log.txt and the saved
  states (§47.5, §47.7, §47.8). Pumping-induced seawater
  intrusion is recorded in the derivative experiment of developer.md §16.3.

## Related documents

- [docs/users_guide/salt.md](../../../docs/en/users_guide/salt.md) — settings of the surface and subsurface salt layers
- developer.md §47 (design, known numerical properties, verification record) (in Japanese), [docs/swi_plan.md](../../../docs/swi_plan.md) (in Japanese)
