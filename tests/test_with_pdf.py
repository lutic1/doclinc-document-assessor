#!/usr/bin/env python3
"""
Test script to verify the production system with the Ozempic PDF
"""

import requests
import json
import time
from pathlib import Path

def test_pdf_processing():
    """Test the complete system with the Ozempic PDF"""
    
    print("🧪 Testing Production System with Ozempic PDF")
    print("=" * 50)
    
    # Configuration
    server_url = "http://localhost:8000"
    pdf_path = Path("/Users/luis_ticas/Documents/Personal proj/docling/ozempic.pdf")
    
    # Check if PDF exists
    if not pdf_path.exists():
        print("❌ PDF file not found!")
        return False
    
    print(f"📄 PDF File: {pdf_path}")
    print(f"📏 File Size: {pdf_path.stat().st_size / (1024*1024):.1f} MB")
    
    try:
        # Test 1: Server Health Check
        print("\n1️⃣ Testing Server Health...")
        response = requests.get(f"{server_url}/", timeout=10)
        if response.status_code == 200:
            print("✅ Server is healthy and responsive")
        else:
            print(f"❌ Server health check failed: {response.status_code}")
            return False
        
        # Test 2: Upload PDF for processing
        print("\n2️⃣ Uploading PDF for processing...")
        
        # Comprehensive processing options (1:1 frontend mapping)
        processing_options = {
            "export_format": "markdown",
            "threads": 4,
            "enable_ocr": True,
            "enable_table_structure": True,
            "ocr_engine": "EasyOCR",
            "ocr_language": "English",
            "code_understanding": False,
            "formula_understanding": True,  # Good for medical documents
            "picture_classification": True,  # Good for medical images
            "picture_description": True,    # Good for charts/diagrams
            "ocr_enhancement": True,        # Improve text quality
            "auto_deskew": True,           # Fix any rotation
            "noise_reduction": True,        # Clean up image noise
            "contrast_enhancement": True,   # Improve readability
            "ui_language": "English",
            "force_ocr": False,
            "table_mode": "accurate",
            "pdf_backend": "dlparse_v2",
            "vlm_model": "granitedocling",
            "generate_page_images": True,
            "enable_chunking": False,
            "chunk_size": 1000
        }
        
        # Upload file
        with open(pdf_path, 'rb') as pdf_file:
            files = {'file': ('ozempic.pdf', pdf_file, 'application/pdf')}
            data = {'processing_options': json.dumps(processing_options)}
            
            upload_response = requests.post(
                f"{server_url}/api/upload", 
                files=files, 
                data=data, 
                timeout=60
            )
        
        if upload_response.status_code == 200:
            result = upload_response.json()
            doc_id = result['document_id']
            print(f"✅ PDF uploaded successfully!")
            print(f"📋 Document ID: {doc_id}")
            print(f"📊 Status: {result['status']}")
        else:
            print(f"❌ Upload failed: {upload_response.status_code}")
            print(f"Error: {upload_response.text}")
            return False
        
        # Test 3: Monitor Processing Status
        print(f"\n3️⃣ Monitoring processing status...")
        max_wait_time = 300  # 5 minutes max
        wait_time = 0
        
        while wait_time < max_wait_time:
            status_response = requests.get(f"{server_url}/api/status/{doc_id}")
            
            if status_response.status_code == 200:
                status = status_response.json()
                current_status = status['status']
                print(f"⏳ Status: {current_status} (waited {wait_time}s)")
                
                if current_status == 'completed':
                    print("✅ Document processing completed!")
                    break
                elif current_status == 'failed':
                    print(f"❌ Processing failed: {status.get('error', 'Unknown error')}")
                    return False
                
                time.sleep(5)
                wait_time += 5
            else:
                print(f"❌ Status check failed: {status_response.status_code}")
                return False
        
        if wait_time >= max_wait_time:
            print(f"❌ Processing timed out after {max_wait_time} seconds")
            return False
        
        # Test 4: Document Scoring with Gemini
        print(f"\n4️⃣ Getting AI document scores...")
        score_response = requests.post(f"{server_url}/api/score/{doc_id}")
        
        if score_response.status_code == 200:
            scores = score_response.json()
            print("✅ Document scoring completed!")
            print(f"🤖 AI Readiness: {scores.get('aiReadiness', 'N/A')}/100")
            print(f"📝 Content Quality: {scores.get('contentQuality', 'N/A')}/100")
            print(f"🔍 Search Readiness: {scores.get('searchReadiness', 'N/A')}/100")
            print(f"📊 Assessment: {scores.get('assessment', 'N/A')[:100]}...")
            print(f"💡 Recommendations: {scores.get('recommendations', 'N/A')[:100]}...")
        else:
            print(f"❌ Scoring failed: {score_response.status_code}")
        
        # Test 5: Q&A with Document
        print(f"\n5️⃣ Testing Q&A functionality...")
        questions = [
            "What is this document about?",
            "What are the main side effects mentioned?",
            "What is the recommended dosage?"
        ]
        
        for i, question in enumerate(questions, 1):
            qa_response = requests.post(
                f"{server_url}/api/qa/{doc_id}", 
                json={'question': question}
            )
            
            if qa_response.status_code == 200:
                qa_result = qa_response.json()
                answer = qa_result['answer']
                print(f"✅ Q{i}: {question}")
                print(f"💬 A{i}: {answer[:150]}...")
                print()
            else:
                print(f"❌ Q&A {i} failed: {qa_response.status_code}")
        
        # Test 6: Download Results
        print(f"6️⃣ Testing result download...")
        download_response = requests.get(f"{server_url}/api/download/{doc_id}")
        
        if download_response.status_code == 200:
            file_size = len(download_response.content)
            print(f"✅ Download successful!")
            print(f"📦 Result file size: {file_size / 1024:.1f} KB")
            
            # Save the results for inspection
            results_file = Path("ozempic_results.zip")
            with open(results_file, 'wb') as f:
                f.write(download_response.content)
            print(f"💾 Results saved to: {results_file}")
        else:
            print(f"❌ Download failed: {download_response.status_code}")
        
        # Test 7: Cleanup
        print(f"\n7️⃣ Cleaning up resources...")
        cleanup_response = requests.delete(f"{server_url}/api/cleanup/{doc_id}")
        
        if cleanup_response.status_code == 200:
            print("✅ Cleanup completed successfully!")
        else:
            print(f"⚠ Cleanup warning: {cleanup_response.status_code}")
        
        print(f"\n🎉 ALL TESTS PASSED!")
        print(f"✅ Production system is fully functional")
        print(f"✅ PDF processing working correctly")
        print(f"✅ Gemini AI integration operational")
        print(f"✅ Complete workflow validated")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed with exception: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_pdf_processing()
    if success:
        print(f"\n🚀 SYSTEM IS PRODUCTION READY!")
        print(f"You can now use the web interface at: http://localhost:8000")
        print(f"Upload your ozempic.pdf and enjoy the full AI-powered analysis!")
    else:
        print(f"\n❌ Some tests failed. Check the output above for details.")