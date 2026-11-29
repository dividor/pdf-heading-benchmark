"""Check API access without parsing documents; explicitly create a Google processor."""

import argparse
import json
import os
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import urlparse

import requests
from run_hosted_ocr import load_env

GOOGLE_VERSION = "pretrained-layout-parser-v3.5-2026-07-09"


def required(name):
    value = os.environ.get(name, "").strip()
    if not value:
        raise SystemExit(f"Set {name} in the env file first.")
    return value


def command_json(arguments):
    result = subprocess.run(arguments, capture_output=True, text=True, check=False)
    if result.returncode:
        raise SystemExit("Google CLI check failed. Check the selected account and project access.")
    return json.loads(result.stdout)


def request_json(method, url, headers, body=None):
    response = requests.request(method, url, headers=headers, json=body, timeout=60, allow_redirects=False)
    if not response.ok:
        raise SystemExit(f"Provider setup check failed: HTTP {response.status_code}. No automatic retry.")
    return response.json()


def check_mistral():
    data = request_json(
        "GET",
        "https://api.mistral.ai/v1/models",
        {"Authorization": "Bearer " + required("MISTRAL_API_KEY")},
    )
    models = {item["id"] for item in data["data"]}
    expected = {"mistral-ocr-2512", "mistral-ocr-4-1"}
    if not expected.issubset(models):
        raise SystemExit("The account does not list both requested Mistral OCR versions.")
    return {"provider": "mistral", "models": sorted(expected), "documents_submitted": 0}


def check_azure():
    endpoint = required("AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT").rstrip("/")
    parsed = urlparse(endpoint)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise SystemExit("Azure endpoint must be an HTTPS URL without embedded credentials.")
    data = request_json(
        "GET",
        endpoint + "/documentintelligence/documentModels/prebuilt-layout?api-version=2024-11-30",
        {"Ocp-Apim-Subscription-Key": required("AZURE_DOCUMENT_INTELLIGENCE_KEY")},
    )
    if data["modelId"] != "prebuilt-layout":
        raise SystemExit("Azure did not return the requested Layout model.")
    return {"provider": "azure", "model": data["modelId"], "documents_submitted": 0}


def check_mistral_billing():
    headers = {"Authorization": "Bearer " + required("MISTRAL_API_KEY")}
    base = "https://api.mistral.ai/v1/billing/"
    subscription = request_json("GET", base + "subscription", headers)
    budget = request_json("GET", base + "budget", headers)
    return {
        "provider": "mistral",
        "documents_submitted": 0,
        "plan": subscription["plan_name"],
        "pay_as_you_go_enabled": subscription["payg_enabled"],
        "api_budget": budget["api_budget"],
    }


def google_connection():
    project = required("GOOGLE_CLOUD_PROJECT")
    location = required("GOOGLE_DOCUMENT_AI_LOCATION")
    if location not in {"us", "eu"}:
        raise SystemExit("This setup command supports Document AI locations us and eu.")
    billing = command_json(
        [
            "gcloud",
            "billing",
            "projects",
            "describe",
            project,
            "--format=json(billingEnabled)",
        ]
    )
    if not billing.get("billingEnabled"):
        raise SystemExit("Link a billing account to this Google project before continuing.")
    result = subprocess.run(
        ["gcloud", "auth", "application-default", "print-access-token"],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode or not result.stdout.strip():
        raise SystemExit("Renew local credentials with: gcloud auth application-default login")
    headers = {"Authorization": "Bearer " + result.stdout.strip(), "x-goog-user-project": project}
    base = f"https://{location}-documentai.googleapis.com/v1/projects/{project}/locations/{location}"
    return base, headers


def list_resources(url, headers, field):
    items = []
    while True:
        data = request_json("GET", url, headers)
        items.extend(data.get(field, []))
        token = data.get("nextPageToken")
        if not token:
            return items
        from urllib.parse import urlencode

        url = url.split("?", 1)[0] + "?" + urlencode({"pageToken": token})


def save_settings(path, updates):
    lines = path.read_text().splitlines()
    for name, value in updates.items():
        matches = [i for i, line in enumerate(lines) if line.partition("=")[0].strip() == name]
        if len(matches) != 1:
            raise SystemExit(f"Expected one {name} field in the env file. Update it from .env.example.")
        if "\n" in value or "\r" in value:
            raise SystemExit("A configuration value contains a line break; file not changed.")
        lines[matches[0]] = name + "=" + value
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, prefix=".env.", delete=False) as stream:
        stream.write("\n".join(lines) + "\n")
        temporary = Path(stream.name)
    temporary.replace(path)
    os.environ.update(updates)


def check_google():
    base, headers = google_connection()
    processor_id = required("GOOGLE_DOCUMENT_AI_PROCESSOR_ID")
    version = required("GOOGLE_DOCUMENT_AI_PROCESSOR_VERSION")
    url = base + "/processors/" + processor_id
    processor = request_json("GET", url, headers)
    if processor["type"] != "LAYOUT_PARSER_PROCESSOR" or processor["state"] != "ENABLED":
        raise SystemExit("Google processor must be an enabled Layout Parser.")
    model = request_json("GET", url + "/processorVersions/" + version, headers)
    if model["state"] != "DEPLOYED":
        raise SystemExit("Selected Google processor version is not deployed.")
    return {"provider": "google", "version": version, "billing_enabled": True, "documents_submitted": 0}


def create_google(path, name, version):
    base, headers = google_connection()
    processors = list_resources(base + "/processors", headers, "processors")
    matches = [p for p in processors if p.get("displayName") == name]
    if len(matches) > 1:
        raise SystemExit("Multiple processors have this name. Set the processor ID manually.")
    if matches:
        processor = matches[0]
        if processor["type"] != "LAYOUT_PARSER_PROCESSOR":
            raise SystemExit("An existing processor with this name has a different type.")
    else:
        processor = request_json(
            "POST",
            base + "/processors",
            headers,
            {
                "displayName": name,
                "type": "LAYOUT_PARSER_PROCESSOR",
            },
        )
    # Save the ID immediately so an unavailable version does not lose the new resource.
    save_settings(path, {"GOOGLE_DOCUMENT_AI_PROCESSOR_ID": processor["name"].rsplit("/", 1)[1]})
    versions = list_resources(
        base + "/processors/" + required("GOOGLE_DOCUMENT_AI_PROCESSOR_ID") + "/processorVersions",
        headers,
        "processorVersions",
    )
    if version not in {item["name"].rsplit("/", 1)[1] for item in versions}:
        raise SystemExit(
            "Requested Google version is unavailable. Processor ID saved; no substitute selected."
        )
    save_settings(path, {"GOOGLE_DOCUMENT_AI_PROCESSOR_VERSION": version})
    return check_google()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["mistral", "mistral-billing", "azure", "google", "google-create"])
    parser.add_argument("--env-file", type=Path, default=Path(".env"))
    parser.add_argument("--name", default="pdf-heading-benchmark")
    parser.add_argument("--version", default=GOOGLE_VERSION)
    args = parser.parse_args()
    load_env(args.env_file)
    if args.action == "google-create":
        result = create_google(args.env_file, args.name, args.version)
    else:
        checks = {
            "mistral": check_mistral,
            "mistral-billing": check_mistral_billing,
            "azure": check_azure,
            "google": check_google,
        }
        result = checks[args.action]()
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
