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
| Mistral | `MISTRAL_API_KEY`: your Mistral Studio API key | Existing runner targets `mistral-ocr-4-1`. The requested `mistral-ocr-2512` configuration is not implemented yet. |
| Azure Document Intelligence | `AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT`: the resource's HTTPS endpoint; `AZURE_DOCUMENT_INTELLIGENCE_KEY`: its key | Existing runner uses `prebuilt-layout`, API `2024-11-30`, Markdown output. |
| LlamaParse | `LLAMA_CLOUD_API_KEY`: your LlamaCloud API key | Setup only; adapter not implemented yet. |
| Google Document AI | Project, processor, location, processor version and bucket in the template's `GOOGLE_*` fields | Setup only; adapter not implemented yet. Authentication uses Google credentials outside the repository. |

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

For Google, use local Application Default Credentials (ADC):

```bash
gcloud auth application-default login
gcloud auth application-default set-quota-project YOUR_PROJECT_ID
```

Google stores these credentials in its local configuration directory, outside this repo.
A Gemini API key is not the credential used by this Document AI workflow. Do not copy
the generated credential JSON into the checkout or `.env`.

## Run the supported adapters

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
These commands use Mistral OCR 4.1 and Azure Layout; they do not run OCR 3, Google or LlamaParse.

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
uv run pytest tests/test_hosted.py -q
```

These checks do not establish that your key is valid or that a fresh paid run reproduces
published results. Google, LlamaParse and Mistral OCR 3 still need implemented, tested
adapters before a blog reader can run those configurations end to end.
