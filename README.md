# ESRL Notes System

Esrl is a learning platform that helps you to deal with your lengthy notes and topics to be covered in a single night.

## Features

- 📄 **PDF Processing**: Automatically extract and chunk text from PDF documents
- 🔍 **Semantic Search**: Find relevant content using vector similarity search
- 🤖 **AI-Powered Answers**: Get intelligent responses using Google Gemini
- 🌐 **REST API**: FastAPI-based endpoints for integration
- 🎨 **Web Interface**: Streamlit app for easy interaction
- 🔄 **Workflow Management**: Inngest for reliable background processing

## Prerequisites

- Python 3.8+
- Docker (for Qdrant vector database)
- Node.js (for Inngest CLI)
- Google AI API Key

## Setup Instructions

### 1. Clone the Repository

```bash
git clone <your-repo-url>
cd esrl_start
```

### 2. Create and Activate Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate
# On Windows:
# venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Environment Configuration

Create a `.env` file in the project root:

```env
GOOGLE_API_KEY=your_google_ai_api_key_here
```

To get a Google AI API key:
1. Visit [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Create a new API key
3. Copy it to your `.env` file

### 5. Start Qdrant Vector Database

```bash
docker run -d --name qdrantRagDb -p 6333:6333 -v "./qdrant_storage:/qdrant/storage" qdrant/qdrant
```

This will:
- Run Qdrant in a Docker container
- Expose it on port 6333
- Persist data in the local `qdrant_storage` directory

### 6. Start the FastAPI Server

```bash
uvicorn main:app --reload
```

The API will be available at `http://127.0.0.1:8000`

### 7. Start Inngest Development Server

In a new terminal (keep the virtual environment activated):

```bash
npx inngest-cli@latest dev -u http://127.0.0.1:8000/api/inngest --no-discovery
```

This starts the Inngest development environment for workflow orchestration.

### 8. Start Streamlit Web Interface (Optional)

In another terminal (keep the virtual environment activated):

```bash
streamlit run streamlit_app.py
```

The web interface will be available at `http://localhost:8501`

## Usage

### API Endpoints

#### 1. Ingest PDF Document

**Endpoint**: `POST /api/inngest` (via Inngest event)

**Event**: `esrl/ingest_pdf`

**Payload**:
```json
{
  "name": "esrl/ingest_pdf",
  "data": {
    "pdf_path": "/path/to/your/document.pdf",
    "source_id": "optional_unique_identifier"
  }
}
```

#### 2. Query Documents

**Endpoint**: `POST /api/inngest` (via Inngest event)

**Event**: `esrl/query_pdf`

**Payload**:
```json
{
  "name": "esrl/query_pdf",
  "data": {
    "question": "Your question here",
    "top_k": 5
  }
}
```

### Using the Streamlit Interface

1. Navigate to `http://localhost:8501`
2. Upload a PDF document
3. Wait for processing to complete
4. Ask questions about the document content
5. Get AI-powered answers with source references

### Example Workflow

1. **Upload a PDF**: Use the Streamlit interface or send an ingest event
2. **Wait for Processing**: The system will chunk the document and create embeddings
3. **Ask Questions**: Query the document using natural language
4. **Get Answers**: Receive contextual answers powered by Gemini AI

## Project Structure

```
esrl_start/
├── main.py                 # FastAPI app with Inngest functions
├── data_processor.py       # PDF reading and embedding functions
├── vector_db.py           # Qdrant vector database wrapper
├── models.py              # Pydantic models for data validation
├── streamlit_app.py       # Web interface
├── requirements.txt       # Python dependencies
├── .env                   # Environment variables (create this)
├── qdrant_storage/        # Qdrant data persistence
└── uploads/               # Uploaded files (if using file uploads)
```

## Technology Stack

- **FastAPI**: Modern Python web framework for APIs
- **Inngest**: Workflow orchestration and background job processing
- **Google Gemini**: AI model for embeddings and text generation
- **Qdrant**: Vector database for similarity search
- **Streamlit**: Web interface framework
- **LlamaIndex**: Document processing and text splitting

## Troubleshooting

### Common Issues

1. **Qdrant Connection Error**:
   - Ensure Docker is running
   - Check if port 6333 is available
   - Verify the Qdrant container is running: `docker ps`

2. **Google AI API Errors**:
   - Verify your API key in the `.env` file
   - Check your API quota and billing status
   - Ensure the API key has the necessary permissions

3. **Inngest Connection Issues**:
   - Make sure the FastAPI server is running on port 8000
   - Verify the Inngest CLI is pointing to the correct URL
   - Check for any firewall restrictions

4. **Module Import Errors**:
   - Ensure the virtual environment is activated
   - Install dependencies: `pip install -r requirements.txt`
   - Check Python version compatibility

### Useful Commands

```bash
# Check Qdrant status
curl http://localhost:6333/collections

# View Qdrant logs
docker logs qdrantRagDb

# Restart Qdrant
docker restart qdrantRagDb

# Check FastAPI docs
# Visit http://127.0.0.1:8000/docs

# View Inngest dashboard
# Visit the URL provided by the Inngest CLI
```

## Dockerized Setup

All runtime dependencies (FastAPI backend, Streamlit UI, Qdrant, Inngest dev server, Ollama LLM, and FFmpeg) can be launched with Docker.

1. Create the `.env` file described above so the containers can read your API keys.
2. Build and start the stack:

```bash
docker compose up --build
```

This brings up the following services:

- `api`: FastAPI + Inngest handlers on port `8000` (talks to Qdrant via the internal network)
- `streamlit`: Streamlit UI on port `8501` (uses the shared `uploads`/`outputs` volumes and FFmpeg inside the image)
- `inngest-dev`: Runs `npx inngest-cli dev` on port `8288` so Inngest events are coordinated
- `qdrant`: Vector database with persistent data in the `qdrant_storage` named volume
- `ollama`: LLM runtime exposed on port `11434` (video generation relies on this)

The FastAPI and Streamlit containers export `INNGEST_API_BASE_URL=http://inngest-dev:8288/` (and the matching event URL) so that the SDK registers functions with the bundled Inngest Dev Server instead of trying to reach `127.0.0.1` inside each container.

Uploads, generated videos, and vector storage are mounted as named volumes so both the API and Streamlit containers can read the same files. FFmpeg/ffprobe are installed in the base image, so video rendering works without additional setup.

### Pull the Ollama model (first run only)

The Ollama container ships without models. After `docker compose up` is running, execute:

```bash
docker compose exec ollama ollama pull llama3.1:8b
```

You can change the model name via the `OLLAMA_MODEL` environment variable (see `docker-compose.yml`).

When you're done, stop everything with `docker compose down` (add `-v` if you also want to remove the named volumes).
