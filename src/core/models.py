"""Data models + defensive parsing of rea-video's breakdown.json.

Upstream schema (verified against rea_video/*.py, 2026-12): top level has
``shots`` (each with start/end/duration/label/confidence/evidence/
description), ``summary`` and assorted aspect sections. Fields evolve, so
every access here is defensive: unknown shapes degrade to empty values,
never raise.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

# label -> (display, semantic bucket) ; buckets drive timeline colours
LABELS = {
    "live_action": ("Filmed", "filmed"),
    "film_clip": ("Film clip", "filmed"),
    "ai_video": ("AI-generated", "ai"),
    "ai_video_native": ("AI-generated", "ai"),
    "digital_human": ("Digital human", "ai"),
    "code_render": ("Coded", "coded"),
    "screen_recording": ("Screen recording", "coded"),
    "render_3d": ("3D render", "coded"),
    "animation_2d": ("2D animation", "coded"),
    "stop_motion": ("Stop motion", "filmed"),
    "still_motion": ("Still + motion", "uncertain"),
    "still": ("Still frame", "uncertain"),
}


@dataclass
class JobOptions:
    video: Path
    output_dir: Path
    language: str = "en"               # en | zh
    use_vlm: bool = False
    highlights: bool = False           # moments analysis (needs VLM upstream)
    ocr_lang: str | None = None        # en | ja | ko | None = upstream default
    max_vlm_shots: int = 60
    packaging: bool = True
    provider: str = "gemini"           # gemini | openai-compatible (Doubao etc.)
    endpoint: str = ""                 # base URL for openai-compatible
    model: str = ""
    workers: int = 0                   # --workers (VLM parallelism), 0 = upstream default
    no_ocr: bool = False               # --no-ocr
    no_stems: bool = False             # --no-stems (skip voice/music separation)
    no_asr: bool = False               # --no-asr
    keep_intermediates: bool = True    # app-level: keep temp files after success
    perf: dict = field(default_factory=dict)  # PerfProfile dict; never holds keys


@dataclass
class Shot:
    index: int
    start: float
    end: float
    label: str = ""
    confidence: float | None = None
    description: str = ""
    evidence: str = ""
    remake: str = ""
    thumbnail: Path | None = None

    @property
    def duration(self) -> float:
        return max(0.0, self.end - self.start)

    @property
    def display_label(self) -> str:
        return LABELS.get(self.label, (self.label or "Uncertain", "uncertain"))[0]

    @property
    def bucket(self) -> str:
        if self.confidence is not None and self.confidence < 0.45:
            return "uncertain"
        return LABELS.get(self.label, ("", "uncertain"))[1]


@dataclass
class Breakdown:
    folder: Path
    title: str
    shots: list[Shot] = field(default_factory=list)
    duration: float = 0.0
    verdict: str = ""
    vlm_status: str = ""

    @property
    def report_html(self) -> Path:
        return self.folder / "report.html"

    @property
    def video_md(self) -> Path:
        return self.folder / "VIDEO.md"

    @property
    def storyboard(self) -> Path | None:
        p = self.folder / "storyboard.jpg"
        return p if p.exists() else None

    @property
    def dominant_bucket(self) -> str:
        totals: dict[str, float] = {}
        for s in self.shots:
            totals[s.bucket] = totals.get(s.bucket, 0.0) + s.duration
        return max(totals, key=totals.get) if totals else "uncertain"


def _f(v, default=0.0) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def _text(v) -> str:
    if isinstance(v, str):
        return v
    if isinstance(v, (list, tuple)):
        return "\n".join(_text(x) for x in v if x)
    if isinstance(v, dict):
        return "\n".join(f"{k}: {_text(val)}" for k, val in v.items() if val)
    return "" if v is None else str(v)


def parse_breakdown(folder: Path) -> Breakdown | None:
    folder = Path(folder)
    path = folder / "breakdown.json"
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict):
        return None

    shots: list[Shot] = []
    raw_shots = data.get("shots") if isinstance(data.get("shots"), list) else []
    for i, raw in enumerate(raw_shots, 1):
        if not isinstance(raw, dict):
            continue
        start = _f(raw.get("start", raw.get("start_s")))
        end = _f(raw.get("end", raw.get("end_s")), start + _f(raw.get("duration")))
        thumb = None
        for cand in (folder / "shots" / f"shot_{i:03d}.jpg",
                     folder / "shots" / f"shot_{i:03d}_first.jpg",
                     folder / "shots" / f"{i:03d}.jpg"):
            if cand.exists():
                thumb = cand
                break
        shots.append(Shot(
            index=i, start=start, end=end,
            label=str(raw.get("label") or ""),
            confidence=(None if raw.get("confidence") is None else _f(raw.get("confidence"))),
            description=_text(raw.get("description")),
            evidence=_text(raw.get("evidence")),
            remake=_text(raw.get("remake") or raw.get("production_plan") or raw.get("prompt")),
            thumbnail=thumb,
        ))

    summary = data.get("summary") if isinstance(data.get("summary"), dict) else {}
    duration = _f(data.get("duration", data.get("duration_s")))
    if duration <= 0 and shots:
        duration = max(s.end for s in shots)
    vlm = summary.get("vlm")
    return Breakdown(
        folder=folder,
        title=folder.name,
        shots=shots,
        duration=duration,
        verdict=_text(summary.get("verdict") or data.get("verdict")),
        vlm_status=_text(vlm.get("status") if isinstance(vlm, dict) else vlm),
    )
