// Enhanced Frontend-Backend Mapping Functions
// This file contains the complete 1:1 mapping logic for all frontend elements to backend configuration

function collectCompleteProcessingOptions() {
    /**
     * Comprehensive collection of ALL processing options from the frontend UI
     * Maps every single toggle, dropdown, input, and checkbox to backend parameters
     */
    
    return {
        // === EXPORT OPTIONS ===
        // From "Export Format" dropdown in options card
        export_format: (() => {
            const format = document.getElementById('export-format').value;
            if (format.toLowerCase().includes('json')) return 'json';
            if (format.toLowerCase().includes('text') || format.toLowerCase().includes('plain')) return 'text';
            return 'markdown'; // default
        })(),
        
        // === PROCESSING OPTIONS ===
        // From "Processing Threads" number input in options card
        threads: parseInt(document.getElementById('threads').value) || 2,
        
        // === BASIC PROCESSING TOGGLES ===
        // From toggle switches in the processing card
        enable_ocr: document.getElementById('enable-ocr-toggle')?.checked ?? 
                   document.querySelector('input[type="checkbox"]')?.checked ?? true,
        
        enable_table_structure: document.getElementById('enable-table-toggle')?.checked ?? 
                               document.querySelectorAll('input[type="checkbox"]')[1]?.checked ?? true,
        
        // === OCR CONFIGURATION ===
        // From OCR dropdowns in processing card
        ocr_engine: document.getElementById('ocr-engine')?.value || 'EasyOCR',
        ocr_language: document.getElementById('ocr-lang')?.value || 'English',
        
        // === ENRICHMENT FEATURES ===
        // From checkboxes in the enrichment section of options card
        code_understanding: document.getElementById('code-understanding')?.checked ?? false,
        formula_understanding: document.getElementById('formula-understanding')?.checked ?? false,
        picture_classification: document.getElementById('picture-classification')?.checked ?? false,
        picture_description: document.getElementById('picture-description')?.checked ?? false,
        
        // === OCR ENHANCEMENT OPTIONS ===
        // From enhancement checkboxes in processing card
        ocr_enhancement: document.getElementById('ocr-enhancement')?.checked ?? false,
        auto_deskew: document.getElementById('auto-deskew')?.checked ?? false,
        noise_reduction: document.getElementById('noise-reduction')?.checked ?? false,
        contrast_enhancement: document.getElementById('contrast-enhancement')?.checked ?? false,
        
        // === LANGUAGE SETTINGS ===
        // From language dropdown in processing card header
        ui_language: document.getElementById('ui-language')?.value || 
                    document.querySelector('select')?.value || 'English',
        
        // === ADVANCED PROCESSING OPTIONS ===
        // These can be made configurable through additional UI elements
        force_ocr: document.getElementById('force-ocr')?.checked ?? false,
        
        table_mode: document.getElementById('table-mode')?.value || 'accurate',
        
        pdf_backend: document.getElementById('pdf-backend')?.value || 'dlparse_v2',
        
        vlm_model: document.getElementById('vlm-model')?.value || 'granitedocling',
        
        // Derived options based on other settings
        generate_page_images: (() => {
            const format = document.getElementById('export-format').value;
            return !format.toLowerCase().includes('text');
        })(),
        
        enable_chunking: document.getElementById('enable-chunking')?.checked ?? false,
        chunk_size: parseInt(document.getElementById('chunk-size')?.value) || 1000,
        
        // === FILE HANDLING OPTIONS ===
        // URL input from upload card
        document_url: document.querySelector('input[type="text"][placeholder*="https://"]')?.value || '',
        
        // === PROCESSING PERFORMANCE ===
        // Performance and timeout settings
        document_timeout: parseInt(document.getElementById('document-timeout')?.value) || 300,
        page_batch_size: parseInt(document.getElementById('page-batch-size')?.value) || 10,
        
        // === IMAGE PROCESSING ===
        images_scale: parseInt(document.getElementById('images-scale')?.value) || 2,
        image_export_mode: document.getElementById('image-export-mode')?.value || 'embedded',
        
        // === ACCESSIBILITY & DISPLAY ===
        dark_mode: document.documentElement.classList.contains('dark'),
        
        // === METADATA ===
        // Timestamp and session information
        processing_timestamp: new Date().toISOString(),
        session_id: generateSessionId(),
        
        // Browser and client information
        client_info: {
            user_agent: navigator.userAgent,
            screen_resolution: `${screen.width}x${screen.height}`,
            timezone: Intl.DateTimeFormat().resolvedOptions().timeZone
        }
    };
}

function generateSessionId() {
    /**
     * Generate a unique session ID for tracking processing requests
     */
    return 'session_' + Math.random().toString(36).substr(2, 9) + '_' + Date.now();
}

function validateProcessingOptions(options) {
    /**
     * Validate all collected processing options before sending to backend
     */
    const errors = [];
    
    // Validate required fields
    if (!options.export_format) {
        errors.push('Export format is required');
    }
    
    if (!options.threads || options.threads < 1 || options.threads > 16) {
        errors.push('Thread count must be between 1 and 16');
    }
    
    if (!['EasyOCR', 'Tesseract'].includes(options.ocr_engine)) {
        errors.push('Invalid OCR engine selected');
    }
    
    // Validate file constraints
    if (options.document_url && !isValidUrl(options.document_url)) {
        errors.push('Invalid document URL provided');
    }
    
    return {
        isValid: errors.length === 0,
        errors: errors,
        validatedOptions: errors.length === 0 ? options : null
    };
}

function isValidUrl(string) {
    /**
     * Validate URL format
     */
    try {
        new URL(string);
        return true;
    } catch (_) {
        return false;
    }
}

function updateUIFromBackendStatus(statusData) {
    /**
     * Update frontend UI based on backend processing status
     * Complete mapping from backend status to frontend display elements
     */
    
    // Update processing status display
    const statusElement = document.getElementById('processing-status');
    const resultStatus = document.getElementById('result-status');
    
    switch (statusData.status) {
        case 'processing':
            statusElement.classList.remove('hidden');
            statusElement.innerHTML = `
                <div class="flex items-center justify-center text-blue-500">
                    <svg class="animate-spin -ml-1 mr-3 h-5 w-5" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                        <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                        <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                    </svg>
                    <span>Processing document with Docling...</span>
                </div>
            `;
            break;
            
        case 'completed':
            statusElement.classList.add('hidden');
            resultStatus.classList.remove('hidden');
            resultStatus.innerHTML = `
                <div class="flex items-center">
                    <svg class="w-6 h-6 mr-3 text-green-500" fill="currentColor" viewBox="0 0 20 20">
                        <path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clip-rule="evenodd"></path>
                    </svg>
                    <div>
                        <h3 class="font-bold">Processing Complete!</h3>
                        <p class="text-sm">Document processed successfully with Docling.</p>
                        ${statusData.completed_at ? `<p class="text-xs opacity-75">Completed: ${new Date(statusData.completed_at).toLocaleString()}</p>` : ''}
                    </div>
                </div>
            `;
            
            // Show result buttons
            document.getElementById('result-buttons').classList.remove('hidden');
            break;
            
        case 'failed':
            statusElement.innerHTML = `
                <div class="text-red-500">
                    <div class="flex items-center">
                        <svg class="w-6 h-6 mr-3" fill="currentColor" viewBox="0 0 20 20">
                            <path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clip-rule="evenodd"></path>
                        </svg>
                        <div>
                            <h3 class="font-bold">Processing Failed</h3>
                            <p class="text-sm">${statusData.error || 'Unknown error occurred during processing.'}</p>
                        </div>
                    </div>
                </div>
            `;
            
            // Re-enable extract button
            const extractBtn = document.getElementById('extract-btn');
            extractBtn.disabled = false;
            extractBtn.classList.remove('hidden');
            break;
    }
}

function mapBackendScoresToUI(scores) {
    /**
     * Map backend scoring results to frontend display elements
     */
    
    // Update score displays
    document.getElementById('ai-readiness-score').textContent = scores.aiReadiness || 0;
    document.getElementById('content-quality-score').textContent = scores.contentQuality || 0;
    document.getElementById('search-readiness-score').textContent = scores.searchReadiness || 0;
    
    // Update assessment and recommendations
    document.getElementById('assessment-text').textContent = scores.assessment || 'No assessment available.';
    document.getElementById('recommendations-text').textContent = scores.recommendations || 'No recommendations available.';
    
    // Update score colors based on values
    updateScoreColors('ai-readiness-score', scores.aiReadiness);
    updateScoreColors('content-quality-score', scores.contentQuality);
    updateScoreColors('search-readiness-score', scores.searchReadiness);
}

function updateScoreColors(elementId, score) {
    /**
     * Update score display colors based on score value
     */
    const element = document.getElementById(elementId);
    if (!element) return;
    
    // Remove existing color classes
    element.classList.remove('text-green-500', 'text-yellow-500', 'text-red-500', 'text-blue-500');
    
    // Add appropriate color class
    if (score >= 80) {
        element.classList.add('text-green-500');
    } else if (score >= 60) {
        element.classList.add('text-yellow-500');
    } else if (score >= 40) {
        element.classList.add('text-orange-500');
    } else {
        element.classList.add('text-red-500');
    }
}

// Export functions for use in main HTML file
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        collectCompleteProcessingOptions,
        validateProcessingOptions,
        updateUIFromBackendStatus,
        mapBackendScoresToUI,
        updateScoreColors
    };
}