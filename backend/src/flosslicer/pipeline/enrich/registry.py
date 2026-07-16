"""Model registry (safetensors) + per-tier variants + licenses.

Full-size / high-res models on GPU tiers; small variants on CPU-only / OpenVINO.
"""

from __future__ import annotations

MODELS: dict[str, dict[str, str]] = {
    # Subject matte: BiRefNet is Apache-2.0 (preferred for an open-source app).
    # RMBG-2.0 is higher quality but source-available / non-commercial — not default.
    "matte": {
        "full": "ZhengPeng7/BiRefNet",
        "small": "ZhengPeng7/BiRefNet_lite",
    },
    # Semantic labels on ADE20k (sky / tree / grass / water / sand / …).
    "semantic": {
        "full": "nvidia/segformer-b2-finetuned-ade-512-512",
        "small": "nvidia/segformer-b0-finetuned-ade-512-512",
    },
    # Form-following depth.
    "depth": {
        "full": "depth-anything/Depth-Anything-V2-Base-hf",
        "small": "depth-anything/Depth-Anything-V2-Small-hf",
    },
}

LICENSES: dict[str, str] = {
    "ZhengPeng7/BiRefNet": "Apache-2.0",
    "ZhengPeng7/BiRefNet_lite": "Apache-2.0",
    "nvidia/segformer-b0-finetuned-ade-512-512": "NVIDIA (research)",
    "nvidia/segformer-b2-finetuned-ade-512-512": "NVIDIA (research)",
    "depth-anything/Depth-Anything-V2-Small-hf": "Apache-2.0",
    "depth-anything/Depth-Anything-V2-Base-hf": "Apache-2.0",
}

# ADE20k label substrings → a fill-style hint (semantics seed better defaults).
LABEL_STYLE_HINTS: dict[str, str] = {
    "sky": "long_and_short",
    "sea": "french_knots",
    "water": "long_and_short",
    "river": "long_and_short",
    "foam": "french_knots",
    "sand": "seed_scatter",
    "earth": "seed_scatter",
    "grass": "seed_scatter",
    "tree": "long_and_short",
    "plant": "long_and_short",
    "flower": "long_and_short",
}


def model_id(kind: str, variant: str) -> str:
    return MODELS[kind][variant]


def style_hint_for_label(label: str | None) -> str | None:
    if not label:
        return None
    low = label.lower()
    for key, style in LABEL_STYLE_HINTS.items():
        if key in low:
            return style
    return None
