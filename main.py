"""
Document Extraction Server
A FastAPI server that extracts content from documents using py-zerox OCR.
"""

import os
import tempfile
import asyncio
from pathlib import Path
from typing import Optional, List
from contextlib import asynccontextmanager

from fastapi import FastAPI, UploadFile, File, HTTPException, Security, Depends
from fastapi.security import APIKeyHeader
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# API Key Security
API_KEY_HEADER = APIKeyHeader(name="X-API-Key", auto_error=False)

def get_valid_api_keys() -> set:
    """Get valid API keys from environment."""
    keys_str = os.getenv("API_KEYS", "")
    if not keys_str:
        return set()
    return set(key.strip() for key in keys_str.split(",") if key.strip())

async def verify_api_key(api_key: str = Security(API_KEY_HEADER)) -> str:
    """Verify the API key from request header."""
    valid_keys = get_valid_api_keys()
    
    # If no API keys configured, allow all requests (development mode)
    if not valid_keys:
        return "dev-mode"
    
    if not api_key:
        raise HTTPException(
            status_code=401,
            detail={"success": False, "error": "Missing API key", "detail": "X-API-Key header required"}
        )
    
    if api_key not in valid_keys:
        raise HTTPException(
            status_code=403,
            detail={"success": False, "error": "Invalid API key", "detail": "The provided API key is not valid"}
        )
    
    return api_key

# Load environment variables
load_dotenv()

# Supported file extensions
SUPPORTED_EXTENSIONS = {
    ".pdf", ".doc", ".docx", ".odt", ".ott", ".rtf", ".txt",
    ".html", ".htm", ".xml", ".wps", ".wpd",
    ".xls", ".xlsx", ".ods", ".ots", ".csv", ".tsv",
    ".ppt", ".pptx", ".odp", ".otp",
    ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tiff", ".webp"
}

# Custom prompt for clean plain text extraction (no markdown syntax)
CLEAN_TEXT_PROMPT = """Extract ALL text content from this document page.

Rules:
- Return ONLY the plain text content, exactly as it appears
- Do NOT use any markdown formatting (no #, *, **, >, |, ---, etc.)
- Do NOT add headers with # symbols
- Do NOT format tables with | pipes
- Preserve the natural reading order and paragraph structure
- Keep line breaks between paragraphs
- For tables, present data in a readable format with spacing or colons
- Remove any visual artifacts or page numbers if possible
- Return clean, human-readable text only"""


# Pydantic models for response
class PageContent(BaseModel):
    """Represents extracted content from a single page."""
    page: int
    content: str
    content_length: int


class ExtractionResponse(BaseModel):
    """Response model for document extraction."""
    success: bool
    file_name: str
    completion_time_ms: float
    pages: List[PageContent]
    total_pages: int
    input_tokens: int
    output_tokens: int


class ErrorResponse(BaseModel):
    """Error response model."""
    success: bool = False
    error: str
    detail: Optional[str] = None


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    message: str


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key == "your-openai-api-key-here":
        print("⚠️  WARNING: OPENAI_API_KEY not configured. Document extraction will fail.")
    else:
        print("✅ OpenAI API key configured")
    
    # Check API key auth
    valid_keys = get_valid_api_keys()
    if valid_keys:
        print(f"🔐 API key authentication enabled ({len(valid_keys)} key(s))")
    else:
        print("⚠️  WARNING: No API_KEYS configured. Server is open to all requests!")
    
    print("🚀 Document Extraction Server started")
    yield
    # Shutdown
    print("👋 Server shutting down")


# Create FastAPI app
app = FastAPI(
    title="Document Extraction Server",
    description="Extract content from documents (PDF, Word, PPT, etc.) using OCR",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware for mobile app access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(
        status="ok",
        message="Document Extraction Server is running"
    )


@app.post("/extract", response_model=ExtractionResponse, responses={
    400: {"model": ErrorResponse},
    401: {"model": ErrorResponse},
    403: {"model": ErrorResponse},
    500: {"model": ErrorResponse}
})
async def extract_document(
    file: UploadFile = File(...),
    api_key: str = Depends(verify_api_key)
):
    """
    Extract content from an uploaded document.
    
    Supported formats: PDF, DOC, DOCX, PPT, PPTX, XLS, XLSX, ODT, RTF, and more.
    
    Returns the document content as markdown.
    """
    # Validate file extension
    file_ext = Path(file.filename).suffix.lower() if file.filename else ""
    if file_ext not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail={
                "success": False,
                "error": "Unsupported file type",
                "detail": f"Supported types: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
            }
        )
    
    # Check API key
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key == "your-openai-api-key-here":
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "error": "Server configuration error",
                "detail": "OPENAI_API_KEY is not configured"
            }
        )
    
    # Save uploaded file to temp directory
    temp_dir = tempfile.mkdtemp()
    temp_file_path = os.path.join(temp_dir, file.filename)
    
    try:
        # Write uploaded file to temp location
        content = await file.read()
        with open(temp_file_path, "wb") as f:
            f.write(content)
        
        # For non-PDF/non-image files, convert to PDF first using LibreOffice
        # py-zerox's built-in conversion is buggy, so we handle it manually
        file_to_process = temp_file_path
        converted_pdf_path = None
        
        non_pdf_extensions = {
            ".doc", ".docx", ".odt", ".ott", ".rtf", ".txt",
            ".html", ".htm", ".xml", ".wps", ".wpd",
            ".xls", ".xlsx", ".ods", ".ots", ".csv", ".tsv",
            ".ppt", ".pptx", ".odp", ".otp"
        }
        
        if file_ext in non_pdf_extensions:
            import subprocess
            import shutil
            
            # Check if libreoffice is available
            libreoffice_path = shutil.which("libreoffice") or shutil.which("soffice")
            if not libreoffice_path:
                raise HTTPException(
                    status_code=500,
                    detail={
                        "success": False,
                        "error": "Missing system dependency",
                        "detail": "LibreOffice is required to process non-PDF files. Please install it."
                    }
                )
            
            # Convert to PDF using LibreOffice
            pdf_output_dir = temp_dir
            proc = await asyncio.create_subprocess_exec(
                libreoffice_path, "--headless", "--convert-to", "pdf",
                "--outdir", pdf_output_dir, temp_file_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await proc.communicate()
            
            if proc.returncode != 0:
                raise HTTPException(
                    status_code=500,
                    detail={
                        "success": False,
                        "error": "Conversion failed",
                        "detail": f"LibreOffice conversion error: {stderr.decode()}"
                    }
                )
            
            # Find the converted PDF
            pdf_filename = Path(file.filename).stem + ".pdf"
            converted_pdf_path = os.path.join(pdf_output_dir, pdf_filename)
            
            if not os.path.exists(converted_pdf_path):
                raise HTTPException(
                    status_code=500,
                    detail={
                        "success": False,
                        "error": "Conversion failed",
                        "detail": "PDF conversion completed but output file not found"
                    }
                )
            
            file_to_process = converted_pdf_path
        
        # Import py-zerox (lazy import to speed up startup)
        from pyzerox import zerox
        
        # Get configuration from environment
        model = os.getenv("MODEL", "gpt-4o-mini")
        concurrency = int(os.getenv("CONCURRENCY", "10"))
        
        # Run zerox extraction with clean text prompt
        result = await zerox(
            file_path=file_to_process,
            model=model,
            cleanup=True,
            concurrency=concurrency,
            maintain_format=False,
            custom_system_prompt=CLEAN_TEXT_PROMPT
        )
        
        # Build response
        pages = [
            PageContent(
                page=page.page,
                content=page.content,
                content_length=page.content_length
            )
            for page in result.pages
        ]
        
        return ExtractionResponse(
            success=True,
            file_name=result.file_name,
            completion_time_ms=result.completion_time,
            pages=pages,
            total_pages=len(pages),
            input_tokens=result.input_tokens,
            output_tokens=result.output_tokens
        )
        
    except ImportError as e:
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "error": "Missing dependency",
                "detail": f"py-zerox not installed correctly: {str(e)}"
            }
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "error": "Extraction failed",
                "detail": str(e)
            }
        )
    finally:
        # Cleanup temp files
        try:
            import shutil
            if os.path.exists(temp_dir):
                shutil.rmtree(temp_dir, ignore_errors=True)
        except Exception:
            pass


# Custom system prompt for structured JSON extraction
STRUCTURED_EXTRACTION_PROMPT = """You are a document content extractor. Extract ALL content from this document page as structured JSON.

Return a JSON object with a "elements" array containing each content element in order of appearance.

Each element must have a "type" field. Supported types and their fields:

1. "heading": {"type": "heading", "level": 1-6, "text": "..."}
2. "paragraph": {"type": "paragraph", "text": "..."}
3. "list": {"type": "list", "style": "bullet|numbered", "items": ["item1", "item2"]}
4. "table": {"type": "table", "headers": ["col1", "col2"], "rows": [["cell1", "cell2"], ...]}
5. "image": {"type": "image", "caption": "description of image if any"}
6. "quote": {"type": "quote", "text": "..."}
7. "code": {"type": "code", "language": "...", "content": "..."}

Rules:
- Extract ALL visible text content
- Preserve the exact order of elements
- For tables, extract ALL rows and columns accurately
- Return ONLY valid JSON, no markdown or explanations
- If unsure about element type, use "paragraph"

Example output:
{"elements": [{"type": "heading", "level": 1, "text": "Title"}, {"type": "paragraph", "text": "Some text..."}]}"""


# Pydantic models for structured response
class StructuredElement(BaseModel):
    """Base model for structured content elements."""
    type: str
    # Additional fields vary by type, so we use a flexible approach
    
class StructuredPageContent(BaseModel):
    """Represents structured content from a single page."""
    page: int
    elements: List[dict]  # List of structured elements
    raw_json: str  # Original JSON string for debugging

class StructuredExtractionResponse(BaseModel):
    """Response model for structured document extraction."""
    success: bool
    file_name: str
    completion_time_ms: float
    pages: List[StructuredPageContent]
    total_pages: int
    input_tokens: int
    output_tokens: int


@app.post("/extract/structured", response_model=StructuredExtractionResponse, responses={
    400: {"model": ErrorResponse},
    401: {"model": ErrorResponse},
    403: {"model": ErrorResponse},
    500: {"model": ErrorResponse}
})
async def extract_document_structured(
    file: UploadFile = File(...),
    api_key: str = Depends(verify_api_key)
):
    """
    Extract content from an uploaded document as structured JSON.
    
    Returns content with typed elements: headings, paragraphs, tables, lists, etc.
    Each element has a type and appropriate fields for that type.
    """
    import json as json_module
    
    # Validate file extension
    file_ext = Path(file.filename).suffix.lower() if file.filename else ""
    if file_ext not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail={
                "success": False,
                "error": "Unsupported file type",
                "detail": f"Supported types: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
            }
        )
    
    # Check API key
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key == "your-openai-api-key-here":
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "error": "Server configuration error",
                "detail": "OPENAI_API_KEY is not configured"
            }
        )
    
    # Save uploaded file to temp directory
    temp_dir = tempfile.mkdtemp()
    temp_file_path = os.path.join(temp_dir, file.filename)
    
    try:
        # Write uploaded file to temp location
        content = await file.read()
        with open(temp_file_path, "wb") as f:
            f.write(content)
        
        # For non-PDF/non-image files, convert to PDF first using LibreOffice
        file_to_process = temp_file_path
        
        non_pdf_extensions = {
            ".doc", ".docx", ".odt", ".ott", ".rtf", ".txt",
            ".html", ".htm", ".xml", ".wps", ".wpd",
            ".xls", ".xlsx", ".ods", ".ots", ".csv", ".tsv",
            ".ppt", ".pptx", ".odp", ".otp"
        }
        
        if file_ext in non_pdf_extensions:
            import shutil
            
            libreoffice_path = shutil.which("libreoffice") or shutil.which("soffice")
            if not libreoffice_path:
                raise HTTPException(
                    status_code=500,
                    detail={
                        "success": False,
                        "error": "Missing system dependency",
                        "detail": "LibreOffice is required to process non-PDF files."
                    }
                )
            
            pdf_output_dir = temp_dir
            proc = await asyncio.create_subprocess_exec(
                libreoffice_path, "--headless", "--convert-to", "pdf",
                "--outdir", pdf_output_dir, temp_file_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            await proc.communicate()
            
            pdf_filename = Path(file.filename).stem + ".pdf"
            converted_pdf_path = os.path.join(pdf_output_dir, pdf_filename)
            
            if os.path.exists(converted_pdf_path):
                file_to_process = converted_pdf_path
        
        # Import py-zerox
        from pyzerox import zerox
        
        # Get configuration
        model = os.getenv("MODEL", "gpt-4o-mini")
        concurrency = int(os.getenv("CONCURRENCY", "10"))
        
        # Run zerox with custom structured prompt
        result = await zerox(
            file_path=file_to_process,
            model=model,
            cleanup=True,
            concurrency=concurrency,
            maintain_format=False,
            custom_system_prompt=STRUCTURED_EXTRACTION_PROMPT
        )
        
        # Parse JSON from each page
        structured_pages = []
        for page in result.pages:
            raw_content = page.content.strip()
            
            # Try to parse JSON from the response
            elements = []
            try:
                # Handle potential markdown code blocks
                if raw_content.startswith("```"):
                    # Extract JSON from code block
                    lines = raw_content.split("\n")
                    json_lines = []
                    in_block = False
                    for line in lines:
                        if line.startswith("```") and not in_block:
                            in_block = True
                            continue
                        elif line.startswith("```") and in_block:
                            break
                        elif in_block:
                            json_lines.append(line)
                    raw_content = "\n".join(json_lines)
                
                parsed = json_module.loads(raw_content)
                if isinstance(parsed, dict) and "elements" in parsed:
                    elements = parsed["elements"]
                elif isinstance(parsed, list):
                    elements = parsed
                else:
                    elements = [parsed]
            except json_module.JSONDecodeError:
                # If JSON parsing fails, wrap content as paragraph
                elements = [{"type": "paragraph", "text": page.content}]
            
            structured_pages.append(StructuredPageContent(
                page=page.page,
                elements=elements,
                raw_json=raw_content
            ))
        
        return StructuredExtractionResponse(
            success=True,
            file_name=result.file_name,
            completion_time_ms=result.completion_time,
            pages=structured_pages,
            total_pages=len(structured_pages),
            input_tokens=result.input_tokens,
            output_tokens=result.output_tokens
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "error": "Extraction failed",
                "detail": str(e)
            }
        )
    finally:
        try:
            import shutil
            if os.path.exists(temp_dir):
                shutil.rmtree(temp_dir, ignore_errors=True)
        except Exception:
            pass


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

