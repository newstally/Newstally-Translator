"""Lazy-loading, CPU/GPU-aware IndicTrans2 inference engine."""

from __future__ import annotations

import os
from typing import Any

from .chunking import chunk_text
from .languages import normalize_language
from .routing import ModelSpec, select_model


class IndicTrans2Engine:
    """Load one immutable, officially published distilled model per process."""

    def __init__(self, batch_size: int = 4, max_chunk_chars: int = 420) -> None:
        if batch_size < 1:
            raise ValueError("batch_size must be at least 1")
        self.batch_size = batch_size
        self.max_chunk_chars = max_chunk_chars
        self._loaded: dict[str, tuple[Any, Any, Any, str, Any]] = {}

    def _load(self, spec: ModelSpec) -> tuple[Any, Any, Any, str, Any]:
        if spec.key in self._loaded:
            return self._loaded[spec.key]

        try:
            import torch
            from IndicTransToolkit import IndicProcessor
            from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
        except ImportError as exc:
            raise RuntimeError(
                "Inference dependencies are missing. Install with: "
                "pip install -r requirements-inference-cpu.txt"
            ) from exc

        token = os.getenv("HF_TOKEN") or None
        device = "cuda" if torch.cuda.is_available() else "cpu"
        tokenizer = AutoTokenizer.from_pretrained(
            spec.repo_id,
            revision=spec.revision,
            trust_remote_code=True,
            token=token,
        )
        model = AutoModelForSeq2SeqLM.from_pretrained(
            spec.repo_id,
            revision=spec.revision,
            trust_remote_code=True,
            token=token,
            torch_dtype=torch.float32,
        )
        model.to(device)
        model.eval()
        processor = IndicProcessor(inference=True)
        loaded = (torch, tokenizer, model, device, processor)
        self._loaded[spec.key] = loaded
        return loaded

    @staticmethod
    def _split_overlong_chunk(chunk: str) -> list[str]:
        """Split again when tokenizer length exceeds the model's 256-token input."""
        if len(chunk) <= 40:
            raise ValueError(
                "A text segment exceeds IndicTrans2's 256-token input limit even "
                "after conservative chunking. Review this segment manually."
            )
        smaller = chunk_text(chunk, max_chars=max(40, len(chunk) // 2))
        if len(smaller) > 1:
            return smaller
        midpoint = len(chunk) // 2
        split_at = chunk.rfind(" ", 0, midpoint)
        if split_at <= 0:
            split_at = chunk.find(" ", midpoint)
        if split_at <= 0:
            split_at = midpoint
        left, right = chunk[:split_at].strip(), chunk[split_at:].strip()
        if not left or not right:
            raise ValueError("Unable to split a tokenizer-overflow segment safely.")
        return [left, right]

    def _translate_chunks(
        self,
        chunks: list[str],
        source: str,
        target: str,
        torch: Any,
        tokenizer: Any,
        model: Any,
        device: str,
        processor: Any,
    ) -> list[str]:
        translated: list[str] = []
        for offset in range(0, len(chunks), self.batch_size):
            sentences = chunks[offset : offset + self.batch_size]
            prepared = processor.preprocess_batch(
                sentences, src_lang=source, tgt_lang=target, visualize=False
            )
            tokenized = tokenizer(
                prepared, padding="longest", truncation=False, return_tensors="pt"
            )
            token_lengths = tokenized["attention_mask"].sum(dim=1).tolist()
            if any(length > 256 for length in token_lengths):
                expanded: list[str] = []
                for sentence, token_length in zip(sentences, token_lengths):
                    if token_length > 256:
                        expanded.extend(self._split_overlong_chunk(sentence))
                    else:
                        expanded.append(sentence)
                translated.extend(
                    self._translate_chunks(
                        expanded, source, target, torch, tokenizer, model, device, processor
                    )
                )
                continue

            tokenized = tokenized.to(device)
            with torch.inference_mode():
                generated = model.generate(
                    **tokenized, num_beams=4, num_return_sequences=1, max_length=256
                )
            decoded = tokenizer.batch_decode(
                generated, skip_special_tokens=True, clean_up_tokenization_spaces=True
            )
            translated.extend(processor.postprocess_batch(decoded, lang=target))
        return translated

    def translate(self, text: str, source_language: str, target_language: str) -> str:
        """Translate text, keeping chunk order and blank input stable."""
        if not isinstance(text, str):
            raise TypeError("text must be a string")
        if not text.strip():
            return ""
        source = normalize_language(source_language)
        target = normalize_language(target_language)
        spec = select_model(source, target)
        torch, tokenizer, model, device, processor = self._load(spec)
        chunks = chunk_text(text, max_chars=self.max_chunk_chars)
        translated = self._translate_chunks(
            chunks, source, target, torch, tokenizer, model, device, processor
        )
        return "\n\n".join(translated)
