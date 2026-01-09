import os
import time
import requests
import tempfile
import zipfile
import json
import re
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("MINER_U_TOKEN")
if not TOKEN:
    raise ValueError("Add MINER_U_TOKEN=mu_... to your .env file!")

HEADERS = {"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"}

def extract_text_from_pdf(pdf_path: str) -> str:
    """
        Extract text from PDF using MinerU API.
        Handles OCR, tables, formulas, and multi-page documents.

        Args:
            pdf_path (str): Path to PDF file on disk

        Returns:
            str: Extracted text with page separators and cleaned formatting

        Raises:
            ValueError: If MINER_U_TOKEN not found in environment
            Exception: If API request fails or times out
            TimeoutError: If extraction takes longer than 4 minutes

        Note:
            Automatically removes page numbers, headers, and footers
        """
    print("MinerU extraction starting...")

    payload = {
        "enable_formula": True,
        "enable_table": True,
        "enable_ocr": True,
        "language": "en",
        "layout_model": "doclayout_yolo",
        "files": [
            {
                "name": Path(pdf_path).name,
                "is_ocr": True,
                "data_id": "doc_1"
            }
        ]
    }

    print("Getting upload URL...")
    r = requests.post("https://mineru.net/api/v4/file-urls/batch", json=payload, headers=HEADERS, timeout=30)
    r.raise_for_status()
    resp = r.json()
    if resp.get("code") != 0:
        raise Exception(f"MinerU error: {resp.get('msg')}")

    batch_id = resp["data"]["batch_id"]
    upload_url = resp["data"]["file_urls"][0]


    print("Uploading PDF...")
    with open(pdf_path, "rb") as f:
        upload_r = requests.put(upload_url, data=f, headers={}, timeout=120)
    if upload_r.status_code != 200:
        raise Exception(f"Upload failed: {upload_r.status_code}")

    print("Upload complete. Waiting for extraction...")

    poll_url = f"https://mineru.net/api/v4/extract-results/batch/{batch_id}"
    for i in range(48):
        time.sleep(5)
        poll_r = requests.get(poll_url, headers=HEADERS, timeout=10)
        poll_r.raise_for_status()
        result = poll_r.json()

        if result.get("code") == 0 and result["data"]["extract_result"][0]["state"] == "done":
            zip_url = result["data"]["extract_result"][0]["full_zip_url"]
            print("Extraction done! Downloading ZIP...")
            break
    else:
        raise TimeoutError("MinerU timed out")

    zip_r = requests.get(zip_url, timeout=60)
    zip_r.raise_for_status()

    with tempfile.TemporaryDirectory() as tmpdir:
        zip_path = Path(tmpdir) / "result.zip"
        zip_path.write_bytes(zip_r.content)

        with zipfile.ZipFile(zip_path) as z:
            z.extractall(tmpdir)

        content_files = list(Path(tmpdir).rglob("*content_list*.json"))
        if not content_files:
            for file in Path(tmpdir).rglob("*.json"):
                try:
                    data = json.loads(file.read_text(encoding="utf-8"))
                    if isinstance(data, list) and data and "text" in data[0]:
                        content_files = [file]
                        break
                except:
                    continue

        if not content_files:
            all_files = [f.name for f in Path(tmpdir).rglob("*") if f.is_file()]
            raise FileNotFoundError(f"No content_list.json found! Files: {all_files}")

        content_path = content_files[0]
        print(f"Parsing: {content_path.name}")
        content_data = json.loads(content_path.read_text(encoding="utf-8"))

        texts_by_page = {}
        for block in content_data:
            if not isinstance(block, dict):
                continue
            text = block.get("text", "").strip()
            if not text or len(text) < 4:
                continue

            page_idx = block.get("page_idx", 0)
            if page_idx not in texts_by_page:
                texts_by_page[page_idx] = []
            texts_by_page[page_idx].append(text)

        final_parts = []
        sorted_pages = sorted(texts_by_page.keys())
        for i, page_idx in enumerate(sorted_pages):
            page_lines = texts_by_page[page_idx]
            page_text = "\n".join(page_lines)
            final_parts.append(page_text)

            if i < len(sorted_pages) - 1:
                final_parts.append("\n\n---\n\n")

        full_text = "".join(final_parts).strip()

        lines = full_text.split('\n')
        cleaned = []
        for line in lines:
            stripped = line.strip()
            if not stripped:
                cleaned.append("")
                continue
            if re.match(r'^\s*\d+\s*$', stripped):
                continue
            if re.search(r'^(Page \d+|Confidential|©|\d{4}-\d{4})', stripped, re.I):
                continue
            cleaned.append(line)
        full_text = "\n".join(cleaned).strip()

        char_count = len(full_text)
        print(f"Extracted {char_count:,} characters across {len(sorted_pages)} page(s)")

        if char_count < 50:
            return "Warning: Very little text extracted — PDF might be image-only or protected."

        return full_text