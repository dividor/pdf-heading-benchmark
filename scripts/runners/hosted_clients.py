"""Pinned hosted parsers, without reference headings or document-specific repairs."""

import base64
import json
import re

import requests
from api_setup import google_connection, required
from run_hosted_ocr import decode, markdown_headings, request_azure

MODELS = {
    "mistral": "mistral-ocr-2512",
    "azure": "prebuilt-layout@2024-11-30",
    "google": "pretrained-layout-parser-v3.5-2026-07-09",
}
RATES = {"mistral": 0.002, "azure": 0.010, "google": 0.010}
METHODS = {"mistral": "mistral_ocr3_api", "azure": "azure_layout_api", "google": "google_layout_api"}


def connection(provider):
    if provider == "google":
        base, headers = google_connection()
        version = required("GOOGLE_DOCUMENT_AI_PROCESSOR_VERSION")
        if version != MODELS[provider]:
            raise ValueError("Google processor version differs from the benchmark configuration")
        return (
            base
            + "/processors/"
            + required("GOOGLE_DOCUMENT_AI_PROCESSOR_ID")
            + "/processorVersions/"
            + version
            + ":process",
            headers,
        )
    if provider == "mistral":
        return "https://api.mistral.ai/v1/ocr", {"Authorization": "Bearer " + required("MISTRAL_API_KEY")}
    endpoint = required("AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT").rstrip("/")
    if not endpoint.startswith("https://"):
        raise ValueError("Azure endpoint must use HTTPS")
    return endpoint, {"Ocp-Apim-Subscription-Key": required("AZURE_DOCUMENT_INTELLIGENCE_KEY")}


def submit(provider, pdf, output, address):
    endpoint, headers = address
    rawpath = output / "response.json"
    if provider == "azure":
        return request_azure(
            {"path": str(pdf)},
            endpoint,
            headers["Ocp-Apim-Subscription-Key"],
            rawpath,
            output,
            "azure_layout",
        )
    encoded = base64.b64encode(pdf.read_bytes()).decode()
    if provider == "mistral":
        payload = {
            "model": MODELS[provider],
            "document": {
                "type": "document_url",
                "document_url": "data:application/pdf;base64," + encoded,
            },
            "include_image_base64": False,
        }
    else:
        payload = {
            "rawDocument": {"content": encoded, "mimeType": "application/pdf"},
            "skipHumanReview": True,
        }
    response = requests.post(endpoint, headers=headers, json=payload, timeout=900, allow_redirects=False)
    if not response.ok:
        (output / "provider-error.txt").write_text(response.text)
        raise SystemExit(f"{provider} failed: HTTP {response.status_code}. No automatic paid retry.")
    raw = response.json()
    rawpath.write_text(json.dumps(raw, ensure_ascii=False, indent=2))
    return raw


def google_blocks(value):
    if isinstance(value, dict):
        if "textBlock" in value:
            yield value
        for child in value.values():
            yield from google_blocks(child)
    elif isinstance(value, list):
        for child in value:
            yield from google_blocks(child)


def google_output(raw, count):
    document = raw["document"]
    headings, records = [], {n: [] for n in range(1, count + 1)}
    for block in google_blocks(document["documentLayout"]):
        text = block["textBlock"].get("text", "")
        if not text:
            continue
        page = block["pageSpan"]["pageStart"]
        if page not in records:
            raise ValueError("Google returned a page outside the submitted PDF")
        match = re.fullmatch(r"heading-(\d+)", block["textBlock"].get("type", ""))
        level = int(match[1]) if match else None
        if level is not None:
            headings.append({"page": page, "title": text, "level": level})
        records[page].append(("#" * level + " " if level else "") + text)
    return headings, [{"page": page, "text": "\n\n".join(text)} for page, text in records.items()]


def output_pages(raw, provider, count):
    if provider == "google":
        return google_output(raw, count)
    if provider == "mistral":
        records = [{"page": p["index"] + 1, "text": p["markdown"]} for p in raw["pages"]]
        headings = [h for record in records for h in markdown_headings(record["text"], record["page"])]
    else:
        headings, text, _ = decode(raw, "azure")
        records = [
            {
                "page": p["pageNumber"],
                "text": "\n".join(text[s["offset"] : s["offset"] + s["length"]] for s in p["spans"]),
            }
            for p in raw["analyzeResult"]["pages"]
        ]
    if [p["page"] for p in records] != list(range(1, count + 1)):
        raise ValueError("Provider did not return every submitted page in order")
    return headings, records
