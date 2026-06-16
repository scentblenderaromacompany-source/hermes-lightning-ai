# Trigger Patterns Reference

Battle-tested regex patterns for precise hook triggering.

---

## Music Video Pipeline Patterns

```python
MV_FFMPEG_PATTERNS = [
    # Scene animation
    r"zoompan",
    # Lyrics overlay
    r"drawtext",
    # Concatenation
    r"concat",
    # Complex filters
    r"filter_complex",
    # Audio normalization
    r"loudnorm",
    r"dynaudnorm",
    r"acompressor",
    # Video encoding flags
    r"libx264.*crf",
    r"libx264.*preset",
    r"-vsync\s+cfr",
    r"-movflags.*faststart",
    r"-pix_fmt.*yuv420p",
]

def _is_mv_ffmpeg(cmd: str) -> bool:
    if "ffmpeg" not in cmd:
        return False
    return any(re.search(p, cmd) for p in MV_FFMPEG_PATTERNS)
```

**Matches:**
- `ffmpeg -y -i key_intro.png -vf "zoompan=z=1.0:d=150" -c:v libx264 seg_0.mp4` ✅
- `ffmpeg -y -f concat -safe 0 -i concat_list.txt -c:v libx264 full.mp4` ✅
- `ffmpeg -y -i video.mp4 -vf "drawtext=text=Hello" out.mp4` ✅

**Does NOT match:**
- `ffmpeg -y -i input.mp4 -vf scale=640:360 output.mp4` ❌
- `ffmpeg -y -i input.mp4 -c copy output.mp4` ❌
- `ls -la` ❌

---

## File Path Patterns

```python
# HyperFrames file detection
def _is_hyperframes(path: str) -> bool:
    return path.endswith(".hyperframes.json")

# Slug extraction
def _slug_from_path(path: str) -> str:
    if not path.endswith(".hyperframes.json"):
        return ""
    return Path(path).name.removesuffix(".hyperframes.json")

# MV output directories
MV_OUTPUT_DIRS = {
    "scripts", "frames", "audio", "renders",
    "keyframes", "segments", "posts", "thumbnails", "reports"
}

def _is_mv_write(path: str) -> bool:
    if not path:
        return False
    return any(part in MV_OUTPUT_DIRS for part in Path(path).parts)
```

---

## Pipeline Phase Detection (post_tool)

```python
FFMPEG_PHASE_PRODUCERS = [
    # Order matters — specific first
    ("final_encode", [
        r"libx264.*crf.*preset.*-shortest",
        r"-vsync\s+cfr.*-movflags.*faststart.*-pix_fmt.*yuv420p",
    ]),
    ("lyrics_overlay", [r"drawtext"]),
    ("scene_animation", [r"zoompan"]),
    ("concatenation", [r"-f\s+concat", r"concat.*demuxer"]),
    ("audio_synthesis", [r"loudnorm", r"dynaudnorm", r"acompressor"]),
]

def _detect_phase(cmd: str) -> Optional[str]:
    for phase, patterns in FFMPEG_PHASE_PRODUCERS:
        if any(re.search(p, cmd) for p in patterns):
            return phase
    return None
```

---

## File-Based Phase Completion

```python
PHASE_OUTPUT_FILES = {
    "songwriting": ("scripts", "{slug}.md"),
    "audio_synthesis": ("audio", "{slug}_instrumental.wav"),
    "scene_planning": ("frames", "{slug}.hyperframes.json"),
    "keyframe_generation": ("keyframes", "key_*.png"),
    "scene_animation": ("segments", "seg_*.mp4"),
    "concatenation": ("renders", "full_video.mp4"),
    "lyrics_overlay": ("renders", "video_with_lyrics.mp4"),
    "final_encode": ("renders", "final_{slug}.mp4"),
    "qa_complete": ("reports", "{slug}_qa.json"),
    "caption_ready": ("posts", "{slug}_caption.md"),
    "thumbnail_ready": ("thumbnails", "{slug}_prompt.md"),
}

def _check_file_phase(path: str, slug: str) -> Optional[str]:
    for phase, (subdir, pattern) in PHASE_OUTPUT_FILES.items():
        if subdir not in Path(path).parts:
            continue
        expected = pattern.format(slug=slug)
        if "*" in expected:
            import fnmatch
            if fnmatch.fnmatch(Path(path).name, expected):
                return phase
        elif Path(path).name == expected:
            return phase
    return None
```

---

## Music Video Keyword Detection

```python
MV_KEYWORDS = [
    "music video", "music_video", "mv_", "synthwave",
    "hyperframes", "lyric video", "audio synthesis",
    "zoompan", "drawtext", "ffmpeg", "keyframe",
    "scene", "render", "instrumental", "BPM", "key:"
]

def _is_mv_content(text: str) -> bool:
    text_lower = text.lower()
    return any(kw in text_lower for kw in MV_KEYWORDS)
```

---

## Slug Detection

```python
SLUG_PATTERN = re.compile(r'(?:slug|job)[:\\s]+([a-zA-Z0-9_-]+)', re.IGNORECASE)

def _extract_slug(text: str) -> Optional[str]:
    match = SLUG_PATTERN.search(text)
    return match.group(1) if match else None
```

---

## Modal Deploy Detection

```python
def _is_modal_deploy(cmd: str) -> bool:
    return "modal" in cmd and "deploy" in cmd

def _extract_app_name(cmd: str) -> Optional[str]:
    match = re.search(r"modal\s+deploy\s+(\S+)", cmd)
    return match.group(1) if match else None
```

---

## Modal Health Check Endpoints

```python
MODAL_ENDPOINTS = {
    "system_stats": "/system_stats",
    "models_checkpoints": "/models/checkpoints",
    "models_loras": "/models/loras",
    "models_text_encoders": "/models/text_encoders",
    "models_vae": "/models/vae",
    "models_controlnet": "/models/controlnet",
    "queue": "/queue",
    "object_info": "/object_info",
}

async def _fetch_json(url: str, timeout: int = 10) -> tuple[bool, Any, str]:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "modal-health-check/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return True, json.loads(resp.read().decode()), ""
    except urllib.error.HTTPError as e:
        return False, None, f"HTTP {e.code}: {e.reason}"
    except urllib.error.URLError as e:
        return False, None, f"URL error: {e.reason}"
    except json.JSONDecodeError as e:
        return False, None, f"JSON decode error: {e}"
    except Exception as e:
        return False, None, str(e)
```

---

## Pre-LLM Call Keyword Detection

```python
MV_LLM_KEYWORDS = [
    "music video", "music_video", "mv_", "synthwave", "hyperframes",
    "lyric video", "audio synthesis", "zoompan", "drawtext",
    "ffmpeg", "keyframe", "scene", "render", "instrumental",
    "[intro]", "[verse]", "[chorus]", "[outro]", "bpm", "key:"
]

def _is_mv_llm_turn(user_message: str, conversation_history: list) -> bool:
    if any(kw in user_message.lower() for kw in MV_LLM_KEYWORDS):
        return True
    for msg in conversation_history[-5:]:
        if any(kw in str(msg.get("content", "")).lower() for kw in MV_LLM_KEYWORDS):
            return True
    return False
```

---

## Environment Variable Detection

```python
def _get_mv_slug() -> str:
    return os.environ.get("MV_CURRENT_SLUG", "")

def _get_modal_config() -> dict:
    return {
        "app_dir": os.environ.get("MODAL_COMFYUI_DIR", "/teamspace/studios/this_studio/modal-comfyui"),
        "models_volume": os.environ.get("MODAL_MODELS_VOLUME", "music-video-models"),
        "gpu_type": os.environ.get("MODAL_GPU_TYPE", "L4"),
        "deploy_timeout": int(os.environ.get("MODAL_DEPLOY_TIMEOUT", "600")),
        "health_timeout": int(os.environ.get("MODAL_HEALTH_TIMEOUT", "30")),
    }
```

---

## Validation Helpers

```python
def _validate_ffmpeg_command(cmd: str) -> tuple[str, list]:
    """Returns (fixed_cmd, warnings)"""
    warnings = []
    fixed = cmd

    # zoompan d=1 is ALWAYS wrong
    if re.search(r"zoompan=.*?d=1\b", fixed):
        warnings.append("ERROR: zoompan d=1 is wrong. Use d=fps*duration (e.g., d=150 for 5s@30fps)")

    # Missing critical flags
    if "libx264" in fixed and "-vsync cfr -r 30" not in fixed:
        fixed = re.sub(r'(ffmpeg\s+.*?)(?=\s+-c:v\s+libx264)', r'\1 -vsync cfr -r 30', fixed)
        warnings.append("Added -vsync cfr -r 30")

    if "-movflags +faststart" not in fixed:
        fixed = re.sub(r'(ffmpeg\s+.*?)(?=\s+-c:a|\s+-shortest|\s+-t\s|$)', r'\1 -movflags +faststart', fixed)
        warnings.append("Added -movflags +faststart")

    if "-pix_fmt yuv420p" not in fixed:
        fixed = re.sub(r'(ffmpeg\s+.*?)(?=\s+-c:a|\s+-shortest|\s+-t\s|$)', r'\1 -pix_fmt yuv420p', fixed)
        warnings.append("Added -pix_fmt yuv420p")

    # drawtext issues
    if "text_align=" in fixed:
        fixed = re.sub(r'text_align=([LRCTBM])([LRCTBM])',
                       lambda m: f'text_align={m.group(1)}:y=(h-text_h)/2' if m.group(1) == 'C' else f'text_align={m.group(1)}',
                       fixed)

    if "drawtext=" in fixed and "fix_bounds=1" not in fixed:
        fixed = re.sub(r'(drawtext=(?:[^:]+:)*[^:]+)(?=,|$)', r'\1:fix_bounds=1', fixed)

    return fixed, warnings
```

---

## Usage Notes

1. **Always use specific patterns** — avoid `.*` catch-all
2. **Order matters** for phase detection — specific patterns first
3. **Test patterns** with `re.search()` not `re.match()` (search anywhere)
4. **Escape properly** for shell and JSON contexts
5. **Prefer `any()` with generator** for short-circuit evaluation
6. **Log skipped triggers** for debugging: `logger.debug(f"Skipped: not MV context {tool_name}")`