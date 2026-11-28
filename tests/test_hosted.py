"""Paid requests must not be silently repeated when Azure already returned a job."""

import json
import secrets
import sys
from unittest.mock import Mock

import pytest
import run_hosted_ocr as hosted


def test_azure_resume_does_not_submit_again(tmp_path, monkeypatch):
    job = "https://example.cognitiveservices.azure.com/jobs/123"
    (tmp_path / "azure_layout.job.json").write_text(json.dumps({"operation_url": job}))
    post = Mock(side_effect=AssertionError("Must reuse the job"))
    response = Mock()
    response.json.return_value = {"status": "succeeded", "analyzeResult": {}}
    get = Mock(return_value=response)
    monkeypatch.setattr(hosted.requests, "post", post)
    monkeypatch.setattr(hosted.requests, "get", get)
    result = hosted.request_azure(
        {},
        "https://example.cognitiveservices.azure.com",
        "test-value",
        tmp_path / "raw.json",
        tmp_path,
        "azure_layout",
    )
    assert result["status"] == "succeeded"
    post.assert_not_called()
    assert get.call_args.args[0] == job


def test_missing_credentials_never_submits(monkeypatch):
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    monkeypatch.setattr(sys, "argv", ["runner", "mistral"])
    post = Mock(side_effect=AssertionError("No credentials, no request"))
    monkeypatch.setattr(hosted.requests, "post", post)
    with pytest.raises(SystemExit, match="Missing MISTRAL_API_KEY"):
        hosted.main()
    post.assert_not_called()


def test_env_file_selects_data_directory_before_reading_manifest(tmp_path, monkeypatch):
    root = tmp_path / "external-data"
    (root / "corpus").mkdir(parents=True)
    (root / "corpus/manifest.json").write_text("[]")
    env = tmp_path / ".env"
    env.write_text(f"PDF_BENCHMARK_DATA='{root}'\nMISTRAL_API_KEY=\n")
    monkeypatch.setenv("PDF_BENCHMARK_DATA", str(tmp_path / "wrong-directory"))
    monkeypatch.setenv("MISTRAL_API_KEY", "")
    # A generated value exercises credential loading without embedding a credential.
    env.write_text(env.read_text().replace("MISTRAL_API_KEY=", "MISTRAL_API_KEY=" + secrets.token_hex(16)))
    monkeypatch.setattr(sys, "argv", ["runner", "mistral", "--env-file", str(env)])
    post = Mock(side_effect=AssertionError("An empty manifest must make no requests"))
    monkeypatch.setattr(hosted.requests, "post", post)
    hosted.main()
    assert hosted.os.environ["PDF_BENCHMARK_DATA"] == str(root)
    post.assert_not_called()
