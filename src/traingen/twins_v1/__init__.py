"""Training twins v1 (written by Claude Code, 2026-11-29) under docs/methodology/02_training_data.md:
parents only from train_source (data/eval/assignment_v1.json); each twin keeps the parent's failure mechanism AND its
difficulty (number of tools, schema length, wording style and noise), with a new domain, names and values.
Types: A/B single-turn (single.py), C multi-turn on src/traingen/envs (multiturn.py), D memory personas (memory.py).
Run: TWINS_SET=v1 uv run python -m src.traingen.twins export|run."""
