# test/floors — floors placed side by side on one grid, joined by stair weirs (representing underground flooding)

> English mirror of test/floors/README.md. The Japanese file is the master copy.

[日本語](../README.md)

Verification case for placing the ground level and the underground floors side by side on
one grid and joining them at the stairs by culverts, internal hydraulic structures
("Joining several floors" in [Internal hydraulic structures](../../../docs/en/users_guide/structure.md);
developer record §152). Three blocks, the ground G, the first basement B1 and the second
basement B2, are separated by cells outside the region mask, so that water moves between
floors only through two stairs. The water placed on G drops through stair 1 into B1, and
when B1 has filled up to the height of the flood barrier at the entrance of stair 2, it drops
into B2. The four sides are walls, and no water leaves the domain.

The discharge through the stairs is recorded in the flow ledger
`result/structures/culvert000n.csv`. The case checks that the target discharge of the ledger
follows the Honma formula (with the weir coefficient `culv_cw = 0.385` for stair 2), that the
total volume is conserved, that the volume on each floor agrees with the cumulative volumes of
the ledger, that the water level of G falls as the analytic solution of drainage over a weir,
and that the volume of B2 follows the ordinary differential equation of two weirs.

## Setup

| Item | Value |
|---|---|
| Grid | 98 m × 30 m, 49 × 15 cells (Δx = 2 m) |
| Floors | G at i = 1..15 (floor 0 m), B1 at i = 18..32 (floor −5 m), B2 at i = 35..49 (floor −10 m). Each 15 × 15 cells = 900 m². The two columns between them are outside the region mask |
| Initial condition | water depth 0.5 m on G; the basements are dry |
| Stair 1 | G (15, 8) → B1 (18, 8). Width B = 0.5 m, crest of the entrance 0.1 m (a step), coefficient of the Honma formula (default 0.35) |
| Stair 2 | B1 (32, 8) → B2 (35, 8). Width B = 0.5 m, crest of the entrance −4.8 m (a flood barrier 0.2 m above the floor of B1), coefficient `culv_cw = 0.385` (step-drop formula, μ = 0.544) |
| Height of the stair openings | D = 2.5 m (the water never reaches it, so the flow is always a free-surface weir) |
| Roughness | n = 0.015 |
| Time | dt = 0.25 s, 7200 s. Flow ledger every 60 s, depth field H every 600 s |

Each stair is a single cell, and the pools are wide compared with the stairs (30 m against
0.5 m), so the pool on each floor stays nearly flat while its level falls (or rises). This
allows a comparison with the solution for a 0D pool and the weir formula.

| File | Contents |
|---|---|
| `param.txt` | the setup above (with reference) |
| `make_data.py` | writes the three files of `data_floors/` (region mask, floor elevation, initial depth) |
| `Run.sh` / `Run_MPI.sh N` | compares Log.txt and the flow ledgers of the two stairs with the reference (ULP = 0, excluding the Runge column of the log and the cumulative-volume column of the ledgers), then checks with `Check_floors.py`. `Run.sh` also checks that weir coefficients out of range (0 and 1.5) stop at start-up |
| `Check_floors.py` | checks (see "What is checked" below) |
| `Fig.py` | draws `figs/floors.png` below |

## What is checked

1. **Weir law**: on each line of the ledgers, the target discharge Qtarget equals, to the
   printed digits of the ledger (8 significant digits), the Honma formula
   $`Q = C B \sqrt{2g}\,h_1^{1.5}`$ evaluated at the levels of the representative cells ref_in
   and ref_out of the same line ($`h_1`$ = ref_in − crest of the entrance; submerged overflow
   $`C \times 0.91/0.35\,B\,h_2\sqrt{2g(h_1-h_2)}`$). C = 0.35 for stair 1 and C = 0.385 for stair 2
2. **Conservation of volume**: S in Log.txt (mean water depth over all active cells) is constant
   in all digits (1e-12 m)
3. **Closure of the ledgers**: the volume on each floor from the depth field H (printed in f12.4)
   agrees within 0.05 m³ with the value from the initial volume and the cumulative volumes V of
   the ledgers (G = 450 m³ − V₁, B1 = V₁ − V₂, B2 = V₂)
4. **Analytic solution of drainage over a weir**: when a flat pool (area A) drains over a weir in
   free overflow, the overflow depth is $`h_1(t) = h_{10}/(1 + k t \sqrt{h_{10}}/2)^2`$
   ($`k = C B\sqrt{2g}/A`$, $`h_{10}`$ = 0.4 m). The cumulative volume V₁ of stair 1 is compared
   with $`A(h_{10} - h_1(t))`$ (relative 1 %)
5. **ODE of two weirs**: for the volume $`V_{B1}`$ of B1, $`dV_{B1}/dt = Q_1(t) - Q_2(V_{B1})`$
   ($`Q_1`$ is the discharge of the analytic solution of 4, and $`Q_2`$ the free overflow of the
   part of the level of B1 above the crest −4.8 m) is solved by the 4th-order Runge-Kutta
   method and compared with the cumulative volume V₂ of stair 2 (relative 2 % on the lines with
   V₂ > 10 m³)

## How to run

```bash
make
./Run.sh          # regression (ULP = 0) + checks + stops on invalid settings
./Run_MPI.sh 4
python3 Fig.py    # figs/floors.png (with the argument en, the English version in en/figs/)
```

## Figure

![Floors placed side by side on one grid and the stair weirs](figs/floors.png)

(a) The one grid that is computed, with the depth at 60 min. The three floors are separated by
the two columns between them (grey), and water passes only through the stairs (arrows).
(b) The volume on each floor: dots are the flow ledgers, lines the analytic solution (G) and
the ODE (B1 and B2). B1 fills up to the height of the flood barrier (0.2 m = 180 m³) before water
starts flowing into B2. (c) The target discharge of the stairs divided by the discharge of the Honma formula
(C = 0.35) at the same overflow depth: stair 1 lies on 1 and stair 2 on 0.385/0.35 = 1.1
(overflow depths from 1 mm to 0.4 m).

## Findings

| Check | Result | Condition to pass |
|---|---|---|
| 1 weir law | all 215 lines with flow agree to the printed digits | all lines |
| 2 conservation of volume | max \|S − S₀\| = 0 (S₀ = 0.16666666666667 m) | 1e-12 m |
| 3 closure of the ledgers | at most 0.032 m³ (13 depth fields) | 0.05 m³ |
| 4 drainage of G | at most 0.40 % from the analytic solution (in the first minutes, until the drawdown of the pool surface reaches the entrance) | 1 % |
| 5 B1 → B2 | at most 0.55 % from the ODE | 2 % |

The main cause of the differences in 4 and 5 is that the pools are not perfectly flat. The depth
at the entrance cell of a stair (the representative cell) is a little lower than the mean of
the pool because of the flow towards the entrance, and the discharge is smaller by that much.
The 0D solution has no such difference.

## What this case does not check

- The validity of the stair discharge formula itself (the differences between the formulas of
  the literature are in the table of §2 of
  [Hydraulic laws of structures and boundaries explained](../../../docs/en/users_guide/hydraulics.md#2-culverts-sluices)).
- The momentum of the flow jetting out at the foot of the stairs (the transfer carries mass
  only), and pressurised flow after a floor fills up to its ceiling (the shallow-water
  equations do not represent a ceiling).
- The size of the drawdown at the entrance when the floor is not a wide pool (an elongated
  floor such as a corridor of an underground mall).

## Related documents

- [Internal hydraulic structures](../../../docs/en/users_guide/structure.md) (culverts, flow ledger, weir coefficient)
- [Hydraulic laws of structures and boundaries explained](../../../docs/en/users_guide/hydraulics.md) §2
- [test/culvert](../../culvert/en/README.md) (discharge law of the three culvert regimes)
- Developer record [§152](../../../docs/developer/152.md) (in Japanese)
