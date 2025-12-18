# Document Extraction Server

A Python FastAPI server that extracts content from documents (PDF, Word, PPT, Excel, etc.) using OCR and returns markdown.

## Features

- 📄 Support for multiple file formats (PDF, DOCX, PPTX, XLSX, etc.)
- 🔍 OCR-powered content extraction using GPT-4o-mini vision model
- ⚡ Async processing for better performance
- 📱 RESTful API designed for mobile app integration

## Prerequisites

1. **Python 3.9+**
2. **Poppler** (for PDF processing):
   ```bash
   # macOS
   brew install poppler
   
   # Ubuntu/Debian
   sudo apt-get install poppler-utils
   
   # Windows - Download from: https://github.com/oschwartz10612/poppler-windows/releases
   ```
3. **OpenAI API Key**

## Installation

```bash
# Clone or navigate to the project
cd doc-extraction-server

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env and add your OpenAI API key
```

## Running the Server

```bash
# Development mode with auto-reload
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The server will be available at `http://localhost:8000`

## API Endpoints

### Health Check
```bash
GET /
```

### Extract Document Content
```bash
POST /extract
Content-Type: multipart/form-data

file: <your-document>
```

**Example with curl:**
```bash
curl -X POST "http://localhost:8000/extract" \
  -H "accept: application/json" \
  -F "file=@/path/to/document.pdf"
```

**Response:**
```json
{
  "success": true,
  "file_name": "document.pdf",
  "completion_time_ms": 5432.5,
  "pages": [
    {
      "page": 1,
      "content": "# Extracted Markdown Content...",
      "content_length": 1234
    }
  ],
  "total_pages": 1,
  "input_tokens": 25000,
  "output_tokens": 500
}
```

## API Documentation

Interactive API docs available at:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Supported File Types

PDF, DOC, DOCX, ODT, RTF, TXT, HTML, XLS, XLSX, ODS, CSV, PPT, PPTX, ODP, and more.

## License

MIT
