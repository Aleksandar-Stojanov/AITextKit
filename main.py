from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
import os
import asyncio
import tempfile
from dotenv import load_dotenv

from config_loader import load_config, get_api_config
from model_utils import load_formality_model, load_ai_detector, predict_formality, predict_ai
from gemini_utils import initialize_gemini, transform_formality, get_gemini_client
from mineru_extractor import extract_text_from_pdf
from pdf_generator import generate_pdf_from_text

load_dotenv()

app = FastAPI(title="Formality & AI Detector")
app.mount("/static", StaticFiles(directory="static"), name="static")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")


@app.on_event("startup")
async def startup_event():
    """
    Initialize application on startup.
    Loads ML models (formality classifier and AI detector) and initializes Gemini API client.
    Runs once when the FastAPI server starts.
    """
    config = load_config()

    formality_model_path = config['models']['formality_model_path']
    ai_detector_path = config['models']['ai_detector_path']

    load_formality_model(formality_model_path)
    load_ai_detector(ai_detector_path)
    initialize_gemini(GEMINI_API_KEY)

    print("All systems ready!")


@app.get("/")
async def home():
    """
    Serve the main HTML page.
    Returns the static index.html file for the web interface.
    """
    return FileResponse("static/index.html")


@app.post("/api/detect-formality")
async def detect_formality(data: dict):
    """
    Analyze text formality level.

    Args:
        data (dict): JSON with 'text' field containing the text to analyze

    Returns:
        dict: Formality score, level, and boolean flags for informal/neutral classification

    Raises:
        HTTPException: 400 if text is empty, 500 if prediction fails
    """
    text = data.get("text", "").strip()
    if not text:
        raise HTTPException(400, "Text required")

    result = predict_formality(text)
    return {
        "score": result["score"],
        "formality_level": result["formality_level"],
        "is_informal": result["is_informal"],
        "is_neutral": result["is_neutral"]
    }


@app.post("/api/detect-ai")
async def detect_ai(data: dict):
    """
        Detect if text is AI-generated or human-written.

        Args:
            data (dict): JSON with 'text' field containing the text to analyze

        Returns:
            dict: AI classification boolean, confidence score, and label

        Raises:
            HTTPException: 400 if text is empty, 500 if detection fails
        """
    text = data.get("text", "").strip()
    if not text:
        raise HTTPException(400, "Text required")

    result = predict_ai(text)
    return {
        "is_ai": result["is_ai"],
        "ai_score": result["ai_score"],
        "ai_label": result["ai_label"]
    }


@app.post("/api/transform-formality")
async def transform_formality_endpoint(data: dict):
    """
    Transform text between formal and informal tones using Gemini API.
    Makes multiple attempts until target formality level is achieved.

    Args:
        data (dict): JSON with 'text', 'direction' (formalize/informalize),
                    and optional 'custom_prompt' for additional instructions

    Returns:
        dict: Transformed text, new formality level, score, attempts count, and success flag

    Raises:
        HTTPException: 400 if text is empty or direction is invalid,
                      500 if transformation fails after max attempts
    """
    text = data.get("text", "").strip()
    direction = data.get("direction", "")
    custom_prompt = data.get("custom_prompt", "").strip()

    if not text:
        raise HTTPException(400, "Text required")
    if direction not in ["formalize", "informalize"]:
        raise HTTPException(400, "Invalid direction")

    result = transform_formality(text, direction, custom_prompt)

    if not result["success"]:
        raise HTTPException(500, "Transformation failed after max attempts. Try again!")

    final_formality = predict_formality(result["final_text"])

    return {
        "transformed_text": result["final_text"],
        "formality_level": final_formality["formality_level"],
        "score": final_formality["score"],
        "attempts": result["attempts"],
        "success": result["success"]
    }


@app.post("/api/upload-pdf")
async def upload_pdf(file: UploadFile = File(...), mode: str = "formality"):
    """
        Extract text from uploaded PDF and analyze it.
        Uses MinerU API for text extraction with OCR support.

        Args:
            file (UploadFile): PDF file to process
            mode (str): Analysis mode - 'formality' or 'ai'

        Returns:
            dict: Extracted text, length, and analysis results based on mode

        Raises:
            HTTPException: 400 if file is not PDF, 500 if extraction fails
        """
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Only PDF files allowed")

    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        text = extract_text_from_pdf(tmp_path)

        result = {"extracted_text": text, "text_length": len(text)}

        if mode == "formality":
            formality = predict_formality(text)
            result.update({
                "formality_level": formality["formality_level"],
                "score": formality["score"],
                "is_informal": formality["is_informal"],
                "is_neutral": formality["is_neutral"]
            })
        elif mode == "ai":
            ai_result = predict_ai(text)
            result.update({
                "is_ai": ai_result["is_ai"],
                "ai_score": ai_result["ai_score"],
                "ai_label": ai_result["ai_label"]
            })

        return result
    finally:
        try:
            os.unlink(tmp_path)
        except:
            pass


@app.post("/api/generate-pdf")
async def generate_pdf(data: dict):
    """
       Generate a styled PDF document from text using Gemini for HTML generation.
       Supports custom styling and image embedding.

       Args:
           data (dict): JSON with 'text', optional 'custom_instructions' for styling,
                       and optional 'title' for the document

       Returns:
           FileResponse: Generated PDF file for download

       Raises:
           HTTPException: 400 if text is empty, 500 if PDF generation fails
       """
    text = data.get("text", "").strip()
    custom_instructions = data.get("custom_instructions", "").strip()
    title = data.get("title", "Generated Document")

    if not text:
        raise HTTPException(400, "No text provided")

    try:
        gemini_client = get_gemini_client()
        pdf_path = generate_pdf_from_text(
            text,
            gemini_client=gemini_client,
            custom_instructions=custom_instructions
        )

        def cleanup():
            import time
            cleanup_delay = get_api_config('pdf_cleanup_delay_seconds')
            time.sleep(cleanup_delay)
            try:
                if pdf_path.exists():
                    pdf_path.unlink()
            except:
                pass

        asyncio.get_event_loop().run_in_executor(None, cleanup)

        safe_title = "".join(c for c in title if c.isalnum() or c in " _-")[:50]
        filename = f"{safe_title or 'Document'}.pdf"

        return FileResponse(
            str(pdf_path),
            media_type="application/pdf",
            filename=filename
        )

    except Exception as e:
        raise HTTPException(500, f"PDF generation failed: {str(e)}")