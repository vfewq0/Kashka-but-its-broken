from pathlib import Path
import re

import torch

from transformers import AutoTokenizer, GPT2LMHeadModel

ROOT = Path(__file__).resolve().parent
BASE = ROOT / "model"


def prompt(history, message):
    return "".join(f"Человек: {q}\nКашка: {a}\n" for q, a in history[-4:]) + f"Человек: {message}\nКашка:"


def load():
    tok = AutoTokenizer.from_pretrained(BASE,local_files_only=True)
    model = GPT2LMHeadModel.from_pretrained(BASE,local_files_only=True,use_safetensors=True).eval()
    return tok, model


@torch.inference_mode()
def reply(tok, model, history, message, limit=40, benchmark=False, blocked=()):
    ids = tok.encode(prompt(history, message), add_special_tokens=False)[-192:]
    x = torch.tensor([ids], device=model.device)
    kwargs = dict(max_new_tokens=limit, pad_token_id=tok.pad_token_id, use_cache=True)
    if benchmark:
        kwargs.update(min_new_tokens=limit, do_sample=False)
    else:
        if blocked:
            kwargs["bad_words_ids"] = [tok.encode(" " + word, add_special_tokens=False) for word in blocked]
        kwargs.update(do_sample=True, temperature=0.85, top_p=0.92, repetition_penalty=1.12,
                      eos_token_id=[tok.eos_token_id, tok.encode("\n", add_special_tokens=False)[0]])
    output = model.generate(x, attention_mask=torch.ones_like(x), **kwargs)
    return tok.decode(output[0, len(ids):], skip_special_tokens=True).split("\n")[0].strip()


def canonical(text):
    return " ".join(re.findall(r"\w+", text.casefold().replace("ё", "е")))



