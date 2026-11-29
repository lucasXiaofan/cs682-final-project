# CS682 placebo set: 200 general-chat rows (no tool use)

Control for the Gemma 4 E2B distillation experiments: trained with the same QLoRA recipe and row count as the 200-row tool-use sets, it measures how many BFCL test items a LoRA update flips without learning tool use.

- Source: [databricks/databricks-dolly-15k](https://huggingface.co/datasets/databricks/databricks-dolly-15k), license **CC BY-SA 3.0** (this derived set is shared under the same license). Rows that mention code, functions, APIs or tools were removed; 200 picked with seed 0.
- `sft_call.jsonl`: user -> Dolly answer. `sft_think.jsonl`: the same plus a short thought (<= 60 words) written by DeepSeek V4.1 Flash.
- Format: `{id, type: "P", category: "placebo_chat", variant, messages, text}`, `text` = official Gemma 4 chat template, no leading `<bos>`. Train with `--types P`.
