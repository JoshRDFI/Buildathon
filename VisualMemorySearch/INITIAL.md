# Visual Memory Search — INITIAL

**Directory**: `VisualMemorySearch/`  
**Screenshots folder**: `VisualMemorySearch/screenshots/` (only `.png` and `.jpg` files are indexed)

## Features (production-ready scope)
- **Local/Cloud-aware indexing**: Run the indexer locally against `VisualMemorySearch/screenshots/`, push docs to MongoDB Atlas.
- **Image filtering**: Only files ending in `.png` or `.jpg` are processed; others ignored. Optional recursive mode.
- **Deduplication**: Perceptual hash (pHash) to skip identical/near-identical screenshots.
- **OCR**: Tesseract (prod default) → full text + word-level bounding boxes; optional PaddleOCR for higher accuracy when running locally.
- **Captioning & visual tags**: OpenAI `gpt-4o-mini` (vision) produces concise captions and UI tags (e.g., `button`, `toast`, `dialog`), cached by image hash.
- **Color & UI heuristics**: HSV k-means → dominant color names; lightweight “button” detector (rounded rectangle + centered short text) with color labeling.
- **Dual embeddings (hybrid search)**:
  - `vec_text`: OpenAI `text-embedding-3-small` (1536-d) over caption + OCR + tags.
  - `vec_image`: OpenCLIP ViT-L/14 image embedding (computed locally; fast on a 4060).
- **MongoDB storage**: One document per screenshot; vectors, text, tags, boxes, and metadata in a single collection.
- **Retrieval**:
  - Vector search on `vec_text` and `vec_image` (two separate `$vectorSearch` calls).
  - BM25 keyword search on `ocr_text`, `caption`, `tags` via Atlas Search `$search`.
  - **Score fusion** with weighting + boosts for colors and UI elements.
- **Natural-language queries**: Examples—“error message about auth”, “screenshot with blue button”.
- **Top‑5 results** with confidence scores, subscores, best-matching OCR snippet, and a bbox for hover highlight.
- **Streamlit UI**: Single-page app (Replit-friendly) with query box, filters (date, color, required tag), result tiles, “why it matched” explainer.
- **Operational hardening**: Idempotent indexing, cache for captions, retries/backoff for OpenAI, structured logging, and Pydantic validation.

## Tech Stack
- **Runtime**: Python 3.12, `uv` for env/install/run.
- **LLM/Embeddings (OpenAI API)**:
  - `text-embedding-3-small` (low-cost) for text vectors.
  - `gpt-4o-mini` (vision) for captions/tags as compact JSON.
- **Vision/Embeddings (local)**: `open_clip_torch` ViT‑L/14 for image embeddings.
- **OCR**: `pytesseract` (+ system `tesseract-ocr`); optional `paddleocr` locally.
- **DB**: MongoDB Atlas (Vector Search + Atlas Search). `pymongo` client.
- **Frontend**: Streamlit (runs locally or on Replit).
- **Utilities**: `opencv-python`, `Pillow`, `imagehash`, `rapidfuzz`, `pydantic-settings`, `structlog`, `tenacity`.

## Example Code (core snippets)

### 1) Index folder (`VisualMemorySearch/screenshots/`)
```python
from pathlib import Path
import hashlib, json, time, datetime
import numpy as np
from PIL import Image
import imagehash
import pytesseract
import open_clip
import torch
from openai import OpenAI
from pymongo import MongoClient
import cv2

SCREENSHOT_DIR = Path("VisualMemorySearch/screenshots")
IMG_EXT = {".png", ".jpg", ".jpeg"}

# --- Setup ---
client = OpenAI()
clip_model, _, clip_preprocess = open_clip.create_model_and_transforms("ViT-L-14", pretrained="openai")
clip_model.eval().cuda() if torch.cuda.is_available() else clip_model.eval()

mongo = MongoClient("<MONGODB_URI>")
col = mongo["visual_memory"]["screenshots"]

def phash(img: Image.Image) -> str:
    return f"phash:{imagehash.phash(img)}"

def ocr(img: Image.Image):
    # tesseract config tuned for UI text
    cfg = r'--psm 6 --oem 3'
    text = pytesseract.image_to_string(img, config=cfg)
    data = pytesseract.image_to_data(img, config=cfg, output_type=pytesseract.Output.DICT)
    spans = []
    for i in range(len(data["text"])):
        if int(data["conf"][i]) > 40 and data["text"][i].strip():
            x, y, w, h = data["left"][i], data["top"][i], data["width"][i], data["height"][i]
            spans.append({"text": data["text"][i], "bbox": [x, y, x+w, y+h], "conf": float(data["conf"][i]) / 100.0})
    return text, spans

def embed_clip_image(img: Image.Image) -> list:
    with torch.no_grad():
        tens = clip_preprocess(img).unsqueeze(0)
        if torch.cuda.is_available(): tens = tens.cuda()
        feats = clip_model.encode_image(tens)
        feats = feats / feats.norm(dim=-1, keepdim=True)
    return feats.squeeze(0).detach().cpu().numpy().astype("float32").tolist()

def embed_text(text: str) -> list:
    em = client.embeddings.create(model="text-embedding-3-small", input=text)
    return em.data[0].embedding

def index_one(path: Path):
    img = Image.open(path).convert("RGB")
    h = phash(img)
    if col.count_documents({"hash": h}, limit=1): return

    ocr_text, ocr_spans = ocr(img)
    # (Optional) Call gpt-4o-mini to produce caption/tags; omitted here for brevity.
    cap, ui_tags, color_tags = "", [], []

    vec_img = embed_clip_image(img)
    text_for_embed = "\n".join([cap, ocr_text[:4000], " ".join(ui_tags + color_tags)])
    vec_txt = embed_text(text_for_embed)

    doc = {
        "path": str(path.resolve()),
        "hash": h,
        "width": img.width, "height": img.height,
        "captured_at": datetime.datetime.utcfromtimestamp(path.stat().st_mtime),
        "ocr_text": ocr_text,
        "ocr_spans": ocr_spans,
        "caption": cap,
        "tags": ui_tags,
        "colors": color_tags,
        "vec_text": vec_txt,
        "vec_image": vec_img,
        "created_at": datetime.datetime.utcnow(),
        "updated_at": datetime.datetime.utcnow()
    }
    col.update_one({"hash": h}, {"$set": doc}, upsert=True)

for p in sorted(SCREENSHOT_DIR.glob("*")):
    if p.suffix.lower() in IMG_EXT:
        index_one(p)
```

### 2) Query & score fusion (MongoDB Atlas)
```python
from openai import OpenAI
import open_clip, torch, numpy as np
from pymongo import MongoClient

client = OpenAI()
clip_model, _, clip_preprocess = open_clip.create_model_and_transforms("ViT-L-14", pretrained="openai")
clip_model.eval().cuda() if torch.cuda.is_available() else clip_model.eval()
mongo = MongoClient("<MONGODB_URI>")
col = mongo["visual_memory"]["screenshots"]

def embed_text_q(q):
    return client.embeddings.create(model="text-embedding-3-small", input=q).data[0].embedding

def embed_clip_text_q(q):
    tok = open_clip.get_tokenizer("ViT-L-14")
    with torch.no_grad():
        t = tok(q).unsqueeze(0)
        if torch.cuda.is_available(): t = t.cuda()
        f = clip_model.encode_text(t)
        f = f / f.norm(dim=-1, keepdim=True)
    return f.squeeze(0).detach().cpu().numpy().astype("float32").tolist()

def top_k_vector(field, qvec, limit=30, index="vms_vector_idx"):
    pipe = [
        {"$vectorSearch": {
            "index": index,
            "path": field,
            "queryVector": qvec,
            "numCandidates": 200,
            "limit": limit
        }},
        {"$project": {"path":1, "score": {"$meta": "vectorSearchScore"}, "caption":1, "ocr_text":1, "tags":1, "colors":1, "ocr_spans":1}}
    ]
    return list(col.aggregate(pipe))

def top_k_bm25(q, limit=30, index="vms_text_idx"):
    pipe = [
        {"$search": {
            "index": index,
            "text": {
                "query": q,
                "path": ["ocr_text","caption","tags"]
            }
        }},
        {"$limit": limit},
        {"$project": {"path":1, "score": {"$meta": "searchScore"}, "caption":1, "ocr_text":1, "tags":1, "colors":1, "ocr_spans":1}}
    ]
    return list(col.aggregate(pipe))

def fuse(query):
    qt = embed_text_q(query)
    qc = embed_clip_text_q(query)
    a = top_k_vector("vec_text", qt)
    b = top_k_vector("vec_image", qc)
    c = top_k_bm25(query)

    def norm(xs):
        if not xs: return []
        scores = np.array([x["score"] for x in xs], dtype="float32")
        lo, hi = float(scores.min()), float(scores.max())
        rng = hi - lo if hi > lo else 1.0
        for x in xs:
            x["_n"] = (x["score"] - lo) / rng
        return xs

    a, b, c = norm(a), norm(b), norm(c)
    by_path = {}
    for w, lst in [(0.45,a), (0.35,b), (0.20,c)]:
        for it in lst:
            d = by_path.setdefault(it["path"], {"path": it["path"], "caption": it.get("caption",""), "ocr_text": it.get("ocr_text",""), "tags": it.get("tags",[]), "colors": it.get("colors",[]), "ocr_spans": it.get("ocr_spans",[]) , "s_text":0,"s_img":0,"s_bm25":0})
            if lst is a: d["s_text"] = it["_n"]
            if lst is b: d["s_img"]  = it["_n"]
            if lst is c: d["s_bm25"]= it["_n"]
    # boosts
    q_lower = query.lower()
    for d in by_path.values():
        boost = 0.0
        color_words = {"blue","red","green","yellow","purple","orange","teal","gray"}
        for cw in color_words:
            if cw in q_lower and cw in [c.lower() for c in d["colors"]]:
                boost += 0.05
        if any(k in q_lower for k in ["error","auth","login","token","denied","forbidden","exception"]):
            # micro-boost if those appear in OCR spans
            if any(k in (s.get("text","").lower()) for s in d["ocr_spans"] for k in ["error","auth","login","token","denied","forbidden","exception"]):
                boost += 0.05
        d["final"] = 0.45*d["s_text"] + 0.35*d["s_img"] + 0.20*d["s_bm25"] + boost
    out = sorted(by_path.values(), key=lambda x: x["final"], reverse=True)[:5]
    return out
```

### 3) Streamlit sketch (Replit-friendly)
```python
import streamlit as st
from search_backend import fuse  # wrap the function above

st.set_page_config(page_title="Visual Memory Search", layout="wide")
q = st.text_input("Search your screenshots", placeholder="e.g., error message about auth  •  screenshot with blue button")
if st.button("Search") or q:
    results = fuse(q)
    for r in results:
        with st.container():
            st.markdown(f"**{r['path']}**  \nScore: **{r['final']:.3f}**  |  text:{r['s_text']:.2f}  img:{r['s_img']:.2f}  bm25:{r['s_bm25']:.2f}")
            if r.get("caption"):
                st.caption(r["caption"])
            if r.get("ocr_text"):
                st.code(r["ocr_text"][:400])
```

## Other Considerations (gotchas)
- **Index dimension mismatches**: Ensure Atlas vector index `dimensions` exactly match the embedding size (1536 for `text-embedding-3-small`, 1024 for ViT‑L/14 image).
- **$vectorSearch vs $search**: They cannot be in a single pipeline; do two queries and fuse in app code.
- **Tesseract quality**: Use `--psm 6` for UI; consider deskew & scale; handle light-on-dark text.
- **EXIF/orientation**: Normalize images to upright before OCR/embedding.
- **RGBA/alpha**: Convert to RGB to avoid OCR/embedding surprises.
- **Rate limits/costs**: Cache captions and text embeddings keyed by image hash; batch requests.
- **Large screenshots**: Resize long edges to ~1600–2048 px for CLIP to save VRAM/time.
- **Replit**: No GPU; keep the demo query-time light (only embeddings for query; all heavy compute during indexing).
- **Paths vs sharing**: Store absolute paths, but for Replit demo provide thumbnails or S3-like links if you want click-to-open.
- **Security**: Use Replit Secrets for `OPENAI_API_KEY` and `MONGODB_URI`; never commit `.env`.
- **Testing**: Fix random seeds in color k-means; provide golden fixtures; snapshot test query results.

## Documentation sources to reference
- MongoDB Atlas Vector Search & Atlas Search docs (index creation, `$vectorSearch`, `$search`).
- OpenAI API docs for `text-embedding-3-small` and `gpt-4o-mini` (vision prompts & JSON responses).
- OpenCLIP (`open_clip_torch`) model zoo & usage.
- Tesseract OCR user manual (PSM/OEM modes for UI text).
- Streamlit docs (file serving, layout).
