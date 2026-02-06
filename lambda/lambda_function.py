"""Main Alexa skill handler for kid-friendly AI conversation assistant."""

import logging

import ask_sdk_core.utils as ask_utils
from ask_sdk_core.dispatch_components import (
    AbstractExceptionHandler,
    AbstractRequestHandler,
)
from ask_sdk_core.handler_input import HandlerInput
from ask_sdk_core.skill_builder import SkillBuilder
from ask_sdk_model import Response
from ask_sdk_model.ui import SimpleCard

from config import (
    DEFAULT_LANGUAGE,
    ERROR_MESSAGES,
    GOODBYE_MESSAGES,
    HELP_MESSAGES,
    LANGUAGE_NAME_MAP,
    LANGUAGE_SWITCH_MESSAGES,
    LOCALE_TO_LANGUAGE,
    SUPPORTED_LANGUAGES,
    THINKING_MESSAGES,
    WELCOME_MESSAGES,
)
from conversation import get_ai_response
from s3_audio import upload_audio
from tts import synthesize_speech

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


# --------------- Helper functions ---------------


def get_language(handler_input: HandlerInput) -> str:
    """Get the current conversation language from session attributes or locale."""
    session_attrs = handler_input.attributes_manager.session_attributes
    if "language" in session_attrs:
        return session_attrs["language"]
    # Derive from Alexa locale
    locale = handler_input.request_envelope.request.locale or "en-US"
    return LOCALE_TO_LANGUAGE.get(locale, DEFAULT_LANGUAGE)


def get_turn(handler_input: HandlerInput) -> int:
    """Get and increment the conversation turn counter."""
    session_attrs = handler_input.attributes_manager.session_attributes
    turn = session_attrs.get("turn", 0) + 1
    session_attrs["turn"] = turn
    return turn


def get_session_id(handler_input: HandlerInput) -> str:
    """Get the Alexa session ID."""
    return handler_input.request_envelope.session.session_id


def send_progressive_response(handler_input: HandlerInput, speech: str):
    """Send a progressive response so the user hears feedback while we process."""
    try:
        request_id = handler_input.request_envelope.request.request_id
        directive_service = handler_input.service_client_factory.get_directive_service()
        directive_service.enqueue(
            {
                "header": {
                    "requestId": request_id,
                },
                "directive": {
                    "type": "VoicePlayer.Speak",
                    "speech": speech,
                },
            }
        )
    except Exception:
        # Progressive response is best-effort; don't fail the main flow
        logger.warning("Failed to send progressive response", exc_info=True)


def build_audio_response(
    handler_input: HandlerInput,
    audio_url: str,
    text_fallback: str,
) -> Response:
    """Build an SSML response that plays the TTS audio and keeps the session open."""
    ssml = f'<speak><audio src="{audio_url}" />{text_fallback}</speak>'

    return (
        handler_input.response_builder
        .speak(ssml)
        .ask(text_fallback)
        .set_card(SimpleCard("AI Buddy", text_fallback))
        .response
    )


# --------------- Request Handlers ---------------


class LaunchRequestHandler(AbstractRequestHandler):
    """Handle skill launch - welcome the child and initialize session."""

    def can_handle(self, handler_input: HandlerInput) -> bool:
        return ask_utils.is_request_type("LaunchRequest")(handler_input)

    def handle(self, handler_input: HandlerInput) -> Response:
        language = get_language(handler_input)
        session_attrs = handler_input.attributes_manager.session_attributes
        session_attrs["language"] = language
        session_attrs["history"] = []
        session_attrs["turn"] = 0

        welcome = WELCOME_MESSAGES.get(language, WELCOME_MESSAGES["en-US"])

        return (
            handler_input.response_builder
            .speak(welcome)
            .ask(welcome)
            .set_card(SimpleCard("AI Buddy", welcome))
            .response
        )


class CatchAllIntentHandler(AbstractRequestHandler):
    """Handle free-form speech - main conversation loop.

    Captures the child's speech via the AMAZON.SearchQuery slot,
    sends it to Claude, generates TTS audio, and plays it back.
    """

    def can_handle(self, handler_input: HandlerInput) -> bool:
        return ask_utils.is_intent_name("CatchAllIntent")(handler_input)

    def handle(self, handler_input: HandlerInput) -> Response:
        language = get_language(handler_input)
        session_attrs = handler_input.attributes_manager.session_attributes
        history = session_attrs.get("history", [])

        # Extract user speech from the SearchQuery slot
        slots = handler_input.request_envelope.request.intent.slots
        user_text = ""
        if slots and "query" in slots and slots["query"].value:
            user_text = slots["query"].value

        if not user_text:
            # No speech captured; ask the child to try again
            reprompt = WELCOME_MESSAGES.get(language, WELCOME_MESSAGES["en-US"])
            return (
                handler_input.response_builder
                .speak(reprompt)
                .ask(reprompt)
                .response
            )

        # Send progressive response ("Let me think...")
        thinking = THINKING_MESSAGES.get(language, THINKING_MESSAGES["en-US"])
        send_progressive_response(handler_input, thinking)

        # Get AI response from Claude
        ai_text, updated_history = get_ai_response(user_text, history, language)

        # Generate child-voice TTS audio
        audio_bytes = synthesize_speech(ai_text, language)

        # Upload to S3
        turn = get_turn(handler_input)
        session_id = get_session_id(handler_input)
        audio_url = upload_audio(audio_bytes, session_id, turn)

        # Update session
        session_attrs["history"] = updated_history

        return build_audio_response(handler_input, audio_url, ai_text)


class SwitchLanguageIntentHandler(AbstractRequestHandler):
    """Handle language switching mid-conversation."""

    def can_handle(self, handler_input: HandlerInput) -> bool:
        return ask_utils.is_intent_name("SwitchLanguageIntent")(handler_input)

    def handle(self, handler_input: HandlerInput) -> Response:
        slots = handler_input.request_envelope.request.intent.slots
        target_language = None

        if slots and "language" in slots and slots["language"].value:
            spoken_name = slots["language"].value.lower().strip()
            target_language = LANGUAGE_NAME_MAP.get(spoken_name)

        if not target_language or target_language not in SUPPORTED_LANGUAGES:
            # Could not determine the target language
            current_lang = get_language(handler_input)
            error = ERROR_MESSAGES.get(current_lang, ERROR_MESSAGES["en-US"])
            return (
                handler_input.response_builder
                .speak(error)
                .ask(error)
                .response
            )

        # Update session language and clear history (fresh start in new language)
        session_attrs = handler_input.attributes_manager.session_attributes
        session_attrs["language"] = target_language
        session_attrs["history"] = []

        confirm = LANGUAGE_SWITCH_MESSAGES.get(
            target_language, LANGUAGE_SWITCH_MESSAGES["en-US"]
        )

        return (
            handler_input.response_builder
            .speak(confirm)
            .ask(confirm)
            .set_card(SimpleCard("AI Buddy", confirm))
            .response
        )


class HelpIntentHandler(AbstractRequestHandler):
    """Handle AMAZON.HelpIntent."""

    def can_handle(self, handler_input: HandlerInput) -> bool:
        return ask_utils.is_intent_name("AMAZON.HelpIntent")(handler_input)

    def handle(self, handler_input: HandlerInput) -> Response:
        language = get_language(handler_input)
        help_text = HELP_MESSAGES.get(language, HELP_MESSAGES["en-US"])

        return (
            handler_input.response_builder
            .speak(help_text)
            .ask(help_text)
            .set_card(SimpleCard("AI Buddy", help_text))
            .response
        )


class StopCancelHandler(AbstractRequestHandler):
    """Handle AMAZON.StopIntent and AMAZON.CancelIntent."""

    def can_handle(self, handler_input: HandlerInput) -> bool:
        return ask_utils.is_intent_name("AMAZON.StopIntent")(
            handler_input
        ) or ask_utils.is_intent_name("AMAZON.CancelIntent")(handler_input)

    def handle(self, handler_input: HandlerInput) -> Response:
        language = get_language(handler_input)
        goodbye = GOODBYE_MESSAGES.get(language, GOODBYE_MESSAGES["en-US"])

        return (
            handler_input.response_builder
            .speak(goodbye)
            .set_card(SimpleCard("AI Buddy", goodbye))
            .set_should_end_session(True)
            .response
        )


class FallbackIntentHandler(AbstractRequestHandler):
    """Handle AMAZON.FallbackIntent as a safety net."""

    def can_handle(self, handler_input: HandlerInput) -> bool:
        return ask_utils.is_intent_name("AMAZON.FallbackIntent")(handler_input)

    def handle(self, handler_input: HandlerInput) -> Response:
        language = get_language(handler_input)
        reprompt = WELCOME_MESSAGES.get(language, WELCOME_MESSAGES["en-US"])

        return (
            handler_input.response_builder
            .speak(reprompt)
            .ask(reprompt)
            .response
        )


class SessionEndedRequestHandler(AbstractRequestHandler):
    """Handle session ended events (cleanup)."""

    def can_handle(self, handler_input: HandlerInput) -> bool:
        return ask_utils.is_request_type("SessionEndedRequest")(handler_input)

    def handle(self, handler_input: HandlerInput) -> Response:
        reason = handler_input.request_envelope.request.reason
        logger.info("Session ended with reason: %s", reason)
        return handler_input.response_builder.response


class CatchAllExceptionHandler(AbstractExceptionHandler):
    """Catch-all exception handler for graceful error recovery."""

    def can_handle(self, handler_input: HandlerInput, exception: Exception) -> bool:
        return True

    def handle(self, handler_input: HandlerInput, exception: Exception) -> Response:
        logger.error("Unhandled exception", exc_info=exception)

        language = get_language(handler_input)
        error = ERROR_MESSAGES.get(language, ERROR_MESSAGES["en-US"])

        return (
            handler_input.response_builder
            .speak(error)
            .ask(error)
            .response
        )


# --------------- Skill Builder ---------------

sb = SkillBuilder()

# Register handlers in priority order
sb.add_request_handler(LaunchRequestHandler())
sb.add_request_handler(SwitchLanguageIntentHandler())
sb.add_request_handler(CatchAllIntentHandler())
sb.add_request_handler(HelpIntentHandler())
sb.add_request_handler(StopCancelHandler())
sb.add_request_handler(FallbackIntentHandler())
sb.add_request_handler(SessionEndedRequestHandler())

sb.add_exception_handler(CatchAllExceptionHandler())

handler = sb.lambda_handler()
