#!/usr/bin/env python3
"""
Test server without Docling for basic functionality testing
"""

import os
import sys
import logging
import tempfile
import zipfile
import shutil
import json
import traceback
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime

import uvicorn
from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Docling API Server (Test Mode)", version="1.0.0")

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

# Data models
class ProcessingRequest(BaseModel):
    export_format: str = "markdown"
    threads: int = 2
    enable_ocr: bool = True
    enable_table_structure: bool = True
    ocr_engine: str = "EasyOCR"
    ocr_language: str = "English"
    code_understanding: bool = False
    formula_understanding: bool = False
    picture_classification: bool = False
    picture_description: bool = False
    ocr_enhancement: bool = False
    auto_deskew: bool = False
    noise_reduction: bool = False
    contrast_enhancement: bool = False

# Global storage for processed documents
processed_documents: Dict[str, Dict] = {}
document_counter = 0

def get_next_document_id() -> str:
    """Generate a unique document ID"""
    global document_counter
    document_counter += 1
    return f"doc_{document_counter}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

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
    """Upload and process a document (test mode - basic text extraction)"""
    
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
        
        # Process document in background (mock processing)
        background_tasks.add_task(mock_process_document, doc_id, str(input_file))
        
        return {"document_id": doc_id, "status": "processing", "message": "Document uploaded and processing started"}
        
    except Exception as e:
        logger.error(f"Error uploading document: {e}")
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Failed to upload document: {str(e)}")

async def mock_process_document(doc_id: str, input_file: str):
    """Mock document processing for testing"""
    
    try:
        logger.info(f"Mock processing document {doc_id}")
        
        # Simulate processing time
        import time
        time.sleep(3)
        
        # Try to read file as text (basic processing)
        text_content = ""
        try:
            with open(input_file, 'r', encoding='utf-8', errors='ignore') as f:
                text_content = f.read()
        except Exception:
            # If not text, create placeholder content
            text_content = f"Mock processed content for {Path(input_file).name}\n\nThis is a test document that has been processed in test mode.\n\n# Document Structure\n\nThe document contains various elements that would normally be processed by Docling:\n- Headers and paragraphs\n- Tables and lists\n- Images and figures\n\n## Summary\n\nThis document has been successfully processed using the test system."
        
        processed_documents[doc_id]["text_content"] = text_content
        
        # Create mock results
        temp_dir = Path(processed_documents[doc_id]["temp_dir"])
        results_dir = temp_dir / "results"
        results_dir.mkdir(exist_ok=True)
        
        # Save mock results in different formats
        base_name = Path(input_file).stem
        
        # Markdown
        md_file = results_dir / f"{base_name}.md"
        with open(md_file, 'w', encoding='utf-8') as f:
            f.write(text_content)
        
        # JSON
        json_file = results_dir / f"{base_name}.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump({
                "document": {
                    "name": base_name,
                    "content": text_content,
                    "metadata": {
                        "processed_at": datetime.now().isoformat(),
                        "mode": "test"
                    }
                }
            }, f, indent=2)
        
        # HTML
        html_file = results_dir / f"{base_name}.html"
        html_content = f"""<!DOCTYPE html>
<html>
<head>
    <title>{base_name}</title>
    <style>body {{ font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; }}</style>
</head>
<body>
    <h1>{base_name}</h1>
    <pre>{text_content}</pre>
</body>
</html>"""
        with open(html_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        # Create ZIP file with results
        zip_file = temp_dir / f"{base_name}_results.zip"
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
        
        logger.info(f"Successfully mock processed document {doc_id}")
        
    except Exception as e:
        error_msg = f"Error mock processing document: {str(e)}"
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
    
    # Mock scoring (in real version, this would use more sophisticated analysis)
    ai_readiness = min(100, 70 + len(text_content.split('\n')) // 10)
    content_quality = min(100, 60 + len(text_content.split()) // 50)
    search_readiness = min(100, 65 + text_content.count('#') * 5)
    
    assessment = f"Mock assessment: Document has {len(text_content.split())} words and appears well-structured for AI processing."
    recommendations = "This is a test mode assessment. In production, more detailed recommendations would be provided."
    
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
    
    # Mock Q&A (in real version, this would use more sophisticated NLP)
    answer = f"Mock answer: Based on the document content, here's a response to '{user_question}'. This is test mode, so the answer is generated using simple keyword matching. The document contains {len(text_content.split())} words."
    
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

if __name__ == "__main__":
    print("=== Docling API Server (Test Mode) ===")
    print("This is a test server without full Docling integration")
    print("Server will be available at: http://localhost:8000")
    print("Press Ctrl+C to stop")
    
    uvicorn.run(
        "test_server:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )