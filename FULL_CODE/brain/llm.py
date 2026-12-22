"""Optional on-laptop LLM (Qwen2.5-0.5B-Instruct q4_k_m via llama-cpp-python, CPU only).

It WRITES the chat reply (warm Hinglish / English) from the retrieved protocol text only. The reply is shown only if
conversation.verify_reply passes (no new numbers, key number kept, no junk/loops); otherwise the template reply is used.
It never decides danger or scope.
"""
from __future__ import annotations

from pathlib import Path

from conversation import clean_reply, llm_messages, verify_reply

ROOT = Path(__file__).resolve().parents[2]
GGUF = ROOT / "models" / "Qwen__Qwen2.5-0.5B-Instruct-GGUF" / "qwen2.5-0.5b-instruct-q4_k_m.gguf"


class LocalLLM:
    def __init__(self, chat_cfg: dict, path: Path | str = GGUF, n_ctx: int = 1536, n_threads: int | None = None):
        from llama_cpp import Llama
        self.chat_cfg = chat_cfg
        self.llm = Llama(model_path=str(path), n_ctx=n_ctx, n_threads=n_threads, verbose=False)
        self.path = Path(path)

    def reply(self, res: dict, max_tokens: int = 150) -> str | None:
        hist = [(res["prev_question"], res["prev_answer"])] if res.get("prev_question") else []
        system, user = llm_messages(self.chat_cfg, res["question"], hist, res["protocol"], res["lang"])
        out = self.llm.create_chat_completion(
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            max_tokens=max_tokens, temperature=0.2, repeat_penalty=1.15)
        text = clean_reply((out["choices"][0]["message"]["content"] or ""))
        ok = verify_reply(text, res["allowed_text"], res["question"], set(res["key_numbers"]), res["cited_section_ids"],
                          self.chat_cfg["llm"], res["lang"])
        return text if ok else None
