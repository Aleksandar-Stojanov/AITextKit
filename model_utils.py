import torch
import os
from transformers import AutoTokenizer, AutoModelForSequenceClassification

_formality_model = None
_formality_tokenizer = None
_ai_detector_model = None
_ai_detector_tokenizer = None


def load_formality_model(model_path):
    """
    Load the formality classification model and tokenizer.
    Uses DistilBERT fine-tuned on formality scores.

    Args:
        model_path (str): Path to saved model directory

    Raises:
        FileNotFoundError: If model directory doesn't exist
    """
    global _formality_model, _formality_tokenizer

    if not os.path.exists(model_path):
        raise FileNotFoundError(f"Formality model not found at: {model_path}")

    print(f"Loading formality model from {model_path}...")
    _formality_tokenizer = AutoTokenizer.from_pretrained(model_path)
    _formality_model = AutoModelForSequenceClassification.from_pretrained(model_path)
    _formality_model.eval()
    print("Formality model loaded!")


def load_ai_detector(model_path):
    """
    Load the AI detection model and tokenizer.
    Uses MiniLM fine-tuned for binary classification (human vs AI).

    Args:
        model_path (str): Path to saved model directory

    Note:
        Gracefully handles missing model without raising exceptions
    """
    global _ai_detector_model, _ai_detector_tokenizer

    if not os.path.exists(model_path):
        print(f"AI detector not found at: {model_path}")
        return

    print(f"Loading AI detector from {model_path}...")
    try:
        _ai_detector_tokenizer = AutoTokenizer.from_pretrained(model_path)
        _ai_detector_model = AutoModelForSequenceClassification.from_pretrained(model_path)
        _ai_detector_model.eval()
        print("AI detector loaded!")
    except Exception as e:
        print(f"Failed to load AI detector: {e}")


def predict_formality(text):
    """
    Predict formality level of input text.

    Args:
        text (str): Text to analyze

    Returns:
        dict: Contains 'score' (float), 'formality_level' (str),
              'is_informal' (bool), 'is_neutral' (bool)

    Raises:
        RuntimeError: If model is not loaded
    """
    if _formality_model is None or _formality_tokenizer is None:
        raise RuntimeError("Formality model not loaded")

    inputs = _formality_tokenizer(
        text,
        truncation=True,
        padding=True,
        max_length=512,
        return_tensors='pt'
    )

    with torch.no_grad():
        score = _formality_model(**inputs).logits.item()

    if score < -1.5:
        level = "Very Informal"
        is_informal = True
        is_neutral = False
    elif score < -0.5:
        level = "Informal"
        is_informal = True
        is_neutral = False
    elif score < 0.5:
        level = "Neutral"
        is_informal = False
        is_neutral = True
    elif score < 1.5:
        level = "Formal"
        is_informal = False
        is_neutral = False
    else:
        level = "Very Formal"
        is_informal = False
        is_neutral = False

    return {
        'score': round(score, 2),
        'formality_level': level,
        'is_informal': is_informal,
        'is_neutral': is_neutral
    }


def predict_ai(text):
    """
        Detect if text is AI-generated.

        Args:
            text (str): Text to analyze

        Returns:
            dict: Contains 'is_ai' (bool), 'ai_score' (float 0-1),
                  'ai_label' (str classification)

        Note:
            Returns safe defaults if model unavailable or text too short
        """
    if not text or len(text.strip()) < 10:
        return {"is_ai": False, "ai_score": 0.0, "ai_label": "Text Too Short"}

    if _ai_detector_model is None or _ai_detector_tokenizer is None:
        return {"is_ai": False, "ai_score": 0.0, "ai_label": "Detector Unavailable"}

    try:
        inputs = _ai_detector_tokenizer(
            text,
            truncation=True,
            padding=True,
            max_length=512,
            return_tensors='pt'
        )

        with torch.no_grad():
            logits = _ai_detector_model(**inputs).logits

        prob_ai = torch.softmax(logits, dim=1)[0][1].item()

        if prob_ai < 0.40:
            label = "Human-Written"
            is_ai = False
        elif prob_ai < 0.65:
            label = "Mostly Human"
            is_ai = False
        elif prob_ai < 0.85:
            label = "Likely AI"
            is_ai = True
        else:
            label = "AI-Generated"
            is_ai = True

        return {
            "is_ai": is_ai,
            "ai_score": round(prob_ai, 3),
            "ai_label": label
        }
    except Exception as e:
        print(f"AI detection error: {e}")
        return {"is_ai": False, "ai_score": 0.0, "ai_label": "Error"}