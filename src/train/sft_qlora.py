"""QLoRA SFT of Gemma 4 E2B (Unsloth, 4-bit) on data/train/<set>/sft_{call,think}.jsonl. Standalone: runs on Kaggle (T4) or RunPod.

  pip install unsloth                       # + the same pins as kaggle/notebooks/gemma4_e2b_bfcl_v4_baseline.ipynb on Kaggle
  python sft_qlora.py --data sft_call.jsonl  --out lora_call  --max-len 8192
  python sft_qlora.py --data sft_think.jsonl --out lora_think --max-len 8192
  python sft_qlora.py --data sft_call.jsonl  --out lora_call  --pilot-steps 20     # VRAM pilot: longest rows first, report peak

Rows hold a ready `text` (official Gemma 4 chat template, no leading <bos>). Loss is on model turns only
(`train_on_responses_only`): system, user and tool-result messages are masked; every assistant step of a multi-step row trains.
Rows longer than --max-len are dropped (and counted), never truncated: a cut row would teach an unfinished call.
"""
import argparse, json, math, os, time


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="unsloth/gemma-4-E2B-it-unsloth-bnb-4bit")
    ap.add_argument("--max-len", type=int, default=8192)
    ap.add_argument("--epochs", type=float, default=2.0)
    ap.add_argument("--lr", type=float, default=1e-4)
    ap.add_argument("--rank", type=int, default=16)
    ap.add_argument("--batch", type=int, default=1)
    ap.add_argument("--grad-accum", type=int, default=8)
    ap.add_argument("--seed", type=int, default=3407, help="LoRA init + data order; 3407 = all runs before 2026-11-28")
    ap.add_argument("--types", default="ABCD", help="keep only these task types, e.g. AB for a 2048-token Kaggle run")
    ap.add_argument("--pilot-steps", type=int, default=0, help=">0: train this many steps on the LONGEST rows, print peak VRAM, exit")
    ap.add_argument("--gguf", default="", help="also export a merged GGUF, e.g. q4_k_m (for the Mac / Unsloth Studio harness)")
    a = ap.parse_args()

    from unsloth import FastModel, is_bf16_supported
    from unsloth.chat_templates import train_on_responses_only
    import torch
    from datasets import Dataset
    from trl import SFTConfig, SFTTrainer

    model, tok = FastModel.from_pretrained(a.model, max_seq_length=a.max_len, load_in_4bit=True, full_finetuning=False)
    model = FastModel.get_peft_model(model, finetune_vision_layers=False, finetune_language_layers=True,
                                     finetune_attention_modules=True, finetune_mlp_modules=True,
                                     r=a.rank, lora_alpha=a.rank, lora_dropout=0, bias="none", random_state=a.seed,
                                     use_gradient_checkpointing="unsloth")
    text_tok = getattr(tok, "tokenizer", tok)

    rows = [json.loads(l) for l in open(a.data)]
    rows = [r for r in rows if r["type"] in a.types]
    for r in rows: r["n_tok"] = len(text_tok(r["text"], add_special_tokens=True)["input_ids"])
    keep = [r for r in rows if r["n_tok"] <= a.max_len]
    dropped = len(rows) - len(keep)
    if a.pilot_steps: keep = sorted(keep, key=lambda r: -r["n_tok"])[: a.pilot_steps * a.batch * a.grad_accum]
    print(f"rows {len(rows)} kept {len(keep)} dropped(>{a.max_len} tok) {dropped}; tokens max {max(r['n_tok'] for r in keep)} "
          f"sum {sum(r['n_tok'] for r in keep)}; by type {dict((t, sum(r['type'] == t for r in keep)) for t in 'ABCD')}")
    ds = Dataset.from_list([{"text": r["text"]} for r in keep])

    steps_per_epoch = math.ceil(len(keep) / (a.batch * a.grad_accum))
    cfg = SFTConfig(dataset_text_field="text", max_length=a.max_len, per_device_train_batch_size=a.batch,
                    gradient_accumulation_steps=a.grad_accum, num_train_epochs=a.epochs if not a.pilot_steps else 1,
                    max_steps=a.pilot_steps or -1, learning_rate=a.lr, warmup_steps=max(1, int(0.05 * steps_per_epoch * a.epochs)),
                    lr_scheduler_type="cosine", optim="adamw_8bit", weight_decay=0.01, logging_steps=5, seed=a.seed, data_seed=a.seed,
                    fp16=not is_bf16_supported(), bf16=is_bf16_supported(), output_dir=a.out + "_ckpt", save_strategy="no",
                    report_to="none", dataset_num_proc=1, group_by_length=not a.pilot_steps)
    tr = SFTTrainer(model=model, tokenizer=tok, train_dataset=ds, args=cfg)
    tr = train_on_responses_only(tr, instruction_part="<|turn>user\n", response_part="<|turn>model\n")

    # sanity: the first row must have unmasked (trained) tokens, and they must start inside a model turn
    lab = tr.train_dataset[0]["labels"]; ids = tr.train_dataset[0]["input_ids"]
    trained = [i for i, l in zip(ids, lab) if l != -100]
    assert trained, "train_on_responses_only masked everything: check instruction/response parts"
    print("trained tokens in row 0:", len(trained), "| first:", repr(text_tok.decode(trained[:30])))

    torch.cuda.reset_peak_memory_stats(); t0 = time.time()
    stats = tr.train()
    peak = torch.cuda.max_memory_reserved() / 2**30
    info = {"rows": len(keep), "dropped_too_long": dropped, "max_len": a.max_len, "peak_vram_gb": round(peak, 2),
            "gpu": torch.cuda.get_device_name(0), "minutes": round((time.time() - t0) / 60, 1), "train_loss": stats.training_loss,
            "args": vars(a)}
    print(json.dumps(info, indent=1))
    os.makedirs(a.out, exist_ok=True); json.dump(info, open(os.path.join(a.out, "train_info.json"), "w"), indent=1)
    if a.pilot_steps: return
    model.save_pretrained(a.out); tok.save_pretrained(a.out)
    if a.gguf: model.save_pretrained_gguf(a.out + "_gguf", tok, quantization_method=a.gguf)


if __name__ == "__main__":
    main()
