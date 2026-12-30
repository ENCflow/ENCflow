# drifting_ships — where a group of ships drifts in a tsunami, compared with a model experiment in a bay

> English mirror of [examples/drifting_ships/README.md](../README.md). The Japanese file is the master copy.

When a tsunami arrives, ships without moorings drift with the flow in and out of a bay. Some are carried out to sea, and others run
aground in shallow water. This example computes an experiment in which a tsunami was sent into a 1:100 model of a bay with nine ships
afloat (Heo et al. 2015)[^heo], and compares where the ships go. The ships are moved one by one in the flow computed by ENCflow, by
[`drift_ships.py`](../../../bmi/README.en.md#sample-for-drifting-and-moored-ships), a sample for the coupling through BMI. The same bay is
also computed with the debris model of ENCflow, to see how moving ships one by one differs from carrying them as a volume. Maps of the
probability of the destination of one ship are also made with ENCflow alone.

**Summary of the results**

- **In the shallow case, where ships run aground (CASE-2), the destinations show the same tendency.** For ships whose starting points are
  known, 60 % of those that start in the circle on the side away from the breakwater go out to sea in the experiment, and 59 % in the
  computation.
- **In the deep case, where no ship runs aground (CASE-1), too few ships go out to sea.** Of the ships that start in the same circle, 93 %
  go out to sea in the experiment, and none in the computation.
- **The shortfall comes from the computation of the flow, not from the forces on the ships.** The ships of CASE-1 follow the water almost
  exactly (the velocities of the ships and the water differ by 5–8 % of the speed of the water), and other formulas of the forces change
  the destination of only 4–7 % of the ships. The computed flow changes greatly with the size of the grid. As the grid is refined from 8 to
  4 and 2 cm (8, 4 and 2 m in the field), the ships from the circle on the other side end 1.4, 0.9 and 0.3 m short of the line that counts
  as out to sea, and in the flow on a 1 cm grid most of them go out to sea (80–90 % by an estimate).
- **Even so, the flow cannot be said to agree with the experiment.** On the 1 cm grid the ships go out to sea in the third backwash, one
  cycle later than in the experiment, where they go out in the second. Of the ships from the other two circles, still none goes out to sea
  on the 1 cm grid (23 and 34 % do in the experiment). The reason for the remaining difference is not known
  ([why too few ships go out to sea in CASE-1](#why-too-few-ships-go-out-to-sea-in-case-1)).
- **The shares of the 270 ships depend on where the ships are assumed to start**, because the paper does not list their starting points.
  The mean difference from the experiment is 21–33 points in CASE-1 and 4.7–22 points in CASE-2 (10 points in both cases for the
  computation of the paper's authors).
- **The debris model gives nearly the same result in CASE-1**, because the same flow carries the objects in both computations. In CASE-2
  the two part in the first backwash: of what starts in the circle on the other side, 59 % of the ships but only 35 % of the debris goes
  out to sea ([Difference from the debris model](#difference-from-the-debris-model)).
- **ENCflow alone can map the probability of the destination of one ship.** With the default settings of the function for drifting objects
  (`fn_drifters`), the probability of going out to sea from the circle on the other side is 49 % in CASE-2 (60 % in the experiment) and 48 %
  in CASE-1 (93 % in the experiment). With coefficients of the spread from 2 to 50, the probability in CASE-1 changes widely, from 2 to 69 %,
  so it has to be read as a range ([Probability maps with ENCflow alone](#probability-maps-with-encflow-alone)).
- **The destination of a single ship cannot be told.** In the experiment, even two ships that start within 0.1 m of each other end 0.6–3.5
  m apart (60–350 m in the field).

**Contents**

- [Experiment](#experiment)
- [How the input is made](#how-the-input-is-made)
- [Settings of the computation](#settings-of-the-computation)
- [How to run](#how-to-run)
- [Results](#results)
- [Why too few ships go out to sea in CASE-1](#why-too-few-ships-go-out-to-sea-in-case-1)
- [Sensitivity](#sensitivity)
- [Difference from the debris model](#difference-from-the-debris-model)
- [Maps of where ships go](#maps-of-where-ships-go)
- [Probability maps with ENCflow alone](#probability-maps-with-encflow-alone)
- [What the model does not represent, and its limits](#what-the-model-does-not-represent-and-its-limits)
- [Source of the data and terms of use](#source-of-the-data-and-terms-of-use)
- [Related documents](#related-documents)

## Experiment

![Plan and section of the basin, size of the ship models, starting points in the experiment](figs/setup.svg)

Heo et al. of the National Defense Academy of Japan did the experiment in a wave basin 11 m long and 7 m wide[^heo]. The scale is 1:100,
and time and speed are reduced by the Froude law (one second in the model is ten seconds in the field, and speeds are ten times higher in
the field). Values are those of the model unless stated otherwise.

- **Bay**: The entrance is 5.84 m wide. The bay narrows towards the shore and leads to an inner channel 1.75 m wide. The bed of the bay
  and of the inner channel rises gently at 1:100. A breakwater 2.23 m long stands on one side of the entrance (at the bottom of the
  figure).
- **Two cases**: They differ in the level of the still water. In CASE-1 the water is 5.5 cm deep at the wall at the end, and no ship
  touches the bed. In CASE-2 it is 0 cm deep there, and ships run aground when the water draws down.
- **Tsunami**: A wave paddle makes a single sine wave with a period of 20 s (200 s in the field) and a height of 3 cm (3 m in the field),
  beginning with the crest. After the paddle stops, reflected waves keep travelling back and forth in the basin.
- **Ships**: Nine models (Table 1) float in the bay without moorings. Their positions, headings and types are arranged irregularly, and a
  camera above the basin records them for 60 s from the start of the wave (10 min in the field). Each case is repeated 30 times, which
  gives 270 ships in total.

Table 1. Ship models. Field lengths are in parentheses.

| Type | Number | Length (cm) | Width (cm) | Draft (cm) | Mass (g) |
|---|---|---|---|---|---|
| Tug | 1 | 28.0 (28 m) | 9.9 | 1.0 | 162.4 |
| Fishing boat | 2 | 24.6 (25 m) | 5.3 | 1.0 | 71.3–71.6 |
| Pleasure boat, large | 3 | 19.5 (20 m) | 7.5 | 1.5 | 60.0–61.9 |
| Pleasure boat, small | 3 | 14.5 (15 m) | 5.7 | 1.0 | 19.3–20.5 |

Three things that can be read from the figures of the paper are compared.

- **Flow**: The water level at P2 offshore and at P7 in the inner channel, and the velocity at P6 behind the breakwater (CASE-1 only;
  Figure 2 of the paper).
- **Tracks of ships that start in three circles**: The starting point and the end of the ships that start in the circles of the figure
  (Figure 4 of the paper). Of the 109 ships in the figure, the 105 whose lines can be told apart are used. The figure does not give the
  type of the ship or its initial heading.
- **Shares of the regions where the ships end**: For each region where the ships start (A behind the breakwater, B in the middle of the
  bay, C on the other side), the share of the ships that end seaward of the line of the breakwater, in the bay, or in the inner channel
  (Figure 11 of the paper).

The tracks in the paper are not drawn seaward of the line of the breakwater. Ships that crossed the line seem to have been counted as "out
to sea", so in the computation, too, a ship counts as "out to sea" once its centre has crossed this line.

## How the input is made

`make_init.py` makes the input for the basin, the wave, the ships and the walls from the dimensions in the paper and the values in
`data_heo/`.

- **Basin**: The 9.2 m × 7 m from the paddle to the wall at the end of the bay are computed on a 4 cm grid. The dimensions are those of
  Figure 1 of the paper. The figure does not give the thickness of the breakwater, so 10 cm is assumed (judged from the way it is drawn).
  The roughness coefficient is 0.010 (smooth bed; assumed).
- **Wave**: The paper does not say how the motion of the paddle varies in time. Its displacement is assumed to be one period of a sine
  wave, smoothed over the first and last 2 s. The speed of the paddle times the still-water depth is added to or taken from the column of
  cells next to the paddle (the same way as in the computation of the paper). After one period the paddle is a wall at rest.
- **Period of the wave**: The paper gives 20 s, but the standard computation uses 22 s with an amplitude of 14.2 cm. These values were
  chosen to match the first 30 s of the offshore water level (P2) of CASE-1. On an 8 cm grid, 15 combinations of a period of 20–24 s and a
  smoothing time of 1–3 s were compared, and the amplitude of the best one was corrected by least squares. The same motion is used for
  CASE-2. Runs with a period of 20 s are in [Sensitivity](#sensitivity).
- **Ships**: Dimensions, mass and draft are those of Table 1 of the paper. The friction coefficient of the bed is 0.2, as in the
  computation of the paper.
- **Placement of the ships**: There are three sets.
  - `start`: Ships are placed at the 105 starting points read from Figure 4 of the paper. Since the type and the heading are unknown, each
    of the nine models is placed with two random headings, which gives 18 ships from each starting point (combinations that do not fit
    beside a wall are left out).
  - `fleet`: The nine ships of the experiment are placed at uniformly random points of the bay, from the line of the breakwater to the
    entrance of the inner channel (the area shown in Photo 1 of the paper). There are 120 trials, four times the 30 of the experiment. The
    paper does not list the positions of the 270 ships.
  - `place`: One fishing boat is placed in each of the three circles and run 200 times with the option `--trials` of `drift_ships.py`. The
    point in the circle, the heading and the coefficients of the forces (±20 %) are drawn at random for each trial.
- **Walls**: The side walls of the bay and the breakwater are given twice, as a mask that stops the water and as rectangles that stop the
  ships (`walls.csv`). The faces of the rectangles stand 0.1 mm into the water from the line of the wall, so that they cover the centres
  of all the dry cells along it. (A cell that is not covered counts as shallow bed, and
  [friction would hold a ship that touches the wall](../../../bmi/README.en.md#sample-for-drifting-bodies).)
- **Debris model**: 100 cm³ of debris per ship (or per starting point) is placed at the starting points in the circles of Figure 4 and at
  the positions of the ships of `fleet`, spread over the water that the ship covers. The debris from A, B and C is computed in separate
  runs, so that its origin is known. All of it floats up in the first step. The draft of the debris is 1 cm. It stops at once where the
  water is shallower than that, and floats again where the water gets deeper.
- **Probability maps** (function of ENCflow for drifting objects): The probability of one fishing boat is placed uniformly in the same three
  circles as in `place` (radius 0.3 m). The draft is 1 cm. The area seaward of the line of the breakwater, the bay and the inner channel are
  zones 1, 2 and 3, and what arrives in zone 1 ends there, to match the way the experiment was counted.

Table 2. Input files.

| File | Content |
|---|---|
| `data_heo/ships.csv` | Dimensions of the ship models (Table 1 of the paper) |
| `data_heo/flow.csv` | Time series of water level and velocity in CASE-1, from the experiment and from the computation of the paper's authors (Figure 2) |
| `data_heo/tracks.csv` | Starting point, end, most seaward position, and size of the movements towards the shore and out to sea of the 105 ships (Figure 4) |
| `data_heo/share.csv` | Shares of the regions where the ships end, from the experiment and from the computation of the authors (Figure 11) |
| `input/tank<case>/` | Terrain, mask, wave and gauges |
| `input/<case>/ships.csv`, `walls.csv` | Ships, and rectangles that stop them. Passed to `drift_ships.py` |
| `input/<case>/stock.txt` | Amount of debris placed for the debris model |
| `input/<case>/zone.txt` | Zone numbers used for the probability maps |
| `param_<case>.txt` | Settings of ENCflow, written by replacing lines of `param.txt` |

## Settings of the computation

ENCflow computes the flow, and [drift_ships.py](../../../bmi/python/drift_ships.py) moves the ships. Each time ENCflow advances by one
step, the sample takes the depth and the velocity and moves the ships by the same time. The sources of the formulas and coefficients are
listed at the top of the script.

- **Forces on a ship**: The drag and the added mass depend on the heading and the depth. They come from the formulas of the design
  criteria for moorings in the US[^ufc159]. Only the length, width, draft and displacement of the ship and the depth of the water enter,
  and nothing is fitted to this experiment. The formulas summarise the forces on large ships, though, and model ships 15–28 cm long are
  outside their range.
- **Running aground**: Where the water is shallower than the draft, the bed carries part of the weight of the ship and friction acts on it
  (friction coefficient 0.2).
- **Contact**: Ships of the same trial, and ships and walls, neither overlap nor bounce. Ships of different trials do not affect each
  other. Each ship of `start` is a trial of its own.
- **No effect on the flow**: The ships do not push back on the flow (the standard setting). The 1080 ships of 120 trials are therefore
  carried in a single computation of the flow.
- **Grid and time step**: 4 cm and 0.008 s. The smallest ship is 3.6 cells long and 1.4 cells wide. This grid is still too coarse to
  reproduce where the ships of CASE-1 go ([reason](#why-too-few-ships-go-out-to-sea-in-case-1)).
- **Debris model**: Debris is carried as a distribution of volume at the speed of the water. The size, heading and inertia of the ships
  and the contact between them are not included.
- **Probability maps**: The probability that a ship is there is also carried at the speed of the water. In addition, it is spread by a
  diffusion set as a multiple of friction velocity × depth. The size, heading and inertia of the ships are not included.

## How to run

```sh
make                # link to the executable, and the input and settings of all cases
make -j4 run        # 6 cases with ships, 12 with the debris model and 2 with probability maps
make -j4 sens       # sensitivity (eight cases; the two with a 2 cm grid take long)
make figs           # figures (Japanese and English) and tables (printed on the screen in English)
```

Python 3 with numpy, matplotlib and Pillow is needed. Each case runs on one thread. The number of threads can be changed, for example with
`make run OMP_NUM_THREADS=2`. On a computer with four cores, `make -j4 run` takes about an hour and a half, and `make -j4 sens` two to three
hours. `make figs` uses only the cases that have results (`grid.webp`, the figure on the size of the grid, needs those of `make sens`).

## Results

### Flow (CASE-1)

![Water level offshore and in the inner channel, and velocity behind the breakwater, over time](figs/flow.svg)

Table 3. Difference from the measured flow: root mean square of the difference divided by that of the measurement, with the correlation
coefficient in parentheses.

| Computation | Time | Level offshore, P2 | Level in the inner channel, P7 | Velocity u at P6 (towards the shore) | Velocity v at P6 (sideways) |
|---|---|---|---|---|---|
| This example | 0–30 s | 0.36 (0.93) | 0.59 (0.93) | 0.80 (0.64) | 0.38 (0.92) |
| Paper's authors | 0–30 s | 0.60 (0.81) | 0.65 (0.84) | 0.49 (0.84) | 0.43 (0.89) |
| This example | 30–60 s | 0.87 (0.56) | 0.82 (0.89) | 0.84 (0.50) | 1.07 (0.64) |
| Paper's authors | 30–60 s | 0.91 (0.41) | 0.80 (0.73) | 0.71 (0.67) | 1.61 (0.46) |

- **The motion of the paddle was fitted to the offshore level (P2).** Its agreement is therefore no verification. P7 and P6, which were
  not fitted, are.
- **In the inner channel (P7), the height and the arrival of the surges roughly agree.** The highest level is 3.9 cm in the measurement
  and 3.6 cm in the computation for the first surge, and 4.2 cm and 4.5 cm for the second. The second surge arrives at 24.5 s in the
  measurement and at 23.6 s in the computation. During the drawdown, the measured level stays between −1.5 and −2.6 cm from 16 to 21 s,
  while the computed level falls to −5.1 cm. It falls to −4.6 cm in the computation of the paper's authors, too.
- **Behind the breakwater (P6), the velocity along x has the opposite sign from 22 to 27 s.** It points out to sea in the measurement and
  towards the shore in the computation.
- **After 30 s, both this example and the computation of the paper's authors depart from the measurement.** The paper, too, states that
  the errors grow after the paddle has stopped[^heo].

### Ships that start in the three circles

![Starting points and ends of the ships that start in the three circles of the experiment, and the computed tracks](figs/tracks.webp)

The starting points of these ships are known, so they give the most reliable comparison of where ships go. Ships that go out to sea are
drawn up to the point where they cross the line of the breakwater.

Table 4. Share of the ships by the region where they end (%), in the order out to sea / in the bay / inner channel. Because of rounding,
some do not add up to 100.

| Case | Circle of the start | Ships | Experiment | This example | Paper's authors |
|---|---|---|---|---|---|
| CASE-1 | A (behind the breakwater) | 13 | 23 / 77 / 0 | 0 / 100 / 0 | 15 / 85 / 0 |
| | B (middle of the bay) | 35 | 34 / 63 / 3 | 0 / 87 / 13 | 0 / 74 / 26 |
| | C (other side) | 14 | 93 / 7 / 0 | 0 / 100 / 0 | 43 / 57 / 0 |
| CASE-2 | A (behind the breakwater) | 14 | 14 / 57 / 29 | 11 / 83 / 6 | 14 / 86 / 0 |
| | B (middle of the bay) | 19 | 0 / 84 / 16 | 0 / 70 / 30 | 0 / 84 / 16 |
| | C (other side) | 10 | 60 / 20 / 20 | 59 / 19 / 21 | 50 / 30 / 20 |

- **In CASE-2, the most frequent destination agrees for each of the circles.** Too few of the ships from A and too many of those from B
  enter the inner channel. With only 10–19 ships per circle, the shares of the experiment also vary by about 10 points by chance.
- **In CASE-1, no ship goes out to sea in the computation.** In the experiment, 28 of the 62 ships do.

Table 5. Size of the movements of the ships of CASE-1 towards the shore and out to sea (m): median distance along x between two turning
points, positive towards the shore.

| Circle | | 1st, to the shore | out to sea | 2nd, to the shore | out to sea |
|---|---|---|---|---|---|
| A | Experiment | +0.15 | −0.70 | +0.26 | −0.93 |
| | This example | +0.20 | −0.64 | +0.25 | −0.98 |
| | Paper's authors | +0.10 | −0.62 | +0.17 | −1.03 |
| B | Experiment | +0.63 | −1.81 | +1.89 | −1.17 |
| | This example | +0.61 | −1.76 | +1.72 | −1.25 |
| | Paper's authors | +0.50 | −1.59 | +1.33 | −0.86 |
| C | Experiment | +0.42 | −1.23 | +0.67 | −1.43 |
| | This example | +0.47 | −1.14 | +1.11 | −0.81 |
| | Paper's authors | +0.37 | −1.02 | +0.59 | −1.21 |

- **The distances over which the water carries the ships back and forth agree for A and B**, within 0.17 m.
- **The ships from C depart from the experiment in the second cycle.** In the experiment they return only a little towards the shore and
  then go out to sea (the last movement of C in the experiment is larger than the value in the table, because the tracks end where they
  cross the line). In the computation they return far towards the shore and stay in the bay.
- **Ships that start close together end far apart in the experiment, too.** The median distance between the ends of two ships that start
  within 0.1 m of each other is 0.7–3.5 m in CASE-1 and 0.6–1.9 m in CASE-2. The computed ships spread by a similar 1.0–1.9 m in CASE-2,
  but by only 0.1–0.2 m in CASE-1. In the computation, ships that do not run aground follow the water almost exactly, and do not show the
  scatter of the experiment. Differences of the flow from trial to trial and contact with other ships, which may cause this scatter, are
  not part of this computation.

### Shares of the 270 ships

![Positions of the ships and speed of the flow before the wave and at 10, 20, 30 and 60 s](figs/maps.webp)

![Share of the ships by the region where they end, for each region where they start](figs/share.svg)

The bars "debris, uniform" in the figure are the shares computed with the debris model, counted by the end position only
([Difference from the debris model](#difference-from-the-debris-model)).

These are compared with the shares of the 270 ships in the 30 trials of the experiment. The paper does not list the starting point of each
ship, so the computed shares depend on where the ships are assumed to start. Two assumptions are shown side by side.

- **Uniform**: 1080 ships placed uniformly from the line of the breakwater to the entrance of the inner channel.
- **Nearshore**: the 434 of them that start at x > 6.1 m. In the photograph of an example in the paper, all nine ships are in this range.
  The number of ships that start in circle B of Figure 4 (around x = 7.1 m) is also more than twice the number expected from a uniform
  placement.

Table 6. Share of the 270 ships by the region where they end (%), in the order out to sea / in the bay / inner channel.

| Case | Region of the start | Experiment | Ships, uniform | Ships, nearshore | Paper's authors |
|---|---|---|---|---|---|
| CASE-1 | A | 13 / 86 / 1 | 20 / 80 / 0 | 0 / 100 / 0 | 9 / 88 / 3 |
| | B | 54 / 45 / 1 | 32 / 66 / 2 | 0 / 96 / 4 | 33 / 57 / 10 |
| | C | 81 / 19 / 0 | 14 / 86 / 0 | 0 / 100 / 0 | 61 / 39 / 0 |
| | Mean difference from the experiment | — | 21.2 | 33.1 | 10.0 |
| CASE-2 | A | 4 / 88 / 8 | 20 / 77 / 4 | 9 / 81 / 10 | 12 / 85 / 3 |
| | B | 9 / 68 / 23 | 39 / 48 / 14 | 5 / 69 / 25 | 12 / 76 / 12 |
| | C | 31 / 29 / 40 | 83 / 9 / 9 | 40 / 30 / 30 | 46 / 40 / 14 |
| | Mean difference from the experiment | — | 21.7 | 4.7 | 10.0 |

- **In CASE-2, the computation with the nearshore placement agrees well with the experiment.** The mean difference is 4.7 points, about
  the same as the chance variation of the experiment (a standard error of up to about 5 points, if each region has 90 ships). The
  nearshore placement has not been confirmed as that of the experiment, though. With the uniform placement, too many ships go out to sea.
- **In CASE-1, neither placement agrees.** In the experiment, ships that start in the nearshore circles also go out to sea. In the
  computation, only ships placed near the open sea do.
- **The random placement makes a smaller difference.** When the 1080 ships are divided into four sets of 270, as many as in the
  experiment, the share that goes out to sea varies by up to 12 points in any region.

## Why too few ships go out to sea in CASE-1

Many of the ships that went out to sea in the experiment moved along the oblique side wall at the top of the figure, on the side away from
the breakwater. The computed ships take the same side, but do not reach the line that counts as out to sea within the 60 s. The ships are
carried by the water, so the reason lies in the computation of the flow. Changing one condition at a time separates the difference from
the experiment into two parts. One comes from the coarseness of the grid: on a coarse grid, the flow that carries ships seaward along the
side wall comes out too weak. The other is a difference of the flow during the second inflow. It remains however fine the grid, and its
reason is not known.

### Coarseness of the grid

![Mean flow after the wave maker stops, and tracks of the ships from circle C, on grids of 8, 4 and 2 cm](figs/grid.webp)

Table 7. Grid size and the ships from the three circles in CASE-1. The mean velocity is that after the wave maker stops (22–60 s), averaged
over x = 5.5–6.5 m within 0.6 m of the side wall on the side of C, and is positive towards the shore. The difference of the levels is the
one in Table 3 (0–30 s).

| Grid (in the field) | Median of x at the end, A / B / C (m) | Ships from C that go out to sea (%) | Ships from B that end in the inner channel (%) | Mean velocity along the side wall (cm/s) | Difference from the measured levels, P2 / P7 |
|---|---|---|---|---|---|
| 8 cm (8 m) | 5.16 / 7.00 / 6.38 | 0 | 3 | +0.4 | 0.36 / 0.57 |
| 4 cm (4 m, standard) | 5.22 / 7.20 / 5.92 | 0 | 13 | −0.4 | 0.36 / 0.59 |
| 2 cm (2 m) | 5.34 / 7.32 / 5.30 | 0 | 39 | −1.6 | 0.36 / 0.58 |
| 1 cm (1 m, see below) | 5.30 / 7.38 / 4.90 | 91 | 51 | −3.3 | 0.36 / 0.57 |
| Experiment | 6.12 / 6.01 / 4.86 | 93 | 3 | — | — |

The 1 cm row is not a computation of ships but an estimate from the flow alone (about two and a half hours on 4 threads; it is not among
the cases of this example). Instead of ships, plates of the same size as the ships were moved with the mean flow under each plate. On the
other three grids, the ends of these plates (medians) agree with those of the computed ships within 0.2 m. On the 2 cm grid, however, the
plates from circle C end 0.1 m farther seaward than the ships, and 7 % of them go out to sea (none of the ships does). If the plates are
as far seaward on the 1 cm grid, the share of the ships from C that go out to sea becomes 76 %. The share from B that ends in the inner
channel is also up to 10 points larger with the plates.

The 4.86 m of circle C in the experiment is where the tracks in the figure of the paper stop, just past the line that counts as out to sea.

- **The finer the grid, the farther seaward the ships from C go, and on the 1 cm grid they go out to sea.** From 8 to 2 cm, each halving of
  the grid moves their end seaward by 0.5–0.6 m. On the 2 cm grid they come within 0.3 m of the line that counts as out to sea (x = 4.98
  m), but none of them crosses it. On the 1 cm grid most of them do (93 % in the experiment).
- **The difference arises after the wave maker stops.** At 22 s, when it stops, the positions of the ships from C differ by only 0.05 m
  between the four grids (medians). In the 38 s that follow, they move 0.3 m towards the shore on the 8 cm grid, and seaward by 0.2 m on
  the 4 cm grid, 0.8 m on the 2 cm grid and 1.2 m on the 1 cm grid.
- **What carries the ships is a mean flow that remains after the wave maker stops.** Beside the flow that enters the bay from the tip of the
  breakwater (red in the figure), a flow returns seaward along the side wall on the side of C (blue). This return flow hardly appears on
  the 8 cm grid, and grows stronger as the grid is refined.
- **A computation on a coarse grid resembles that of a more viscous water.** Adding an eddy viscosity of 24 cm²/s on the 4 cm grid
  (`f_diffusion_term = 1`, `p_diffusion_nu = 2.4e-3`) changes the mean velocity along the side wall from −0.4 to +0.2 cm/s, close to the
  value on the 8 cm grid (+0.4). This viscosity is about 100 times the turbulent mixing estimated from the bed friction
  ([zero-equation model](../../../docs/en/users_guide/diffusion.md), 0.2–0.3 cm²/s). Neither adding the zero-equation model nor changing
  the advection scheme to first-order upwind changes the value on the 4 cm grid. None of the settings tried can stand in for a finer grid.
- **Even at 1 cm, the result cannot be said to have converged with the grid.** The flow that returns seaward along the side wall still
  becomes twice as fast from 2 to 1 cm. No grid finer than 1 cm was tried.
- **Comparing water levels does not reveal that the grid is too coarse.** The differences from the measured levels off the bay (P2) and in
  the inner channel (P7) are nearly the same on the four grids.
- **Refining the grid does not bring everything closer to the experiment.** Of the ships from circle B, 3 % end in the inner channel in the
  experiment, but in the computation the share grows as the grid is refined, to 39 % on the 2 cm grid and 40–50 % on the 1 cm grid. None of
  the ships from circles A and B goes out to sea on any of the grids (23 and 34 % do in the experiment).

### The difference that remains on a finer grid

- **The ships go out to sea one cycle later than in the experiment.** The 13 ships that went out to sea from circle C in the experiment all
  did so in the second backwash, and so did the 6 ships in the computation of the paper's authors. On the 1 cm grid they go out in the third
  backwash, at 46–60 s. Even if the share comes closer to that of the experiment, it does not mean that the flow is right.
- **In the second inflow, just before that, the computed ships go back too far towards the shore.** The ships from C move 0.67 m towards the
  shore in the experiment, but 1.0–1.1 m on every grid (0.59 m in the computation of the paper's authors). At about the same time (22–27 s),
  the mean cross-shore velocity behind the breakwater (P6) is 13 cm/s seaward in the measurement, but 4–5 cm/s shoreward on every grid. The
  pattern of the flow in the bay differs from that of the experiment.
- **The reason is not known.** A separate program was written with a finite-difference method of the same kind as that of the paper's
  authors, and particles of water were followed while the treatment of the side walls and the motion of the paddle (periods of 20–23 s)
  were changed. In every run the particles from C go back 0.9–1.0 m towards the shore in the second inflow, and none goes out to sea in the
  second backwash. One candidate is the motion of the paddle, which had to be assumed because the paper does not give it, but this could not
  be confirmed.

### Other conditions tried

- **The treatment of the side walls also changes where the ships go.** An oblique side wall becomes a flight of steps on a square grid. In
  the separate program on a 2 cm grid, where these steps take momentum from the flow, 36 % of the particles from circle C go out to sea,
  near the end (56–59 s), and where they do not, none does. The ends differ by only about 0.2 m: the particles either cross the line or stop
  just short of it. ENCflow is close to the second treatment
  ([Advection schemes](../../../docs/en/users_guide/advection.md#44-when-the-upwind-value-does-not-represent-the-entering-water-walls-dry-cells-boundaries),
  §4.4), and does not count the friction of side walls either. The momentum taken by the steps is a numerical effect set by the grid, not
  the friction of the walls in the experiment. Even if it brings the result closer to the experiment, it does not show that the flow has
  become right.
- **The formulas of the forces on the ships are not the reason.** The velocities of floating ships and of the water differ by 5–8 % of the
  speed of the water (root mean square). Halving the drag, doubling the added mass, or using the formula for boxes shifts the ends of the
  ships by only 0.07–0.15 m ([Sensitivity](#sensitivity)). The ships are carried by the water, so an error in where they go is an error of
  the flow.
- **With a paddle period of 20 s, the value of the paper, still none of the ships from the three circles goes out to sea.** The ships from
  C end at x = 6.15 m, closer to the shore than in the standard computation.

### What this result shows

**A grid fine enough to represent eddies and the flow along the side walls is needed to compute whether a ship that does not run aground
leaves the bay after several cycles.** In the computations with ENCflow, the ships from C went out to sea only on the 1 cm grid, which
divides the 3.6 m from the tip of the breakwater to the opposite side wall into 360 cells. Water levels that agree with measurements do not
mean that ships go to the right places, and shares of destinations that agree do not mean that the motion on the way is right. Unless you
have confirmed that halving the grid does not change where the ships go, do not use the computed share of ships that go out to sea as an
estimate. For tsunamis in real harbors too, it has been pointed out that velocities need relatively fine grids and are harder to match than
water levels[^lynett].

## Sensitivity

Table 8. Runs with other settings, compared for the first 270 ships of `fleet` (uniform placement). "Changed" is the share of the ships
that end in a region other than in the standard computation. "Shift" is the median distance between the ends of the same ship in that run and
in the standard computation.

| Setting | CASE-1, out to sea from A / B / C (%) | Mean difference from the experiment | Changed (%) | Shift (m) | CASE-2, out to sea from A / B / C (%) | Mean difference from the experiment | Changed (%) | Shift (m) |
|---|---|---|---|---|---|---|---|---|
| Standard | 16 / 28 / 12 | 21.8 | — | — | 23 / 35 / 82 | 21.4 | — | — |
| Formula for boxes | 24 / 30 / 11 | 23.4 | 6 | 0.10 | 17 / 39 / 83 | 21.3 | 16 | 0.51 |
| Half the drag | 11 / 22 / 11 | 23.2 | 7 | 0.15 | 20 / 49 / 82 | 23.7 | 19 | 0.75 |
| Twice the added mass | 11 / 28 / 11 | 22.1 | 4 | 0.07 | 23 / 42 / 81 | 22.6 | 12 | 0.42 |
| Bed friction coefficient 0.3 | 16 / 28 / 12 | 21.8 | 0 | 0.00 | 23 / 35 / 82 | 21.4 | 6 | 0.01 |
| No contact between ships | 15 / 28 / 11 | 21.8 | 1 | 0.00 | 20 / 34 / 83 | 20.8 | 5 | 0.01 |
| 8 cm grid | 17 / 30 / 14 | 21.2 | 10 | 0.42 | 15 / 36 / 80 | 19.3 | 16 | 0.52 |
| 2 cm grid | 20 / 40 / 23 | 17.6 | 14 | 0.47 | 27 / 35 / 82 | 22.3 | 12 | 0.51 |
| Period of the paddle 20 s | 15 / 19 / 14 | 23.1 | 9 | 0.32 | 15 / 43 / 81 | 21.0 | 20 | 0.81 |

- **Other formulas of the forces change the mean difference from the experiment little.** With the formula for boxes, half the drag, or
  twice the added mass, 4–7 % of the ships end in another region in CASE-1 and 12–19 % in CASE-2, and their ends shift by 0.07–0.15 m in
  CASE-1 and by 0.42–0.75 m in CASE-2. The share that goes out to sea changes most for B in CASE-2 with half the drag, from 35 % to 49 %.
  Even so, the mean difference moves by no more than 2.3 points from the standard.
- **The friction coefficient of the bed and the contact between ships matter less.** Raising the friction coefficient from 0.2 to 0.3
  changes the destination of 6 % of the ships in CASE-2 (and of none in CASE-1, where ships do not touch the bed). Leaving out the contact
  between ships changes 1 % in CASE-1 and 5 % in CASE-2.
- **In CASE-1 the size of the grid matters more than the formulas of the forces.** With grids of 8 and 2 cm the ends shift by 0.42 and 0.47
  m, three to seven times as far as with the other formulas. On the 2 cm grid the share that goes out to sea grows in every region (from
  12 % to 23 % for C), and the mean difference from the experiment shrinks from 21.8 to 17.6 points. In CASE-2 an 8 cm
  grid changes the destination of 16 % of the ships and a 2 cm grid that of 12 %, but the share that goes out to sea moves by no more than
  8 points in any region.
- **The period of the paddle matters about as much as the grid.** With 20 s, the ends shift by 0.32 m in CASE-1 and by 0.81 m in CASE-2. The
  mean difference from the experiment moves by no more than 1.3 points from the standard.
- **Differences of about 2 % in CASE-2 have no meaning.** Even with the standard settings, the destination of 2 % of the ships changed
  when other ships were computed along with them, because the number of substeps of the ship computation changes.

## Difference from the debris model

The [debris model](../../../docs/en/users_guide/bldgdebris.md) inside ENCflow carries drifting objects not one by one but as a
distribution of their volume. Debris was placed at the starting points in the three circles, and at the positions of the 1080 ships of
`fleet`, with the same amount for each ship, and the result was compared with the ships moved one by one.

![Positions of the debris (debris model) and of the ships (moved one by one) over time, sent from the three circles of the experiment](figs/debris.webp)

Table 9. Share of the debris and of the ships from the three circles by the region at the end (%), in the order out to sea / in the bay /
inner channel. The debris model cannot tell the part that went out to sea and came back, so in both computations only the end position
counts.

| Case | Circle of the start | Experiment | Debris model | Ships, one by one |
|---|---|---|---|---|
| CASE-1 | A (behind the breakwater) | 23 / 77 / 0 | 1 / 99 / 0 | 0 / 100 / 0 |
| | B (middle of the bay) | 34 / 63 / 3 | 0 / 77 / 23 | 0 / 87 / 13 |
| | C (other side) | 93 / 7 / 0 | 0 / 100 / 0 | 0 / 100 / 0 |
| | Mean difference from the experiment | — | 33.2 | 33.4 |
| CASE-2 | A (behind the breakwater) | 14 / 57 / 29 | 0 / 80 / 19 | 10 / 84 / 6 |
| | B (middle of the bay) | 0 / 84 / 16 | 0 / 94 / 6 | 0 / 70 / 30 |
| | C (other side) | 60 / 20 / 20 | 35 / 32 / 33 | 59 / 19 / 21 |
| | Mean difference from the experiment | — | 13.0 | 9.3 |

- **In CASE-1 the debris model and the ships moved one by one give nearly the same result.** The shares by the region at the end differ by
  2.4 points on average. Floating ships follow the water almost exactly, and debris is carried at the speed of the water. Too little goes
  out to sea from circle C in both, so changing to the debris model does not bring the result closer to the experiment.
- **In CASE-2 the two part in the first backwash.** Up to 12 s, while the water runs up, the mean positions of the debris and of the ships
  differ by no more than 0.12 m. In the backwash (13–21 s), ships that come out to depths of 4–9 cm keep moving seaward at 0.08–0.10 m/s
  by their momentum although the water there has almost stopped, while the debris slows down with the water. Where the water becomes
  shallower than the draft, the debris stops at once, while the ships keep sliding, pushed by the flow. The difference remains to the end:
  59 % of the ships from circle C go out to sea, but only 35 % of the debris.
- **Which of the two is closer to the experiment depends on the comparison.** For CASE-2 in Table 9, the ships are closer. With the
  positions of `fleet`, compared with the shares of the 270 ships of the experiment, the debris is closer (mean difference 14.0 points for
  the debris and 18.6 for the ships, also counted by the end position only). This experiment alone cannot tell which computation is right.
- **How the discharge that carries the debris is shared out does not change the conclusions.** Table 9 is for the setting that carries the
  debris with the discharges of the water computation as they are (`f_scalar_flux = 0`). With the setting that reduces the mixing with
  neighbouring rows caused by the grid (`f_scalar_flux = 1`,
  [rearranging the carrying discharge](../../../docs/en/users_guide/diagonal_diffusion.md#scalar-flux)), the shares change by up to 3 points
  and the mean positions by up to 0.08 m. The mean difference from the experiment changes by only 0.3 points.
- **When to use which**: The debris model suits large amounts of debris, to see how the amount spreads and where it piles up. The
  probability of the destinations of ships, cars and containers can be mapped with the
  [function for drifting objects](#probability-maps-with-encflow-alone). Both need nothing but ENCflow (no Python). Use `drift_ships.py` to
  include the size, heading and moorings of a ship, and sliding along the bed.

## Maps of where ships go

![Share of the trials in which a ship passes, and in which a ship is aground at the end](figs/place.webp)

With `--trials` and `--map`, `drift_ships.py` sends the same ship many times with random changes of its starting point, heading and force
coefficients, and writes gridded maps of the share of the trials in which a ship passes, and of those in which it is aground at the end.
Here one fishing boat was placed in each of the three circles and sent 200 times.

```sh
python3 ../../bmi/python/drift_ships.py param_2_place.txt input/2_place/ships.csv --fixed input/2_place/walls.csv \
    --trials 200 --map result_2_place/drift --csv result_2_place/drift.csv --every 0.5
```

Table 10. Destinations in 200 trials, and share of the trials in which the ship is aground at the end (%). Destinations are in the order
out to sea / in the bay / inner channel. The last column shows the ships of the experiment that start in the same circle (Table 4).

| Case | Circle of the start | Destination | Aground | Destination in the experiment |
|---|---|---|---|---|
| CASE-1 | A (behind the breakwater) | 1 / 99 / 0 | 0 | 23 / 77 / 0 |
| | B (middle of the bay) | 0 / 91 / 9 | 0 | 34 / 63 / 3 |
| | C (other side) | 0 / 100 / 0 | 0 | 93 / 7 / 0 |
| CASE-2 | A (behind the breakwater) | 22 / 78 / 0 | 0 | 14 / 57 / 29 |
| | B (middle of the bay) | 0 / 74 / 26 | 14 | 0 / 84 / 16 |
| | C (other side) | 80 / 10 / 10 | 1 | 60 / 20 / 20 |

- **Shares from 200 trials also vary by chance.** The standard error is 3.5 points for a share of 50 % and 1.5 points for 5 %.
- **The maps contain only the uncertainty of the starting point, the heading and the force coefficients.** The error of the computed flow
  is not in them. Of the ships from C in CASE-1, 93 % went out to sea in the experiment, but none does on the map. Do not read the areas
  without colour as places that ships do not reach.

## Probability maps with ENCflow alone

![Areas in which ships from the three circles are likely to be after 60 s, and their ends in the experiment](figs/prob.webp)

The function of ENCflow for [where drifting objects go](../../../docs/en/users_guide/drifters.md) (`fn_drifters`) carries the probability of
one ship at the speed of the water, spreads it, and stops it where the water becomes shallower than the draft. It needs neither Python nor
repeated runs. The settings are as follows.

```
&list_drifters
  df_x = 6.39, 7.12, 6.35   ! centres of circles A, B and C (m)
  df_y = 2.15, 3.71, 5.09
  df_radius = 3*0.3         ! radius of the circles (m)
  df_draft = 3*0.01         ! draft (m)
  df_absorb = 3*1           ! ships that arrive in zone 1 (seaward of the line of the breakwater) end there
  fn_dfzone = 'zone.txt'    ! zone numbers. 1 = out to sea, 2 = bay, 3 = inner channel
/
```

`param_1_drifters.txt` and `param_2_drifters.txt` set these side by side for three coefficients of the spread `df_disp` (20, 2 and 50 times
friction velocity × depth), which makes nine groups. One run computes all nine.

The colours of the figure show where a ship that did not go out to sea is after 60 s: from the darkest, the smallest area in which it is with a
probability of 50, 90 and 99 %.

Table 11. Probability of the destination after 60 s (%), in the order out to sea / in the bay / inner channel. The last column is the
probability of being aground at the end with the default spread.

| Case | Circle of the start | Experiment | df_disp = 2 | 20 (default) | 50 | Aground |
|---|---|---|---|---|---|---|
| CASE-1 | A (behind the breakwater) | 23 / 77 / 0 | 7 / 92 / 1 | 36 / 59 / 5 | 50 / 44 / 7 | 0 |
| | B (middle of the bay) | 34 / 63 / 3 | 0 / 71 / 29 | 17 / 52 / 32 | 32 / 40 / 28 | 0 |
| | C (other side) | 93 / 7 / 0 | 2 / 98 / 0 | 48 / 43 / 9 | 69 / 21 / 10 | 0 |
| CASE-2 | A (behind the breakwater) | 14 / 57 / 29 | 3 / 75 / 22 | 29 / 59 / 12 | 48 / 45 / 7 | 5 |
| | B (middle of the bay) | 0 / 84 / 16 | 0 / 89 / 11 | 3 / 60 / 36 | 16 / 45 / 40 | 19 |
| | C (other side) | 60 / 20 / 20 | 35 / 33 / 33 | 49 / 31 / 20 | 63 / 22 / 15 | 7 |

- **This table does not confirm the default spread.** The default of 20 is a guide value that was chosen by comparison with this experiment. It
  has not been compared with another experiment or with anything at full size.
- **In the shallow case (CASE-2), the circles rank in the same order as in the experiment by the probability of going out to sea.** With the
  default spread it is 49 % for C, 29 % for A and 3 % for B (60, 14 and 0 % in the experiment). The probability of entering the inner channel is
  too high for B (36 %, against 16 % in the experiment) and too low for A (12 %, against 29 %).
- **In the deep case (CASE-1) it does not agree.** The probability of going out to sea from C is 48 %, half the share in the experiment. For A it is
  higher than in the experiment, and for B lower. Of the ships from B, 32 % enter the inner channel, where hardly any ship goes in the experiment
  (3 %). The flow on the 4 cm grid gives a flow along the side wall towards the sea that is too weak
  ([reason](#why-too-few-ships-go-out-to-sea-in-case-1)), and a probability does not remove an error of the flow.
- **The coefficient of the spread changes the answer widely.** From 2 to 50, the probability of going out to sea from C in CASE-1 grows from 2 to
  69 %. Even with 50 it does not reach the 93 % of the experiment, while for A it is more than twice that of the experiment. This range is a guide
  to how uncertain the answer is. Do not judge from one map alone; set about three coefficients side by side.

  ![Probability maps of the ships from circle C in CASE-1 with coefficients of the spread of 2, 20 and 50](figs/prob_disp.webp)

- **The difference from moving ships one by one is the spread.** In the 200 trials of Table 10, no more than 1 % of the ships go out to sea in
  CASE-1. Whatever the starting point, the heading and the force coefficients, the ships follow the water to the same place. This function counts
  the small errors of the computed flow as part of the spread, so it also gives a low probability to places that the computed flow alone does not
  lead to.
- **In some cells the spread was reduced.** Where friction velocity × depth is large, the spread with coefficients of 20 and 50 exceeds the limit
  that can be solved with the time step of 0.008 s. ENCflow reduces the coefficient to the limit in those cells only, and shows a warning.
  With half the time step (0.004 s), the shares of the destinations change by up to 1.0 point with a coefficient of 2 and up to 1.9 points with 20,
  but by up to 9.2 points with 50 (from B in CASE-1, the probability of going out to sea rises from 32 to 41 %). With 50 it rises for every circle,
  so the column for 50 in the table above is on the low side. Even with half the time step, some cells are still reduced.

## What the model does not represent, and its limits

- **The destination of a single ship cannot be told.** In the experiment, too, ships that start close together end far apart. Use the
  results for the shares of many ships and for a rough idea of where ships tend to pass.
- **The scatter of the computation is smaller than the real uncertainty.** For ships that do not run aground, the computed destination is
  almost the same for any starting point nearby and any heading. The errors of the computed flow do not appear in `--trials`. The spread of
  the function for drifting objects roughly allows for them, but its coefficient is a guide value chosen from this experiment alone.
- **On the 4 cm grid, eddies and the flow along the side walls come out too weak.** The share of the ships that go out to sea without
  running aground is underestimated ([reason](#why-too-few-ships-go-out-to-sea-in-case-1)). Even on a finer grid, the flow from the second
  inflow on still differs from that of the experiment. The friction of side walls is not included.
- **The formulas of the forces are for large ships.** The models of this experiment are small and outside the range of the formulas. In
  CASE-1 this matters less, because the ships follow the water. Before and after a ship runs aground, the size of the forces does affect
  its motion.
- **The ships do not affect the flow.** Many ships that gather in a narrow place and block the flow cannot be represented.
- **Vertical motion and heel are not included.** Neither are capsizing and flooding of ships that run aground.
- **The motion of the paddle is an assumption.** It was fitted to the offshore level of CASE-1. The flow of CASE-2 has not been compared
  with measurements (the paper gives no levels or velocities for CASE-2).
- **This is a comparison with a 1:100 model.** Records of ships carried by real tsunamis have not been compared. Wind, moorings and
  steering are not included.

## Source of the data and terms of use

- The experimental values come from the paper by Heo et al. (2015)[^heo]. The paper is open to anyone on J-STAGE.
- The values in `data_heo/` are those of a table of the paper and values read from its figures. The header of each file says which table
  or figure they come from. Figures 2 and 4 were read from the coordinates of the lines in the PDF.
- The copyright of the paper belongs to the Japan Society of Civil Engineers, and its page on J-STAGE carries no statement that allows
  free use. This example contains no figure, photograph or text of the paper. All figures here are drawn from numbers. Cite the paper when
  you use the values.

## Related documents

- [How to use the sample for drifting and moored ships](../../../bmi/README.en.md#sample-for-drifting-and-moored-ships) (columns of the
  CSV files, formulas of the forces, `--trials` and `--map`, what is not computed)
- [test/bmi_drift, which compares the sample with theory](../../../test/bmi_drift/en/README.md)
- [Chapter on where drifting objects go](../../../docs/en/users_guide/drifters.md) (settings and output of `fn_drifters`), and
  [its test, test/drifters](../../../test/drifters/en/README.md)
- [moored_ship: a ship moored in the flow of a tsunami](../../moored_ship/en/README.md) (the forces on a ship and the tension of its
  lines, compared with a model test)
- [tsunami_debris: a basin experiment of boxes carried by a tsunami](../../tsunami_debris/en/README.md) (the debris model, and boxes moved
  one by one)
- [Where drifting objects go, explained](../../../docs/en/users_guide/drift_prediction.md) (how to estimate destinations as a distribution of
  shares, guide values of the spread, ranges of the values to vary)
- [Use cases: drifting and moored ships](../../../docs/en/users_guide/usecases.md#uc-ships)
- [Building destruction and debris](../../../docs/en/users_guide/bldgdebris.md),
  [How fast debris is carried, and its lag behind the water](../../../docs/en/users_guide/bldgdebris_models.md#6-how-fast-debris-is-carried-and-its-lag-behind-the-water)

[^heo]: Heo, S., Shigihara, Y., Tada, T. and Hayashi, K. (2015): Hydraulic experiment and verification of numerical simulation for drifting and stranding multiple vessel by tsunami. *Journal of Japan Society of Civil Engineers, Ser. B2 (Coastal Engineering)*, 71(2), I_277–I_282 (in Japanese). <https://doi.org/10.2208/kaigan.71.I_277>
[^lynett]: Lynett, P. J., Borrero, J., Son, S., Wilson, R. and Miller, K. (2014): Assessment of the tsunami-induced current hazard. *Geophysical Research Letters*, 41, 2048–2055. <https://doi.org/10.1002/2013GL058680>
[^ufc159]: U.S. Department of Defense (2020): *Design: Moorings*. Unified Facilities Criteria UFC 4-159-03. Superseded by a later edition. <https://www.wbdg.org/FFC/DOD/UFC/ufc_4_159_03_2020.pdf>
