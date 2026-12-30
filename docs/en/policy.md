> English mirror of docs/policy.md. The Japanese file is the master copy.

# ENCflow project policy

Every design decision is made against this policy. A proposal that conflicts with it must first
open a discussion to revise the policy (do not quietly create an exception). For the positioning
relative to other models see docs/comparison.md.

The main text holds only the purpose of development and the 14 policies. Examples, the scope of
application and development practice for each policy are in
[Notes on the policies](#notes-on-the-policies), the agreed exceptions in
[Exceptions to the policies](#exceptions-to-the-policies), and how this document is cited and its
revision record in [About this document](#about-this-document).

**Contents**

- [Purpose of development](#purpose-of-development)
- [Policies](#policies)
- [Notes on the policies](#notes-on-the-policies)
- [Exceptions to the policies](#exceptions-to-the-policies)
- [About this document](#about-this-document)

## Purpose of development

ENCflow does not compete on accuracy with the specialised models of each field. It aims at the
following three things.

1. **A unified representation**: to represent the whole world of phenomena involving water on the
   land surface as one integrated process-chain model (a rough estimate is acceptable). The value
   lies not in the detailed reproduction of individual processes but in the chain of processes
   (rainfall → snowmelt → runoff → erosion → inundation …) being connected within one grid and one
   time evolution.
2. **A laboratory**: to be a laboratory in which whatever one is curious about can be tried at once.
   "What happens under this condition", "how does it change when this process is added" can be run
   just by adding or changing configuration files, even on a laptop.
3. **Lowering the barrier to entry**: to lower the barrier for a researcher to "compute once, as a
   first try" a phenomenon adjacent to their speciality. Keeping the same grid, the same input
   system and the same way of running, adjacent processes are added one at a time, the size of
   their effect is estimated with a concise model, and only once they are found to matter does one
   move on to a specialised model where necessary. ENCflow supports that first step. What is
   lowered, however, is the barrier to "trying", not the barrier of expertise. Interpreting the
   results requires knowledge of the field concerned.

"Why is each process not elaborated to the highest accuracy" (policies 4 and 5) follows from all
three of these purposes.

## Policies

1. **Aim to solve seamlessly every phenomenon related to the flow of water on the land surface.**
2. **Build every model raster-based on an orthogonal grid.** Vector-based models are not brought in
   (where needed, they are handled by external coupling).
3. **The target scale extends as far as can be solved in a projected coordinate system.** The
   continental scale is out of scope.
4. **The framework is plane two-dimensional, and its purpose is to estimate several processes
   simultaneously and roughly.** Detailed reproduction of physical processes is not the purpose.
   "Roughly" refers to the level of abstraction of the physics; numerical rigour (bit
   reproducibility, mass conservation) is not relaxed.
5. **Horizontal processes are implemented at most up to the full shallow water equations (SWE)
   plus a one-equation diffusion model. Vertical processes are abstracted and conceptualised, and
   implemented simply** (for the agreed exceptions see
   [Exceptions to policy 5](#exceptions-to-policy-5)).
6. **Do not over-complicate the model; refine it gradually to match the information available.**
   It must run, for a start, with a simple specification of parameters (for the agreed exception
   see [Exceptions to policy 6](#exceptions-to-policy-6)).
7. **Unneeded processes are "not enabled" by not creating or specifying their configuration file**
   (rather than being "disabled").
8. **A model that is not enabled wastes as little memory and CPU as possible.**
9. **A single source code covers everything from a laptop for learning to large computations on a
   supercomputer.**
10. **The program (the computational core) consists of Fortran only, all source code is published,
    and no external library is used**, which secures absolute portability.
11. **Keep the formats of input and output data as simple as possible**, and leave pre-processing,
    post-processing and GUIs for creating parameter files to the user side.
12. **Give the physical quantities used in the computation directly wherever they can be given
    directly.** Generating a derived quantity from other data inside the model is limited to cases
    with a clear reason. Pre-processing such as conversion through code tables belongs in utils or
    on the GIS side.
13. **Fulfil accountability.** In addition to publishing all source (policy 10), keep the state in
    which users and third parties can trace back and verify "why this result". To that end, state
    the sources of the models, governing equations and parameters, check behaviour that has a
    theoretical solution with verification scripts, check mechanically the agreement between code
    and documentation, master copy and translation, and tests and references, and state what cannot
    be done and the limits of accuracy.
14. **Write the documents as explanations that hold outside ENCflow.** The documents for users are
    written so that they read not only as instructions for using ENCflow but also as a textbook of
    numerical analysis and hydraulics that is useful to users of other models.

## Notes on the policies

Examples, the scope of application and development practice for each policy.

- **Purpose of development**: purpose 1 rests on policies 1, 2, 4 and 5, purpose 2 on policies 6,
  7, 9 and 11, and purpose 3 on policies 1, 4, 6 and 7. The line drawn in purpose 3 (what is lowered
  is the barrier to "trying", not the barrier of expertise) is kept in the wording of user
  documentation too.
- **Policy 2**: implementation examples. Channels are a sub-grid raster (rw + width + σ cross
  section), structures are specified as groups of cells, and gauging lines are DDA staircase faces.
  None of them carries a vector representation.
- **Policy 4**: numerical rigour includes ULP=0 verification. The disciplines of §7 and §11 are
  compatible with this policy.
- **Policy 5**: examples of the vertical abstraction are the Green–Ampt piston, priority
  subtraction for evapotranspiration and the bucket coupling of the two-layer groundwater.
- **Policy 7**: the presence or absence of fn_* is authoritative; a flag inside a file (f_*=0) is a
  convenience for temporary deactivation.
- **Policy 8**: arrays not allocated, no calls, no halo exchange; verified by "bit-identical when
  disabled".
- **Policy 9**: the single-source scheme MODE=serial|mpi (§2); cross-compilation for NEC vector
  machines and the like (make.inc).
- **Policy 10**:
  - The only permitted dependencies are the language standard (iso_fortran_env etc.) and the
    standard parallel specifications (OpenMP and MPI). Compression (RLE, inflate) and GeoTIFF
    input/output are also implemented in house (m_geotiff_* is the example).
  - The verification scripts under test/ (shell, Python, gnuplot) are outside the computational
    core and outside this item.
  - External coupling adapters (bmi/ etc.) are likewise outside the computational core and outside
    this item. However, the default build of src/ (encflow / encflow_mpi / libencflow.a) must not
    depend on an adapter. Bundling a **specification file** for an adapter (one that contains only
    abstract interfaces and constants and no implementation code, e.g. CSDMS bmi.f90) is permitted
    provided its origin and licence are shown in NOTICE. Bundling implementation code is not (agreed
    in docs/bmi_plan.md §4).
- **Policy 11**: text matrices, namelists and CSV as the basis; binary only to the practical
  minimum of bil/GeoTIFF.
- **Policy 12**: an example of internal generation is the sea-to-domain mask of f_masktype=2 (it
  uses the knowledge, internal to the discretisation, of the "one-cell sea band"). Examples of
  pre-processing placed in utils or on the GIS side are lu2mask (§40) and the removal of
  f_rntype=2 (§41).
- **Policy 13**: the following five points are part of every piece of work that adds or changes a
  feature.
  - **State the sources**: write, wherever possible, the source of each model, governing equation
    and parameter (including default and recommended values). The origin of equations and
    formulations goes in the relevant § of developer.md or in the respective plan document; the
    sources of the coefficients a user chooses go in the relevant chapter of the users guide (its
    "References" section). Simplifications and conceptualisations original to this project that do
    not rest on the literature (the vertical abstraction of policy 5 is the typical case) are
    marked explicitly as "original".
  - **Verify against theoretical solutions**: behaviour for which an analytical solution, a
    conservation law or an exact solution exists is checked for being "correct" by an
    environment-independent verification script that judges pass/fail by itself
    (test/<case>/Check_*.py), separately from regression against the reference (which checks that
    "nothing has changed"). The visual confirmation at reference updates (§10) complements this and
    does not replace it. The cases that have a verification script are listed in test/README.en.md
    ("analytic" in the "Check" column).
  - **Automate consistency checks**: the agreement between "code and documentation", "master copy
    and translation" and "tests and references" is checked mechanically by CI rather than relying
    on human attention (ci.yml, nightly.yml and i18n.yml in .github/workflows/; what each checks is
    written at the top of the file). When a new kind of inconsistency actually occurs, do not only
    fix the instance but add a check so that the recurrence is blocked mechanically. Checks live
    outside the computational core (shell, Python standard library; outside the scope of policy 10)
    and no generation mechanism is built (§35.1).
  - **State the limits**: state what cannot be done as "cannot be done" (phenomena out of scope,
    structures and processes that cannot be represented). For what can be done, too, write the
    limits of accuracy (known biases; dependence on the grid, time step, orientation and settings;
    the range that has been verified and the range that has not) where users read the results --
    the relevant chapter and explanation page of the users guide, the README of each example and
    test. Being able to chain many processes approximately and easily (purposes 2 and 3, policy 4)
    also means being able to draw plausible-looking figures for combinations that have not been
    verified or outside the range of applicability. The more plausible a result looks, the more
    easily it is over-trusted, so limits are written not as a confession of weakness but as
    information for using the results correctly.
  - **Show unfavourable results too**: the README of each example and test shows, as results of the
    current code, not only the conditions that work but also where the results disagree with
    measurements or theory and where they get worse with the grid, time step, orientation or
    settings (written in the form "with X, Y happens" of §35.1). The quantities compared and the pass
    criteria are not chosen afterwards so that the results agree, and conditions are not selected so
    that only agreeing results are shown (no cherry-picking). Unfavourable results, like the limits,
    are information for using the results correctly.
  - **Where "wherever possible" draws the line**: for sources, analytical solutions and checks
    alike, the rule is not "do not implement because there is none" but "when there is none, say
    so". Neither the absence of a source nor what cannot be done is hidden. Retrofitting the existing
    modules proceeds step by step as items in docs/handoff.md.
- **Policy 14**: balance three purposes -- the general theory of numerical analysis, the
  implementation in ENCflow and the use of ENCflow. The role of each kind of document and how to
  write it are as follows (the details of the forms and how they were decided are in developer.md
  §195).
  - **Chapter pages** (each chapter of the users guide): put usage first. Write what can be set, how
    to choose, the defaults and examples, and link to the explanation pages for the reasons and the
    mechanisms.
  - **Explanation pages**: write the general theory, the implementation in ENCflow, the usage derived
    from them and the limits, in this order. The key points at the top follow the same order, so
    that readers who only want to know how to use ENCflow reach the answer quickly. Pages that list
    models (`*_models.md` and the like) repeat this order on a small scale within the section for
    each model.
  - **Sections on the general theory**: so that they can be read without knowing ENCflow, do not use
    names peculiar to ENCflow (`f_*` settings, ENC edges and the like); use standard terms and
    symbols. Listing ENCflow as one of the methods in a table that compares methods is fine. Claims
    rest on the literature or on estimates that do not depend on the method (marked as estimates,
    with their conditions); do not generalise beyond what has been checked. Measures of our own are
    marked as our own (policy 13).
  - **The README of each example and test** plays the part of a worked example in the textbook. It
    compares the computation with theory and measurements and shows unfavourable results too
    (policy 13). How the design was decided and the details of numerical experiments go in the
    developer records; the documents for users describe the current version.
  - Writing a textbook does not move the line drawn in purpose 3 (interpreting the results needs
    knowledge of the field). The explanations help readers understand; they do not make expert
    knowledge unnecessary.
  - Retrofitting the existing explanation pages proceeds as item 00cd of docs/handoff.md, when each
    page is next worked on.

## Exceptions to the policies

Implementations beyond the limits of policies 5 and 6, permitted only within the agreed uses and
conditions.

### Exceptions to policy 5

- **Non-hydrostatic correction** (agreed 2026-10-05; the authoritative design is
  docs/nonhydrostatic_plan.md and the record of the decision is §69): only for research uses in
  which dispersion is essential (soliton fission of tsunamis running up rivers, near-field wave
  generation by landslide tsunamis), a non-hydrostatic correction with one cell scalar (one layer;
  the vertical structure is abstracted to β = h²/4) may be superposed on the SWE. The default is the
  SWE; the conditions are zero additional memory, CPU and communication when not enabled, and
  bit-identical results with the existing references when disabled.
- **Vertical unsaturated flow (VZ) runoff** (agreed 2026-10-26; the authoritative design is
  docs/vz_plan.md and the record of the decision is §87): only for uses in which the response of
  vertical unsaturated infiltration itself is the object of study (the VZ runoff model of Tani
  (2023)), the one-dimensional Richards equation may be solved on a small number of **shared
  reference columns**. Conditions:
  - (1) no vertical grid is held per cell (the vertical state is number of columns × number of
    layers; the cell side holds only the zone number and the read-out weights of the soil depth)
  - (2) lateral subsurface flow is not solved, and the drainage of a zone is moved to explicitly
    specified outlets (the horizontal upper limit is unchanged)
  - (3) zero additional memory, CPU and communication when fn_vz is not specified, and
    bit-identical results with the existing references when disabled
- **Coastal wave field** (agreed 2026-10-27; the authoritative design is docs/wavefield_plan.md and
  the record of the decision is §90): only for uses in which coastal morphological change driven by
  waves and the interaction between waves and currents are the object of study, short-period waves
  may be solved on the same grid as the SWE as a phase-averaged **action balance with one
  representative frequency and directional bins**. Conditions:
  - (1) the phase is not resolved (phase-resolving short waves are out of scope; the dispersion of
    long waves is the task of the non-hydrostatic correction)
  - (2) there is no frequency dimension (one representative frequency; the state per cell is at
    most N_θ directional values plus one roller energy)
  - (3) no wind growth and no nonlinear wave–wave interactions (offshore waves are given at the
    boundary)
  - (4) the effects on the flow are limited to three paths -- a body force (radiation stress), mass
    transport (Stokes) and bottom friction -- and the effects on sediment to two paths, stirring
    and the transport velocity
  - (5) zero additional memory, CPU and communication when fn_wavefield is not specified, and
    bit-identical results with the existing references when disabled
- **Inertia of the salt water flowing along the bed** (agreed 2026-12-29; the authoritative design
  is docs/swi_plan.md and the record of the decision is §266): only for uses in which the movement
  of the salt water along the bed of the surface water is the object of study, such as the salt
  wedge in a river mouth, a local-inertia momentum equation with a discharge per cell edge as its
  state is allowed for the surface salt layer of the two-layer model of fresh and salt water
  (`fn_salt`). Conditions:
  - (1) the salt water is a single layer with a sharp interface, with no mixing, no entrainment and
    no continuous concentration
  - (2) it does not act back on the flow as a whole (SWE)
  - (3) the upper limit of the discharge (composite Froude number G² ≤ 1) is always applied, and no
    attempt is made to resolve internal bores or breaking internal waves
  - (4) zero additional memory, CPU and communication when fn_salt is not specified, and
    bit-identical results with the existing references when disabled

### Exceptions to policy 6

- **Mixed grain sizes** (agreed 2026-11-22; the authoritative design is
  docs/mixed_sediment_plan.md and the record of the decision is §84.19): only for uses in which the
  sorting of the bed material (armouring, sand passing over gravel, fining) governs the results to
  first order, bed load may be divided into a few grain-size classes and the bed gradation may be
  held in one exchange layer and one substrate layer (Hirano type). This revises, within this
  scope, the decision of 2026-10-18 (§84.10: general mixed-size sediment is not adopted).
  Conditions:
  - (1) no vertical stratigraphy (the substrate is a single uniformly mixed layer; the vertical
    abstraction of policy 5)
  - (2) the size-specific transport formulas and hiding functions are limited to formulas from the
    literature
  - (3) the suspended load keeps a single grain size (no suspended load per size class)
  - (4) sediment moved by processes other than bed load is either carried with its composition
    preserved, or the combination is stopped at initialisation
  - (5) zero additional memory, CPU and communication when not enabled, and bit-identical results
    with the existing references when disabled (no branch is added to the existing bed-load loops;
    a separate path is used)
  - Addition (agreed 2026-11-27; the record of the decision is §139): the flowing mass of a debris
    flow (f_debris) may hold fields only for carrying the class composition passively (a solid
    column per size class). The exchange with the bed does not select grain sizes (erosion and
    fluidisation keep the composition of the bed, deposition keeps the composition of the flow), and
    the constitutive laws (equilibrium concentration, resistance, exchange rates) keep a single
    representative grain size. Fines becoming part of the interstitial fluid and grain-size sorting
    inside the flow are not included. Condition (3) for the suspended load and condition (5) are
    unchanged (zero addition and bit-identical results unless the two are combined).
  - Addition (agreed 2026-11-28; the record of the decision is §143): erosion by the debris-flow
    laws may select grain sizes only through the judgement of the movable size classes by formulas
    from the literature (the flow depth, and the critical shear stress in the bed-load regime). The
    default does not select. Deposition and fluidisation do not select grain sizes. This revises,
    within this scope, the part of the addition of 2026-11-27 that erosion keeps the composition of
    the bed. The single representative grain size of the constitutive laws, and the exclusion of
    fines in the interstitial fluid and of sorting inside the flow, are unchanged.

## About this document

- Until 2026-11-22 this document was §0 of the developer records, developer.md. A citation
  "developer.md §0" or "§0 policy N" refers to policy N of this document.
- A section number written without a document name (§N) refers to a section of developer.md (its
  text is in docs/developer/NNN.md; the developer records are kept in Japanese only, developer.md
  §34.2).
- Revision record: established 2026-08-10. 2026-08-15 policy 12 added. 2026-08-26 the purpose of
  development stated explicitly. 2026-08-28 the treatment of external coupling adapters added to
  policy 10. Exceptions to policy 5 agreed on 2026-10-05, 10-26 and 10-27, and to policy 6 on
  2026-11-22 (additions on the scope of the combination with debris flow on 2026-11-27 and 11-28).
  2026-10-24 policy 13 added (stating the limits added on 2026-11-03). 2026-11-22
  separated from developer.md §0. 2026-11-28 structure reorganised (the main text narrowed to the
  purpose of development and the 13 policies; examples, the scope of application, development
  practice and exceptions moved to separate sections; the content of the policies unchanged).
  2026-11-29 showing unfavourable results in the examples too (no cherry-picking) added to
  policy 13. 2026-12-20 policy 14 (write the documents as explanations that hold outside ENCflow)
  added, and the main text of policies 13 and 14 narrowed to their gist, with the rest moved to the
  notes on the policies (the content of policy 13 unchanged). 2026-12-29 the inertia of the salt
  water flowing along the bed added to the exceptions to policy 5.
