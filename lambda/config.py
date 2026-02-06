"""Configuration constants and environment variable loading."""

import os

# Claude API via Google Vertex AI
VERTEX_PROJECT_ID = os.environ.get("VERTEX_PROJECT_ID", "prj-six-aa2bbe69")
VERTEX_REGION = os.environ.get("VERTEX_REGION", "us-east5")
CLAUDE_MODEL = "claude-sonnet-4-20250514"
CLAUDE_MAX_TOKENS = 256
# Path to GCP service account key JSON (set via GOOGLE_APPLICATION_CREDENTIALS)
GCP_SA_KEY_PATH = os.environ.get(
    "GOOGLE_APPLICATION_CREDENTIALS", ""
)

# Azure Speech TTS
AZURE_SPEECH_KEY = os.environ.get("AZURE_SPEECH_KEY", "")
AZURE_SPEECH_REGION = os.environ.get("AZURE_SPEECH_REGION", "eastasia")

# S3 audio storage
S3_BUCKET = os.environ.get("S3_BUCKET", "alexa-kid-tts-a2e070e3")
CLOUDFRONT_DOMAIN = os.environ.get("CLOUDFRONT_DOMAIN", "")

# Language settings
DEFAULT_LANGUAGE = os.environ.get("DEFAULT_LANGUAGE", "zh-CN")

SUPPORTED_LANGUAGES = {"zh-CN", "de-DE", "en-US"}

# Mapping from Alexa locale to language code used in session
LOCALE_TO_LANGUAGE = {
    "zh-CN": "zh-CN",
    "de-DE": "de-DE",
    "en-US": "en-US",
}

# Azure TTS voice configuration per language
# Each entry: (voice_name, use_childlike_style)
VOICE_CONFIG = {
    "zh-CN": ("zh-CN-XiaoxiaoNeural", True),
    "de-DE": ("de-DE-GiselaNeural", False),
    "en-US": ("en-US-AnaNeural", False),
}

# Conversation history limits
MAX_HISTORY_TURNS = 10  # Keep last N user/assistant turn pairs

# Thinking messages shown via progressive response while processing
THINKING_MESSAGES = {
    "zh-CN": "让我想想...",
    "de-DE": "Lass mich nachdenken...",
    "en-US": "Let me think...",
}

# Welcome messages
WELCOME_MESSAGES = {
    "zh-CN": "你好！我是你的小伙伴。你想聊什么呢？",
    "de-DE": "Hallo! Ich bin dein kleiner Freund. Worüber möchtest du reden?",
    "en-US": "Hi there! I'm your little buddy. What would you like to talk about?",
}

# Help messages
HELP_MESSAGES = {
    "zh-CN": "你可以跟我聊天！问我问题，讲故事，或者我们一起玩游戏。你也可以说'换成英语'来换语言。",
    "de-DE": "Du kannst mit mir plaudern! Stell mir Fragen, erzähl Geschichten, oder wir spielen zusammen. Du kannst auch sagen 'wechsle zu Chinesisch' um die Sprache zu ändern.",
    "en-US": "You can chat with me! Ask me questions, tell stories, or we can play games together. You can also say 'switch to Chinese' to change the language.",
}

# Goodbye messages
GOODBYE_MESSAGES = {
    "zh-CN": "再见！下次再聊哦！",
    "de-DE": "Tschüss! Bis zum nächsten Mal!",
    "en-US": "Bye bye! Talk to you next time!",
}

# Language switch confirmation messages (with placeholder for language name)
LANGUAGE_SWITCH_MESSAGES = {
    "zh-CN": "好的，我们现在说中文！你想聊什么？",
    "de-DE": "Okay, wir sprechen jetzt Deutsch! Worüber möchtest du reden?",
    "en-US": "Okay, we're speaking English now! What would you like to talk about?",
}

# Error messages
ERROR_MESSAGES = {
    "zh-CN": "哎呀，出了点小问题。我们再试一次吧！",
    "de-DE": "Ups, da ist etwas schiefgelaufen. Lass es uns nochmal versuchen!",
    "en-US": "Oops, something went wrong. Let's try again!",
}

# Mapping of spoken language names to language codes (for SwitchLanguageIntent)
LANGUAGE_NAME_MAP = {
    # Chinese names
    "中文": "zh-CN",
    "chinese": "zh-CN",
    "chinesisch": "zh-CN",
    # German names
    "德语": "de-DE",
    "german": "de-DE",
    "deutsch": "de-DE",
    # English names
    "英语": "en-US",
    "english": "en-US",
    "englisch": "en-US",
}

# S3 audio key prefix
S3_KEY_PREFIX = "tts"

# Pre-signed URL expiration (seconds)
PRESIGNED_URL_EXPIRY = 3600
