"""
NEXUS — Azure Speech Service
Role-based auth via DefaultAzureCredential. Falls back to Web Speech API on client.
"""

import json
from config import config, get_azure_credential

_speech_config = None


def _get_speech_config():
    global _speech_config
    if _speech_config is not None:
        return _speech_config
    if not config.ENABLE_AZURE_SPEECH:
        return None
    try:
        import azure.cognitiveservices.speech as speechsdk

        credential = get_azure_credential()
        token = credential.get_token("https://cognitiveservices.azure.com/.default")

        _speech_config = speechsdk.SpeechConfig(
            auth_token=token.token,
            region=config.AZURE_SPEECH_REGION,
        )
        _speech_config.speech_recognition_language = "en-US"
        _speech_config.speech_synthesis_voice_name = "en-US-JennyNeural"
        return _speech_config
    except Exception as e:
        print(f"[AzureSpeech] Init failed, using client-side fallback: {e}")
        return None


def speech_to_text(audio_data: bytes) -> dict:
    """Convert audio bytes to text. Falls back to client-side Web Speech API."""
    sc = _get_speech_config()
    if sc:
        try:
            import azure.cognitiveservices.speech as speechsdk
            audio_stream = speechsdk.audio.PushAudioInputStream()
            audio_stream.write(audio_data)
            audio_stream.close()
            audio_config = speechsdk.audio.AudioConfig(stream=audio_stream)
            recognizer = speechsdk.SpeechRecognizer(speech_config=sc, audio_config=audio_config)
            result = recognizer.recognize_once()
            if result.reason == speechsdk.ResultReason.RecognizedSpeech:
                return {"text": result.text, "confidence": 0.95, "source": "azure"}
            return {"text": "", "confidence": 0, "source": "azure", "error": str(result.reason)}
        except Exception as e:
            print(f"[AzureSpeech] STT failed: {e}")

    return {"text": "", "confidence": 0, "source": "client_fallback",
            "message": "Use browser Web Speech API for speech recognition"}


def text_to_speech(text: str) -> bytes:
    """Convert text to speech audio. Falls back to client-side synthesis."""
    sc = _get_speech_config()
    if sc:
        try:
            import azure.cognitiveservices.speech as speechsdk
            synthesizer = speechsdk.SpeechSynthesizer(speech_config=sc, audio_config=None)
            result = synthesizer.speak_text(text)
            if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
                return result.audio_data
        except Exception as e:
            print(f"[AzureSpeech] TTS failed: {e}")

    return b""


def classify_intent(text: str) -> dict:
    """Classify driver voice command intent."""
    text_lower = text.lower()

    intents = [
        (["next stop", "where am i going", "next destination", "directions"], "next_stop"),
        (["status update", "update status", "i'm at", "arrived", "delivered", "picked up", "loading", "unloading"], "status_update"),
        (["eta", "how long", "when will", "arrival time", "time left"], "eta_query"),
        (["help", "emergency", "breakdown", "accident", "issue"], "emergency"),
        (["weather", "rain", "snow", "storm", "conditions"], "weather_query"),
        (["route", "alternate", "detour", "reroute", "traffic"], "route_query"),
        (["break", "rest", "stop", "fuel", "gas"], "break_request"),
        (["temperature", "temp", "reefer", "cold"], "temp_query"),
    ]

    for keywords, intent in intents:
        if any(kw in text_lower for kw in keywords):
            return {"intent": intent, "confidence": 0.88, "original_text": text}

    return {"intent": "general_query", "confidence": 0.5, "original_text": text}
