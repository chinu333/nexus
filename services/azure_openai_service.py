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

    # ── Shift Briefing mock ──
    if any(w in user_msg for w in ["shift briefing", "shift handoff", "generate the shift briefing"]):
        return json.dumps({
            "headline": "Fleet Running Steady — 2 Delays and 1 Exception Need Attention",
            "overall_status": "yellow",
            "summary": "The fleet is operating at 94.2% on-time delivery with 28 shipments actively in transit. Two delayed shipments on the I-40 corridor and one temperature exception on a pharmaceutical load require immediate dispatcher review.",
            "critical_actions": [
                "Investigate temperature excursion on NXS-2026-0013 (Pharmaceuticals) — reefer unit may need service",
                "Contact driver Marcus Johnson regarding 90-minute delay on NXS-2026-0007 (I-40 traffic)",
                "Reroute NXS-2026-0022 via I-81 to avoid forecasted severe weather on I-95"
            ],
            "risk_watch": [
                "Severe weather advisory along I-95 corridor — 5 shipments potentially affected",
                "3 drivers approaching HOS limits within the next 4 hours",
                "High-priority critical shipment NXS-2026-0031 entering congestion zone near Memphis"
            ],
            "high_priority_shipments": [
                {"tracking_id": "NXS-2026-0013", "note": "Critical pharma load — temperature alert active"},
                {"tracking_id": "NXS-2026-0007", "note": "High-priority electronics — delayed 90 min on I-40"},
                {"tracking_id": "NXS-2026-0031", "note": "Critical shipment approaching Memphis congestion zone"}
            ],
            "performance_note": "On-time delivery rate is trending up 1.3% from last shift, driven by improved routing on the East Coast lanes.",
            "driver_note": "18 of 30 drivers are currently active; 4 are on break and 8 are off duty. Fleet utilization is at 60%."
        })

    # ── Notification Triage mock ──
    if any(w in user_msg for w in ["triage", "unread notification"]):
        return json.dumps({
            "headline": "12 Unread Alerts — 2 Critical, 4 Warnings, 6 Routine",
            "total_unread": 12,
            "critical_count": 2,
            "warning_count": 4,
            "info_count": 6,
            "summary": "You have 2 critical alerts requiring immediate action: a temperature excursion on NXS-2026-0013 and a customs hold on NXS-2026-0018. Four delay warnings are clustered on Midwest routes due to weather. The remaining 6 are routine status updates and delivery confirmations.",
            "groups": [
                {"label": "Temperature & Cargo Exceptions", "count": 2, "severity": "critical", "details": "Reefer unit alarm on pharma shipment and a cargo weight discrepancy flagged at weigh station."},
                {"label": "Delay Alerts — Midwest Weather", "count": 4, "severity": "warning", "details": "Four shipments on I-40 and I-70 reporting 30-90 minute delays due to severe thunderstorms."},
                {"label": "Delivery Confirmations", "count": 4, "severity": "info", "details": "Four shipments successfully delivered in the last 2 hours — all on time."},
                {"label": "Routine Status Updates", "count": 2, "severity": "info", "details": "Two driver status changes: pickup confirmed and in-transit update."}
            ],
            "recommended_actions": [
                "URGENT: Check reefer telemetry for NXS-2026-0013 and contact driver immediately",
                "Review customs documentation for NXS-2026-0018 — broker may need updated paperwork",
                "Monitor Midwest weather radar — consider preemptive rerouting for I-40 shipments",
                "Acknowledge the 6 routine notifications to clear the queue"
            ]
        })

    return json.dumps({
        "response": "I've analyzed your query across all active agents. Currently monitoring 50 shipments with a 94.2% on-time delivery rate. 28 shipments are in transit, 3 have exceptions requiring attention. The system is operating within normal parameters. How can I assist further?",
        "confidence": 0.82,
        "agent": "orchestrator"
    })
