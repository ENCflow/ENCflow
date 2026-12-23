# benchmark — reference problems of rainfall runoff (comparison with theory, and the check of grid orientation and neighbour count)

> English mirror of examples/benchmark/README.md. The Japanese file is the master copy.

[日本語](../README.md)

Two problems compute rainfall runoff, in which rain runs down hillslopes and collects in a valley or a channel, on well-known
simple catchments and check in numbers whether the answer is right. They use only the shallow-water flow and rainfall, and all
settings are at their defaults. The question is how much the answer changes with the grid spacing (20, 10 and 5 m), with the
orientation of the catchment to the grid (0° and 45°), and between the eight neighbours of the ENC grid (default) and four neighbours
(`p_diagratio = 0`; for the meaning of the words see the primer
[Eight and four neighbours](../../../docs/en/users_guide/connectivity.md)).

**Summary of the results**

| | [v-shaped](../v-shaped/en/README.md) | [v-valley](../v-valley/en/README.md) |
|---|---|---|
| Catchment | V-shaped catchment in which two 800 m hillslopes drain into a 20 m wide channel (1000 m long) | V-shaped valley without a channel (1000 m long, 1620 m wide) |
| Rain | 10.8 mm/h for 90 min | 10.8 mm/h for 60 min |
| Compared with | kinematic-wave theory | the run at 0° |
| Eight neighbours (default) | on the theory for every grid spacing and orientation (error of the discharge 1.5–2.0 % of the maximum) | at 45° on the run at 0° (difference of the discharge 0.5–1.8 % of the maximum) |
| Four neighbours, 0° | the same as eight neighbours | almost the same as eight neighbours |
| Four neighbours, 45° | on the 20 m grid no water comes out at all; 5 min late at 10 m, 2 min late at 5 m | spurious depressions form on the valley floor; on the 20 m grid the peak is 29 min late and 0.84 times as high |

Errors and differences of the discharge are root mean squares divided by the maximum (NRMSE). **With the default eight neighbours, the
grid can be chosen without regard to the orientation of the catchment. With four neighbours, runoff is delayed or stops where a valley or a
channel runs diagonally to the grid.**

**Contents**

- [v-shaped: a V-shaped catchment with a theoretical solution](#v-shaped-a-v-shaped-catchment-with-a-theoretical-solution)
- [v-valley: spurious depressions on a diagonal valley floor](#v-valley-spurious-depressions-on-a-diagonal-valley-floor)
- [Running](#running)
- [What they do not do and limits of accuracy](#what-they-do-not-do-and-limits-of-accuracy)
- [Related pages](#related-pages)

## v-shaped: a V-shaped catchment with a theoretical solution

This standard problem has been used to validate many two-dimensional models since Overton & Brakensiek (1973) and Di Giammarco et al.
(1996), and it is the validation problem of the original paper of the ENC grid, Tada (2026)[^tada26]. The rain on the hillslopes collects in
the channel and flows to the outlet. The discharge becomes constant while the rain lasts and falls slowly after it stops.

![Discharge at the outlet and from the hillslope foot into the channel, eight neighbours](../v-shaped/en/figs/hydrographs.png)

Top: discharge at the outlet; bottom: discharge from the hillslope foot into the channel; left: 0°, right: 45°. Circles are the theory, lines the
runs, and the light blue area is the time of the rain.

- **Eight neighbours follow the theory.** The peak agrees within 0.1 % with the value expected from the area of the catchment on the grid, and
  the discharge reaches half of the theoretical maximum after 37 to 40 minutes (theory: 39 minutes). This also holds on the 20 m grid at 45°,
  where the channel is a single diagonal row of cells.
- **Four neighbours are late in a diagonal channel** (right side of the figure below). On the 20 m grid at 45° the cells of the channel touch
  only at their corners, and the four neighbours of each are cells of the higher hillslopes, so no water comes out even after 3 hours.
- **With other governing equations the discharge at the outlet differs by at most 1.5 % of the peak.** The dynamic, diffusive and kinematic
  waves are compared on the 10 m grid (for the meaning of the words see the primer
  [The shallow water equations and the dynamic, diffusion and kinematic waves](../../../docs/en/users_guide/shallow_water.md)).
- **A channel narrower than the grid can be represented on the raster.** When the cells of the channel on a 40 m grid are given a width of 20 m
  (sub-grid channel width), the delay of the rise shrinks from 5–7 minutes to 1–2 minutes, and the depth changes from 0.7–0.8 to 1.03–1.05 times
  the theoretical depth.

![Discharge at the outlet with four neighbours](../v-shaped/en/figs/fournb.png)

Detailed setup, derivation of the theory and tables: [v-shaped](../v-shaped/en/README.md)

## v-valley: spurious depressions on a diagonal valley floor

This is a V-shaped valley without a channel, with a valley slope of 0.02 and hillslope slopes of 0.01 to 0.04. When the valley floor runs at
45° to the grid and the hillslopes are steeper than the valley, all four neighbours of a valley-floor cell are higher with four neighbours, and
a depression forms that does not exist in the terrain. Its depth is (√2/2)(hillslope slope − valley slope) × grid spacing: it grows with the
hillslope slope and with the grid spacing. With eight neighbours, water flows directly to the diagonal neighbour, and no depression forms.

![Discharge at the downstream end for three grid spacings; left: eight neighbours, right: four neighbours](../v-valley/en/figs/grids.png)

Discharge at the downstream end for a hillslope slope of 0.03 at 45°. The dotted lines are the runs at 0° with the same grid spacing, and the
light blue area is the time of the rain.

- **Eight neighbours give the result of 0°.** For all four hillslope slopes and all three grid spacings the peak is 0.99 to 1.00 times as high,
  and its time differs by at most 2 minutes.
- **Four neighbours are the later, the coarser the grid.** The peak is 29 minutes late at 20 m, 6 minutes at 10 m and 1 minute at 5 m. On the
  20 m grid, 21 % of the rain is still in the valley after 6 hours (9 % with eight neighbours). The difference is almost the volume of the
  depressions estimated with the formula above.

Detailed setup, figures of the mechanism and tables: [v-valley](../v-valley/en/README.md)

## Running

In both cases `make` generates the inputs (terrain, roughness, masks) with Python, and the parameter files of the individual cases are
generated from the annotated template `param.txt`.

```bash
cd examples/benchmark/v-shaped     # or v-valley
make                               # links, inputs, parameter files (and the theory for v-shaped)
make run                           # all cases (v-shaped: 23 cases, about 40 min; v-valley: 19 cases, about 75 min)
python3 check.py                   # tables of the differences from the theory or the reference and of the water balance (with pass/fail)
python3 plot_results.py            # figures figs/*.png (the argument en writes the English versions to en/figs/)
```

## What they do not do and limits of accuracy

- **Only the core of shallow-water flow and rainfall is examined.** Infiltration, interception, structures and sediment are not used, and of the
  channel features only the sub-grid channel width of v-shaped.
- **The theory of v-shaped is the kinematic-wave approximation**, not an exact solution of the shallow-water equations. The channel is
  integrated numerically along characteristics.
- **There is no theoretical solution for v-valley.** The runs are compared with the run at 0° on the same grid, so the influence of the grid
  spacing (the peaks at 20 m and 5 m differ by 2 %) does not appear in this comparison.
- **There is no comparison with observations of a real catchment.** The cases hold no regression reference either; pass or fail is judged by the
  guide values of `check.py` (such as the NRMSE).

## Related pages

- [test/vshaped](../../../test/vshaped/en/README.md): the two 20 m cases of v-shaped as a pass/fail check that also runs in CI.
- [test/hillslope](../../../test/hillslope/en/README.md): a uniform plane slope against the kinematic wave, and a V-shaped catchment on a coarse
  grid.
- [Passage-width adjustment](../../../docs/en/users_guide/passage_width.md): the list of checks of the reassignment of blocked openings.
- [Example ea_2d_benchmark](../../ea_2d_benchmark/en/README.md): a standard benchmark of flood computations with inundation, dam breaks and flooded
  streets.

[^tada26]: Tada, T. (2026): An eight-neighborhood connected collocated grid scheme for overland flow simulation. *Hydrological Research Letters*, 20(2), 113–118. doi:10.3178/hrl.25-00052.
