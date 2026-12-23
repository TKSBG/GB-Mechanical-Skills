# GB Mechanical Skills

**Trace a feature from a STEP solid to the inspection sheet.** A groove can have the right width and still lack a location. [Select C05 and C06 on the drawing](https://tksbg.github.io/GB-Mechanical-Skills/case/index.html#C05) to compare the two requirements. Then see [which operation makes the groove](https://tksbg.github.io/GB-Mechanical-Skills/case/stages.svg).

[Search the Chinese reference catalog](https://tksbg.github.io/GB-Mechanical-Skills/) · [Downloads](https://github.com/TKSBG/GB-Mechanical-Skills/releases/latest) · [中文](README.md)

[![Six operation states, from stock to first article](docs/states.png)](https://tksbg.github.io/GB-Mechanical-Skills/case/index.html)

## Try it locally

In a Python 3.12 virtual environment, from the source directory run

```sh
python -m pip install ".[drawing]"
python -m gbmech demo --out out/spindle
python -m gbmech search 1182 --kind standard
```

Open `out/spindle/index.html`. Open CASCADE computes the projections and section. The demonstration associates 20 controlled characteristics with DXF handles, operations and 30 blank inspection positions. The DXF includes 13 editable dimensions. The Chinese first-article forms are printable. The reference PDF is a ZWCAD Mechanical plot. The new DXF uses generic CAD entities.

For another trusted, single-solid model run `python -m gbmech part model.step --out out/candidate`. This produces unannotated views and geometry-based process suggestions. Only the verified sample receives its design-specific annotations. Material, limits, datums, tooling and quality requirements need explicit engineering input. See the [projection notes](docs/projection.md), [route selection](docs/routes.md) and [process schema](docs/process.md). The process command validates a separate plan before generating cards.

## Install one skill or the collection

[Get the skills ZIP](https://tksbg.github.io/GB-Mechanical-Skills/files/skills.zip). Copy selected skill folders with their assets into your agent's skills directory. The instructions are in Chinese. Source and optional CAD dependencies are installed separately.

[STEP to first article](skills/gb-mechanical-workflow/SKILL.md) · [Standards lookup](skills/gb-reference-search/SKILL.md) · [Engineering handbooks](skills/gb-handbook-guide/SKILL.md) · [Projection and sections](skills/gb-step-projection/SKILL.md) · [Dimension audit](skills/gb-dimension-audit/SKILL.md) · [Fits and GD&T](skills/gb-gps-tolerance/SKILL.md) · [Surface texture](skills/gb-surface-texture/SKILL.md) · [ZWCAD Mechanical](skills/gb-zwcad-review/SKILL.md) · [Process planning](skills/gb-machining-route/SKILL.md) · [Setups and stock](skills/gb-setup-allowance/SKILL.md) · [Shop coordinates](skills/gb-shop-coordinates/SKILL.md) · [First article inspection](skills/gb-first-article/SKILL.md) · [Blind drawing review](skills/gb-blind-read/SKILL.md)

The local catalog has 153 standards records and 12 handbook references, checked on 2026-12-23. It links to official records and publishers. Check the current edition before use. No full standards or licensed handbook tables are included. For optional read-only MCP search, install `python -m pip install ".[mcp]"` and start `python -m gbmech.mcp` over stdio. Tools are `gb_lookup` and `gb_topic`.

[Apache-2.0](LICENSE) · [Credits](NOTICE) · Educational examples only. No machine commands or manufacturing authorization.
