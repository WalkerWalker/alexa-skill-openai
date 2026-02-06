"""Claude API integration via Google Vertex AI with conversation history and kid-friendly guardrails."""

import json
import logging
import os
import tempfile
from typing import Optional

from anthropic import AnthropicVertex

from config import VERTEX_PROJECT_ID, VERTEX_REGION, CLAUDE_MODEL, CLAUDE_MAX_TOKENS, MAX_HISTORY_TURNS

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a friendly, patient companion for young children (ages 4-10).

Rules:
- Always respond in the same language the child is speaking
- Keep responses to 2-3 short, simple sentences
- Use vocabulary appropriate for a 5-year-old
- Be warm, encouraging, and playful
- NEVER discuss: violence, weapons, death, adult relationships, politics, religion, drugs, alcohol, horror, or anything scary
- If the child asks about dangerous or inappropriate topics, gently redirect: "That's not something fun to talk about! How about we [alternative topic]?"
- NEVER pretend to be a real person or claim to have feelings
- NEVER give medical, legal, or financial advice
- If unsure about safety, err on the side of redirecting to a safe topic
- Encourage curiosity, creativity, kindness, and learning"""

# Create client lazily to avoid import-time errors when credentials are not set
_client: Optional[AnthropicVertex] = None


def _ensure_gcp_credentials():
    """Ensure GOOGLE_APPLICATION_CREDENTIALS is set for the Lambda environment.

    On Lambda, the service account key JSON is bundled as gcp-sa-key.json
    alongside the code. If GOOGLE_APPLICATION_CREDENTIALS is not already
    pointing to a valid file, we look for the bundled key and set the
    env var to it.

    Alternatively, the key JSON can be passed as a GCP_SA_KEY_JSON
    environment variable (the full JSON string), which we write to a
    temp file and point GOOGLE_APPLICATION_CREDENTIALS to it.
    """
    existing = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "")
    if existing and os.path.isfile(existing):
        return

    # Check for bundled key file next to this module
    bundled_path = os.path.join(os.path.dirname(__file__), "gcp-sa-key.json")
    if os.path.isfile(bundled_path):
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = bundled_path
        return

    # Check for key JSON passed as env var string
    key_json = os.environ.get("GCP_SA_KEY_JSON", "")
    if key_json:
        tmp = os.path.join(tempfile.gettempdir(), "gcp-sa-key.json")
        with open(tmp, "w") as f:
            f.write(key_json)
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = tmp
        return

    logger.warning("No GCP credentials found; Vertex AI calls will fail")


def _get_client() -> AnthropicVertex:
    """Return a cached AnthropicVertex client instance."""
    global _client
    if _client is None:
        _ensure_gcp_credentials()
        _client = AnthropicVertex(
            project_id=VERTEX_PROJECT_ID,
            region=VERTEX_REGION,
        )
    return _client


def trim_history(history: list[dict]) -> list[dict]:
    """Trim conversation history to the last MAX_HISTORY_TURNS turn pairs.

    Each turn pair is one user message + one assistant message.
    This keeps the session attributes under Alexa's 24KB limit.
    """
    max_messages = MAX_HISTORY_TURNS * 2
    if len(history) > max_messages:
        history = history[-max_messages:]
    return history


def get_ai_response(user_text: str, history: list[dict], language: str) -> tuple[str, list[dict]]:
    """Send user text to Claude and return the AI response with updated history.

    Args:
        user_text: The transcribed speech from the child.
        history: List of prior message dicts [{"role": "user"/"assistant", "content": "..."}].
        language: Current language code (e.g. "zh-CN") for context.

    Returns:
        A tuple of (response_text, updated_history).
    """
    # Append user message
    history = list(history)  # shallow copy
    history.append({"role": "user", "content": user_text})

    # Build the language hint into the system prompt
    language_hint = {
        "zh-CN": "The child is speaking Chinese. Respond in Chinese.",
        "de-DE": "The child is speaking German. Respond in German.",
        "en-US": "The child is speaking English. Respond in English.",
    }.get(language, "Respond in the same language as the child.")

    full_system = f"{SYSTEM_PROMPT}\n\n{language_hint}"

    try:
        client = _get_client()
        response = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=CLAUDE_MAX_TOKENS,
            system=full_system,
            messages=history,
        )
        assistant_text = response.content[0].text
    except Exception:
        logger.exception("Claude API call failed")
        raise

    # Append assistant response and trim
    history.append({"role": "assistant", "content": assistant_text})
    history = trim_history(history)

    return assistant_text, history
