# Local Terminal Agents (CS682 Final Project)

Distill judge-filtered trajectories from cheap frontier models (GPT-5.6 Luna, DeepSeek-V4-Flash)
into Gemma 4 E2B (`unsloth/gemma-4-E2B-it`) with LoRA, so terminal agents can run on a laptop.

- `proposal/`: project proposal (LaTeX, course CVPR template). Build with `cd proposal && tectonic main.tex`.
- `CS682_2026_project_report_template/`: original course template.

Benchmark: [TerminalWorld](https://github.com/EuniAI/TerminalWorld). The Verified-200 split is held out for evaluation.

## Repository layout
- `data/`: all datasets and ground truth (`data/README.md`); `configs/`: model registry; `src/`: code (`src/README.md`);
  `tutorial/`: teaching notebooks; `kaggle/`: Kaggle GPU runs (`run.sh`, experiment notebooks, README); `docs/`: paper and progress notes; `results/` (gitignored): experiment folders; `video/`: explainer video.
