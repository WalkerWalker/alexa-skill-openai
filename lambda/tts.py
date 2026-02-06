"""Azure Speech TTS integration with child voice support."""

import logging

import requests

from config import AZURE_SPEECH_KEY, AZURE_SPEECH_REGION, VOICE_CONFIG

logger = logging.getLogger(__name__)

# Azure Speech TTS endpoint template
_TTS_URL_TEMPLATE = (
    "https://{region}.tts.speech.microsoft.com/cognitiveservices/v1"
)

# Token endpoint for fetching access tokens (alternative auth)
_TOKEN_URL_TEMPLATE = (
    "https://{region}.api.cognitive.microsoft.com/sts/v1.0/issueToken"
)


def _build_ssml(text: str, language: str) -> str:
    """Build SSML markup for Azure TTS with the appropriate child voice.

    Args:
        text: The text to synthesize.
        language: Language code (e.g. "zh-CN").

    Returns:
        SSML string ready to send to Azure.
    """
    voice_name, use_childlike_style = VOICE_CONFIG.get(
        language, ("en-US-AnaNeural", False)
    )

    # Escape XML special characters in text
    escaped_text = (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )

    if use_childlike_style:
        # Use mstts:express-as for voices that support the childlike style
        content = (
            f'<mstts:express-as style="childlike">'
            f"{escaped_text}"
            f"</mstts:express-as>"
        )
    else:
        # For child voices (AnaNeural, GiselaNeural) that are already young-sounding,
        # optionally adjust pitch slightly higher
        content = f'<prosody pitch="+5%">{escaped_text}</prosody>'

    ssml = (
        '<speak version="1.0"'
        f' xml:lang="{language}"'
        ' xmlns="http://www.w3.org/2001/10/synthesis"'
        ' xmlns:mstts="http://www.w3.org/2001/mstts">'
        f'<voice name="{voice_name}">'
        f"{content}"
        f"</voice>"
        f"</speak>"
    )

    return ssml


def synthesize_speech(text: str, language: str) -> bytes:
    """Convert text to speech using Azure Speech Service.

    Args:
        text: The text to synthesize.
        language: Language code (e.g. "zh-CN").

    Returns:
        MP3 audio bytes.

    Raises:
        requests.HTTPError: If the Azure API call fails.
    """
    url = _TTS_URL_TEMPLATE.format(region=AZURE_SPEECH_REGION)

    headers = {
        "Ocp-Apim-Subscription-Key": AZURE_SPEECH_KEY,
        "Content-Type": "application/ssml+xml",
        # 24kHz mono MP3 meets Alexa audio requirements
        "X-Microsoft-OutputFormat": "audio-24khz-48kbitrate-mono-mp3",
        "User-Agent": "AlexaKidSkill",
    }

    ssml = _build_ssml(text, language)
    logger.info("Sending TTS request for language=%s, text_length=%d", language, len(text))

    response = requests.post(url, headers=headers, data=ssml.encode("utf-8"), timeout=10)
    response.raise_for_status()

    logger.info("TTS response received, audio_size=%d bytes", len(response.content))
    return response.content
