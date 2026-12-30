# Partial checkout (get.sh)

> English mirror of docs/partial_checkout.md. The Japanese file is the master copy.

This page explains how to check out only part of the repository (a partial checkout) and the script `get.sh` that
does it. If you cloned the whole project at once as in
[chapter 1 of the installation guide](install.md#1-up-and-running-in-5-minutes), everything is already here and you
do not need this page. Either way, you move to a new version with `./get.sh update` as in
[chapter 8 of the installation guide](install.md#8-checking-for-and-installing-updates).

A partial checkout is for cases such as these:

- A slow connection, or saving disk space: the program and the documents alone are a download of a dozen MB or so
  (the whole project is about 300 MB). You add examples and test cases when you need them.
- Working with an AI agent: with everything but the figures checked out (a few tens of MB), the agent can find and
  read the READMEs and parameter files of the examples and test cases
  ([Using ENCflow with AI agents](ai_guide.md)).

A partial checkout needs Git 2.26 or later (check with `git --version`). With an older Git, clone everything as in
chapter 1 of the installation guide.

**Contents**

1. [Cloning](#1-cloning)
2. [The commands of get.sh](#2-the-commands-of-getsh)
3. [The state shown](#3-the-state-shown)
4. [Common uses](#4-common-uses)
5. [Good to know](#5-good-to-know)
6. [Error messages](#6-error-messages)

## 1. Cloning

```bash
cd                 # move to your home directory
git clone --filter=blob:none --depth 1 --sparse https://github.com/ENCflow/ENCflow.git
cd ENCflow         # move into the cloned directory
pwd                # -> .../ENCflow
ls                 # you can see get.sh and other files (directories such as src are not there yet)
./get.sh core      # check out the program and the documents (src, utils, tutorials, the docs text, test/wave, ...)
ls                 # src, docs, tutorials and so on have appeared
cd src             # move into the source directory
pwd                # -> .../ENCflow/src
make -j4 install   # build -> ../bin/encflow is created
```

`--filter=blob:none --depth 1 --sparse` means "fetch the contents of a file only when it is checked out, take only
the latest version, and start with just the files at the top". Then verify the installation as in
[1.4 of the installation guide](install.md#14-checking-that-it-works) (`cd ../test/wave` and `./Run.sh`). To work
with an AI agent, you may run `./get.sh text` (everything but the figures) instead of `./get.sh core`.

## 2. The commands of get.sh

`get.sh` sits at the top of the repository and widens what is checked out. Run it at the top of the repository.

| Command | What it checks out or does |
|---|---|
| `./get.sh core` | The program and the documents: everything but `examples/`, `test/` and `docs/figs/`, plus the annotated parameter samples `examples/List_samples`, the first test case `test/wave` and the shared scripts of the test cases `test/Scripts` |
| `./get.sh text` | Everything but the figures (the `figs/` directories): the text, parameters and data of every example and test case (a few tens of MB) |
| `./get.sh add <directory>` | Adds the directory with its figures (e.g. `./get.sh add examples/meander`; list as many as you like) |
| `./get.sh all` | Everything (with the figures). This ends the partial checkout and gives the same as cloning everything |
| `./get.sh list` | The tutorials, examples and test cases, and whether each is here (the table below). With directories as arguments, the directories under them |
| `./get.sh update` | Moves to a new version ([section 8.4 of the installation guide](install.md#84-updating)). What is checked out stays as it is |
| `./get.sh` | Shows the current state ([section 3](#3-the-state-shown)) and the usage |

The mark at the start of each line of `./get.sh list` means:

| Mark | Meaning |
|---|---|
| `full` | Here (with the figures) |
| `text` | Here without the figures |
| `-` | Not here (add it with `./get.sh add <directory>`) |

- Running `text` after `core` keeps the directories that `core` checked out with their figures and checks out the
  rest without figures. A directory you `add` after `text` comes with its figures.
- The figures of the users guide (`docs/figs/`) are in neither `core` nor `text`. You can see them on the GitHub
  pages, and `./get.sh add docs/figs` adds them. How to read the documents you checked out on your own computer
  is in [Reading the documents on your own computer](reading.md).
- What is checked out can only grow; there is no command to shrink it (by the way git works, the results in a
  directory that is taken out may be deleted with it). To shrink it, move your own work elsewhere and clone again.
- In a clone of the whole project, `core`, `text`, `add` and `all` do nothing (they report that everything is
  already here). `list` and `update` work.

## 3. The state shown

`./get.sh` (with no argument) shows the current state on its first line.

| Shown | State |
|---|---|
| `state: everything is checked out (not a partial checkout)` | Everything (a clone of the whole project, or after `./get.sh all`) |
| `state: only the files at the top` | Only the files at the top (right after cloning; next, `./get.sh core` or `./get.sh text`) |
| `state: these directories (with their figures):` | The directories listed below it, with their figures (after `core` or `add`) |
| `state: everything but the figures (figs/)` | Everything but the figures (after `text`). The lines `with the figures of:` that follow name the directories checked out with their figures |
| `state: own patterns` | A range you set yourself with `git sparse-checkout`. `text` does not work there (the other commands do) |

## 4. Common uses

- To try one example: find its name with `./get.sh list`, then run `./get.sh add examples/<name>`.
- To have an AI agent build a case: run `./get.sh text` before starting the agent (without it, the agent checks out
  the examples it needs with `./get.sh add`).
- To take part in development: check out everything with `./get.sh all` (the test cases, the figures and the checks
  of the documents use the files on disk; [CONTRIBUTING](../../CONTRIBUTING.en.md)).
- To read files that are not checked out: list them with `git ls-tree -r --name-only HEAD` and read one with
  `git show HEAD:<path>` (which fetches only that file).

## 5. Good to know

- `make install` and `make clean` at the top of the repository skip the directories that are not checked out (each
  is reported on one line, such as `skip test/chichibu: not checked out (./get.sh add test/chichibu)`; this is not
  an error).
- `./get.sh update` moves to the new version and keeps what is checked out. If you have only the program and the
  documents (`core`), it also checks out the directories of the program and the documents that the new version
  added (it only adds: what you added with `add` stays).
- A ZIP download has everything (it is not a git clone, so `get.sh` does not work there).

## 6. Error messages

| Shown | Meaning and what to do |
|---|---|
| `get.sh: no such directory in the repository: …` | There is no directory by that name. Check the name with `./get.sh list` |
| `get.sh: Git … cannot do partial checkouts (2.26 or later is needed).` | Your Git is too old. Clone everything as in chapter 1 of the installation guide |
| `get.sh: not inside a git clone (…)` | You are outside a git clone (such as an unpacked ZIP download). A ZIP download has everything, so you do not need `get.sh` |
| `get.sh: the update stopped (…)` | The update stopped and nothing has changed. You have edited files yourself, so go to [section 8.5 of the installation guide](install.md#85-when-you-have-edited-files) |
| `get.sh: the checkout uses its own patterns (…)` | You ran `text` on a range you set yourself. Set the range directly with `git sparse-checkout` |
