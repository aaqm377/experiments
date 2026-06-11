# Plotting Conventions

This document should capture the rules that make plots consistent across runs.

## What Belongs Here

- Figure naming conventions.
- Plot ordering rules.
- Color and gradient rules.
- Shared axis or label behavior.
- Conditions for generating optional figures.

## Current Direction

- Use configuration to control plot type where practical.
- Keep plot logic modular so new graph types are easy to add.
- Make plot outputs easy to compare across experiment folders.
- Choose condition order from YAML.
- Keep controls visually distinct, often with neutral or gray styling.
- Include individual data points on summary plots when that helps interpretation.
- Use slight x-offsets for replicate jitter when a plot needs to show overlapping points.

## Figure Families

- Bar graphs.
- Line graphs.
- MIC-style figures.
- CFU-style figures.
- Any future graph type should follow the same configuration-driven pattern.
