"""
Nemotron service — the single point of contact with the NVIDIA API.
All API calls go through this service. The API key stays server-side only.
"""
import logging
from typing import List, Dict, Any, Optional, AsyncGenerator
from openai import OpenAI, AsyncOpenAI, APIError, APITimeoutError, RateLimitError, AuthenticationError
from backend.config import get_settings

logger = logging.getLogger(__name__)

settings = get_settings()


def _get_sync_client() -> OpenAI:
    return OpenAI(
        base_url=settings.nvidia_base_url,
        api_key=settings.nvidia_api_key,
        timeout=120.0,
    )


def _get_async_client() -> AsyncOpenAI:
    return AsyncOpenAI(
        base_url=settings.nvidia_base_url,
        api_key=settings.nvidia_api_key,
        timeout=120.0,
    )


def _get_model_params() -> Dict[str, Any]:
    """Load current model params from DB settings."""
    from backend.database.database import SessionLocal
    from backend.database.models import Settings as DBSettings
    db = SessionLocal()
    try:
        s = db.query(DBSettings).filter(DBSettings.id == 1).first()
        if s:
            return {
                "temperature": s.temperature,
                "top_p": s.top_p,
                "max_tokens": s.max_tokens,
            }
    except Exception:
        pass
    finally:
        db.close()
    return {"temperature": 0.7, "top_p": 0.95, "max_tokens": 4096}


async def chat_completion(
    messages: List[Dict[str, str]],
    tools: Optional[List[Dict]] = None,
    override_params: Optional[Dict] = None,
) -> str:
    """
    Non-streaming chat completion.
    Returns the assistant's message content string.
    """
    client = _get_async_client()
    params = _get_model_params()
    if override_params:
        params.update(override_params)

    kwargs: Dict[str, Any] = {
        "model": settings.nemotron_model,
        "messages": messages,
        "temperature": params["temperature"],
        "top_p": params["top_p"],
        "max_tokens": params["max_tokens"],
    }
    if tools:
        kwargs["tools"] = tools
        kwargs["tool_choice"] = "auto"

    try:
        response = await client.chat.completions.create(**kwargs)
        choice = response.choices[0]
        if choice.message.tool_calls:
            return choice.message  # Return full message for tool-call handling
        return choice.message.content or ""
    except AuthenticationError:
        raise ValueError("Invalid NVIDIA API key. Please check your .env file.")
    except RateLimitError:
        raise ValueError("NVIDIA API rate limit reached. Please wait and try again.")
    except APITimeoutError:
        raise ValueError("Request to NVIDIA API timed out. Please try again.")
    except APIError as e:
        logger.error(f"NVIDIA API error: {e}")
        raise ValueError(f"NVIDIA API error: {str(e)}")
    except Exception as e:
        logger.error(f"Unexpected Nemotron error: {e}")
        raise ValueError(f"An unexpected error occurred: {str(e)}")


async def stream_chat_completion(
    messages: List[Dict[str, str]],
    override_params: Optional[Dict] = None,
) -> AsyncGenerator[str, None]:
    """
    Streaming chat completion.
    Yields text chunks as they arrive from the NVIDIA API.
    """
    client = _get_async_client()
    params = _get_model_params()
    if override_params:
        params.update(override_params)

    try:
        stream = await client.chat.completions.create(
            model=settings.nemotron_model,
            messages=messages,
            temperature=params["temperature"],
            top_p=params["top_p"],
            max_tokens=params["max_tokens"],
            stream=True,
        )
        async for chunk in stream:
            delta = chunk.choices[0].delta if chunk.choices else None
            if delta and delta.content:
                yield delta.content
    except AuthenticationError:
        yield "\n\n❌ **Error**: Invalid API key. Please check your .env file."
    except RateLimitError:
        yield "\n\n❌ **Error**: Rate limit reached. Please wait a moment."
    except APITimeoutError:
        yield "\n\n❌ **Error**: Request timed out. Please try again."
    except APIError as e:
        logger.error(f"Stream API error: {e}")
        yield f"\n\n❌ **Error**: {str(e)}"
    except Exception as e:
        logger.error(f"Stream unexpected error: {e}")
        yield f"\n\n❌ **Error**: An unexpected error occurred."


async def verify_api_connection() -> Dict[str, Any]:
    """Test API connectivity without making a full request."""
    try:
        client = _get_async_client()
        # Small test request
        response = await client.chat.completions.create(
            model=settings.nemotron_model,
            messages=[{"role": "user", "content": "Say 'OK' only."}],
            max_tokens=5,
        )
        return {"status": "connected", "model": settings.nemotron_model}
    except AuthenticationError:
        return {"status": "error", "message": "Invalid API key"}
    except Exception as e:
        return {"status": "error", "message": str(e)}
