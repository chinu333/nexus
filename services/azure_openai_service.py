"""
NEXUS — Azure OpenAI Service
Uses DefaultAzureCredential (role-based auth). Falls back to mock responses.
"""

import json
from config import config, get_azure_credential

_client = None


def _get_client():
    global _client
    if _client is not None:
        return _client
    if not config.ENABLE_AZURE_OPENAI:
        return None
    try:
        from azure.identity import get_bearer_token_provider
        from openai import AzureOpenAI
        credential = get_azure_credential()
        token_provider = get_bearer_token_provider(
            credential, "https://cognitiveservices.azure.com/.default"
        )
        _client = AzureOpenAI(
            azure_endpoint=config.AZURE_OPENAI_ENDPOINT,
            azure_ad_token_provider=token_provider,
            api_version=config.AZURE_OPENAI_API_VERSION,
        )
        return _client
    except Exception as e:
        print(f"[AzureOpenAI] Init failed, using mock: {e}")
        return None


def chat_completion(messages: list[dict], temperature: float = 0.3, max_tokens: int = 1024) -> str:
    """Send messages to Azure OpenAI and return the assistant response."""
    client = _get_client()
    if client:
        try:
            resp = client.chat.completions.create(
                model=config.AZURE_OPENAI_DEPLOYMENT,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return resp.choices[0].message.content
        except Exception as e:
            print(f"[AzureOpenAI] API call failed: {e}")

    # ── Mock response engine ──
    return _mock_response(messages)


def _mock_response(messages: list[dict]) -> str:
    """Generate contextual mock responses for demo purposes."""
    user_msg = messages[-1].get("content", "").lower() if messages else ""

    if any(w in user_msg for w in ["eta", "arrival", "when", "deliver"]):
        return json.dumps({
            "response": "Based on current traffic conditions and route analysis, the estimated arrival time is approximately 4 hours and 23 minutes from now. The shipment is currently progressing on schedule with no significant delays detected.",
            "confidence": 0.92,
            "agent": "route_optimization"
        })
    if any(w in user_msg for w in ["delay", "late", "behind"]):
        return json.dumps({
            "response": "I've detected a potential delay of approximately 45 minutes due to traffic congestion on I-40 near Memphis. The Route Optimization Agent is calculating an alternate route that could save 20 minutes. I've notified the dispatcher and receiver.",
            "confidence": 0.88,
            "agent": "shipment_tracking"
        })
    if any(w in user_msg for w in ["weather", "rain", "storm", "snow"]):
        return json.dumps({
            "response": "Weather advisory: Moderate rain expected along the I-95 corridor for the next 3 hours. Visibility may be reduced. I recommend reducing speed and increasing following distance. No route change needed at this time.",
            "confidence": 0.85,
            "agent": "route_optimization"
        })
    if any(w in user_msg for w in ["status", "where", "location", "track"]):
        return json.dumps({
            "response": "The shipment is currently in transit, approximately 65% complete. The truck is near Nashville, TN traveling at 62 mph on I-40 East. All telemetry readings are normal. Temperature is within the required range.",
            "confidence": 0.95,
            "agent": "shipment_tracking"
        })
    if any(w in user_msg for w in ["route", "direction", "navigate", "next stop"]):
        return json.dumps({
            "response": "Your next stop is the Distribution Center #3 in Charlotte, NC — approximately 180 miles ahead. Continue on I-40 East, then merge onto I-77 South. Estimated time to next checkpoint: 2 hours 50 minutes.",
            "confidence": 0.90,
            "agent": "route_optimization"
        })
    if any(w in user_msg for w in ["temperature", "temp", "cold", "refriger"]):
        return json.dumps({
            "response": "Current cargo temperature: 38.2°F (required range: 35-45°F). Temperature has been stable for the last 4 hours. All refrigeration units are operating normally. No alerts.",
            "confidence": 0.97,
            "agent": "shipment_tracking"
        })

    return json.dumps({
        "response": "I've analyzed your query across all active agents. Currently monitoring 50 shipments with a 94.2% on-time delivery rate. 28 shipments are in transit, 3 have exceptions requiring attention. The system is operating within normal parameters. How can I assist further?",
        "confidence": 0.82,
        "agent": "orchestrator"
    })
