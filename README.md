# Microsoft Agent Framework Multi-Agent Console App

## Project Overview
This project is a production-ready, terminal-based multi-agent AI application built with the latest Microsoft Agent Framework (Python SDK) and Azure OpenAI.

Execution pipeline:

1. User submits a request in the terminal.
2. Writer Agent generates a detailed Markdown draft.
3. Reviewer Agent receives only the writer output and improves grammar, clarity, formatting, technical quality, and tone.
4. The reviewed response is printed to the terminal.

## Architecture Diagram
```mermaid
flowchart TD
    U[User Input] --> W[Writer Agent]
    W --> R[Reviewer Agent]
    R --> F[Final Reviewed Response]
```

## Folder Structure
```text
project/
|-- agents/
|   |-- __init__.py
|   |-- writer_agent.py
|   `-- reviewer_agent.py
|-- prompts/
|   |-- writer.yaml
|   `-- reviewer.yaml
|-- config/
|   |-- settings.py
|   |-- logging_config.py
|   `-- prompt_loader.py
|-- utils/
|   |-- __init__.py
|   `-- helpers.py
|-- logs/
|-- .env
|-- .env.example
|-- requirements.txt
|-- Dockerfile
|-- docker-compose.yml
|-- .gitignore
`-- main.py
```

## Installation

### Python Setup
Use Python 3.12 or newer.

```bash
python --version
```

### Virtual Environment
```bash
python -m venv .venv
.venv\\Scripts\\activate
```

### Install Dependencies
```bash
pip install -r requirements.txt
```

## Azure OpenAI Configuration
Populate `.env` using `.env.example`:

- `AZURE_OPENAI_ENDPOINT`
- `AZURE_OPENAI_API_KEY`
- `AZURE_OPENAI_CHAT_DEPLOYMENT_NAME`
- `AZURE_OPENAI_API_VERSION`

## YAML Prompt Configuration
Prompts are managed in YAML files:

- `prompts/writer.yaml`
- `prompts/reviewer.yaml`

The `PromptLoader` validates mandatory fields and builds final system prompts consumed by agents.

Required YAML sections:

- `agent`
- `system_prompt`
- `instructions`
- `constraints`
- `input_expectations`
- `output_expectations`
- `response_format`

Optional sections:

- `examples`
- `model_parameters`

## Running Locally
```bash
python main.py
```

## Running with Docker
```bash
docker build -t maf-console-app .
docker run --rm -it --env-file .env -v ${PWD}/logs:/app/logs maf-console-app
```

## Running with Docker Compose
```bash
docker compose up --build
```

## Example Terminal Session
```text
---------------------------------------------------
Microsoft Agent Framework Demo
---------------------------------------------------

Enter your request:

> Explain Azure Container Apps

Writer Agent Running...

Writer Agent Completed

Reviewer Agent Running...

Reviewer Agent Completed

---------------------------------------------------
FINAL RESPONSE
---------------------------------------------------

## Azure Container Apps
...
```

## Logging
Application logs are written to `logs/app.log` and include:

- Application Started
- User Prompt Received
- Writer Started / Completed
- Reviewer Started / Completed
- Execution Time
- Errors and warnings

## Troubleshooting

- Missing `.env`: copy `.env.example` to `.env` and set all required values.
- Missing or invalid YAML: verify files in `prompts/` and required sections.
- Authentication errors: verify endpoint, API key, deployment name, and API version.
- Timeout/network issues: retry and validate outbound connectivity to Azure OpenAI endpoint.

## Future Enhancements

1. Add new agents (Planner, Researcher, Validator, Summarizer) via new YAML files and dedicated classes.
2. Add retry/backoff policies and distributed tracing.
3. Support multi-turn interactive sessions.
4. Add unit/integration tests and CI pipelines.
