#!/usr/bin/env python3
"""Myst bookshelf importer — generic, idempotent PDF → Markdown.

Reads books/import.config.json (one block per game system), converts each
listed PDF with Docling into books/<system>/<out>.md, and records a hash-based
manifest per system so re-runs NEVER re-convert unchanged files.

Usage:
    .venv\\Scripts\\python.exe tools/import_books.py            # all systems
    .venv\\Scripts\\python.exe tools/import_books.py cairn      # one system
    .venv\\Scripts\\python.exe tools/import_books.py --list     # status overview

Add a new system anytime: add a block to books/import.config.json and point it
at a folder of PDFs. Drop in a new PDF for an existing system: add it to that
system's "files" and re-run — only the new file converts.
"""
import argparse
import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CONFIG = REPO / "books" / "import.config.json"
MANIFEST_NAME = ".import-manifest.json"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            block = f.read(1 << 20)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def slugify(pdf_name: str) -> str:
    return Path(pdf_name).stem.lower().replace(" ", "-")


def load_manifest(system: str) -> dict:
    p = REPO / "books" / system / MANIFEST_NAME
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {}


def save_manifest(system: str, manifest: dict) -> None:
    p = REPO / "books" / system / MANIFEST_NAME
    p.write_text(json.dumps(manifest, indent=1), encoding="utf-8")


def convert_pdf(converter, pdf: Path, out_md: Path) -> None:
    result = converter.convert(str(pdf))
    md = result.document.export_to_markdown()
    out_md.write_text(md, encoding="utf-8")


def make_converter():
    """Build a DocumentConverter, preferring an NVIDIA CUDA accelerator
    (onnxruntime-gpu) and falling back to CPU when unavailable. OCR is disabled:
    the bookshelf PDFs are digital-text, so the OCR stage is pure waste here."""
    from docling.document_converter import PdfFormatOption, DocumentConverter
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import (
        AcceleratorDevice,
        AcceleratorOptions,
        PdfPipelineOptions,
    )

    opts = PdfPipelineOptions()
    opts.do_ocr = False  # digital-text PDFs: skip the OCR stage entirely
    opts.do_code_enrichment = False
    opts.do_formula_enrichment = False

    device = AcceleratorDevice.AUTO
    try:
        import onnxruntime

        if "CUDAExecutionProvider" in onnxruntime.get_available_providers():
            print("[docling] ONNX CUDA provider present (torch is CPU-only here; using AUTO device)")
        else:
            print("[docling] ONNX CUDA provider missing")
    except Exception as e:
        print(f"[docling] accelerator probe failed ({e})")
    opts.accelerator_options = AcceleratorOptions(device=device)

    return DocumentConverter(
        format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=opts)},
        show_progress=True,  # per-page tqdm bar -> progress + ETA in the log
    )


def run_system(sysname: str, cfg: dict) -> None:
    src = Path(cfg["source"])
    out_root = REPO / "books" / sysname
    out_root.mkdir(parents=True, exist_ok=True)
    manifest = load_manifest(sysname)

    if not cfg.get("files"):
        print(f"[{sysname}] no files configured, nothing to do.")
        return

    converter = None  # built lazily, only if something actually converts
    skipped, converted, failed = 0, 0, 0
    for item in cfg["files"]:
        name = item["file"]
        pdf = src / name
        if not pdf.exists():
            print(f"[{sysname}] MISSING source: {pdf}")
            failed += 1
            continue
        size = pdf.stat().st_size
        prev = manifest.get(name)
        if prev and prev.get("size") == size and prev.get("sha256") == sha256(pdf):
            print(f"[{sysname}] skip  {name}  (already imported -> books/{sysname}/{prev.get('out')})")
            skipped += 1
            continue
        if converter is None:
            print(f"[{sysname}] loading Docling models (first run only)...")
            converter = make_converter()

        out_name = item.get("out") or (slugify(name) + ".md")
        out_path = out_root / out_name
        t0 = time.time()
        try:
            convert_pdf(converter, pdf, out_path)
        except Exception as e:
            print(f"[{sysname}] FAIL  {name}: {e}")
            failed += 1
            continue
        manifest[name] = {
            "size": size,
            "sha256": sha256(pdf),
            "out": out_name,
            "converted_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        save_manifest(sysname, manifest)
        print(f"[{sysname}] OK    {name} -> books/{sysname}/{out_name}  ({time.time() - t0:.0f}s)")
        converted += 1

    print(f"[{sysname}] done: {converted} converted, {skipped} skipped, {failed} failed")


def run_urls(sysname: str, cfg: dict) -> None:
    """Download source-markdown files (e.g. Cairn adventures from GitHub) straight
    into books/<system>/ - no PDF conversion. Idempotent via the same manifest."""
    urls = cfg.get("urls") or []
    if not urls:
        return
    out_root = REPO / "books" / sysname
    out_root.mkdir(parents=True, exist_ok=True)
    manifest = load_manifest(sysname)
    for item in urls:
        url = item["url"]
        out_name = item.get("out") or (url.rstrip("/").split("/")[-1] or "download") + ".md"
        out_path = out_root / out_name
        key = "url:" + out_name
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "myst-importer"})
            with urllib.request.urlopen(req, timeout=180) as r:
                data = r.read()
        except Exception as e:
            print(f"[{sysname}] URL FAIL {url}: {e}")
            continue
        newhash = sha256_bytes(data)
        prev = manifest.get(key)
        if prev and prev.get("sha256") == newhash and out_path.exists():
            print(f"[{sysname}] skip  {out_name}  (unchanged)")
            continue
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(data)
        manifest[key] = {"url": url, "sha256": newhash, "size": len(data),
                         "downloaded_at": time.strftime("%Y-%m-%d %H:%M:%S")}
        save_manifest(sysname, manifest)
        print(f"[{sysname}] OK    {out_name}  <- {url}  ({len(data)} bytes)")


def main() -> None:
    ap = argparse.ArgumentParser(description="PDF -> Markdown bookshelf importer")
    ap.add_argument("systems", nargs="*", help="system names from import.config.json; empty = all")
    ap.add_argument("--list", action="store_true", help="show configured systems and current status")
    args = ap.parse_args()

    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    systems = {k: v for k, v in config.items() if not k.startswith("_")}

    if args.list:
        for name, cfg in systems.items():
            manifest = load_manifest(name)
            done = [f"{v.get('out')}" for v in manifest.values()]
            print(f"{name:12} source={cfg['source']}  imported={len(done)}  [{', '.join(done) or 'none'}]")
        return

    targets = args.systems or list(systems)
    for name in targets:
        if name not in systems:
            print(f"unknown system: {name} (see books/import.config.json)")
            sys.exit(2)
        run_system(name, systems[name])
        run_urls(name, systems[name])


if __name__ == "__main__":
    main()