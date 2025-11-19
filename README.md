# Invoice LLM Parser

A FastAPI web app to upload PDF invoices, extract structured data using a local LLM (Ollama), and store/display the results in PostgreSQL. The application uses a microservices architecture with Kafka for message queuing and MinIO for object storage.

## Prerequisites

- **Docker & Docker Compose**: The entire stack runs in containers.
- **Ollama**: You must have [Ollama](https://ollama.ai/) installed and running on your host machine.
  - Ensure you have pulled the model you intend to use (default: `gpt-oss:latest`, but you can use `llama3`, `mistral`, etc.).
  - Example: `ollama pull llama3`

## Stack

- **Web**: FastAPI application for UI and file uploads.
- **Worker**: Background worker for processing PDFs and LLM extraction.
- **PostgreSQL**: Database for storing structured invoice data.
- **Kafka**: Message broker for decoupling uploads from processing (KRaft mode).
- **MinIO**: S3-compatible storage for PDF files.

## Setup & Run

1. **Configure Environment**
   The `docker-compose.yml` comes pre-configured for local development.
   
   By default, it assumes:
   - Ollama is running on the host at port `11434`.
   - The model to use is `gpt-oss:latest`. You can change this in `app/config.py` or by setting `OLLAMA_MODEL` environment variable in `docker-compose.yml`.
   - `OPENAI_API_KEY` is set to "ollama" (required by the client library but not used for auth).

2. **Start the Stack**
   Run the following command to build and start all services:

   ```bash
   docker compose up --build
   ```

   *Note: If you are on Linux, you may need to add `extra_hosts` to the `worker` service in `docker-compose.yml` to access the host's Ollama instance.*

3. **Access the Application**
   - Open your browser to **http://localhost:8000**
   - MinIO Console: http://localhost:9001 (User/Pass: `minioadmin` / `minioadmin`)

## Usage

1. Go to the home page.
2. Use the "Upload Invoice" form to select a PDF file.
3. The file is uploaded to MinIO, and a job is queued in Kafka.
4. The background worker processes the file, extracts text, queries the LLM, and updates the database.
5. Refresh the page to see the extracted details in the table.
