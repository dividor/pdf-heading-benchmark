# Configure API services

Store credentials in `.env` at the root of your clone, beside `pyproject.toml`.
Git ignores `.env` and `.env.*`; only the empty `.env.example` template is committed.
Do not put keys in notebooks, commands, screenshots or committed configuration files.

## Create your local file

From the repository root, copy the template only if `.env` does not already exist:

```bash
test -e .env || cp .env.example .env
chmod 600 .env
```

Open `.env` in your editor. Fill only the providers you intend to use. Keep one
`NAME=value` per line, without inline comments or shell substitutions. Quotes around
values are allowed. An explicitly loaded file overrides matching shell variables.

| Provider | What to put in `.env` | Runner status |
| --- | --- | --- |
| Mistral | `MISTRAL_API_KEY`: your Mistral Studio API key | The benchmark runner pins `mistral-ocr-2512`; the older full-document runner pins OCR 4.1. |
| Azure Document Intelligence | `AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT`: the resource's HTTPS endpoint; `AZURE_DOCUMENT_INTELLIGENCE_KEY`: its key | Existing runner uses `prebuilt-layout`, API `2024-11-30`, Markdown output. |
| LlamaParse | `LLAMA_CLOUD_API_KEY`: your LlamaCloud API key | Setup only; adapter not implemented yet. |
| Google Document AI | Project, processor, location, processor version and bucket in the template's `GOOGLE_*` fields | The benchmark runner pins Gemini Layout Parser 3.5. Authentication uses Google credentials outside the repository. |

Set `PDF_BENCHMARK_DATA` to a directory outside the checkout. For a new API experiment,
use a new directory so it cannot reuse earlier responses or replace their timing records.
Paths beginning with `~` are expanded; relative paths resolve from the command's working directory.

Check ignore rules without printing credentials:

```bash
git check-ignore .env
```

This should print `.env`. It does not validate a key with any provider.

## Obtain credentials

- **Mistral:** create a key in [Mistral Studio](https://console.mistral.ai/).
  Enable API billing before a paid run. [Official setup](https://docs.mistral.ai/getting-started/quickstarts/studio/activate-and-generate-api-key).
- **Azure:** create or reuse a Document Intelligence resource. Copy **Keys and Endpoint**
  from that resource, not an Azure OpenAI deployment. Use S0 for complete reports;
  F0 processes only the first two pages per request.
  [Official setup](https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/quickstarts/get-started-sdks-rest-api?view=doc-intel-4.0.0).
- **LlamaParse:** create a [LlamaCloud API key](https://developers.llamaindex.ai/llamaparse/general/api_key/).
  The $0 subscription plan is sufficient for a trial. Check remaining free credits,
  disable automatic top-ups and select **Pause jobs** when credits run out.
  [Billing controls](https://developers.llamaindex.ai/llamaparse/general/billing/).
- **Google:** enable Document AI in a billed project and create a Layout Parser processor.
  Record its ID, location and explicit version; complete-report batch jobs also need a
  Cloud Storage bucket. [Official setup](https://docs.cloud.google.com/document-ai/docs/setup).

## Activate Google Document AI

Install the [Google Cloud CLI](https://docs.cloud.google.com/sdk/docs/install).
Replace `YOUR_PROJECT_ID` below with a project you own or can administer.
Run these commands in a terminal on the same computer that will run the experiment:

```bash
gcloud auth login
gcloud projects list --format='table(projectId,name)'
gcloud config set project YOUR_PROJECT_ID
gcloud services enable documentai.googleapis.com --project=YOUR_PROJECT_ID
gcloud billing projects describe YOUR_PROJECT_ID --format='value(billingEnabled)'
```

The last command must print `True`. If it prints `False`, open **Google Cloud Console →
Billing → My projects**, select that project and link an existing billing account.
API enablement requires `serviceusage.services.enable`, included in **Service Usage Admin**.
A project appearing in the project list does not prove you can enable services on it.
If permission is denied, use the owning account or ask its administrator to enable the API.
Unsetting the project does not change permissions.

Renew the credentials used by application code, separately from the CLI login:

```bash
gcloud auth application-default login
gcloud auth application-default set-quota-project YOUR_PROJECT_ID
```

Use the same account in both browser sign-ins. Set these fields in `.env`:

```dotenv
GOOGLE_CLOUD_PROJECT=YOUR_PROJECT_ID
GOOGLE_DOCUMENT_AI_LOCATION=us
```

Then create the named Layout Parser, save its ID and pin the exact processor version:

```bash
uv run python scripts/runners/api_setup.py google-create --env-file .env
```

This command reuses an existing processor with the same name; it fails on ambiguous names
or an unavailable version. It saves the processor ID and version into `.env` without
printing credentials. It does not change a shared processor's default version: parsing
requests address the pinned version directly. The eight-page trial PDFs fit Google's
online limit, so this experiment needs no Cloud Storage bucket.

Google stores Application Default Credentials outside this repo. Do not copy its JSON
credential file into the checkout. A Gemini API key is not used by this workflow.
[Authentication instructions](https://docs.cloud.google.com/docs/authentication/set-up-adc-local-dev-environment) ·
[Processor creation](https://docs.cloud.google.com/document-ai/docs/create-processor).

## Configure Azure Document Intelligence

In [Azure Portal](https://portal.azure.com/), select your subscription and open an existing
**Document Intelligence** or compatible **Azure AI Services** resource. If none exists,
create a Document Intelligence resource with the **S0** pay-as-you-go tier.
The free F0 tier returns only two pages per request and cannot run this eight-page test.

Open the resource's **Keys and Endpoint** page. Copy one key and its endpoint into
`AZURE_DOCUMENT_INTELLIGENCE_KEY` and `AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT` in `.env`.
An Azure OpenAI deployment endpoint is not the Document Intelligence endpoint.
To find your existing resources using the Azure CLI, run:

```bash
az login
az account list --query '[].{Name:name,ID:id}' -o table
az account set --subscription YOUR_SUBSCRIPTION_ID
az cognitiveservices account list \
  --query '[].{Name:name,Kind:kind,Group:resourceGroup,Region:location}' -o table
```

The setup checker below confirms that the endpoint and key actually expose `prebuilt-layout`.
The benchmark uses API `2024-11-30`, Markdown output and Unicode code-point offsets.
No custom training, deployment VM, query fields or paid add-on features are requested.

## Test access without paid parsing

After filling the provider fields, run each relevant check:

```bash
uv run python scripts/runners/api_setup.py mistral --env-file .env
uv run python scripts/runners/api_setup.py azure --env-file .env
uv run python scripts/runners/api_setup.py google --env-file .env
```

Each successful check prints JSON containing `documents_submitted: 0`. Mistral lists
accessible OCR model versions; Azure retrieves Layout model metadata; Google checks
billing, Application Default Credentials and the pinned processor version. These checks
do not upload a PDF and cannot establish parsing quality or sufficient Mistral credit.
An OCR call returning HTTP 402 requires checking Mistral billing/credits even if model
listing succeeded. No automatic paid retry is performed.

For Mistral billing errors, inspect the subscription attached to that exact key:

```bash
uv run python scripts/runners/api_setup.py mistral-billing --env-file .env
```

This makes two read-only requests and prints no key. Error `2314`,
`billing_no_api_budget_configured`, means the API reports no configured subscription budget.
If the check returns `pay_as_you_go_enabled: false`, API pay-as-you-go is inactive.
In the key's organization, open **Admin → Subscriptions** and check API pay-as-you-go.
A positive prepaid balance alone does not prove API access is active. If the console and
API disagree, contact Mistral support with the error code. Do not repeatedly submit PDFs.
[Billing API](https://docs.mistral.ai/api/endpoint/beta/billing) ·
[Billing troubleshooting](https://docs.mistral.ai/resources/error-glossary).

Failed Mistral and Google requests save the provider's response in `provider-error.txt`
inside the external run directory. Keep that diagnostic file out of Git.

## Run the 32-page paid experiment

Follow the [README installation](../README.md) first. Put data outside the checkout:

```bash
export PDF_BENCHMARK_DATA="$PWD/../pdf-heading-benchmark-data"
uv run pdf-headings download
```

The download command verifies all four source PDFs against their committed hashes.
The runner then copies the eight audited pages from each PDF into a separate trial PDF,
keeping their order. It maps returned page numbers back to the original document.
No heading labels are sent to a provider. The providers see the selected pages together,
not the intervening pages or the complete report. This differs from full-report parsers.

Start with a dry run (no authentication or paid request):

```bash
uv run python scripts/runners/run_api_benchmark.py mistral --env-file .env \
  --data "$PDF_BENCHMARK_DATA" --output "$PDF_BENCHMARK_DATA/api-trial/mistral"
```

The three commands below **incur parsing charges**. Run them one at a time:

```bash
uv run python scripts/runners/run_api_benchmark.py mistral --env-file .env \
  --data "$PDF_BENCHMARK_DATA" --output "$PDF_BENCHMARK_DATA/api-trial/mistral" \
  --max-pages 32 --max-usd 1 --execute
uv run python scripts/runners/run_api_benchmark.py azure --env-file .env \
  --data "$PDF_BENCHMARK_DATA" --output "$PDF_BENCHMARK_DATA/api-trial/azure" \
  --max-pages 32 --max-usd 1 --execute
uv run python scripts/runners/run_api_benchmark.py google --env-file .env \
  --data "$PDF_BENCHMARK_DATA" --output "$PDF_BENCHMARK_DATA/api-trial/google" \
  --max-pages 32 --max-usd 1 --execute
```

At the recorded standard rates, 32 pages cost $0.064 for Mistral OCR 3 and $0.32 each
for Azure and Google: $0.704 combined, before taxes or account credits. `--max-usd`
checks the published-rate calculation before submission; it is not a provider billing cap.
The actual invoice may differ. The page cap prevents an accidental full-corpus run.
[Rates: Mistral](https://docs.mistral.ai/inference/pricing?currency=usd),
[Azure](https://azure.microsoft.com/en-us/pricing/details/document-intelligence/),
[Google](https://cloud.google.com/products/document-ai/pricing).

Each output directory stores the protocol and code/PDF hashes, exact submitted PDFs,
raw responses, original-page mappings, Markdown, heading predictions, timing and usage.
Timing covers submission, processing, polling and response saving. It excludes local
PDF preparation, credential checks, decoding and scoring. Azure polling uses five-second
intervals. These are client-observed cloud times, not isolated model inference times.

A completed document is reused without another paid request. An incomplete submission
stops the run and requires investigation; do not delete its request ledger and retry blindly.
Changed code or configuration requires a new run directory. Keep all these raw files outside Git.

To import a completed run and regenerate the comparison, run once per provider:

```bash
uv run python scripts/api_report.py --run "$PDF_BENCHMARK_DATA/api-trial/azure" \
  --data "$PDF_BENCHMARK_DATA"
uv run pdf-headings report
```

Replace `azure` with `mistral` or `google` for their imports. The importer rejects changed
PDFs, incomplete page mappings, modified raw responses and source-code hash mismatches.
It commits no credentials or full raw responses: only compact predictions and provenance
belong in the repository. The common scorer still uses the same 77 frozen heading labels.

## Older full-document adapters

Follow the [README installation](../README.md) first. On an ExFAT drive, use the
[documented native-filesystem Python environment](rebuild-heading-model.md).

The general CLI does **not** automatically load `.env`. Export the same external data
directory when downloading the inputs, and set it to the same value in `.env`:

```bash
export PDF_BENCHMARK_DATA="$PWD/../pdf-heading-api-trial"
uv run pdf-headings download
```

The download command fetches and verifies the four public PDFs. It does not call a paid API.
Check the runner's arguments without submitting documents:

```bash
uv run python scripts/runners/run_hosted_ocr.py --help
```

**The following commands submit every complete PDF in that data directory's
`corpus/manifest.json` and incur charges.** They process the full documents, not just
the 32 annotated pages. Run one provider at a time:

```bash
uv run python scripts/runners/run_hosted_ocr.py mistral --env-file .env
uv run python scripts/runners/run_hosted_ocr.py azure --env-file .env
```

Creating `.env` alone does not trigger a request. Missing credentials stop the runner.
These older commands use Mistral OCR 4.1 and Azure Layout over all 523 pages. They are not the new 32-page comparison above.

Results are written under `PDF_BENCHMARK_DATA/results/<document-id>/`:
raw response (`*.document.json`), Markdown (`*.md`), headings (`*.headings.json`)
and timing/usage (`*.run.json`). Existing raw responses are reused. Azure also saves its
operation reference to resume polling without submitting the same job again.
Keep operation references and full responses outside Git.

The existing runner has **no enforced monetary spending cap**. Check the manifest's
page counts and current provider rates before running. `estimated_api_cost_usd` is a
calculation from published rates, not a billing receipt. Store actual provider usage
alongside the run before reporting measured costs. An interrupted Mistral submission
without a saved response needs manual investigation before retrying: the provider may
already have charged for it.

## Verification and limits

Offline tests exercise credential loading, data-directory selection, missing credentials
and Azure job resumption without contacting providers:

```bash
uv run pytest tests/test_hosted.py tests/test_api_setup.py tests/test_api_benchmark.py tests/test_api_evidence.py -q
```

These checks do not establish that your key is valid or that a fresh paid run reproduces
published results. LlamaParse is still pending. A successful setup check is not a completed benchmark run.
