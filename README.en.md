# GB Mechanical Skills

**Trace a feature from a STEP solid to the inspection sheet.** A groove can have the right width and still lack a location. [Select C05 and C06 on the drawing](https://tksbg.github.io/GB-Mechanical-Skills/case/index.html#C05) to compare the two requirements. Then see [which operation makes the groove](https://tksbg.github.io/GB-Mechanical-Skills/case/stages.svg).

[Search the Chinese reference catalog](https://tksbg.github.io/GB-Mechanical-Skills/) · [Downloads](https://github.com/TKSBG/GB-Mechanical-Skills/releases/latest) · [中文](README.md)

[![Six operation states, from stock to first article](docs/states.png)](https://tksbg.github.io/GB-Mechanical-Skills/case/index.html)

## Install one portable skill

[Download mechanical-engineering-drawing.zip](https://github.com/TKSBG/GB-Mechanical-Skills/releases/latest/download/mechanical-engineering-drawing.zip) · [Spindle review](https://tksbg.github.io/GB-Mechanical-Skills/workbench/review.html) · [Guide sleeve](https://tksbg.github.io/GB-Mechanical-Skills/sleeve/review.html)

Extract the folder into your agent's skills directory or run it directly. No CAD installation, MCP server or sibling repositories are required. From the extracted folder in a Python 3.12 environment run

```sh
python -m pip install -r scripts/requirements.txt
python scripts/draw.py demo --out work/spindle
python scripts/draw.py verify work/spindle
python assets/shaft/make_step.py work/guide.step
python scripts/draw.py shaft work/guide.step --intent assets/shaft/intent.json --out work/guide
```

Open `review.html` in each output folder. The spindle links 20 balloons to 30 blank inspection rows. The sleeve has 11 editable dimensions from separate design inputs. The [shaft path](docs/shaft.md) supports one to eight coaxial stages and an optional straight through bore. Use `part` for unannotated projections of other solids. Inspect exported DXF, plot collisions and first article data separately. [19 worked examples](skills/mechanical-engineering-drawing/references/calculations.md) cover fits, stack-ups, GD&T and metrology.

## Run from the repository

In a Python 3.12 virtual environment, from the source directory run

```sh
python -m pip install ".[drawing]"
python -m gbmech demo --out out/spindle
python -m gbmech search 1182 --kind standard
```

Open `out/spindle/index.html`. Open CASCADE computes the projections and section. The demonstration associates 20 controlled characteristics with DXF handles, operations and 30 blank inspection positions. The DXF includes 13 editable dimensions. The Chinese first-article forms are printable. The reference PDF is a ZWCAD Mechanical plot. The new DXF uses generic CAD entities.

For another trusted, single-solid model run `python -m gbmech part model.step --out out/candidate`. This produces unannotated views and geometry-based process suggestions. Only the verified sample receives its design-specific annotations. Material, limits, datums, tooling and quality requirements need explicit engineering input. See the [projection notes](docs/projection.md), [route selection](docs/routes.md) and [process schema](docs/process.md). The process command validates a separate plan before generating cards.

## Install one skill or the collection

[Get the skills ZIP](https://tksbg.github.io/GB-Mechanical-Skills/files/skills.zip). Copy selected skill folders with their assets into your agent's skills directory. The instructions are in Chinese. The portable skill includes source code and examples. The other 13 topic folders can be installed separately.

[STEP to first article](skills/gb-mechanical-workflow/SKILL.md) · [Standards lookup](skills/gb-reference-search/SKILL.md) · [Engineering handbooks](skills/gb-handbook-guide/SKILL.md) · [Projection and sections](skills/gb-step-projection/SKILL.md) · [Dimension audit](skills/gb-dimension-audit/SKILL.md) · [Fits and GD&T](skills/gb-gps-tolerance/SKILL.md) · [Surface texture](skills/gb-surface-texture/SKILL.md) · [ZWCAD Mechanical](skills/gb-zwcad-review/SKILL.md) · [Process planning](skills/gb-machining-route/SKILL.md) · [Setups and stock](skills/gb-setup-allowance/SKILL.md) · [Shop coordinates](skills/gb-shop-coordinates/SKILL.md) · [First article inspection](skills/gb-first-article/SKILL.md) · [Blind drawing review](skills/gb-blind-read/SKILL.md)

The local catalog has 153 standards records and 12 handbook references, checked on 2026-12-23. It links to official records and publishers. Check the current edition before use. No full standards or licensed handbook tables are included. For optional read-only MCP search, install `python -m pip install ".[mcp]"` and start `python -m gbmech.mcp` over stdio. Tools are `gb_lookup` and `gb_topic`.

[Apache-2.0](LICENSE) · [Credits](NOTICE) · Educational examples only. No machine commands or manufacturing authorization.
