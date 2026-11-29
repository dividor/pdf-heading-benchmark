"""Setup checks use metadata only and never submit documents for parsing."""

import json
import secrets
import sys
from unittest.mock import Mock

import api_setup as setup
import pytest


def test_required_rejects_empty(monkeypatch):
    monkeypatch.setenv("MISTRAL_API_KEY", "")
    with pytest.raises(SystemExit, match="Set MISTRAL_API_KEY"):
        setup.required("MISTRAL_API_KEY")


@pytest.mark.parametrize("provider", ["mistral", "azure"])
def test_provider_check_uses_get_only(provider, monkeypatch):
    monkeypatch.setenv("MISTRAL_API_KEY", secrets.token_hex(16))
    monkeypatch.setenv("AZURE_DOCUMENT_INTELLIGENCE_KEY", secrets.token_hex(16))
    monkeypatch.setenv("AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT", "https://example.cognitiveservices.azure.com/")
    data = {"data": [{"id": "mistral-ocr-2512"}, {"id": "mistral-ocr-4-1"}]}
    if provider == "azure":
        data = {"modelId": "prebuilt-layout"}
    response = Mock(ok=True)
    response.json.return_value = data
    request = Mock(return_value=response)
    monkeypatch.setattr(setup.requests, "request", request)
    result = getattr(setup, "check_" + provider)()
    assert result["documents_submitted"] == 0
    assert request.call_args.args[0] == "GET"
    assert request.call_args.kwargs["allow_redirects"] is False


def test_http_failure_hides_provider_body_and_never_retries(monkeypatch, capsys):
    response = Mock(ok=False, status_code=403, text=secrets.token_hex(16))
    request = Mock(return_value=response)
    monkeypatch.setattr(setup.requests, "request", request)
    with pytest.raises(SystemExit, match="HTTP 403"):
        setup.request_json("GET", "https://example.com", {})
    request.assert_called_once()
    assert response.text not in capsys.readouterr().out


def test_mistral_billing_reports_actual_subscription_without_submitting(monkeypatch):
    monkeypatch.setenv("MISTRAL_API_KEY", secrets.token_hex(16))
    request = Mock(
        side_effect=[
            {"plan_name": "FREE", "payg_enabled": False},
            {"api_budget": {"initial_budget": 0, "currency": "USD"}},
        ]
    )
    monkeypatch.setattr(setup, "request_json", request)
    result = setup.check_mistral_billing()
    assert result["documents_submitted"] == 0
    assert result["pay_as_you_go_enabled"] is False
    assert result["api_budget"]["initial_budget"] == 0
    assert [call.args[1].rsplit("/", 1)[1] for call in request.call_args_list] == ["subscription", "budget"]
    assert all(call.args[0] == "GET" for call in request.call_args_list)


@pytest.mark.parametrize("billing,authenticated", [(False, True), (True, False), (True, True)])
def test_google_billing_and_adc(billing, authenticated, monkeypatch):
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "example-project")
    monkeypatch.setenv("GOOGLE_DOCUMENT_AI_LOCATION", "us")
    responses = [Mock(returncode=0, stdout=json.dumps({"billingEnabled": billing}))]
    responses.append(Mock(returncode=0 if authenticated else 1, stdout=secrets.token_hex(16)))
    run = Mock(side_effect=responses)
    monkeypatch.setattr(setup.subprocess, "run", run)
    if not billing or not authenticated:
        message = "billing" if not billing else "Renew local credentials"
        with pytest.raises(SystemExit, match=message):
            setup.google_connection()
    else:
        base, headers = setup.google_connection()
        assert base.endswith("/projects/example-project/locations/us")
        assert headers["x-goog-user-project"] == "example-project"
        assert run.call_args.args[0] == ["gcloud", "auth", "application-default", "print-access-token"]


def test_google_cli_failure(monkeypatch):
    monkeypatch.setattr(setup.subprocess, "run", Mock(return_value=Mock(returncode=1)))
    with pytest.raises(SystemExit, match="Google CLI check failed"):
        setup.command_json(["gcloud"])


def test_google_metadata_checks_processor_and_exact_version(monkeypatch):
    monkeypatch.setenv("GOOGLE_DOCUMENT_AI_PROCESSOR_ID", "processor-id")
    monkeypatch.setenv("GOOGLE_DOCUMENT_AI_PROCESSOR_VERSION", setup.GOOGLE_VERSION)
    monkeypatch.setattr(setup, "google_connection", lambda: ("https://example.com", {}))
    request = Mock(
        side_effect=[{"type": "LAYOUT_PARSER_PROCESSOR", "state": "ENABLED"}, {"state": "DEPLOYED"}]
    )
    monkeypatch.setattr(setup, "request_json", request)
    assert setup.check_google()["documents_submitted"] == 0
    assert all(call.args[0] == "GET" for call in request.call_args_list)
    assert request.call_args.args[1].endswith("/processorVersions/" + setup.GOOGLE_VERSION)


def test_resource_pagination(monkeypatch):
    request = Mock(side_effect=[{"processors": [1], "nextPageToken": "next value"}, {"processors": [2]}])
    monkeypatch.setattr(setup, "request_json", request)
    assert setup.list_resources("https://example.com/processors", {}, "processors") == [1, 2]
    assert request.call_args.args[1].endswith("?pageToken=next+value")


def test_save_settings_preserves_credentials(tmp_path, monkeypatch):
    path = tmp_path / ".env"
    credential = secrets.token_hex(16)
    path.write_text("MISTRAL_API_KEY=" + credential + "\nGOOGLE_DOCUMENT_AI_PROCESSOR_ID=\n")
    monkeypatch.setenv("GOOGLE_DOCUMENT_AI_PROCESSOR_ID", "")
    setup.save_settings(path, {"GOOGLE_DOCUMENT_AI_PROCESSOR_ID": "processor-id"})
    assert credential in path.read_text()
    assert setup.required("GOOGLE_DOCUMENT_AI_PROCESSOR_ID") == "processor-id"
    assert path.stat().st_mode & 0o777 == 0o600
    original = path.read_text()
    with pytest.raises(SystemExit, match="Expected one"):
        setup.save_settings(path, {"MISSING": "x"})
    assert path.read_text() == original


@pytest.mark.parametrize("existing", [False, True])
def test_google_create_reuses_named_processor_and_pins_version(existing, tmp_path, monkeypatch):
    path = tmp_path / ".env"
    path.write_text("GOOGLE_DOCUMENT_AI_PROCESSOR_ID=\nGOOGLE_DOCUMENT_AI_PROCESSOR_VERSION=\n")
    monkeypatch.setenv("GOOGLE_DOCUMENT_AI_PROCESSOR_ID", "")
    monkeypatch.setenv("GOOGLE_DOCUMENT_AI_PROCESSOR_VERSION", "")
    processor = {
        "name": "projects/example/locations/us/processors/123",
        "displayName": "test-parser",
        "type": "LAYOUT_PARSER_PROCESSOR",
    }
    monkeypatch.setattr(setup, "google_connection", lambda: ("https://example.com", {}))
    monkeypatch.setattr(
        setup,
        "list_resources",
        Mock(
            side_effect=[
                [processor] if existing else [],
                [{"name": processor["name"] + "/processorVersions/" + setup.GOOGLE_VERSION}],
            ]
        ),
    )
    request = Mock(return_value=processor)
    monkeypatch.setattr(setup, "request_json", request)
    monkeypatch.setattr(setup, "check_google", lambda: {"documents_submitted": 0})
    assert setup.create_google(path, "test-parser", setup.GOOGLE_VERSION)["documents_submitted"] == 0
    assert request.call_count == (0 if existing else 1)
    assert setup.GOOGLE_VERSION in path.read_text()
    assert "GOOGLE_DOCUMENT_AI_PROCESSOR_ID=123" in path.read_text()


def test_main_only_checks_selected_provider(tmp_path, monkeypatch, capsys):
    path = tmp_path / ".env"
    path.write_text("")
    monkeypatch.setattr(sys, "argv", ["api_setup", "azure", "--env-file", str(path)])
    check = Mock(return_value={"documents_submitted": 0})
    monkeypatch.setattr(setup, "check_azure", check)
    setup.main()
    check.assert_called_once()
    assert json.loads(capsys.readouterr().out)["documents_submitted"] == 0
