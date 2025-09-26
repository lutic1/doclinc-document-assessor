#!/usr/bin/env python3
"""
FastAPI backend server to bridge the frontend with Docling document processing
"""

import os
import sys
import logging
import tempfile
import zipfile
import shutil
import json
import traceback
import asyncio
import httpx
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime
from dotenv import load_dotenv

import uvicorn
from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# Load environment variables
load_dotenv()

# Add the docling package to Python path
sys.path.insert(0, str(Path(__file__).parent / "docling"))

try:
    from docling.document_converter import (
        DocumentConverter, PdfFormatOption, WordFormatOption,
        PowerpointFormatOption, ExcelFormatOption, HTMLFormatOption,
        MarkdownFormatOption
    )
    from docling.datamodel.base_models import InputFormat, ConversionStatus
    from docling.datamodel.pipeline_options import PdfPipelineOptions
    from docling.backend.docling_parse_v2_backend import DoclingParseV2DocumentBackend
    from docling_core.types.doc import ImageRefMode
except ImportError as e:
    print(f"Failed to import Docling modules: {e}")
    print("Make sure you have installed Docling and its dependencies")
    sys.exit(1)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Docling API Server", version="1.0.0")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files for frontend
frontend_dir = Path(__file__).parent.parent / "Frontend"
if frontend_dir.exists():
    app.mount("/static", StaticFiles(directory=str(frontend_dir)), name="static")

# Environment Configuration
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE_MB", "50"))
DEFAULT_THREADS = int(os.getenv("DEFAULT_THREADS", "4"))
MAX_THREADS = int(os.getenv("MAX_THREADS", "16"))
DOCUMENT_TIMEOUT = int(os.getenv("DOCUMENT_TIMEOUT", "300"))

# Data models
class ProcessingRequest(BaseModel):
    # Export Options
    export_format: str = "markdown"  # markdown, json, text
    
    # Processing Options
    threads: int = DEFAULT_THREADS
    
    # Basic Processing
    enable_ocr: bool = True
    enable_table_structure: bool = True
    
    # OCR Configuration
    ocr_engine: str = "EasyOCR"  # EasyOCR, Tesseract
    ocr_language: str = "English"  # English, Spanish, German, etc.
    
    # Enrichment Features
    code_understanding: bool = False
    formula_understanding: bool = False
    picture_classification: bool = False
    picture_description: bool = False
    
    # OCR Enhancement Options
    ocr_enhancement: bool = False
    auto_deskew: bool = False
    noise_reduction: bool = False
    contrast_enhancement: bool = False
    
    # Language Settings
    ui_language: str = "English"  # UI language selection
    
    # Advanced Options (mapped from frontend toggles)
    force_ocr: bool = False
    table_mode: str = "accurate"  # accurate, fast
    pdf_backend: str = "dlparse_v2"  # dlparse_v1, dlparse_v2, dlparse_v4, pypdfium2
    
    # VLM Options (for advanced processing)
    vlm_model: str = "granitedocling"  # granitedocling, smoldocling, etc.
    
    # Additional processing flags
    generate_page_images: bool = False
    enable_chunking: bool = False
    chunk_size: int = 1000

class DocumentScore(BaseModel):
    ai_readiness: int
    content_quality: int
    search_readiness: int
    assessment: str
    recommendations: str

# Global storage for processed documents (in production, use a database)
processed_documents: Dict[str, Dict] = {}
document_counter = 0

def get_next_document_id() -> str:
    """Generate a unique document ID"""
    global document_counter
    document_counter += 1
    return f"doc_{document_counter}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

def setup_docling_converter(processing_options: ProcessingRequest) -> DocumentConverter:
    """Setup the Docling document converter with the specified options"""
    
    from docling.datamodel.accelerator_options import AcceleratorOptions, AcceleratorDevice
    from docling.datamodel.pipeline_options import (
        EasyOcrOptions, OcrOptions, TableFormerMode, PdfBackend
    )
    from docling.backend.docling_parse_backend import DoclingParseDocumentBackend
    from docling.backend.docling_parse_v4_backend import DoclingParseV4DocumentBackend
    from docling.backend.pypdfium2_backend import PyPdfiumDocumentBackend
    
    # Setup OCR options based on frontend selections
    ocr_options: OcrOptions
    if processing_options.ocr_engine.lower() == "tesseract":
        from docling.datamodel.pipeline_options import TesseractOcrOptions
        ocr_options = TesseractOcrOptions(
            force_full_page_ocr=processing_options.force_ocr,
            lang=[processing_options.ocr_language.lower()[:2]]  # Convert to language code
        )
    else:  # Default to EasyOCR
        ocr_options = EasyOcrOptions(
            force_full_page_ocr=processing_options.force_ocr,
            lang=[processing_options.ocr_language.lower()[:2]]
        )
    
    # Configure accelerator options
    accelerator_options = AcceleratorOptions(
        num_threads=min(processing_options.threads, MAX_THREADS),
        device=AcceleratorDevice.AUTO
    )
    
    # Configure pipeline options with all frontend mappings
    pipeline_options = PdfPipelineOptions(
        # Basic toggles from frontend
        do_ocr=processing_options.enable_ocr,
        ocr_options=ocr_options,
        do_table_structure=processing_options.enable_table_structure,
        
        # Enrichment features from frontend checkboxes
        do_code_enrichment=processing_options.code_understanding,
        do_formula_enrichment=processing_options.formula_understanding,
        do_picture_description=processing_options.picture_description,
        do_picture_classification=processing_options.picture_classification,
        
        # Advanced options
        accelerator_options=accelerator_options,
        document_timeout=DOCUMENT_TIMEOUT,
        
        # Image generation (for exports)
        generate_page_images=processing_options.generate_page_images or 
                            processing_options.export_format != "text",
        generate_picture_images=processing_options.picture_description,
        images_scale=2 if processing_options.export_format != "text" else 1,
    )
    
    # Configure table structure options
    table_mode = TableFormerMode.ACCURATE if processing_options.table_mode == "accurate" else TableFormerMode.FAST
    pipeline_options.table_structure_options.mode = table_mode
    pipeline_options.table_structure_options.do_cell_matching = True
    
    # Select PDF backend based on frontend option
    backend_map = {
        "dlparse_v1": DoclingParseDocumentBackend,
        "dlparse_v2": DoclingParseV2DocumentBackend,
        "dlparse_v4": DoclingParseV4DocumentBackend,
        "pypdfium2": PyPdfiumDocumentBackend
    }
    backend = backend_map.get(processing_options.pdf_backend, DoclingParseV2DocumentBackend)
    
    # Configure format options for all supported formats
    pdf_format_option = PdfFormatOption(
        pipeline_options=pipeline_options,
        backend=backend,
    )
    
    # Simple pipeline options for office documents
    from docling.datamodel.pipeline_options import ConvertPipelineOptions
    simple_format_option = ConvertPipelineOptions(
        do_picture_description=processing_options.picture_description,
        do_picture_classification=processing_options.picture_classification,
    )
    
    # Create comprehensive format options mapping
    format_options = {
        InputFormat.PDF: pdf_format_option,
        InputFormat.IMAGE: pdf_format_option,
        InputFormat.DOCX: WordFormatOption(pipeline_options=simple_format_option),
        InputFormat.PPTX: PowerpointFormatOption(pipeline_options=simple_format_option),
        InputFormat.XLSX: ExcelFormatOption(pipeline_options=simple_format_option),
        InputFormat.HTML: HTMLFormatOption(pipeline_options=simple_format_option),
        InputFormat.MD: MarkdownFormatOption(pipeline_options=simple_format_option),
    }
    
    converter = DocumentConverter(
        allowed_formats=list(InputFormat),
        format_options=format_options
    )
    
    return converter

@app.get("/")
async def serve_frontend():
    """Serve the frontend HTML file"""
    frontend_file = frontend_dir / "Frontend.html"
    if frontend_file.exists():
        return FileResponse(str(frontend_file))
    else:
        raise HTTPException(status_code=404, detail="Frontend file not found")

@app.post("/api/upload")
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    processing_options: str = Form(...)
):
    """Upload and process a document"""
    
    try:
        # Parse processing options
        options = ProcessingRequest.parse_raw(processing_options)
        
        # Generate document ID
        doc_id = get_next_document_id()
        
        # Create temporary directory for this document
        temp_dir = Path(tempfile.mkdtemp(prefix=f"docling_{doc_id}_"))
        
        # Save uploaded file
        input_file = temp_dir / file.filename
        with open(input_file, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Store document info
        processed_documents[doc_id] = {
            "id": doc_id,
            "filename": file.filename,
            "status": "processing",
            "temp_dir": str(temp_dir),
            "input_file": str(input_file),
            "processing_options": options.dict(),
            "created_at": datetime.now().isoformat(),
            "text_content": "",
            "results": {}
        }
        
        # Process document in background
        background_tasks.add_task(process_document_background, doc_id, str(input_file), options)
        
        return {"document_id": doc_id, "status": "processing", "message": "Document uploaded and processing started"}
        
    except Exception as e:
        logger.error(f"Error uploading document: {e}")
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Failed to upload document: {str(e)}")

async def process_document_background(doc_id: str, input_file: str, options: ProcessingRequest):
    """Background task to process document with Docling"""
    
    try:
        logger.info(f"Starting processing for document {doc_id}")
        
        # Update status
        processed_documents[doc_id]["status"] = "processing"
        
        # Setup converter
        converter = setup_docling_converter(options)
        
        # Convert document
        result = converter.convert(input_file)
        
        if result.status == ConversionStatus.SUCCESS:
            # Extract text content
            text_content = result.document.export_to_markdown()
            processed_documents[doc_id]["text_content"] = text_content
            
            # Save results in different formats
            temp_dir = Path(processed_documents[doc_id]["temp_dir"])
            results_dir = temp_dir / "results"
            results_dir.mkdir(exist_ok=True)
            
            # Save as markdown
            md_file = results_dir / f"{Path(input_file).stem}.md"
            result.document.save_as_markdown(md_file, image_mode=ImageRefMode.REFERENCED)
            
            # Save as JSON
            json_file = results_dir / f"{Path(input_file).stem}.json"
            result.document.save_as_json(json_file, image_mode=ImageRefMode.REFERENCED)
            
            # Save as HTML
            html_file = results_dir / f"{Path(input_file).stem}.html"
            result.document.save_as_html(html_file, image_mode=ImageRefMode.REFERENCED)
            
            # Create ZIP file with results
            zip_file = temp_dir / f"{Path(input_file).stem}_results.zip"
            with zipfile.ZipFile(zip_file, 'w') as zf:
                for file_path in results_dir.rglob('*'):
                    if file_path.is_file():
                        zf.write(file_path, file_path.relative_to(results_dir))
            
            # Update document info
            processed_documents[doc_id].update({
                "status": "completed",
                "results": {
                    "markdown_file": str(md_file),
                    "json_file": str(json_file),
                    "html_file": str(html_file),
                    "zip_file": str(zip_file)
                },
                "completed_at": datetime.now().isoformat()
            })
            
            logger.info(f"Successfully processed document {doc_id}")
            
        else:
            # Processing failed
            error_msg = f"Document conversion failed: {result.errors}"
            processed_documents[doc_id].update({
                "status": "failed",
                "error": error_msg,
                "completed_at": datetime.now().isoformat()
            })
            logger.error(f"Failed to process document {doc_id}: {error_msg}")
            
    except Exception as e:
        error_msg = f"Error processing document: {str(e)}"
        logger.error(f"Error processing document {doc_id}: {error_msg}")
        logger.error(traceback.format_exc())
        
        processed_documents[doc_id].update({
            "status": "failed",
            "error": error_msg,
            "completed_at": datetime.now().isoformat()
        })

@app.get("/api/status/{doc_id}")
async def get_document_status(doc_id: str):
    """Get the processing status of a document"""
    
    if doc_id not in processed_documents:
        raise HTTPException(status_code=404, detail="Document not found")
    
    doc_info = processed_documents[doc_id]
    
    return {
        "id": doc_id,
        "filename": doc_info["filename"],
        "status": doc_info["status"],
        "created_at": doc_info["created_at"],
        "completed_at": doc_info.get("completed_at"),
        "error": doc_info.get("error")
    }

@app.get("/api/download/{doc_id}")
async def download_results(doc_id: str):
    """Download the processed results as a ZIP file"""
    
    if doc_id not in processed_documents:
        raise HTTPException(status_code=404, detail="Document not found")
    
    doc_info = processed_documents[doc_id]
    
    if doc_info["status"] != "completed":
        raise HTTPException(status_code=400, detail="Document processing not completed")
    
    zip_file = doc_info["results"]["zip_file"]
    
    if not Path(zip_file).exists():
        raise HTTPException(status_code=404, detail="Results file not found")
    
    return FileResponse(
        zip_file,
        media_type="application/zip",
        filename=f"{doc_info['filename']}_results.zip"
    )

@app.post("/api/score/{doc_id}")
async def score_document(doc_id: str):
    """Generate AI readiness scores for a processed document"""
    
    if doc_id not in processed_documents:
        raise HTTPException(status_code=404, detail="Document not found")
    
    doc_info = processed_documents[doc_id]
    
    if doc_info["status"] != "completed":
        raise HTTPException(status_code=400, detail="Document processing not completed")
    
    text_content = doc_info["text_content"]
    
    if not text_content:
        raise HTTPException(status_code=400, detail="No text content available for scoring")
    
    # Use Gemini API for scoring if available, otherwise use simple algorithm
    if GEMINI_API_KEY:
        score_result = await get_gemini_document_analysis(text_content)
    else:
        # Fallback to simple scoring algorithm
        ai_readiness = calculate_ai_readiness_score(text_content)
        content_quality = calculate_content_quality_score(text_content)
        search_readiness = calculate_search_readiness_score(text_content)
        
        assessment = generate_assessment(ai_readiness, content_quality, search_readiness)
        recommendations = generate_recommendations(ai_readiness, content_quality, search_readiness)
        
        score_result = {
            "aiReadiness": ai_readiness,
            "contentQuality": content_quality,
            "searchReadiness": search_readiness,
            "assessment": assessment,
            "recommendations": recommendations
        }
    
    return score_result

@app.post("/api/qa/{doc_id}")
async def document_qa(doc_id: str, question: Dict[str, str]):
    """Answer questions about a processed document"""
    
    if doc_id not in processed_documents:
        raise HTTPException(status_code=404, detail="Document not found")
    
    doc_info = processed_documents[doc_id]
    
    if doc_info["status"] != "completed":
        raise HTTPException(status_code=400, detail="Document processing not completed")
    
    text_content = doc_info["text_content"]
    user_question = question.get("question", "")
    
    if not text_content or not user_question:
        raise HTTPException(status_code=400, detail="No content or question provided")
    
    # Use Gemini API for Q&A if available, otherwise use simple system
    if GEMINI_API_KEY:
        answer = await get_gemini_qa_response(text_content, user_question)
    else:
        answer = simple_qa_system(text_content, user_question)
    
    return {"answer": answer}

@app.delete("/api/cleanup/{doc_id}")
async def cleanup_document(doc_id: str):
    """Clean up temporary files for a processed document"""
    
    if doc_id not in processed_documents:
        raise HTTPException(status_code=404, detail="Document not found")
    
    doc_info = processed_documents[doc_id]
    temp_dir = Path(doc_info["temp_dir"])
    
    try:
        if temp_dir.exists():
            shutil.rmtree(temp_dir)
        
        del processed_documents[doc_id]
        
        return {"message": f"Document {doc_id} cleaned up successfully"}
        
    except Exception as e:
        logger.error(f"Error cleaning up document {doc_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to cleanup document: {str(e)}")

# Helper functions for document scoring
def calculate_ai_readiness_score(text: str) -> int:
    """Calculate AI readiness score based on document structure"""
    score = 50  # Base score
    
    # Check for structured elements
    if "# " in text or "## " in text:  # Headers
        score += 15
    if "|" in text and "---" in text:  # Tables
        score += 10
    if "* " in text or "- " in text:  # Lists
        score += 10
    if "```" in text:  # Code blocks
        score += 10
    if len(text.split('\n')) > 20:  # Good length
        score += 5
    
    return min(100, score)

def calculate_content_quality_score(text: str) -> int:
    """Calculate content quality score"""
    score = 50
    
    # Basic quality metrics
    sentences = text.split('.')
    avg_sentence_length = sum(len(s.split()) for s in sentences) / len(sentences) if sentences else 0
    
    if 10 <= avg_sentence_length <= 25:  # Good sentence length
        score += 20
    if text.count('?') > 0 and text.count('!') > 0:  # Varied punctuation
        score += 10
    if len(set(text.lower().split())) > 100:  # Good vocabulary
        score += 20
    
    return min(100, score)

def calculate_search_readiness_score(text: str) -> int:
    """Calculate search readiness score"""
    score = 50
    
    # Check for search-friendly elements
    words = text.lower().split()
    if len(words) > 200:  # Sufficient content
        score += 20
    if any(word in text.lower() for word in ['what', 'how', 'when', 'where', 'why']):  # Question words
        score += 15
    if "# " in text:  # Clear headings
        score += 15
    
    return min(100, score)

def generate_assessment(ai_readiness: int, content_quality: int, search_readiness: int) -> str:
    """Generate an assessment based on scores"""
    avg_score = (ai_readiness + content_quality + search_readiness) / 3
    
    if avg_score >= 80:
        return "Excellent document quality with strong structure and content suitable for AI processing and search indexing."
    elif avg_score >= 60:
        return "Good document quality with decent structure. Some improvements could enhance AI processing capabilities."
    else:
        return "Document requires improvement in structure and content organization for optimal AI processing."

def generate_recommendations(ai_readiness: int, content_quality: int, search_readiness: int) -> str:
    """Generate recommendations based on scores"""
    recommendations = []
    
    if ai_readiness < 70:
        recommendations.append("Add more structured elements like headers, lists, and tables")
    if content_quality < 70:
        recommendations.append("Improve content clarity and sentence structure")
    if search_readiness < 70:
        recommendations.append("Include more descriptive headings and keywords")
    
    if not recommendations:
        recommendations.append("Document is well-structured for AI processing")
    
    return " ".join(recommendations)

async def get_gemini_document_analysis(text_content: str) -> Dict[str, Any]:
    """Get document analysis using Gemini API"""
    
    system_prompt = """You are a document analysis expert. Your task is to evaluate a document based on three criteria: AI Readiness, Content Quality, and Search Readiness. Provide a score from 0 to 100 for each, a brief "Assessment" of the document's strengths, and a "Recommendations" section for improvement.
        - AI Readiness: How well-structured the document is for machine parsing (e.g., clear headings, lists, tables). High scores for structured data.
        - Content Quality: The clarity, grammar, and coherence of the text.
        - Search Readiness: How well the document uses keywords and clear topics that would make it easy to find in a search engine.
        
        You must respond with only a valid JSON object."""
    
    payload = {
        "contents": [{"parts": [{"text": f"Please analyze the following document:\n\n{text_content}"}]}],
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "generationConfig": {
            "responseMimeType": "application/json",
            "responseSchema": {
                "type": "OBJECT",
                "properties": {
                    "aiReadiness": {"type": "INTEGER", "description": "Score from 0 to 100."},
                    "contentQuality": {"type": "INTEGER", "description": "Score from 0 to 100."},
                    "searchReadiness": {"type": "INTEGER", "description": "Score from 0 to 100."},
                    "assessment": {"type": "STRING", "description": "A 1-2 sentence summary of the document's strengths."},
                    "recommendations": {"type": "STRING", "description": "1-2 sentences on how to improve the document."}
                },
                "required": ["aiReadiness", "contentQuality", "searchReadiness", "assessment", "recommendations"]
            }
        }
    }
    
    api_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash-exp:generateContent?key={GEMINI_API_KEY}"
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(api_url, json=payload)
        
        if not response.is_success:
            raise HTTPException(status_code=500, detail=f"Gemini API error: {response.status_code}")
        
        result = response.json()
        json_text = result.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "")
        
        if not json_text:
            raise HTTPException(status_code=500, detail="Invalid response from Gemini API")
        
        return json.loads(json_text)

async def get_gemini_qa_response(text_content: str, question: str) -> str:
    """Get Q&A response using Gemini API"""
    
    prompt = f"""Based on the following document, answer the user's question accurately and concisely.
    
DOCUMENT:
---
{text_content}
---

QUESTION:
{question}

Please provide a helpful and accurate answer based on the document content."""
    
    payload = {
        "contents": [{"parts": [{"text": prompt}]}]
    }
    
    api_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash-exp:generateContent?key={GEMINI_API_KEY}"
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(api_url, json=payload)
        
        if not response.is_success:
            # Fallback to simple system if Gemini fails
            return simple_qa_system(text_content, question)
        
        result = response.json()
        candidate = result.get("candidates", [{}])[0]
        
        if candidate and candidate.get("content", {}).get("parts", [{}])[0].get("text"):
            return candidate["content"]["parts"][0]["text"]
        else:
            return simple_qa_system(text_content, question)

def simple_qa_system(text: str, question: str) -> str:
    """Simple Q&A system fallback when Gemini is not available"""
    
    # Simple keyword matching approach
    question_lower = question.lower()
    text_sentences = text.split('.')
    
    # Look for sentences containing question keywords
    relevant_sentences = []
    for sentence in text_sentences:
        if any(word in sentence.lower() for word in question_lower.split() if len(word) > 3):
            relevant_sentences.append(sentence.strip())
    
    if relevant_sentences:
        return " ".join(relevant_sentences[:2])  # Return top 2 relevant sentences
    else:
        return "I couldn't find specific information about that in the document. Please try rephrasing your question."

if __name__ == "__main__":
    uvicorn.run(
        "api_server:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )