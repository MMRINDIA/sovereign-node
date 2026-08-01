"""
finetune_overnight.py
Fine-tunes phi3:mini as SYB AI using LoRA (unsloth — fast + memory efficient).
Run AFTER prepare_finetune.py

Setup (one time):
  pip install unsloth datasets transformers trl peft accelerate bitsandbytes
"""

import os, json, sys
from pathlib import Path

TRAIN_FILE = Path(r"C:\Users\Monish\Downloads\sovereign-node\syb_training_data.jsonl")
OUTPUT_DIR = Path(r"C:\Users\Monish\Downloads\sovereign-node\syb_ai_model")
MODEL_NAME = "microsoft/Phi-3-mini-4k-instruct"

if not TRAIN_FILE.exists():
    print("Run prepare_finetune.py first!")
    sys.exit(1)

print("SYB AI Fine-tune — overnight run")
print("=" * 50)
print(f"Training data: {TRAIN_FILE}")
print(f"Output:        {OUTPUT_DIR}")
print()

try:
    from unsloth import FastLanguageModel
    from datasets import load_dataset
    from trl import SFTTrainer
    from transformers import TrainingArguments
    USE_UNSLOTH = True
    print("Using unsloth (fast)")
except ImportError:
    USE_UNSLOTH = False
    print("unsloth not found — using standard HuggingFace")

if USE_UNSLOTH:
    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=MODEL_NAME,
        max_seq_length=2048,
        dtype=None,
        load_in_4bit=True,
    )

    model = FastLanguageModel.get_peft_model(
        model,
        r=16,
        target_modules=["q_proj","k_proj","v_proj","o_proj","gate_proj","up_proj","down_proj"],
        lora_alpha=16,
        lora_dropout=0,
        bias="none",
        use_gradient_checkpointing="unsloth",
        random_state=42,
    )

    dataset = load_dataset("json", data_files=str(TRAIN_FILE), split="train")

    def format(example):
        return {"text": f"### Instruction:\n{example['instruction']}\n\n### Response:\n{example['output']}<|end|>"}

    dataset = dataset.map(format)

    trainer = SFTTrainer(
        model=model,
        tokenizer=tokenizer,
        train_dataset=dataset,
        dataset_text_field="text",
        max_seq_length=2048,
        args=TrainingArguments(
            output_dir=str(OUTPUT_DIR),
            num_train_epochs=2,
            per_device_train_batch_size=2,
            gradient_accumulation_steps=4,
            learning_rate=2e-4,
            warmup_steps=100,
            logging_steps=50,
            save_steps=500,
            fp16=False,
            bf16=False,
            optim="adamw_8bit",
            report_to="none",
        ),
    )

    print("Starting training... (runs overnight)")
    trainer.train()

    model.save_pretrained(str(OUTPUT_DIR))
    tokenizer.save_pretrained(str(OUTPUT_DIR))

    print("\nTraining complete!")
    print(f"Model saved: {OUTPUT_DIR}")
    print("\nNext: convert to GGUF and load into Ollama")
    print("Run: python convert_to_ollama.py")

else:
    print("\nInstall unsloth first:")
    print("pip install unsloth datasets transformers trl peft accelerate bitsandbytes")
    print("\nFor CPU-only (slow but works):")
    print("pip install transformers datasets trl peft accelerate")
