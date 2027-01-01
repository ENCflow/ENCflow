# Using ENCflow with AI agents (a guide for users)

> English mirror of docs/ai_guide.md. The Japanese file is the master copy.

Because all of ENCflow's input and output is text, you can have an AI
coding agent (an AI that operates from the terminal or editor, editing
files and running commands) **build cases from a description of the
phenomenon in plain words**. In fact, much of the development and
verification of ENCflow itself is carried out in collaboration with AI
agents. This page is for people who want to delegate case building,
execution, and analysis to an AI **as a user** — not as a developer.

**Contents**

- [Getting started](#getting-started)
- [What kinds of instructions work](#what-kinds-of-instructions-work)
- [From conceptual cases to real problems (a staged approach)](#from-conceptual-cases-to-real-problems-a-staged-approach)
- [Rules the agent must follow (important)](#rules-the-agent-must-follow-important)
- [When it goes wrong](#when-it-goes-wrong)

## Getting started

With a CLI-type agent (e.g. Claude Code; the idea is the same for
other CLI or IDE-integrated agents), just start it in the cloned
repository directory and the agent reads and uses what is checked out
there — code, documentation, and examples. The agent builds a case on
the READMEs and parameter files of the examples and test cases, so it
can find and read them when they are here. If you cloned the whole
project as in the [installation guide](install.md#1-up-and-running-in-5-minutes),
everything is here:

```bash
cd ~/ENCflow    # move to the top of the repository
pwd             # -> .../ENCflow
ls              # you can see CLAUDE.md, docs, examples and so on
claude          # or the launch command of your agent
```

The agent, like you, works at **the place where it is**. The place
where you start it becomes the place where it works, so always start it
at the top of the repository.

```text
~/ENCflow/                 ← you are here; start the agent here
├── CLAUDE.md              the rules that the agent reads automatically
├── docs/                  the documents; the agent reads them
├── examples/              examples; models for the agent (it must not make cases here)
├── test/                  test cases; also models (it must not make cases here)
├── tutorials/             the tutorials (it must not make cases here)
└── work/                  have it make your cases in here
    └── mycase/            one directory for one case
        ├── param.txt      the settings
        └── result/        the results
```

If directory trees, `cd`, `pwd` and `ls` are new to you, first read
sections 2 and 4 of [Using ENCflow on Windows](windows.md) (useful even
if you do not use Windows). When you know the words for places, your
instructions to the agent become precise too.

If you took only the program and the documents
([partial checkout](partial_checkout.md)), checking out everything but
the figures (a few tens of MB) with `./get.sh text` before starting the
agent is recommended (even without it, the agent checks out the
examples it needs with `./get.sh add`).

With Claude Code, the slash command **`/make-case`** bundled in this
repository becomes available automatically. It encodes the standard
case-building procedure described below — try it first:

```
/make-case a snowmelt-flood-like phenomenon involving snowmelt and frozen ground
```

> **Note**: `/make-case` is merely an entry point that packages the
> standard procedure. You can also **talk to the agent in plain
> language** — the example instructions below are all plain requests
> without any slash command. Modifying an existing case is just as
> direct: "change the roughness rn0 in work/mycase/param.txt to 0.03,
> rerun, and compare the depth distribution with the previous result".
> The conversation continues, so you can iterate on what you see:
> "stronger rain", "put the figures side by side". Compound tasks —
> batch sensitivity runs over many cases, a simple calibration against
> observations, writing up a report of the results — can all be
> delegated as long as you can describe the procedure in words.

The agent asks for permission before creating files or running
commands (or approves automatically, depending on your settings and
plan). Until you are comfortable, reviewing and approving each action
is the safe way to work.

## What kinds of instructions work

You do not need to figure out the feature combination yourself — ask
in the words of the phenomenon. The agent looks the phenomenon up in
the [use-case gallery](users_guide/usecases.md), checks the parameters
in the [User's Guide](users_guide.md) chapters and
[List_samples](../../examples/List_samples/en/), and assembles the case
(parameter file plus terrain or other data as needed).

Three tips for writing instructions:

1. **State the success criterion** — one sentence on "what should be
   visible if it worked". The agent runs the case and checks the Log
   and outputs against it by itself.
2. **Give the place to build in as a path** — write the place as seen
   from the top of the repository, as in "build it in work/mycase/". Do
   not let the agent build inside the places of the examples and test
   cases (test/, examples/, tutorials/). If you forget to name a place,
   the agent may keep asking where to save things, or pick a location on
   its own judgment (`/make-case` is defined to build under work/, so
   there you can omit it). When it is done,
   [check the place with your own eyes](#check-the-place-with-your-own-eyes)
   too.
3. **Ask for verification and figures** — writing "run it, check the
   water budget in the S column of the Log, and plot the result"
   prevents fire-and-forget case generation.

### Example instructions

The examples below are for **instructing the agent directly**, without
`/make-case`. Whereas `/make-case` performs the whole standard
sequence (feature selection, case building, execution, verification,
figures) from a single line describing the phenomenon, a direct
instruction spells out **what to do, how, and how far** in your own
words — which in return gives you fine control over the procedure and
the design of comparisons.

> Build a minimal case in work/ where a 100 mm/h rainstorm falls for
> 30 minutes on a bowl-shaped terrain and the depression ponds up.
> You may generate the terrain with Python. Run it, confirm the S
> column is consistent with the rainfall volume, and plot the
> evolution of the water depth.

> Build a spring snowmelt-flood case in work/ involving snowmelt and
> infiltration suppression by frozen ground. See
> docs/users_guide/usecases.md for the features to use. Compare two
> cases, with and without frozen ground, and show in a figure that
> surface runoff increases with frozen ground.

> Starting from tutorials/chichibu/param_step4.txt, set up a
> sensitivity experiment in work/ with 1.5x the rainfall, and compare
> the hydrographs against the original case in one figure.

> For the case without the barrage in examples/estuary_barrage
> (param_nobarrage.txt), try raising the tide level by 0.2 m in work/
> and report, in numbers, how far up the river the salt wedge reaches.

### Check the place with your own eyes

The agent makes files for you. But unless you know **where it made
them**, you can neither open the results later nor ask it to go on from
there. End your instruction with "tell me the full path of the place
where you made it", open another terminal, and move to that place
yourself to check:

```bash
cd ~/ENCflow/work/mycase    # move to the place that the agent told you
pwd                         # -> .../ENCflow/work/mycase
ls                          # check that param.txt and result are there
```

On Windows (WSL), then type `explorer.exe .`, and the same place opens
in Explorer. Check that you see the same names as with `ls`, and open
the figures from there.

If the answer was inside `test/`, `examples/` or `tutorials/`, move the
case to `work/`: once it is mixed with the files that were there from
the start, you can no longer tell which ones are yours.
`git status --short` lists the files that were not there from the start
with `??`, so you can also use it to look for them:

```bash
cd ~/ENCflow                # move to the top of the repository
pwd                         # -> .../ENCflow
git status --short          # e.g. ?? test/mycase/ -> it was made inside test/
mkdir -p work               # make work/ if it is not there
mv test/mycase work/        # move it from test/ into work/
ls work                     # check that mycase has moved
```

## From conceptual cases to real problems (a staged approach)

Conceptual cases like the examples above (generated terrain, uniform
rainfall) are not practice pieces — they are **the entrance to real
problems**. Because every ENCflow input is an independent text file,
you can confirm the mechanism with model data first and then **swap
the data for real-world data one file at a time**:

1. **Conceptual case** — on a small grid with generated terrain and
   uniform data, confirm in minutes that the intended mechanism works
   and which parameters matter.
2. **To real terrain** — swap fn_z for a DEM (GeoTIFF / bil).
   Preprocessing such as handling depressions can also be delegated
   to the agent.
3. **To real forcing** — swap in observed rainfall and tide time
   series, and roughness/infiltration maps that follow the land use.
4. **To calibration and production runs** — compare against
   observations (flood marks, hydrographs), adjust parameters, refine
   the grid, and proceed to the production run.

Only a handful of input files change at each stage, and the result of
the previous stage serves as the expectation for the next. The
instruction to the agent also stays short at every stage:

> Replace the terrain of the snowmelt case we just built with this
> DEM (dem.tif). Match the resolution and extent to the data. Make
> the same figures as with the conceptual terrain and explain the
> differences in behavior.

Go through these steps -- copy, change one thing and compare, replace the
terrain and check -- once with your own hands too, in
[tutorial 3: new_case](../../tutorials/new_case/en/README.md). You will
then notice when the agent skips a check on the way.

## Rules the agent must follow (important)

These are also in the repository's CLAUDE.md (which agents read
automatically), but for user work in particular:

- **Never modify test/*/reference and never run `Run.sh -u`**
  (these are the regression baselines; breaking them destroys the
  verification machinery).
- Do not overwrite the bundled examples and tests, do not make new cases
  inside test/, examples/ or tutorials/ — **work inside work/** (work/ is
  already in .gitignore).
- Building cases requires no changes to src/ (if the agent starts
  editing code unasked, stop it).

### Recovering from a broken state

If the agent's changes leave the repository in a strange state, it is
**faster and safer to start over** than to hunt for the cause: copy
your own products (the contents of work/, etc.) somewhere else, rename
the broken repository, and start again from a fresh clone. Move **out of**
the repository first:

```bash
cd                                  # move to your home directory (outside the repository)
pwd                                 # -> /home/username (check that you are not inside ENCflow)
cp -R ENCflow/work work_backup      # copy your cases out of the repository
ls work_backup                      # check that your cases are there
mv ENCflow ENCflow-old              # rename the broken repository
git clone --filter=blob:none https://github.com/ENCflow/ENCflow.git
ls                                  # ENCflow, ENCflow-old and work_backup stand side by side
```

```text
~/                   ← you are here (your home directory)
├── ENCflow/         the repository you just cloned; build it again
├── ENCflow-old/     the broken repository; delete it once you are sure you do not need it
└── work_backup/     the copy of your cases
```

Once you have built the new repository
([installation guide, section 1.3](install.md#13-building)), put your
cases back with `cp -R work_backup ENCflow/work`. Think of a cloned
repository as a disposable box you can recreate any number of times —
as long as your own cases are backed up, nothing is lost.

## When it goes wrong

- If the agent seems unsure which features to use, tell it to read the
  [use-case gallery](users_guide/usecases.md).
- The words of the documents are explained in the
  [glossary](glossary.md); parameter meanings are in the
  [full parameter index](users_guide/params_index.md) and the chapters;
  annotated examples are in
  [examples/List_samples](../../examples/List_samples/en/) — a single "refer
  to ..." raises the accuracy noticeably.
- You can also delegate environment setup itself: "run make install in
  src and confirm that Run.sh in test/wave reaches PASS".
- If the agent says that the directory of an example or a test case is
  missing, only part of the repository is checked out
  ([partial checkout](partial_checkout.md)). Ask it to "look at the list
  with ./get.sh list and check out what is needed with ./get.sh add".
- If it still does not resolve, ask a human —
  [Discussions](https://github.com/ENCflow/ENCflow/discussions) is the
  place (attaching what you tried and the tail of the screen output
  speeds things up).
