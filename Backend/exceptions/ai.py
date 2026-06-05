"""AI service layer exceptions."""


class AIServiceUnavailableError(Exception):
    """Raised when Groq inference is unavailable after retries and model fallback."""
