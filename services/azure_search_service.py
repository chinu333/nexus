"""
NEXUS — Azure AI Search Service (RAG)
Role-based auth via DefaultAzureCredential. Falls back to local search.
"""

from config import config, get_azure_credential
from database.models import Session, Shipment, TrackingEvent, Notification

_client = None


def _get_client():
    global _client
    if _client is not None:
        return _client
    if not config.ENABLE_AZURE_SEARCH:
        return None
    try:
        from azure.search.documents import SearchClient
        credential = get_azure_credential()
        _client = SearchClient(
            endpoint=config.AZURE_SEARCH_ENDPOINT,
            index_name=config.AZURE_SEARCH_INDEX,
            credential=credential,
        )
        return _client
    except Exception as e:
        print(f"[AzureSearch] Init failed, using local fallback: {e}")
        return None


def search_knowledge(query: str, top: int = 5) -> list[dict]:
    """Search supply-chain knowledge base. Falls back to SQLite full-text."""
    client = _get_client()
    if client:
        try:
            results = client.search(search_text=query, top=top)
            return [{"content": r["content"], "score": r["@search.score"],
                      "title": r.get("title", "")} for r in results]
        except Exception as e:
            print(f"[AzureSearch] Query failed: {e}")

    # ── Local fallback: search events + notifications ──
    return _local_search(query, top)


def _local_search(query: str, top: int = 5) -> list[dict]:
    session = Session()
    try:
        keywords = query.lower().split()
        results = []

        events = session.query(TrackingEvent).limit(200).all()
        for ev in events:
            score = sum(1 for kw in keywords if kw in (ev.description or "").lower())
            if score > 0:
                results.append({
                    "content": ev.description,
                    "score": score,
                    "title": ev.title,
                    "type": "event",
                    "shipment_id": ev.shipment_id,
                })

        notifs = session.query(Notification).limit(200).all()
        for n in notifs:
            score = sum(1 for kw in keywords if kw in (n.message or "").lower())
            if score > 0:
                results.append({
                    "content": n.message,
                    "score": score,
                    "title": n.title,
                    "type": "notification",
                    "shipment_id": n.shipment_id,
                })

        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:top]
    finally:
        session.close()
