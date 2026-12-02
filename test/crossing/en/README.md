# test/crossing — rivers crossing at different levels (joined by a culvert)

> English mirror of test/crossing/README.md. The Japanese file is the master copy.

[日本語](../README.md)

Verification case for representing two rivers that cross one above the other by giving the crossing cells to one
river and joining the cells just before and just after the crossing of the other river by a single culvert
("Rivers crossing at different levels" in [Internal hydraulic structures](../../../docs/en/users_guide/structure.md);
developer record §161). River X, which occupies the crossing, runs east–west, and river Y, which goes through the
culvert, runs north–south and is split into two reaches before and after the crossing. The ends of the two reaches of
Y are joined by the culvert, and one row of non-channel cells lies between the two rivers on each side. The four
sides are walls, and no water leaves the domain.

River X is still water 2 m deep; the reach of Y before the crossing holds 3 m of water and the reach after it 0.5 m.
The water of Y moves through the culvert into the reach after the crossing and stops when the levels on both sides are
equal. Meanwhile the case checks that the depth of X, which occupies the crossing, does not change at all (the water of
the two rivers does not mix), that the discharge of the culvert follows the discharge law, and that the volume is
conserved. Two bad examples lacking the separation are run alongside, and the case checks that the depth of X does
change in them (the check catches the leak).

## Setup

| Item | Value |
|---|---|
| Grid | 410 m × 410 m, 41 × 41 cells (Δx = 10 m) |
| River X (occupies the crossing) | 3 rows j = 20..22, up to the east and west ends. Bed 0 m, initial depth 2 m |
| River Y (goes through the culvert) | 3 columns i = 20..22. The reach before the crossing j = 1..18 (initial depth 3 m) and the reach after it j = 24..41 (0.5 m). 54 cells = 5400 m² each |
| Separation | The rows j = 19 and j = 23 (non-channel cells, including the columns of Y) |
| Culvert | Inlet (21, 18), (20, 18), (22, 18); outlet (21, 24), (20, 24), (22, 24) (the first cell is the representative cell). Width B = 2 m, height D = 5 m (the depth never reaches it, so it is always a free-surface weir), invert 0 m, length 20 m |
| Roughness | n = 0.03 |
| Time | Δt = 0.5 s, 3600 s. The flow ledger every 30 s, the field H every 600 s |

| Case | Representation of the rivers | Separation |
|---|---|---|
| `dem` | Terrain only (no channel model). Ground around them 10 m | Ground of the separating rows 10 m |
| `bank` | Channel cells of the channel mask `fn_rw`. Low land at 1 m around them | Virtual levee walls `bank0 = 5` (crest 6 m) |
| `touch` (bad example) | Same as `bank` | The 3 cells of Y in the separating row before the crossing are also channel cells (Y touches X directly) |
| `nowall` (bad example) | Same as `bank` | No levee (the separating ground of 1 m is below the water level) |

| File | Contents |
|---|---|
| `make_crossing.py` | Writes `data_crossing/` (ground elevation, channel masks, initial depths) and the settings of the 4 cases `p_<case>.txt` |
| `Run.sh` / `Run_MPI.sh N` | Run the 4 cases and judge them with `Check_crossing.py`. No reference. `Run_MPI.sh` also runs dem and bank on 1 rank and compares Log.txt, the flow ledger and the last field H byte by byte |
| `Check_crossing.py` | The checks ("What is checked" below) |

## What is checked

For dem and bank:

1. **No false coupling**: the depth of every cell of river X stays 2.0000 m in every field H (printed as f12.4)
2. **Discharge law**: the target discharge Qtarget of each line of the flow ledger agrees, within the printed digits
   of the ledger, with the smaller of the Honma formula (free overflow 0.35, submerged 0.91) and the equilibrium cap
   $`0.5 A_h |\Delta\eta| / \Delta t`$ ($`A_h = A_{in} A_{out} / (A_{in} + A_{out}) = 150`$ m²), computed from the
   levels ref_in and ref_out of the representative cells on the same line
3. **Conservation of volume**: S in Log.txt (mean depth over all active cells) is constant to all digits (1e-12 m)
4. **Closure of the ledger**: the increase of the volume of the reach of Y after the crossing and the decrease of the
   reach before it, computed from the fields H, agree with the cumulative volume V of the ledger (0.5 m³; the rounding
   of the printed H is at most 0.27 m³)
5. **Equilibrium**: at the end the level difference between the representative cells is below 5 mm, and the volume
   moved agrees within 1 m³ with the 6750 m³ that brings both sides to (3 + 0.5) / 2 = 1.75 m

For touch and nowall:

- The depth of river X changes by 0.1 m or more (the water of the two rivers mixes), and conservation of volume as in 3

## Running

```bash
make
./Run.sh          # runs the 4 cases + checks (about 20 seconds)
./Run_MPI.sh 4
```

## Findings

| Check | dem | bank | Pass condition |
|---|---|---|---|
| 1 No false coupling | max \|h − 2\| = 0 (7 files) | 0 (7 files) | 0.00005 m |
| 2 Discharge law | all 120 lines agree | same | all lines |
| 3 Conservation of volume | max \|S − S₀\| = 0 | 0 | 1e-12 m |
| 4 Closure of the ledger | max 0.059 m³ | 0.059 m³ | 0.5 m³ |
| 5 Equilibrium | level difference < 0.1 mm, V = 6749.97 m³ | same | 5 mm, 1 m³ |

With MPI np = 2 and 4, where the inlet (j = 18) and the outlet (j = 24) of the culvert fall in different bands,
Log.txt, the flow ledger and the last field H agree byte for byte with 1 rank and with the serial run.

| Bad example | Largest change of the depth of river X |
|---|---|
| touch (Y touches X directly) | 0.14 m |
| nowall (no levee) | 0.88 m |

In dem and bank the separation is well above the water level, so a wall of terrain and a virtual levee wall give the
same result. In touch, no virtual levee wall stands on the edges between channel cells, so the water of the reach of Y
before the crossing flows into X. In nowall, the separating ground (1 m) is below the water level and the water flows
over it. Both show that the water of the two rivers mixes unless "What must be set" in the users guide is followed.

**What this case does not check**

- Of the 120 lines of the flow ledger, the target discharge of 97 is set by the equilibrium cap (the second half, as
  the levels approach each other). The 23 lines set by the weir formula are in the first 12 minutes or so, and the
  full-pipe (orifice) regime is not passed. The discharge law with all three regimes, including the full pipe, is
  checked by [test/culvert](../../culvert/en/README.md).
- Rivers with flow (inflow from upstream, outflow downstream), layouts that touch only diagonally, and the momentum at
  the outlet of the culvert (not represented) are not covered. The dependence of the discharge on the grid through the
  difference between the level at the representative cell and the mean of the pool is in
  [test/floors](../../floors/en/README.md).
