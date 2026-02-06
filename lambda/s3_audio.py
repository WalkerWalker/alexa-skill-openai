"""S3 upload and URL generation for TTS audio files."""

import logging
import uuid

import boto3

from config import S3_BUCKET, S3_KEY_PREFIX, CLOUDFRONT_DOMAIN

logger = logging.getLogger(__name__)

_s3_client = None


def _get_s3_client():
    """Return a cached S3 client instance."""
    global _s3_client
    if _s3_client is None:
        _s3_client = boto3.client("s3")
    return _s3_client


def upload_audio(audio_bytes: bytes, session_id: str, turn: int) -> str:
    """Upload MP3 audio to S3 and return a publicly accessible URL.

    The object key follows the pattern: tts/{session_id}/{turn}.mp3

    Args:
        audio_bytes: Raw MP3 audio data.
        session_id: Alexa session ID (used for organizing files).
        turn: Conversation turn number.

    Returns:
        URL string that Alexa can use in SSML <audio> tags.
    """
    # Sanitize session ID for use as S3 key component
    safe_session_id = session_id.replace("/", "_").replace(":", "_")
    # Add a short UUID to avoid collisions if session IDs repeat
    unique_suffix = uuid.uuid4().hex[:8]
    key = f"{S3_KEY_PREFIX}/{safe_session_id}/{turn}_{unique_suffix}.mp3"

    client = _get_s3_client()

    logger.info("Uploading audio to s3://%s/%s (%d bytes)", S3_BUCKET, key, len(audio_bytes))

    client.put_object(
        Bucket=S3_BUCKET,
        Key=key,
        Body=audio_bytes,
        ContentType="audio/mpeg",
    )

    # Generate URL: prefer CloudFront, then direct S3 public URL
    if CLOUDFRONT_DOMAIN:
        url = f"https://{CLOUDFRONT_DOMAIN}/{key}"
    else:
        # Bucket has public-read policy on tts/* prefix
        url = f"https://{S3_BUCKET}.s3.amazonaws.com/{key}"

    logger.info("Audio URL: %s", url)
    return url
