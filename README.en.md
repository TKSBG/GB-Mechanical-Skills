# GB Mechanical Skills · STEP to drawings, process plans and inspection

Created and maintained by [TKSBG](https://github.com/TKSBG) · [Repository](https://github.com/TKSBG/GB-Mechanical-Skills) · [Citation](CITATION.cff) · [Credits](AUTHORS.md)

**153 standards** (146 GB/T national standards and 7 JB/T machinery industry standards) · **4 handbooks** (12 volumes)

[Browse 165 reference records across 15 topics](catalog/README.md). The catalog includes review guidance and links to official records and publishers. Full texts and proprietary tables are excluded.

One portable Skill takes an engineering agent from a STEP solid to a drawing, process plan and first article records. **Run locally without a CAD session or MCP server.**

- **Draw** the [guide sleeve](https://tksbg.github.io/GB-Mechanical-Skills/sleeve/review.html) with 11 editable dimensions from a STEP model and a design brief. Remove the groove location and the dimension plan fails even with the width intact.
- **Check GD&T** with [two support pads that each vary by 0.01 mm yet exceed a shared 0.02 mm tolerance](docs/tolerance-walkthrough.md#english). Compare separate and common zones on the same measurements.
- **Review** a drawing that [still reads 35 mm after both extension lines move](https://tksbg.github.io/GB-Mechanical-Skills/lab.html?lang=en#location). Find the shifted origins or [catch a roughness symbol pointing to the wrong surface](docs/surface-review.md#surface-callout-readback).
- **Trace** [35 ±0.05 on the spindle](https://tksbg.github.io/GB-Mechanical-Skills/case/index.html#C05) to grooving at OP40 and final inspection at OP50. The example covers **6 operations, 20 balloons and 30 inspection points**.

[**Download the portable Skill**](https://github.com/TKSBG/GB-Mechanical-Skills/releases/latest/download/mechanical-engineering-drawing.zip) · [Six interactive experiments](https://tksbg.github.io/GB-Mechanical-Skills/lab.html?lang=en) · [19 worked calculations](skills/mechanical-engineering-drawing/references/calculations.md) · [13 topic Skills](#install-individual-topics-and-search-locally) · [中文](README.md)

[![A hollow stepped spindle and an excerpt from its reconstructed engineering drawing](docs/spindle-step-to-drawing.png)](https://tksbg.github.io/GB-Mechanical-Skills/workbench/review.html)

[Spin the model](https://tksbg.github.io/DimSift/?lang=en#spindle/model) → [Explore the section drawing](https://tksbg.github.io/GB-Mechanical-Skills/case/index.html#C05) → [Download the DXF](https://tksbg.github.io/GB-Mechanical-Skills/workbench/drawing.dxf) → [Browse the drawing package](https://tksbg.github.io/GB-Mechanical-Skills/workbench/review.html)

**What can it actually draw?** Rebuild the complete DS-002 teaching package, dimension a supported shaft or sleeve from a matching design brief, or project another single solid for review. The last path leaves dimensions open until you supply the engineering requirements.

## What the Skill adds to a CAD connection

A CAD connector exposes operations. A geometric projection shows edges. A drawing also has to tell two people, working independently, which face to machine and where to measure from.

| What you can already do | What can still go wrong | How this project checks it |
|---|---|---|
| Project a solid onto a sheet | A section misses edges behind the cutting plane | Compute the plane intersection and a separate hidden-line projection of the retained solid. |
| Draw a groove and dimension its width | The groove can still slide along the shaft | Check whether independent dimensions connect the groove walls to the end faces. |
| Insert a symbol or a leader | A correct Ra value lands on the groove floor instead of the journal | Trace the tip to the intended contour span in the fixed example. Review the actual native object separately. |
| Export a clean PDF | A common tolerance zone was interpreted as two independent zones | Compare feature intent and datum order, then rerun the same samples under both interpretations. |
| Print an inspection form | One general texture callout covers eleven surfaces | Link each surface to a separate measurement row and check the returned evidence. |

### Why ZWCAD Mechanical commands matter

In a native drawing, a cutting plane has a direction and a linked label. A detail view needs a source boundary, a scale and a corresponding view. A radius dimension should refer to the intended arc. Finding a command name is only the first step. A connector also needs to handle picks, selections, options, follow-up prompts and sometimes a dialog.

In one tested configuration, `zwcad-mcp 1.5.3` exposed mechanical frame and symbol operations. Its tool list lacked dedicated cutting-plane, detail-view and wavy-break tools. A cutting-plane trial also showed how object snapping could shift a cut even when both linked objects existed. The [native command guide](https://github.com/TKSBG/zwcad-mechanical-mcp/blob/main/docs/native-commands.md#english) documents the evidence and the checks for `ZWMSECTIONLINE`, `ZWMDETAIL`, `ZWMRADIUSDIM`, `ZWMNOTE`, `ZWMSURFSYM` and `ZWMFCFRAME`. Availability varies by installation.

| DS-002/B representation | Evidence available |
|---|---|
| [ZWCAD Mechanical reference plot](examples/spindle/after.pdf) | The recorded native reopen and DXF review found **10 dimension entities**, four surface symbols, three feature control frames, one datum identifier, ten notes and a linked cutting-plane label. The public PDF supports visual comparison. The source DWG and native DXF remain unpublished. |
| [Reconstructed drawing](https://tksbg.github.io/GB-Mechanical-Skills/workbench/drawing.dxf) | The portable tool creates **13 editable DXF dimensions** using standard entities. The reconstruction has its own handles, view coordinates and presentation. Compare the feature, reference face and measured span across versions. |

This package writes DXF, SVG and vector PDF. Creating and reopening native DWG objects requires the appropriate CAD environment. The separate public ZWCAD MCP reads selected exports.

## Try six mistakes in your browser

Each experiment has two states. Switch between them to see what changes and which numbers stay the same. The diagrams recalculate locally with fixed teaching inputs. For file-based checks, follow the linked code and examples below.

| Experiment | What to watch |
|---|---|
| [01 · Groove location](https://tksbg.github.io/GB-Mechanical-Skills/lab.html?lang=en#location) | Translate both origins by 1 mm. The difference remains 35 mm. |
| [02 · View layout](https://tksbg.github.io/GB-Mechanical-Skills/lab.html?lang=en#layout) | Two outlines have 44 mm to spare, yet their annotation envelopes overlap by 8 mm. |
| [03 · Leader direction](https://tksbg.github.io/GB-Mechanical-Skills/lab.html?lang=en#leader) | Keep the arrow tip fixed and reverse the approach relative to the material. |
| [04 · Surface texture](https://tksbg.github.io/GB-Mechanical-Skills/lab.html?lang=en#surface) | Keep Ra 1.6 and move its text across the long bar. |
| [05 · GD&T](https://tksbg.github.io/GB-Mechanical-Skills/lab.html?lang=en#zone) | Each pad spans 0.010 mm. Together they need 0.030 mm against a 0.020 mm limit. |
| [06 · First article](https://tksbg.github.io/GB-Mechanical-Skills/lab.html?lang=en#inspection) | A reading of 35.048 mm with expanded uncertainty 0.004 mm reaches 35.052 mm, beyond the 35.050 mm upper limit. |

## Run the complete example

Extract [mechanical-engineering-drawing.zip](https://github.com/TKSBG/GB-Mechanical-Skills/releases/latest/download/mechanical-engineering-drawing.zip). For agent use, copy its entire folder into your skills directory, for example `~/.codex/skills/`, and open a new session. For direct use, start a Python 3.12 virtual environment in the extracted folder containing `SKILL.md`. From a clone, that folder is [skills/mechanical-engineering-drawing](skills/mechanical-engineering-drawing/SKILL.md).

```sh
python -m pip install -r scripts/requirements.txt
python scripts/draw.py demo --out work/spindle
python scripts/draw.py verify work/spindle
```

Open `work/spindle/review.html`. Use a fresh output directory for each run. `verify` compares the file inventory and SHA-256 hashes against the generated manifest. It detects later edits, additions and deletions. It cannot establish design approval.

**Try this with an agent**

> Use $mechanical-engineering-drawing to review my STEP and drawing revision. Identify every groove's width, depth and locating face. Show the controlled feature and datum order for each tolerance. Keep proposed values separate from approved requirements. Deliver a clean part drawing, a separate inspection copy and a list of unresolved manufacturing questions.

## Follow one requirement all the way to measurement

[![Six operation states, ballooned drawing and traceable first-article records for the teaching spindle](docs/trace-en.png)](https://tksbg.github.io/GB-Mechanical-Skills/workbench/balloons.pdf)

1. **Locate the groove.** [C05](https://tksbg.github.io/GB-Mechanical-Skills/case/index.html#C05) gives 35 ±0.05 mm from the right end face to the right wall. [C06](https://tksbg.github.io/GB-Mechanical-Skills/case/index.html#C06) gives 7 ±0.05 mm between walls. With zero at the right face and positive travel to the right, the walls are at −35 and −42 mm. The left wall is a derived location. A requirement for a direct dimension still needs separate evidence.
2. **Recalculate the remaining land.** The distance from the flange's right face to the groove's left wall is `206 − 86 − 24 − 7 − 35 = 54 mm`. Independent worst-case limits give 53.70–54.30 mm. Inspect `chain.json` or [change the tolerance inputs](https://tksbg.github.io/DimSift/tolerance.html#spindle).
3. **Plan the work.** [OP30 leaves the material in place](https://tksbg.github.io/GB-Mechanical-Skills/case/stages.svg). OP40 locates from the right face and cuts the groove. OP50 checks the result. The [process cards](https://tksbg.github.io/GB-Mechanical-Skills/case/process.html) separate product requirements from setup coordinates, stock assumptions and inspection methods.
4. **Trace the inspection copy.** [Twenty balloons](https://tksbg.github.io/GB-Mechanical-Skills/workbench/balloons.pdf) map to [30 blank first-article rows](https://tksbg.github.io/GB-Mechanical-Skills/workbench/first-article.csv). The general Ra 3.2 µm requirement C14 expands to 11 surfaces, including the groove floor at C14.09. The [overlay](docs/balloons.md) checks coverage and estimated clearances for this exact sheet. Its 0.8 mm clearance threshold is a project setting.
5. **Read the drawing independently.** A [reader given the reference PDF alone](docs/review.md) recovered the six axial intervals and flagged an unspecified probe clearance near the bore ends. The `blind` command prepares a PDF and neutral assignment. A separate reader still has to complete the review before seeing the design inputs.

## Bring your own part

The second example is a [five-stage guide sleeve](https://tksbg.github.io/GB-Mechanical-Skills/sleeve/review.html). Its [STEP generator](examples/shaft/make_step.py) and [11 design requirements](examples/shaft/intent.json) are independent. Run both paths on the same solid to see exactly what geometry supplies and what the design brief adds.

```sh
python assets/shaft/make_step.py work/guide.step
python scripts/draw.py part work/guide.step --out work/projection
python scripts/draw.py shaft work/guide.step --intent assets/shaft/intent.json --out work/guide
python scripts/draw.py compare scripts/gbmech/sample/spindle.step work/guide.step
```

| Path | Inputs and results |
|---|---|
| `part` | A trusted single STEP or STP solid. Proposes front, left, top and central section views, an unannotated A3 drawing and a candidate machining route. |
| `shaft` | A matching intent JSON and one to eight full coaxial cylindrical stages with square shoulders, optional rectangular ring grooves and an optional straight through bore. Select ±X, ±Y or ±Z. A solid shaft gets an exterior view, a hollow sleeve an axial section. The tool selects an A3 scale, writes dimensions and reopens the DXF. |
| `compare` | Reports differences in file hashes, bounds, size, volume and cylindrical faces. Align the coordinate systems first. Equal descriptors cannot prove shape identity. |
| `demo` | A pinned DS-002/B teaching model, drawing record and explicit process plan. Its annotations, operation illustrations and balloon positions depend on those inputs. |

**Try removing L04 from a copy of the sleeve intent.** L05 still gives the 6 mm groove width. L04 locates its right wall 38 mm from the end. The [shaft checker](docs/shaft.md) requires N independent lengths to connect N+1 stations without a cycle. It then propagates signed limits along the unique path between adjacent stations. For the intact sleeve the 64 mm land spans 63.72–64.28 mm.

Fillets, chamfers, tapers, keyways, offset holes and stepped bores need other dimensioning methods. Preserve their geometry and use `part` or a dedicated CAD workflow. Establish material, functional tolerances, texture and inspection access separately.

## How the drawing checks work

### Section edges and view planning

[Open CASCADE reads and validates the solid](docs/projection.md). For DS-002/B the station coordinate is `s = 206 − Z`. Section B–B cuts at X = 0 and retains X ≤ 0. The 28 section segments bound the material for hatching. A separate hidden-line calculation returns 26 visible projected segments from the retained half. A cutting-plane intersection alone can miss edges behind the cut.

The [DimSift layout and section experiment](https://github.com/TKSBG/DimSift/blob/main/docs/view-planning.md#layout-and-section-review) shows exactly that failure on a connecting link. Two missing counterbore-floor spans measure 36 and 24 mm. Its detail experiment also shows why a 2∶1 detail fits while 5∶1 exceeds the allocated width by 8 mm.

```sh
python scripts/plan_views.py assets/preflight/proposals.json
python scripts/section_hlr.py scripts/gbmech/sample/spindle.step --origin 0 0 0 --normal 1 0 0 --right 0 0 -1 --out work/cut.json
```

The planner compares supplied layouts using projected alignment, reserved title-block space, annotation envelopes, feature coverage, duplicate or missing independent dimensions, detail sources and scale labels. Check the actual detail boundary, cutting direction, centre lines, break curves and legibility on the print. A source field alone cannot prove that a circle surrounds the correct arc.

### DXF entities, printed ink and independent reading

```sh
python scripts/draw.py audit-dxf work/guide/drawing.dxf --projection work/guide/projection.json --out work/reread
python scripts/draw.py inspect work/guide/drawing.pdf --out work/ink
python scripts/draw.py blind work/guide/drawing.pdf --out work/reader
```

- [DXF readback](docs/dxf-review.md) checks definition points, measured span times `DIMLFAC`, the dimension text template and rendered block text. For C05, the reconstructed 1∶1 sheet uses X = 240 and 275. A 1 mm shift of both origins preserves the span and breaks the point check. Other DXFs need a trusted requirements list to establish coverage. Nested blocks, proprietary objects and paper-space viewports require separate review.
- [PDF inspection](skills/mechanical-engineering-drawing/scripts/dimsift/engine.py) compares candidate vector strokes and text boxes, then examines rendered ink to distinguish actual overlap from a line passing through whitespace. Review warnings and candidates at print scale. The generated vector PDF comes from the same SVG layout. Inspect the final CAD plot separately if it will be issued.
- For blind review, share only the checked PDF, assignment and blank readback form with a fresh reader. Check hidden layers, metadata and comments first. Keep the original requirements separate until the reader records their interpretation.

### A surface symbol on the wrong face

Move the right journal's Ra 1.6 symbol 12 mm left and 3 mm down. The tip still touches a heavy line. It now points at the groove floor. The [surface checker](docs/surface-review.md#surface-callout-readback) checks the intended span, tip, long leg, bar, text anchor and value. It treats the general callout above the lower-right title block separately.

Run this **from the repository root** after installing the portable requirements. The challenge script is in the repository and uses a fresh DS-002/B reconstruction.

```sh
python skills/mechanical-engineering-drawing/scripts/draw.py demo --out work/surface
python examples/surface_review.py work/surface/drawing.svg --challenge
```

Expected output includes `Detected 6/6 in-memory edits`. The [six tests](examples/surface_review.py) depend on this sheet's coordinates, grouping and scale. They leave the drawing unchanged.

## Design tolerances against a function

[Work through the numbers](docs/tolerance-walkthrough.md#english) or run any of the [19 calculation examples](skills/mechanical-engineering-drawing/references/calculations.md) from the **portable folder**. The calculations use only the Python standard library.

```sh
python scripts/draw.py calc assets/advanced/datum_designer.json
python scripts/draw.py calc assets/advanced/gdt_designer.json
python scripts/draw.py calc assets/tolerance/parallelism.json
python scripts/draw.py calc assets/advanced/tolerance_optimizer.json
```

| Engineering question | Method and example |
|---|---|
| Does the datum scheme constrain the part? | Point-normal contact rows add 3, 2 and 1 independent constraints. Full rank still leaves contact stability and datum precedence to verify. |
| Does a hole axis stay inside Ø0.060? | In the fixed datum frame, twice the largest sampled radial offset is 0.064622. The exit section exceeds the cylindrical zone. Check the controlled feature, diameter symbol, theoretical position and datum order independently. |
| Can two pads support one cover? | Evaluate both sets of heights in the same frame. Separate bands each span 0.010. A common band must span 0.030. Flatness allows the bounding planes to rotate. |
| Will the fit work across all stations? | Convert diametral clearance to radial clearance, subtract position and other losses, then test a shared rigid pose. Only two of four sample fit pairs meet the stated budget. |
| Which tolerances should change? | Calculate worst-case chains and constrained counterexamples. Allocate deviations on a manufacturing grid or rank discrete choices. Three of nine combinations meet both example chains. Cost scores come from the input. |
| Can the measurements support a decision? | Check uncertainty intervals, missing evidence and sample capability assumptions. The sensitivity tool uses existing simulation results to distinguish single-variable from coupled changes. It runs no solver. |

The [ten basic examples](skills/mechanical-engineering-drawing/assets/tolerance) cover fit, stack, allocation, a constrained witness, datum rank, position, parallelism, flatness, measurement and capability. The [nine additional studies](skills/mechanical-engineering-drawing/assets/advanced) cover fit selection, assembly variation, datum and GD&T design, multiple chains, allocation, cost ranking, process capability and simulation sensitivity. Numerical screening assumes independently established inputs. It cannot infer design limits from nominal STEP geometry.

## Process planning and first-article checks

The [route classifier](docs/routes.md) uses full cylindrical faces, distinct axes and envelope dimensions to suggest turning, additional operations for offset holes, plate machining or manual decomposition. A process engineer supplies the [versioned plan](docs/process.md), material state, workholding, stock, access, allowances and inspection methods. The process checks connect the model, reference plot and requirements to operations and inspection rows.

```sh
python scripts/setup.py assets/preflight/setup.json
python scripts/allowance.py assets/preflight/allowance-pass.csv
python scripts/allowance.py assets/preflight/allowance-fail.csv
```

Setup checks test orthogonality, reject a mirror presented as a rigid setup and transform witness points both ways. The first four must be noncoplanar. The second allowance file deliberately fails. For an outside diameter, minimum radial stock is half the difference between minimum incoming and maximum finished diameter, less the radial setup loss.

```sh
python scripts/draw.py process scripts/gbmech/sample/plan.json --out work/cards
python scripts/draw.py prepare work/cards/process-review.json --out work/form
python scripts/draw.py check work/cards/process-review.json work/form/first-article.csv --out work/empty
```

The last command deliberately returns **1** with 30 pending records. Fill a copy of `first-article.csv` and repeat `check` with that file and a new output directory. The [first-article checker](docs/first-article.md) preserves revision, row order and fixed requirements, separates measured from simulated data and reports `within`, `outside`, `uncertain` or `pending`. Use a decision rule appropriate to the actual measurement method.

A successful `demo`, `part`, `shaft` or `calc` run means the calculation completed. Read the warnings, unresolved items and `release: false` flags. An `inspect` exit code of 3 indicates limited scan coverage. No command operates a machine or authorizes manufacture.

## Install individual topics and search locally

[All 14 skill folders](https://tksbg.github.io/GB-Mechanical-Skills/files/skills.zip) · [Portable Skill](skills/mechanical-engineering-drawing/SKILL.md) · [Reference catalog](https://tksbg.github.io/GB-Mechanical-Skills/) · [Release files](https://github.com/TKSBG/GB-Mechanical-Skills/releases/latest)

Keep each folder and its assets together. The Skill instructions, most drawing labels and the shop forms are in Chinese. Choose any of the 13 focused topics independently.

| Task | Skills |
|---|---|
| Scope and references | [STEP to first article](skills/gb-mechanical-workflow/SKILL.md) · [Standards lookup](skills/gb-reference-search/SKILL.md) · [Handbooks](skills/gb-handbook-guide/SKILL.md) |
| Drawing | [Views and sections](skills/gb-step-projection/SKILL.md) · [Dimension audit](skills/gb-dimension-audit/SKILL.md) · [Fits and GD&T](skills/gb-gps-tolerance/SKILL.md) · [Surface texture](skills/gb-surface-texture/SKILL.md) · [ZWCAD Mechanical](skills/gb-zwcad-review/SKILL.md) |
| Shop and inspection | [Process planning](skills/gb-machining-route/SKILL.md) · [Setup and stock](skills/gb-setup-allowance/SKILL.md) · [Shop coordinates](skills/gb-shop-coordinates/SKILL.md) · [First article](skills/gb-first-article/SKILL.md) · [Blind review](skills/gb-blind-read/SKILL.md) |

```sh
python scripts/draw.py search 1182 --kind standard
python scripts/draw.py search 成大先 --kind handbook
python scripts/draw.py search 公差 --kind skill --json
```

The [2026-12-23 catalog snapshot](catalog/README.md) includes 146 GB/T and 7 JB/T records plus 12 handbook volumes or titles. Add `--date YYYY-MM-DD` to check date hints. Confirm the applicable edition, scope and replacements with official sources. The index includes bibliographic details and links. Standards texts and licensed handbook tables are excluded.

<details>
<summary>Repository CLI, optional search MCP and tests</summary>

Run these commands from the repository root in a Python 3.12 environment.

```sh
python -m pip install ".[drawing]"
python -m gbmech demo --out out/spindle
python -m gbmech search 1182 --kind standard
python -m unittest discover -s tests -v
```

The repository CLI opens the core example at `out/spindle/index.html`. It also exposes `part`, `shaft`, `audit-dxf` and `process`. Use the portable `scripts/draw.py demo` above for the extended `review.html` with plot checks, balloons and the first-article worksheet. Optional tests skip when dependencies are missing.

For local read-only search, install `python -m pip install ".[mcp]"` and run `python -m gbmech.mcp` over stdio. The tools `gb_lookup` and `gb_topic` query the offline index. They do not access CAD sessions.

</details>

[Apache-2.0](LICENSE) · [Credits](NOTICE) · [DimSift](https://github.com/TKSBG/DimSift) · [ZWCAD Mechanical MCP](https://github.com/TKSBG/zwcad-mechanical-mcp)
