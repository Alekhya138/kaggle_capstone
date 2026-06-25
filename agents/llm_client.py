"""
Tiffin Mitra - LLM Client Wrapper
Wraps the Gemini API. If no API key is set, or the call fails for any reason
(quota, network, etc.), generate() returns None so calling agents can fall
back to their deterministic logic. This makes the LLM layer an enhancement,
not a hard dependency - the system stays fully functional offline.
"""

import os

_model = None
_model_init_attempted = False


def _get_model():
    global _model, _model_init_attempted
    if _model_init_attempted:
        return _model
    _model_init_attempted = True

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return None

    try:
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        _model = genai.GenerativeModel("gemini-2.0-flash")
    except Exception:
        _model = None

    return _model


def is_available() -> bool:
    """Lets agents/UI report whether the LLM layer is active, for transparency."""
    return _get_model() is not None


def generate(prompt: str, max_output_tokens: int = 300):
    """Returns generated text, or None if the LLM is unavailable / call failed.
    Callers MUST handle the None case by falling back to rule-based logic."""
    model = _get_model()
    if model is None:
        return None
    try:
        response = model.generate_content(
            prompt,
            generation_config={"max_output_tokens": max_output_tokens, "temperature": 0.7},
        )
        text = (response.text or "").strip()
        return text if text else None
    except Exception:
        return None


if __name__ == "__main__":
    if is_available():
        print("LLM available. Test response:")
        print(generate("Say hello in one short sentence."))
    else:
        print("LLM NOT available (no GEMINI_API_KEY set, or init failed). "
              "Agents will use their rule-based fallback logic.")
