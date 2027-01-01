# test/wallsed — bedload does not pass the virtual walls (river levee, seawall)

> English mirror of test/wallsed/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A river levee (`fn_bank` in `&list_channel`) and a seawall (`fn_seawall` in `&list_geoinfo`) are both represented by a virtual
wall that stands on the edges between cells. Even when water overtops the crest, sediment that moves along the bed (bedload) does
not pass the wall. This test checks the rule for all five processes that move sediment by edge fluxes (bedload of a single size
and of a mixture, bank erosion, wave-driven longshore drift, transport in the swash zone of waves) and for both ways of routing
bedload. A closed beach is divided into west and east by a wall running from north to south, and the volume of sediment on each
side must be conserved ([guide to sediment transport](../../../docs/en/users_guide/sediment.md) §3, seawalls in
[geographic information](../../../docs/en/users_guide/geoinfo.md#seawall)).

In the 12 configurations with a wall, the sum of the bed change on the west side and on the east side is 2e-13 m cell or less
(round-off). Without the wall, the same processes carry 0.11–124 m³ of sediment across the line. In the configurations with a
difference in water level, 30,000 m³ of water crosses the wall. The test does not check the overflow rate itself or the accuracy
of the scour next to the wall (see Limitations).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan of the beach and the wall, west–east section, section along the wall](figs/setup.webp)

**Figure 1** Setup. (a) Plan. A beach with a slope of 0.04 is divided into west and east by a wall from north to south with a
step on the way (thick line). All four sides are closed walls. (b) West–east section (y = 65 m) with the initial water levels of
the configurations with overflow. (c) Section along the wall. The crest is the higher of 0.3 m and the ground + 0.5 m.

| Item | Value |
|---|---|
| Domain, grid | 400 m × 240 m (40 × 24 cells, Δx = 10 m), closed walls on all sides |
| Terrain | ground level z = 0.04 (y − 140 m), from −5.4 to +3.8 m; soil layer 10 m, n = 0.03 |
| Wall | at x = 200 m for y > 100 m and at x = 220 m for y < 100 m; the step runs 20 m from west to east |
| none | no wall (control) |
| bank | river levee: the west side is the river (`fn_rw`), the east side is the protected land; the west cells next to the wall are given the crest elevation (`fn_bank`, `f_bank_datum = 2`) |
| swall | seawall: the west side is the sea side (`fn_seaside`), the east side is land; the east cells next to the wall are given the crest elevation (`fn_seawall`, `f_seawall_datum = 2`) |
| Time step | Δt = 0.25 s |

There are six sediment processes. The bed is 0.5 mm sand (the mixture has 0.2, 0.5 and 2 mm with fractions 0.3, 0.4 and 0.3).

| Configuration | Sediment process | Flow and waves | Simulated time |
|---|---|---|---|
| fluv | bedload (formula of Ashida and Michiue), distributed on the geometric pass widths (`fluv_route = 0`) | initial water level +1.5 m on the west side and −0.5 m on the east side (water overtops the wall) | 300 s |
| route | bedload routed along the water discharge of the edges (`fluv_route = 1`, the default way) | same as fluv | 300 s |
| mix | bedload of a mixture (`f_bedmix = 1`) | same as fluv | 300 s |
| berode | bank erosion (`f_berode = 1`); bedload stopped by a high critical value | same as fluv | 300 s |
| wave | wave-driven longshore drift (`fn_wave`; wave height 1 m, period 8 s, towards the north-east); bedload stopped | still water (0 m) | 60 s (`morfac` = 10) |
| swash | transport in the swash zone of the wave field (`fn_wavefield`, `f_wfswash = 1`; the same waves); bedload stopped | still water (0 m) | 60 s (`morfac` = 10) |

The wall has a step so that edges along the grid, diagonal edges and edges at the corners of the wall are all exercised.

## Theory

**Rule.** The edges of the wall are the edges in the eight directions that connect cells on both sides of the wall: for a river
levee, those between a channel cell and a cell that is not a channel cell; for a seawall, those between a sea-side cell and a land
cell that has a crest. On these edges the flux of sediment along the bed is set to 0, even when water overtops the crest.

```math
Q_k = 0 \qquad (k:\ \text{edges of the wall})
```

Bedload rolls and jumps close to the bed, so it is assumed not to climb the face of the wall and not to join the water that
passes the crest. The water over the crest carries only suspended sediment (a simplification of ENCflow; see Limitations).

**Conservation on each side.** The bed change is the balance of the sediment fluxes of the edges.

```math
\Delta z_c = -\frac{\Delta t_s}{(1-\lambda)\,\Delta x\,\Delta y}\sum_{k} Q_k
```

In the sum over the cells of one side (the west side W), the edges inside W cancel, because the two cells of an edge see the same
value with opposite signs, and the edges on the outer boundary are 0. Only the edges that connect west and east remain.

```math
\sum_{c\in W} \Delta z_c = -\frac{\Delta t_s}{(1-\lambda)\,\Delta x\,\Delta y}\sum_{k:\,W\to E} Q_k
```

If $`Q_k`$ is 0 on the edges of the wall in every step, the sums of the west side and of the east side therefore stay 0 except for
round-off. Conversely, if even one edge lets sediment through, the east side gains what the west side loses. The relation holds
however complex the flow and the waves near the wall are, so the judgement does not need the value of the transport rate.

| Symbol | Meaning | Unit |
|---|---|---|
| z, $`z_0`$ | ground level and its initial value | m |
| $`Q_k`$ | sediment flux of edge k (volume of solids, positive out of the cell) | m³/s |
| W, E | cells on the west side and on the east side of the wall | − |
| λ | porosity of the bed (0.4) | − |
| $`\Delta t_s`$ | time step of the bed (Δt × `morfac`) | s |

## Pass criteria

`Run.sh` runs the 18 configurations, `Check_wallsed.py` judges `save_*/state.dat` (double precision) at the end, and
`=== wallsed verification PASS ===` is printed if everything passes.

**1. The wall lets no sediment through** (the 12 configurations bank and swall; in m cell).

```math
\left|\sum_{W} (z - z_0)\right| < 10^{-9},
\qquad
\left|\sum_{E} (z - z_0)\right| < 10^{-9}
```

**2. The total volume of sediment is conserved** (18 configurations).

```math
\left|\sum_{W\cup E} (z - z_0)\right| < 10^{-9}
```

**3. The ground next to the wall moved on both sides** (the 12 configurations bank and swall). This confirms that the run is not
idle.

```math
\min\left(\max_{W,\,\mathrm{wall}}|z - z_0|,\ \max_{E,\,\mathrm{wall}}|z - z_0|\right) > 10^{-4}\ \mathrm{m}
```

**4. Without a wall, the same process carries sediment across the line** (the 6 configurations none; control).

```math
\left|\sum_{W} (z - z_0)\right| > 10^{-4}
```

**5. Water crossed the wall** (the 8 configurations bank and swall of fluv, route, mix and berode). The volume of water on the
east side must grow by more than 10,000 m³.

## Results

![Results: plans of the bed change by bedload and by longshore drift without a wall, with a river levee and with a seawall, and the amount of sediment that crossed the wall](figs/result.webp)

**Figure 2** Results. (a)–(c) Bed change by bedload (fluv). (d)–(f) Bed change by longshore drift (wave). From left to right:
no wall (the dashed line shows where the wall would be), river levee, seawall. The number at the lower left is the gain of
sediment on the east side (bulk volume). (g) Absolute sum of the bed change on the west side.

| Configuration | No wall: sum of the west side (m cell) | Levee: larger of the sums of the west and east sides | Seawall: the same | Largest change of the cells next to the wall (levee west, east / seawall west, east) (mm) | Water that crossed the wall (levee / seawall) (m³) |
|---|---:|---:|---:|---|---|
| fluv | −0.225 | 6e-14 | 9e-14 | 7.5, 96 / 6.6, 100 | 30,402 / 30,395 |
| route | −0.243 | 5e-14 | 6e-14 | 10, 101 / 7.3, 117 | 30,403 / 30,396 |
| mix | −0.230 | 1e-14 | 4e-14 | 8.4, 96 / 5.9, 111 | 30,402 / 30,395 |
| berode | −0.00111 | 3e-14 | 4e-14 | 0.9, 12 / 1.2, 11 | 30,398 / 30,389 |
| wave | −1.24 | 3e-14 | 2e-14 | 280, 291 / 280, 291 | — |
| swash | −0.0335 | 2e-14 | 2e-14 | 20, 29 / 20, 29 | — |
| threshold | > 1e-4 (absolute) | < 1e-9 | < 1e-9 | > 0.1 | > 10,000 |

1 m cell is a bulk volume of 100 m³. The total (criterion 2) is 2e-13 m cell or less in all 18 configurations.

- Bedload ((b) and (c) of Figure 2): on the east side, where the overflowing water lands, the cells next to the wall are scoured
  and the sand settles east of them. On the west side the sediment stays in front of the wall. Without a wall, 22.5 m³ of sediment
  moves from west to east.
- Longshore drift ((e) and (f) of Figure 2): the sand that the waves carry towards the east piles up on the west side of the wall,
  and the east side is scoured. The shape is the same as on both sides of a groyne. Without a wall, 124 m³ of sand crosses the
  line, and only the ground in front of the closed walls at the west and east ends changes.
- Difference between the levee and the seawall: both conserve the volume of sediment. In wave and swash, where no water crosses
  the wall, the bed change with the two walls is the same to within 0.4 mm in every cell. Where water crosses the wall, its
  volume differs by less than 0.1 %, but the scour next to the wall differs somewhat (up to 96 mm and 100 mm on the east side in
  fluv; in the same cell by up to 24 mm in fluv and 31 mm in route). The reason is that the crest is given in the cells on the
  west side for the levee and on the east side for the seawall, so that where the crest rises with the ground, the crest of a
  diagonal edge is shifted by one row. In runs with a constant crest (the ground cut off at 0.2 m; not part of Run.sh), the
  depths and the bed of the five processes other than wave agree between the two walls to the digits of the output (0.1 mm). The
  difference that remains in wave (0.4 mm at most) comes from the static correction that returns the share of the diagonal
  openings on the channel side of a levee only ([passage width](../../../docs/en/users_guide/passage_width.md) §4).
- Runs that are not part of Run.sh (the same 18 configurations with a code that does not look at the edges of the seawall): all six
  configurations with a seawall fail criterion 1, and the sediment on the east side grows by 21 (fluv), 22 (route), 19 (mix),
  0.79 (berode), 121 (wave) and 3.4 m³ (swash). The results of the other 12 configurations are unchanged.

## Limitations

- The model does not represent bedload that the overtopping flow carries up the face of the wall and over the crest, or sand that
  piles up in front of the wall, forms a slope and makes the wall less effective. The crest does not move when the ground moves.
- Suspended sand and wash load are not used. Both cross the wall together with the water that passes the crest.
- Slope failure at the angle of repose (`f_repose`) does not look at walls (neither river levees nor seawalls). If the step of the
  ground across the wall exceeds the angle of repose, sediment moves across the wall. It is not used in this test.
- Only walls with overflow (`f_bank_mode = 0`, `f_seawall_mode = 0`) are tested. The types with flap gates and forced drainage (1
  and 2) use the same test of the edges, but they are not run here. The breach of a river levee is judged like a wall while some
  crest is left, and passes sediment once it has failed down to the ground (checked in
  [test/breachflow](../../breachflow/en/README.md)).
- For the water that crosses the wall, only a lower limit is checked. [test/wallflow](../../wallflow/en/README.md) confirms that
  the discharge agrees with the weir formula.
- The waves (wave, swash) do not know the wall. Reflection, diffraction and sheltering by the wall are not included, and the sand
  next to the wall moves as computed with the waves without a wall.
- The runs are short, in a closed domain. The amounts of bed change are compared neither with an analytical solution nor with a
  reference.

## How to run

```
make
./Run.sh            # serial (18 configurations, about 1 minute)
./Run_MPI.sh 2      # MPI (N ranks, default 2; after Run.sh)
python3 Fig.py en   # draws Figures 1 and 2 in en/figs/ (python3 Fig.py draws the Japanese version in figs/)
```

There is no comparison with a reference; `Check_wallsed.py` decides. `Run.sh` creates the inputs and the parameter files
(`wrk_*.txt`) with `make_wallsed.py`, runs as many configurations at a time as there are cores, and copies `save_*/` to
`save_*_serial/` at the end. `Run_MPI.sh` runs the same 18 configurations with N ranks, applies the same criteria and compares
`state.dat` with the serial results byte by byte.

| File | Contents |
|---|---|
| `make_wallsed.py` | creates the terrain, the initial depth, the walls and the parameters of the 18 configurations (`Check_wallsed.py` and `Fig.py` use its constants) |
| `Check_wallsed.py` | criteria 1–5 |
| `Run.sh`, `Run_MPI.sh` | runs and judgement |
| `Fig.py` | Figures 1 and 2 |

## Related documents

- [Guide to sediment transport and long-term hillslope processes](../../../docs/en/users_guide/sediment.md) §3 (treatment of the
  boundary faces for bedload)
- [Geographic information](../../../docs/en/users_guide/geoinfo.md#seawall) (seawalls),
  [guide to the channel models](../../../docs/en/users_guide/channel_models.md) §1 (river levees)
- [test/wallflow](../../wallflow/en/README.md) (discharge over the walls),
  [test/bankface](../../bankface/en/README.md) (blocking at bank faces above the water level),
  [test/wallpond](../../wallpond/en/README.md) (a pond beyond the wall and the water level in front of it)
- [examples/tsunami_deposit](../../../examples/tsunami_deposit/en/README.md) (sand carried by a tsunami over a seawall)
- developer.md §207 (stopping bedload at the edges of seawalls)
