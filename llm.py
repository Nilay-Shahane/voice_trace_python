import os
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Provider switch
#
#   OpenAI (default) : LLM_PROVIDER=openai   (alias: "chatgpt")
#   Groq             : LLM_PROVIDER=groq
#   Gemini           : LLM_PROVIDER=gemini   (alias: "google")
#
# Pick one on the command line, no code edit needed:
#   PowerShell : $env:LLM_PROVIDER="groq"; python -m uvicorn api:app --reload
#   bash/zsh   : LLM_PROVIDER=groq python -m uvicorn api:app --reload
#
# A value exported in the shell wins over .env because load_dotenv() does not
# override variables that already exist. The provider is read once at import,
# so restart the server after switching.
# ---------------------------------------------------------------------------

PROVIDERS = ("openai", "groq", "gemini")

_ALIASES = {"chatgpt": "openai", "google": "gemini"}

_DEFAULT_MODELS = {
    "openai": "gpt-4.1-mini",           # unchanged from the previous setup
    "groq": "llama-3.3-70b-versatile",  # check the current ID in the Groq console
    "gemini": "gemini-2.5-flash",       # check the current ID in Google AI Studio
}

_API_KEY_ENV = {
    "openai": "OPENAI_API_KEY",
    "groq": "GROQ_API_KEY",
    "gemini": "GEMINI_API_KEY",
}


def _resolve_provider(provider: str | None = None) -> str:
    raw = (provider or os.getenv("LLM_PROVIDER", "openai")).strip().lower()
    resolved = _ALIASES.get(raw, raw)
    if resolved not in PROVIDERS:
        raise ValueError(
            f"Unknown LLM_PROVIDER '{raw}'. Expected one of: {', '.join(PROVIDERS)}"
        )
    return resolved


def _api_key(provider: str) -> str:
    env_name = _API_KEY_ENV[provider]
    key = os.getenv(env_name)
    if not key:
        raise RuntimeError(
            f"{env_name} is missing. Add it to .env or export it before starting."
        )
    return key


def build_llm(provider: str | None = None):
    """Create the chat model for the selected provider.

    Only the selected provider's SDK and API key are required.
    """
    provider = _resolve_provider(provider)

    if provider == "groq":
        from langchain_groq import ChatGroq

        return ChatGroq(
            model=os.getenv("GROQ_MODEL", _DEFAULT_MODELS["groq"]),
            api_key=_api_key("groq"),
            temperature=0,
            max_tokens=512,
            timeout=30,
            max_retries=2,
        )

    if provider == "gemini":
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
        except ImportError as exc:
            raise ImportError(
                "Gemini needs the 'langchain-google-genai' package. "
                "Install it with: python -m pip install langchain-google-genai"
            ) from exc

        return ChatGoogleGenerativeAI(
            model=os.getenv("GEMINI_MODEL", _DEFAULT_MODELS["gemini"]),
            google_api_key=_api_key("gemini"),
            temperature=0,
            max_output_tokens=512,
        )

    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", _DEFAULT_MODELS["openai"]),
        api_key=_api_key("openai"),
        temperature=0,
        top_p=1.0,
        max_tokens=512,
        timeout=30,
        max_retries=2,
    )


ACTIVE_PROVIDER = _resolve_provider()

llm = build_llm(ACTIVE_PROVIDER)


def _active_model_name() -> str:
    return str(getattr(llm, "model_name", None) or getattr(llm, "model", "unknown"))


print(f"LLM INITIALIZATION: provider={ACTIVE_PROVIDER} model={_active_model_name()}")


if __name__ == "__main__":
    print(f"provider={ACTIVE_PROVIDER} model={_active_model_name()}")
