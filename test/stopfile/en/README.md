# test/stopfile — Ending a run early with the signal file leaves correct results, and the run can be continued

> English mirror of test/stopfile/README.md. The Japanese file is the master copy.

[日本語](../README.md)

When you create an empty file called `stop.txt` in the result directory while a run is in progress, ENCflow ends the run
there, after writing the maximum maps and the state for a restart. This test checks four things with 10 short runs.

- The results of a run ended this way do not differ by a single byte from those of a run whose end time `tt` was set to that
  moment from the beginning.
- A run continued from the saved state agrees with a run that was never interrupted.
- Nested grids and parallel runs with MPI end together as well.
- When the name of the signal file is already taken, the run stops before it starts and says why.

All 10 runs and 16 items are as expected. Note that the maximum maps are kept for each part separately. In this pond the
continued run alone gives a maximum speed that is too small in 383 of the 640 cells, so you have to take the larger of the
two parts yourself.

How to use the signal is described in
[Ending a run early](../../../docs/en/users_guide/io.md#ending-a-run-early).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Criteria](#criteria)
- [Results](#results)
- [Limits](#limits)
- [Running](#running)
- [Related documents](#related-documents)

## Setup

![Setup: the closed pond of 40 × 16 cells and the time ranges of the four runs that are compared](figs/setup.svg)

**Figure 1** Setup. (a) The closed pond, 1 m deep. The initial flow makes the water surface oscillate and the rain keeps
raising it, so the water is moving at whatever moment the run is ended. The purple frame is the child grid, which only the
nested runs use. (b) The runs that are compared. N is the number of the step where the run ended.

| Item | Value |
|---|---|
| Grid | 40 columns × 16 rows, Δx = Δy = 10 m. Flat, with walls at the edges |
| Child grid | 40 × 16 cells, twice as fine, over 20 × 8 cells in the middle of the pond (`nest.txt`) |
| Initial state | depth 1 m, velocity 0.3 m/s to the east and 0.1 m/s to the south |
| Rain | 120 mm/h throughout |
| Friction | Manning's roughness coefficient 0.01 |
| Computation | Δt = 1 s. `tt` is 1×10⁸ s, so the run does not end without the signal. Maps every 120 s, records every 10 s |

`Check_stopfile.py` places the signal when `Log.txt` has 3 lines of data (120 s of the computed time). The run looks for the
signal once a second, so the step where it ends depends on the speed of the computer. The script therefore reads the step N
from the screen and sets the `tt` of the runs to compare with.

| Run | What it is |
|---|---|
| `cut` | Ended by the signal. The state is saved (`f_state_save = 1`) |
| `tt` | The end time `tt` is set to N Δt from the beginning |
| `cont` | Continued from the state of `cut` for 600 steps (`f_state_restore = 1`) |
| `full` | Runs through to step N + 600 without a break |
| `left` | Starts where the signal for an earlier run (an empty `stop.txt`) was left, and is then ended by a signal. The state is not saved |
| `taken_param`, `taken_note`, `taken_log` | The name `stop.txt` is taken (by the settings file, by a note with something in it, by the log) |
| `nest_cut`, `nest_tt` | The same as `cut` and `tt` with a parent and a child grid. The signal goes into the result directory of the parent |

## Theory

**A run that is ended early equals a run with `tt` at that moment.** A step of the time loop does not use how many steps
follow. The signal only leaves the loop, and what is done afterwards (the last maps, the maxima, the summary and the saved
state) is the same as when the run has reached `tt`. The only difference should be the progress in `Log.txt` (the % column,
a fraction of `tt`).

**The continued run equals the uninterrupted one.** What is saved is the double-precision state itself, so the first step of
the continued run starts from the same values as step N + 1 of the uninterrupted run.

**A maximum can be split into parts.** The maximum over the time from 0 to T is the larger of the maxima of the two parts
before and after a moment $`t_N`$ in between.

```math
\max_{0 \le t \le T} h = \max\left( \max_{0 \le t \le t_N} h,\ \max_{t_N \le t \le T} h \right)
```

The maximum maps start afresh at every restart, so one part alone does not give the maximum of the uninterrupted run.

**Water volume.** No water leaves, so the mean depth is the sum of the initial depth $`h_0`$ = 1 m and the accumulated rain
$`r`$ = 120 mm/h.

```math
\overline{h}(t) = h_0 + r t
```

The runs are compared with other runs of the same program and with this water balance. No literature is used.

## Criteria

`Check_stopfile.py` makes the runs and checks 16 items, and stops with exit code 1 if one of them fails. A run that has not
ended after 120 seconds is stopped and counts as a failure.

**1. Ending early** (`cut` and `tt`)

- 1a. The exit code is 0, and the screen shows the time and step of the end and the place of the saved state. The signal
  file is gone.
- 1b. All result files are byte-identical with those of `tt`. `Log.txt` is compared without the % column, and the copies of
  the settings files are left out.
- 1c. All files of the saved state are byte-identical with those of `tt`. The first line of `save_info.txt`, the date and
  time of writing, is left out.
- 1d. The mean depth of the last map (`H9998`) agrees with the accumulated rain. The tolerance is 5 × 10⁻⁵ m, because the
  values of the maps have 4 decimals.

```math
\left\lvert \overline{h} - (h_0 + r N \Delta t) \right\rvert \le 5 \times 10^{-5}\ \mathrm{m}
```

**2. Continuing** (`cont` and `full`)

- 2a. The last maps and the saved state are byte-identical with those of the uninterrupted run.
- 2b. The numbered maps and the lines of the records (probe and transect) after the end of the first part are byte-identical
  with those of the uninterrupted run.
- 2c. The larger of the two parts equals the uninterrupted run in every cell, for the maximum depth (`H9999`) and the maximum
  speed (`V9999`). The depth is larger in the second part in some cells and the speed in the first part (which confirms
  that one part alone is not enough).

**3. A signal that was left, and a run that does not save its state** (`left`)

- 3a. The empty signal that was there at the start is removed and reported in one line, and the run goes on.
- 3b. With `f_state_save = 0` the signal still ends the run and the maximum maps are written. The screen says that the run
  cannot be continued, and no directory for the state is created.

**4. The name is taken** (`taken_*`, 3 items). The exit code is 1, the reason appears in one line (without a list of
subroutine calls), and the first map is not written. A `stop.txt` that has something in it is kept.

**5. Nested grids**

- 5a. The signal for the parent ends the run with exit code 0.
- 5b. For the parent and for the child, the result files and the saved state are byte-identical with those of `nest_tt`
  (compared as in 1b and 1c; 2 items).

**6. The line that says how to end the run.** On the screens of all 7 runs that start computing, the line
`main: to end this run early …` appears once, right above the progress table.

## Results

![Results: water level of the run that was ended and of the continued run, and the maximum speed of the two parts](figs/parts.svg)

**Figure 2** Results of a run that ended at step 655. (a) Water level at the eastern wall. The run that was ended (blue) and
the continued run (orange) lie one after the other on the uninterrupted run (grey). (b) Maximum speed along the middle row of
the pond. The uninterrupted run equals the larger of the two parts everywhere.

The values below are those of the runs in Figure 2 (serial). The step of the end and the numbers of cells change every time
the test is run.

| Item | Result |
|---|---|
| 1a Ending early | Ended at step 655 (0:10:55), 0.8 s after the signal |
| 1b, 1c Agreement with `tt` | All 24 result files and all 3 files of the saved state are identical |
| 1d Mean depth | 1.021834 m (accumulated rain: 1.021833 m) |
| 2a, 2b Continuing | The 2 last maps, the 3 files of the saved state, 10 numbered maps and 60 lines in each of 2 records are all identical |
| 2c Maxima | The larger of the two parts agrees in all 640 cells. The first part is larger in 51 cells for the depth and 383 for the speed, the second in 589 for the depth and 255 for the speed |
| 3 A signal that was left, and others | Removed and reported; the run also says that it cannot be continued |
| 4 The name is taken | All 3 cases stop before the start with one line |
| 5 Nested grids | Parent and child end at step 204; 13 result files and 3 files of the state are identical for each |
| 6 The line on the screen | Once in each of the 7 runs |

- **The `V9999` of the continued run alone is too small in 383 cells**, because the strong flow at the beginning is only in the
  first part.
- Only one rank looks for the signal, and it passes the answer on to all ranks. All 16 items also pass with 1, 2, 4 and 8 ranks
  of `Run_MPI.sh`.
- The following lines appear on the screen (`cut`).

```text
main: to end this run early and keep the maximum maps: touch result_cut/stop.txt
main: found result_cut/stop.txt; ending the run at 0:10:55.00 (step 655 of 100000000)
main: saving the state in save_cut/; to continue later, set f_state_restore = 1 and another dir_result
```

## Limits

- **Without the signal, nothing of this is kept**. After a power failure, `Ctrl+C`, `kill` or the time limit of a shared
  computer, what remains is the same as for any run that was stopped
  ([When a run is stopped part-way](../../../docs/en/users_guide/io.md#when-a-run-is-stopped-part-way)).
- The runs are small and have only shallow water, rain and records. The test does not look at saving and restarting runs with
  sediment, groundwater and so on (there [are](../../../docs/en/users_guide/restart.md#agreement-with-an-uninterrupted-run)
  settings with which a restarted run does not agree with an uninterrupted one).
- The time from the signal to the end is shown but not judged. In a large computation where one step takes several seconds,
  the run ends when that step is finished.
- Checked on the disk of one computer, with up to 8 ranks. It has not been tried on a computer with a job scheduler, in a
  parallel run over several machines, or on a network disk.
- Runs driven through BMI do not look for the signal, so they are not part of this test.

## Running

```bash
cd test/stopfile
./Run.sh          # serial (about 10 seconds)
./Run_MPI.sh 2    # MPI with 2 ranks (up to 8; about 20 seconds)
python3 Fig.py en # redraw the figures (needs numpy and matplotlib)
```

The screen output of each run is kept in `logs/`. The settings files made by the script are called `wrk_*.txt`.

## Related documents

- [Input and output formats — Ending a run early](../../../docs/en/users_guide/io.md#ending-a-run-early) and
  [When a run is stopped part-way](../../../docs/en/users_guide/io.md#when-a-run-is-stopped-part-way)
- [Suspend and Restart](../../../docs/en/users_guide/restart.md)
- [test/prmap](../../prmap/en/README.md) (a run stopped with the same signal as `Ctrl+C` keeps its records up to the moment
  of the stop)
- The design record is [developer.md §279](../../../docs/developer/279.md) (in Japanese)
