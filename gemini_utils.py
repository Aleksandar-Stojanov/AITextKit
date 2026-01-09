from google import genai
from model_utils import predict_formality
from config_loader import get_prompt, get_model_config, get_api_config

_gemini_client = None


def initialize_gemini(api_key: str):
    """
        Initialize Gemini API client with provided API key.

        Args:
            api_key (str): Google Gemini API key

        Raises:
            ValueError: If API key is empty or invalid
        """
    global _gemini_client
    if not api_key:
        raise ValueError("GEMINI_API_KEY required")
    _gemini_client = genai.Client(api_key=api_key)
    print("Gemini API initialized")


def get_gemini_client():
    """
    Get the initialized Gemini client instance.

    Returns:
        genai.Client: Active Gemini client or None if not initialized
    """
    return _gemini_client


def call_gemini(text: str, direction: str, custom_prompt: str = ""):
    """
        Call Gemini API to transform text formality.

        Args:
            text (str): Text to transform
            direction (str): 'formalize' or 'informalize'
            custom_prompt (str): Optional additional instructions

        Returns:
            str: Transformed text or None if API call fails

        Raises:
            RuntimeError: If Gemini client not initialized
        """
    if _gemini_client is None:
        raise RuntimeError("Gemini not initialized")

    base_prompt = get_prompt('formality', direction)
    full_prompt = f"{base_prompt}\n\n"

    if custom_prompt:
        full_prompt += f"Additional instruction: {custom_prompt}\n\n"

    full_prompt += f"Text:\n{text}\n\nRewritten version:"

    try:
        model_name = get_model_config('gemini_model')
        response = _gemini_client.models.generate_content(
            model=model_name,
            contents=full_prompt
        )
        return response.text.strip()
    except Exception as e:
        print(f"Gemini error: {e}")
        return None


def transform_formality(text: str, direction: str, custom_prompt: str = ""):
    """
        Transform text formality with iterative refinement.
        Makes multiple attempts until target formality level is achieved.

        Args:
            text (str): Original text to transform
            direction (str): 'formalize' or 'informalize'
            custom_prompt (str): Optional custom instructions

        Returns:
            dict: Contains 'final_text' (str), 'attempts' (int), 'success' (bool)

        Note:
            Stops early if transformation succeeds or generates duplicate results
        """
    max_attempts = get_api_config('max_transformation_attempts')
    current_text = text
    seen_texts = {text}

    print(f"Starting {direction} (max {max_attempts} attempts)")
    if custom_prompt:
        print(f"Custom prompt: {custom_prompt}")

    for attempt in range(1, max_attempts + 1):
        print(f"\n→ Attempt {attempt}/{max_attempts}")

        detection = predict_formality(current_text)
        print(f"   Current: {detection['formality_level']} (score: {detection['score']:.2f})")

        if direction == "formalize":
            success = not detection["is_informal"] and not detection["is_neutral"]
        else:
            success = detection["is_informal"]

        if success:
            print(f"Success in {attempt} attempt(s)!")
            return {
                "final_text": current_text,
                "attempts": attempt,
                "success": True
            }

        print(f"Transforming...")
        result_text = call_gemini(current_text, direction, custom_prompt)

        if not result_text or result_text in seen_texts:
            print("Gemini returned empty or duplicate result")
            break

        seen_texts.add(result_text)
        current_text = result_text

    print(f"Failed after {max_attempts} attempts")
    return {
        "final_text": current_text,
        "attempts": max_attempts,
        "success": False
    }