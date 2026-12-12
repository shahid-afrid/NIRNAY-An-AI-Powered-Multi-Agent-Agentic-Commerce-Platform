class LLMError(Exception):
    """Base class: the language model could not give a usable answer."""

    user_message = "The AI assistant is unavailable right now. Please try again shortly."


class LLMNotConfiguredError(LLMError):
    user_message = "The AI assistant is not configured on this server (GEMINI_API_KEY is missing)."


class LLMTimeoutError(LLMError):
    user_message = "The AI assistant took too long to answer. Please try again."


class LLMInvalidOutputError(LLMError):
    user_message = "The AI assistant returned an answer NIRNAY could not use. Please rephrase and try again."
