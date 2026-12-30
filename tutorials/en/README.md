# ENCflow tutorials

[日本語正本](../README.md)

> English mirror of `tutorials/README.md`. The Japanese version is authoritative.

Learn to prepare inputs and read results through runnable examples.
See the [tutorial guide](../../docs/en/tutorial.md) for the learning sequence and
related explanations, and the [installation guide](../../docs/en/install.md)
for prerequisites.

| Order | Tutorial | Contents |
|---|---|---|
| 1 | [wave](../wave/en/README.md) | First run, parameter files, time step and boundary conditions |
| 2 | [chichibu](../chichibu/en/README.md) | Real terrain data, rainfall runoff, recording, water balance and visualization |
| 3 | [bmi](../bmi/en/README.md) | Driving ENCflow from Python (BMI): start, advance time, read the state, live plotting, supplying rain and roughness from outside |
| 4 | [new_case](../new_case/en/README.md) | Making your own case: make a place and copy, change one setting and compare, replace the terrain and check by hand |

**We ask everyone to try 1 (wave) and 2 (chichibu).** These two cover
how ENCflow is used from end to end: preparing the input, running, and
reading the results.

**When you are ready to start your own computation, go on to 4 (new_case)**
(you can skip 3). Starting from a copy of a tutorial, you practise the
procedure for making your own case.

**3 (bmi) is unnecessary for most people.** Ordinary use (write a parameter
file, run, read the result files) does not involve the BMI. Read it only if
you want to couple ENCflow with other models or programs, or to read and
write state variables and parameters from outside while the computation is
running (for example, supplying rain from Python, or repeating runs while
changing the roughness).

The place where you work differs from tutorial to tutorial. Before you
start, move to the place of the tutorial with `cd`, and check where you are
with `pwd` and what is there with `ls`.

```text
~/ENCflow/
├── tutorials/          the tutorials (this page)
│   ├── wave/           for 1, move here and work
│   ├── chichibu/       for 2, move here and work
│   ├── bmi/            for 3, move here and work
│   └── new_case/       explains 4; you work in work/ below
├── test/               regression tests (with cases of the same names, wave and chichibu)
├── examples/           examples by phenomenon
└── work/               where you make your own cases (not there at first; make it with mkdir)
```

Even when reading English,
run commands from the case root, not from `en/`. Do not confuse the location
used to resolve documentation links with the working directory for execution.
If folders (directories) and "the place where you are" are new to you, first
read sections 2 and 4 of [Using ENCflow on Windows](../../docs/en/windows.md)
(useful even if you do not use Windows).

Development regression tests are in [test/](../../test/README.en.md), and
phenomenon-specific examples are in [examples/](../../examples/README.en.md).
Cases with the same name can serve different purposes.

Follow the [multilingual policy](../../docs/en/multilingual.md) when updating
or translating these materials.
