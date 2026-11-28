# NEXUS — Supply Chain Intelligence Platform

> **A multi-agent AI-powered supply chain application delivering end-to-end shipment visibility, driver interaction, and intelligent decision support.**

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.1-000000?logo=flask)
![Azure](https://img.shields.io/badge/Azure-Integrated-0078D4?logo=microsoftazure)
![SQLite](https://img.shields.io/badge/SQLite-Database-003B57?logo=sqlite)
![License](https://img.shields.io/badge/License-MIT-green)

---

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
  - [High-Level Architecture Diagram](#high-level-architecture-diagram)
  - [Agent Interaction Diagram](#agent-interaction-diagram)
  - [Request Flow](#request-flow)
- [Agents](#agents)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Database Schema](#database-schema)
- [API Reference](#api-reference)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Installation](#installation)
  - [Configuration](#configuration)
  - [Running the Application](#running-the-application)
- [Pages & Features](#pages--features)
- [Azure Services Integration](#azure-services-integration)
- [Mock Mode vs Live Mode](#mock-mode-vs-live-mode)

---

## Overview

**NEXUS** is a multi-agent supply chain intelligence platform that brings together five specialized AI agents to deliver:

- **Real-time shipment tracking** with interactive map visualization
- **Driver voice interaction** for hands-free status updates
- **AI-powered route optimization** with traffic and weather awareness
- **Proactive notifications** for delays, exceptions, and emergencies
- **Control tower dashboard** with KPIs, analytics, and fleet overview

The platform uses a **glassmorphism dark-theme UI** designed for senior leadership demos, with real-time WebSocket updates, an AI chat interface, and a mobile-optimized driver view.

---

## Architecture

### High-Level Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                        NEXUS – Frontend                             │
│                                                                     │
│  ┌──────────────┐  ┌──────────────┐  ┌───────────────────────────┐ │
│  │  Dashboard    │  │  Driver      │  │  Analytics                │ │
│  │  (Leaflet.js  │  │  (Voice UI   │  │  (Chart.js                │ │
│  │   + SocketIO) │  │   + Mobile)  │  │   Visualizations)         │ │
│  └──────┬───────┘  └──────┬───────┘  └────────────┬──────────────┘ │
│         │                 │                        │                │
│         └─────────────────┼────────────────────────┘                │
│                           │  HTTP / WebSocket                       │
└───────────────────────────┼─────────────────────────────────────────┘
                            │
                            ▼
┌───────────────────────────────────────────────────────────────────────┐
│                     NEXUS – Backend (Flask + SocketIO)                │
│                                                                       │
│  ┌────────────────────────────────────────────────────────────────┐   │
│  │                    API Layer (22 REST Endpoints)               │   │
│  │    /api/shipments  /api/drivers  /api/voice  /api/agents      │   │
│  │    /api/dashboard  /api/notifications  /api/delays /api/search│   │
│  └────────────────────────────┬───────────────────────────────────┘   │
│                               │                                       │
│  ┌────────────────────────────▼───────────────────────────────────┐   │
│  │                    Agent Orchestrator                          │   │
│  │           (Query Classification → Agent Routing)              │   │
│  │                                                                │   │
│  │  ┌─────────────┐ ┌──────────┐ ┌────────────┐ ┌────────────┐  │   │
│  │  │  Shipment   │ │  Driver  │ │   Route    │ │Notification│  │   │
│  │  │  Tracking   │ │  Voice   │ │Optimization│ │  & Exception│  │   │
│  │  │  Agent      │ │  Agent   │ │   Agent    │ │   Agent    │  │   │
│  │  └──────┬──────┘ └────┬─────┘ └─────┬──────┘ └─────┬──────┘  │   │
│  │         │              │             │              │          │   │
│  │  ┌──────┴──────────────┴─────────────┴──────────────┴──────┐  │   │
│  │  │              Dashboard Agent (KPIs & Analytics)         │  │   │
│  │  └────────────────────────────────────────────────────────-┘  │   │
│  └───────────────────────────┬────────────────────────────────────┘   │
│                              │                                        │
│  ┌───────────────────────────▼────────────────────────────────────┐   │
│  │                     Event Bus (Pub/Sub)                        │   │
│  │        Thread-safe in-process message broker for agents        │   │
│  └───────────────────────────┬────────────────────────────────────┘   │
│                              │                                        │
│  ┌─────────────┬─────────────┼─────────────┬──────────────────────┐  │
│  │  Azure      │  Azure AI   │  Azure      │  Azure Speech        │  │
│  │  OpenAI     │  Search     │  Maps       │  Service             │  │
│  │  Service    │  Service    │  Service    │  Service             │  │
│  └─────────────┴─────────────┴─────────────┴──────────────────────┘  │
│                              │                                        │
│  ┌───────────────────────────▼────────────────────────────────────┐   │
│  │              SQLite Database (SQLAlchemy ORM)                  │   │
│  │  Drivers │ Vehicles │ Shipments │ Checkpoints │ Events │ ...  │   │
│  └────────────────────────────────────────────────────────────────┘   │
└───────────────────────────────────────────────────────────────────────┘
```

### Agent Interaction Diagram

```
                        ┌─────────────────────┐
                        │    User Query /      │
                        │    Voice Command     │
                        └──────────┬──────────┘
                                   │
                                   ▼
                        ┌─────────────────────┐
                        │  Agent Orchestrator  │
                        │  ┌───────────────┐  │
                        │  │  Intent        │  │
                        │  │  Classifier    │  │
                        │  └───────┬───────┘  │
                        └──────────┼──────────┘
                 ┌─────────┬───────┼───────┬──────────┐
                 ▼         ▼       ▼       ▼          ▼
          ┌──────────┐ ┌────────┐ ┌─────┐ ┌─────────┐ ┌──────────┐
          │Shipment  │ │Driver  │ │Route│ │Notif.   │ │Dashboard │
          │Tracking  │ │Voice   │ │Opt. │ │& Except.│ │Agent     │
          └────┬─────┘ └───┬────┘ └──┬──┘ └────┬────┘ └────┬─────┘
               │           │         │          │           │
               └─────┬─────┴────┬────┴─────┬────┘           │
                     ▼          ▼          ▼                ▼
              ┌──────────┐ ┌────────┐ ┌──────────┐  ┌──────────┐
              │ OpenAI   │ │ Speech │ │  Maps    │  │ Database │
              │ Service  │ │Service │ │ Service  │  │  Queries │
              └──────────┘ └────────┘ └──────────┘  └──────────┘
                     │          │          │                │
                     └──────────┴──────────┴────────────────┘
                                    │
                              ┌─────▼──────┐
                              │  Event Bus │
                              │  (Pub/Sub) │
                              └────────────┘
```

### Request Flow

Below is the step-by-step flow for a typical user interaction:

```
1. USER ACTION
   │  User selects a shipment, types a query, or speaks a voice command
   │
   ▼
2. FRONTEND (Browser)
   │  JavaScript captures input → sends HTTP POST or WebSocket event
   │  SocketIO emits: "agent_query" / "voice_command" / REST call
   │
   ▼
3. API LAYER (Flask Routes)
   │  Request hits /api/agents/query, /api/voice/command, or specific endpoint
   │  Validates payload, extracts query text and context
   │
   ▼
4. AGENT ORCHESTRATOR
   │  _classify_target(query):
   │    ├── Keywords: "track, deliver, shipment, eta" → shipment_tracking
   │    ├── Keywords: "route, traffic, optimize, path" → route_optimization
   │    ├── Keywords: "alert, notify, delay, exception" → notification
   │    ├── Keywords: "kpi, dashboard, fleet, status"  → dashboard
   │    └── Keywords: "voice, driver, speak, call"     → driver_voice
   │
   ▼
5. SPECIALIZED AGENT
   │  Agent.process_query(query, context):
   │    ├── Queries SQLite database for relevant data
   │    ├── Calls Azure OpenAI for AI-powered analysis (or mock)
   │    ├── Calls domain-specific Azure service (Maps, Search, Speech)
   │    └── Publishes events to Event Bus for cross-agent awareness
   │
   ▼
6. AZURE SERVICES (or Mock Fallback)
   │  ├── Azure OpenAI  → Natural language understanding & generation
   │  ├── Azure AI Search → RAG over supply chain knowledge base
   │  ├── Azure Maps     → Route calculation, geocoding, traffic
   │  └── Azure Speech   → Speech-to-text, text-to-speech
   │
   ▼
7. RESPONSE ASSEMBLY
   │  Agent returns structured response dict:
   │  { "agent", "response", "data", "suggestions", "confidence" }
   │
   ▼
8. API RESPONSE + WEBSOCKET BROADCAST
   │  Flask returns JSON response to client
   │  SocketIO broadcasts real-time updates to all connected clients
   │
   ▼
9. FRONTEND UPDATE
      Dashboard refreshes map markers, KPI cards, shipment details
      Driver UI shows response text and optional TTS playback
      Notification panel updates with new alerts
```

#### Example: "Where is shipment SHP-001?"

| Step | Component | Action |
|------|-----------|--------|
| 1 | Dashboard UI | User types query in AI Chat panel |
| 2 | `app.js` | Sends POST to `/api/agents/query` with `{ query, context }` |
| 3 | `routes.py` | Receives request, calls `orchestrator.process_query()` |
| 4 | `orchestrator.py` | Classifies as `shipment_tracking` (keyword: "shipment") |
| 5 | `shipment_tracking.py` | Extracts SHP-001, queries DB, calls OpenAI for summary |
| 6 | `azure_openai_service.py` | Returns AI-generated location summary |
| 7 | Agent | Assembles response with shipment data, location, ETA |
| 8 | Flask | Returns JSON; SocketIO emits `agent_response` event |
| 9 | Dashboard | Displays response in chat, highlights shipment on map |

---

## Agent Orchestration — No Framework Required

NEXUS does **not** use LangChain, LangGraph, Semantic Kernel, or any third-party agent framework. Instead, it implements a lightweight, fully custom orchestration pattern built from four simple building blocks:

### Why No Framework?

Agent frameworks add powerful abstractions (tool calling chains, automatic memory, graph-based execution), but they also add complexity, dependency weight, and opaque behavior. For a focused domain like supply chain — where the set of agents is fixed and the routing logic is well-defined — a custom approach gives us:

- **Full transparency** — every routing decision is visible in a few lines of Python
- **Zero framework lock-in** — no version conflicts or breaking API changes from upstream libraries
- **Minimal dependencies** — only the Azure SDKs and Flask; the agent layer is pure Python
- **Predictable latency** — no chain-of-thought overhead or recursive LLM calls for routing

### The Four Building Blocks

#### 1. Base Agent Contract (`agents/base_agent.py`)

Every agent inherits from `BaseAgent`, which enforces a uniform interface:

```python
class BaseAgent:
    def process_query(self, query: str, context: dict = None) -> dict:
        """Handle a direct query and return a structured response dict."""
    def handle_event(self, event: dict):
        """React to an event from the pub/sub bus."""
```

This is the same idea as a LangChain "Tool" or "Agent" — but it's a plain Python class with no decorators, no metadata registry, and no serialization layer. Any new agent just subclasses `BaseAgent` and implements two methods.

#### 2. Keyword-Based Intent Router (`agents/orchestrator.py`)

The `AgentOrchestrator._classify_target()` method replaces what frameworks call an "LLM Router" or "Supervisor Agent." It uses fast, deterministic keyword matching:

```python
def _classify_target(self, query: str) -> str:
    q = query.lower()
    if any(w in q for w in ["track", "shipment", "eta", "deliver"]):
        return "shipment_tracking"
    if any(w in q for w in ["route", "traffic", "weather", "detour"]):
        return "route_optimization"
    # ... more rules ...
    return "shipment_tracking"  # sensible default
```

Once the target is identified, the orchestrator calls the agent through the uniform interface:

```python
result = self.agents[target].process_query(query, context)
```

This gives sub-millisecond routing with no LLM call, no token cost, and no network round-trip. For ambiguous queries that don't match any keyword, the orchestrator falls back to a general Azure OpenAI call.

#### 3. In-Process Event Bus (`services/event_bus.py`)

Inter-agent communication happens through a thread-safe, singleton **publish/subscribe event bus** — the same pattern used by message brokers like RabbitMQ or Azure Service Bus, but running in-process:

```python
# Agent publishes an event
self.publish("delay_detected", {"shipment_id": "SHP-042", "reason": "weather"})

# Another agent reacts
def handle_event(self, event):
    if event["type"] == "delay_detected":
        self.create_alert(event["data"])
```

This decouples agents — the Shipment Tracking Agent doesn't need to know the Notification Agent exists. It just publishes a `delay_detected` event, and any agent subscribed to that event type reacts independently.

#### 4. Direct Azure OpenAI Calls (`services/azure_openai_service.py`)

When an agent needs LLM intelligence (natural language generation, summarization, analysis), it calls `chat_completion()` directly — a thin wrapper around the Azure OpenAI SDK:

```python
from services.azure_openai_service import chat_completion

messages = [
    {"role": "system", "content": "You are a supply chain analyst..."},
    {"role": "user", "content": query},
]
ai_response = chat_completion(messages)
```

There is no chain, no memory buffer, no retrieval step automatically injected. Each agent decides exactly what context to include in the prompt and when to call the LLM. This keeps token usage predictable and prompt engineering explicit.

### How It Compares to Frameworks

| Concern | LangChain / LangGraph | NEXUS Custom Approach |
|---------|----------------------|----------------------|
| **Agent definition** | `@tool` decorators, `AgentExecutor` | Plain Python class extending `BaseAgent` |
| **Routing** | LLM-based router or graph edges | Keyword classifier in `_classify_target()` |
| **Inter-agent comms** | Graph state / shared memory | Pub/sub `EventBus` with typed events |
| **LLM calls** | Chains with prompt templates | Direct `chat_completion()` with explicit messages |
| **Memory** | `ConversationBufferMemory`, etc. | Explicit `context` dict passed per query |
| **Fallbacks** | `with_fallbacks()` chain | Feature flags + mock services per Azure service |
| **Dependencies** | `langchain`, `langgraph`, many sub-packages | Only Azure SDKs + Flask |

### When Would You Add a Framework?

Consider adding LangChain/LangGraph if the project evolves to need:
- **Dynamic tool discovery** — agents that choose from a large, changing set of tools at runtime
- **Multi-turn memory** — long conversations where the LLM must recall prior context
- **Complex execution graphs** — conditional branching, loops, or parallel agent fan-out
- **Streaming token output** — real-time token-by-token response display

For NEXUS's current scope (5 fixed agents, single-turn queries, well-defined domains), the custom approach is simpler, faster, and easier to debug.

---

## Agents

### 1. Shipment Tracking Agent
| Property | Detail |
|----------|--------|
| **File** | `agents/shipment_tracking.py` |
| **Purpose** | Real-time shipment visibility, ETA prediction, delay detection |
| **Capabilities** | Track shipments by ID, predict arrival times, detect and flag delays, process location updates, update driver/shipment status |
| **Events Published** | `shipment_update`, `delay_detected`, `status_change` |
| **Events Subscribed** | `location_update`, `status_change` |

### 2. Driver Voice Interaction Agent
| Property | Detail |
|----------|--------|
| **File** | `agents/driver_voice.py` |
| **Purpose** | Hands-free driver interaction via voice or text commands |
| **Capabilities** | Speech-to-text transcription, intent classification (status update, location query, emergency, navigation), natural language response generation, integration with other agents |
| **Events Published** | `driver_command`, `status_change` |
| **Events Subscribed** | `voice_input` |

### 3. Route Optimization Agent
| Property | Detail |
|----------|--------|
| **File** | `agents/route_optimization.py` |
| **Purpose** | Intelligent route planning with traffic and weather awareness |
| **Capabilities** | Calculate optimized routes between points, estimate duration with traffic simulation, suggest alternate routes, find next-stop information, weather condition impact analysis |
| **Events Published** | `route_update`, `traffic_alert` |
| **Events Subscribed** | `route_request`, `traffic_update` |

#### How the AI Route Analyzer Calculates Its Metrics

When a user clicks **"Analyze with Azure OpenAI"** in the Route Planner, the `analyze_route_ai()` method gathers route data, weather, traffic, and checkpoint status, then sends everything to Azure OpenAI. Here is exactly how each metric is produced:

##### ETA (Estimated Time of Arrival)

The ETA is a **two-stage calculation** — base duration from routing, then adjustment for conditions:

1. **Base duration** comes from one of two sources:
   - **Azure Maps Truck Routing API** (live mode): Returns `travelTimeInSeconds` from the real route summary, converted to minutes.
   - **Haversine fallback** (mock mode): Straight-line distance × **1.3 road factor** ÷ **55 mph** average truck speed.

2. **Condition adjustment**: The base duration is multiplied by a **delay factor** from a traffic × weather lookup table:

   | Traffic | Weather | Delay Factor |
   |---------|---------|-------------|
   | Light | Clear | 1.0× |
   | Moderate | Clear | 1.08× |
   | Moderate | Rain | 1.15× |
   | Heavy | Clear | 1.20× |
   | Heavy | Rain | 1.35× |
   | Heavy | Snow | 1.45× |

   Final ETA = `now + (base_duration_min × delay_factor)`

##### Fuel Estimate & CO₂ Estimate

These are **not calculated in Python** — they are computed by **Azure OpenAI** via prompt instructions. The system prompt provides the formulas:

- **Fuel** = `distance_remaining ÷ 6.5 mpg` (standard US truck fuel economy)
- **CO₂** = `fuel_gallons × 22.4 lbs/gallon` (EPA diesel emission factor)

The LLM receives the shipment's `distance_remaining` value and returns the computed numbers in its JSON response. If the LLM response fails to parse, both default to `null`.

> **Why let the LLM calculate?** The LLM can factor in contextual adjustments (e.g., mountainous terrain, cargo weight, weather headwinds) that a simple formula would miss, while still grounding its math in the provided constants.

##### ETA Confidence

This is a **qualitative percentage generated by Azure OpenAI** (e.g., "87%"). The LLM evaluates weather severity, traffic conditions, remaining distance, and checkpoint progress to judge how likely the ETA is to hold. It is not a statistical model — it's an AI assessment based on the full context.

##### Route Alternatives (Fastest & Shortest)

When **Azure Maps is enabled**, the alternatives are **real routes** from the Azure Maps Route Directions API. The service calls the API with `maxAlternatives=2` and `travelMode=truck`, which returns up to 2 alternate road-level paths, each with:

- Real road distance (`lengthInMeters`)
- Real travel time with traffic (`travelTimeInSeconds`)
- Traffic delay (`trafficDelayInSeconds`)
- Full polyline for map rendering (`legs[].points[]`)

```python
# services/azure_maps_service.py — get_alternative_routes()
params = {
    "api-version": "1.0",
    "query": coords,
    "travelMode": "truck",
    "maxAlternatives": 2,
    "routeType": "fastest",
}
# Returns data["routes"][1:] as the alternatives
```

When **Azure Maps is unavailable** (mock mode), the fallback generates synthetic variations using fixed multipliers on the Haversine-estimated base route:

| Alternative | Duration | Distance |
|------------|----------|----------|
| **Fastest Route** | base × 0.95 (5% faster) | base × 1.05 (5% longer) |
| **Shortest Distance** | base × 1.08 (8% slower) | base × 0.92 (8% shorter) |

This graceful degradation means the Route Planner always shows alternatives, whether running against live Azure services or in offline demo mode.

##### Risk Level, Weather Impact, and Optimization Tips

These are **entirely generated by Azure OpenAI** from the full context payload (shipment data, live weather at 5 route points, traffic conditions, checkpoint status, cargo type). The LLM returns them as structured JSON fields. Every click produces a fresh, contextual analysis — not a canned report.

### 4. Notification & Exception Management Agent
| Property | Detail |
|----------|--------|
| **File** | `agents/notification.py` |
| **Purpose** | Proactive alerts for delays, exceptions, and critical events |
| **Capabilities** | Create notifications on status changes, detect and alert on delays, handle emergency escalation, manage notification acknowledgment, generate AI-powered notification summaries |
| **Events Published** | `notification_created`, `escalation` |
| **Events Subscribed** | `delay_detected`, `status_change`, `emergency` |

### 5. Control Tower Dashboard Agent
| Property | Detail |
|----------|--------|
| **File** | `agents/dashboard_agent.py` |
| **Purpose** | Aggregate KPIs, analytics, and fleet-wide intelligence |
| **Capabilities** | Compute 11 real-time KPIs (total shipments, on-time rate, avg transit time, etc.), status and priority breakdowns, fleet position aggregation, hourly shipment trends, cargo type distribution |
| **Events Published** | `dashboard_refresh` |
| **Events Subscribed** | `shipment_update`, `status_change` |

### Agent Orchestrator
| Property | Detail |
|----------|--------|
| **File** | `agents/orchestrator.py` |
| **Purpose** | Central coordinator — classifies user intent and routes to the appropriate agent |
| **Method** | Keyword-based classification with Azure OpenAI fallback for ambiguous queries |

---

## Tech Stack

### Backend
| Technology | Version | Purpose |
|-----------|---------|---------|
| **Python** | 3.10+ | Runtime |
| **Flask** | 3.1.0 | Web framework |
| **Flask-SocketIO** | 5.4.1 | WebSocket real-time communication |
| **Flask-CORS** | 5.0.1 | Cross-origin resource sharing |
| **SQLAlchemy** | 2.0.36 | ORM / database abstraction |
| **SQLite** | Built-in | Embedded relational database |
| **Faker** | 33.1.0 | Realistic mock data generation |
| **Geopy** | 2.4.1 | Geospatial distance calculations |

### Azure Services
| Service | SDK | Purpose |
|---------|-----|---------|
| **Azure OpenAI** | `openai 1.58.1` | GPT-4o for natural language understanding & generation |
| **Azure AI Search** | `azure-search-documents 11.6.0b8` | RAG — retrieval-augmented generation over supply chain data |
| **Azure Maps** | REST API | Route calculation, geocoding, traffic data |
| **Azure Speech Service** | `azure-cognitiveservices-speech 1.42.0` | Speech-to-text and text-to-speech |
| **Azure Identity** | `azure-identity 1.19.0` | `DefaultAzureCredential` for role-based auth (no API keys) |

### Frontend
| Technology | Purpose |
|-----------|---------|
| **HTML5 / CSS3** | Glassmorphism dark-theme UI |
| **JavaScript (ES6)** | Client logic, WebSocket, API calls |
| **Leaflet.js 1.9.4** | Interactive map with fleet visualization |
| **Chart.js 4.4.1** | Analytics charts (doughnut, bar, line, polar area) |
| **Socket.IO 4.7.4** | Real-time bidirectional communication |
| **Web Speech API** | Browser-native voice recognition |
| **CARTO Dark Matter** | Dark map tiles for Leaflet |

---

## Project Structure

```
supplychain/
│
├── .env                          # Centralized config (Azure endpoints, feature flags)
├── requirements.txt              # Python dependencies
├── config.py                     # Configuration loader (reads .env)
├── app.py                        # Flask application entry point
├── README.md                     # This file
│
├── database/
│   ├── __init__.py
│   ├── models.py                 # SQLAlchemy ORM models (7 tables)
│   └── seed_data.py              # Generates 50 shipments, 30 drivers, 20 vehicles
│
├── agents/
│   ├── __init__.py
│   ├── base_agent.py             # Abstract base agent with event bus wiring
│   ├── orchestrator.py           # Central query router & intent classifier
│   ├── shipment_tracking.py      # Shipment visibility & ETA prediction
│   ├── driver_voice.py           # Voice interaction pipeline
│   ├── route_optimization.py     # Route planning & traffic awareness
│   ├── notification.py           # Alerts, exceptions & escalation
│   └── dashboard_agent.py        # KPIs, analytics & fleet aggregation
│
├── services/
│   ├── __init__.py
│   ├── event_bus.py              # Thread-safe pub/sub message broker
│   ├── azure_openai_service.py   # Azure OpenAI with mock fallback
│   ├── azure_search_service.py   # Azure AI Search with SQLite fallback
│   ├── azure_maps_service.py     # Azure Maps with Haversine fallback
│   └── azure_speech_service.py   # Azure Speech with keyword-intent fallback
│
├── api/
│   ├── __init__.py
│   └── routes.py                 # 22 REST endpoints (Blueprint)
│
├── static/
│   ├── css/
│   │   └── style.css             # Glassmorphism design system (~800 lines)
│   └── js/
│       ├── app.js                # Core NEXUS object, WebSocket, utilities
│       ├── map.js                # Leaflet map, fleet markers, route lines
│       ├── dashboard.js          # KPIs, shipment list, detail panel, AI chat
│       └── voice.js              # Web Speech API, voice commands, TTS
│
└── templates/
    ├── dashboard.html            # Control Tower — main operations view
    ├── driver.html               # Mobile-optimized driver interface
    └── analytics.html            # Chart.js analytics page
```

---

## Database Schema

```
┌──────────────┐     ┌──────────────┐     ┌──────────────────┐
│   drivers    │     │   vehicles   │     │    shipments     │
├──────────────┤     ├──────────────┤     ├──────────────────┤
│ id (PK)      │◄────│ id (PK)      │◄────│ id (PK)          │
│ name         │     │ vehicle_id   │     │ shipment_id (UQ) │
│ license_no   │     │ type         │     │ driver_id (FK)   │
│ phone        │     │ plate_number │     │ vehicle_id (FK)  │
│ status       │     │ capacity     │     │ origin / dest    │
│ current_lat  │     │ fuel_type    │     │ status / priority│
│ current_lng  │     │ mileage      │     │ current_lat/lng  │
│ rating       │     │ status       │     │ eta / weight     │
└──────────────┘     └──────────────┘     │ cargo_type       │
                                          │ temperature_req  │
┌──────────────┐     ┌──────────────┐     └────────┬─────────┘
│ checkpoints  │     │tracking_events│             │
├──────────────┤     ├──────────────┤              │
│ id (PK)      │     │ id (PK)      │              │
│ shipment_id  │────►│ shipment_id  │◄─────────────┘
│ name (FK)    │     │ event_type   │
│ lat / lng    │     │ description  │     ┌──────────────────┐
│ status       │     │ location     │     │   notifications  │
│ arrived_at   │     │ lat / lng    │     ├──────────────────┤
│ sequence     │     │ timestamp    │     │ id (PK)          │
└──────────────┘     └──────────────┘     │ shipment_id (FK) │
                                          │ type / severity  │
┌──────────────────┐                      │ title / message  │
│  agent_messages  │                      │ acknowledged     │
├──────────────────┤                      └──────────────────┘
│ id (PK)          │
│ agent_name       │
│ message_type     │
│ content (JSON)   │
│ timestamp        │
└──────────────────┘
```

**Tables:** `drivers` · `vehicles` · `shipments` · `checkpoints` · `tracking_events` · `notifications` · `agent_messages`

---

## API Reference

### Shipments
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/shipments` | List shipments (filter: `?status=`, `?search=`, `?limit=`) |
| GET | `/api/shipments/<id>` | Get shipment details with related data |
| GET | `/api/shipments/<id>/eta` | AI-predicted ETA for a shipment |
| GET | `/api/shipments/<id>/route` | Calculate route with waypoints |
| GET | `/api/shipments/<id>/next-stop` | Get next checkpoint info |

### Drivers
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/drivers` | List all drivers |
| GET | `/api/drivers/<id>` | Get driver details with assigned shipments |

### Voice & AI
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/voice/command` | Process voice/text command from driver |
| POST | `/api/agents/query` | Send natural language query to orchestrator |
| GET | `/api/agents/info` | List all agents and their status |

### Notifications
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/notifications` | List notifications (filter: `?unread=true`) |
| GET | `/api/notifications/count` | Get unread notification count |
| POST | `/api/notifications/<id>/acknowledge` | Acknowledge a notification |

### Dashboard & Analytics
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/dashboard/kpis` | Get 11 real-time KPI metrics |
| GET | `/api/dashboard/fleet` | Get fleet positions for map |
| GET | `/api/dashboard/status-breakdown` | Shipment status distribution |
| GET | `/api/dashboard/priority-breakdown` | Priority level distribution |
| GET | `/api/dashboard/recent-events` | Latest tracking events |
| GET | `/api/dashboard/hourly-trend` | Shipment activity over time |
| GET | `/api/dashboard/cargo-distribution` | Cargo type breakdown |

### Other
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/delays` | List all delayed shipments |
| GET | `/api/search` | Full-text search across shipments (`?q=`) |

### WebSocket Events
| Event | Direction | Payload |
|-------|-----------|---------|
| `agent_query` | Client → Server | `{ query, context }` |
| `agent_response` | Server → Client | `{ agent, response, data }` |
| `voice_command` | Client → Server | `{ text, driver_id }` |
| `voice_response` | Server → Client | `{ response, intent, data }` |
| `shipment_update` | Server → Client | `{ shipment_id, ... }` |
| `notification` | Server → Client | `{ title, message, severity }` |

---

## Getting Started

### Prerequisites

- **Python 3.10+** installed
- **pip** package manager
- **(Optional)** Azure subscription with the following services:
  - Azure OpenAI (GPT-4o deployment)
  - Azure AI Search
  - Azure Maps
  - Azure Speech Service

> **Note:** The application runs fully in **mock mode** without any Azure resources. All services have intelligent local fallbacks.

### Installation

```bash
# 1. Clone or navigate to the project directory
cd supplychain

# 2. (Recommended) Create a virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS / Linux

# 3. Install dependencies
pip install -r requirements.txt
```

### Configuration

Edit the `.env` file to configure your environment:

```dotenv
# ── Feature Flags (start with mock mode) ──────────
ENABLE_AZURE_OPENAI=false
ENABLE_AZURE_SEARCH=false
ENABLE_AZURE_MAPS=false
ENABLE_AZURE_SPEECH=false
USE_MOCK_DATA=true

# ── When ready for live Azure, set flags to true and fill in: ──
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_DEPLOYMENT=gpt-4o
AZURE_TENANT_ID=your-tenant-id
AZURE_CLIENT_ID=your-client-id
# ... (see .env for all settings)
```

### Running the Application

```bash
python app.py
```

The application will:
1. Initialize the SQLite database
2. Auto-seed with 50 shipments, 30 drivers, and 20 vehicles (first run only)
3. Start all 5 agents via the orchestrator
4. Launch the Flask server with WebSocket support

**Open in browser:**

| Page | URL | Description |
|------|-----|-------------|
| **Control Tower** | [http://localhost:5000](http://localhost:5000) | Main dashboard with map, KPIs, shipments |
| **Driver View** | [http://localhost:5000/driver](http://localhost:5000/driver) | Mobile-optimized driver interface with voice |
| **Analytics** | [http://localhost:5000/analytics](http://localhost:5000/analytics) | Charts and trend analysis |
| **Pitch** | [http://localhost:5000/pitch](http://localhost:5000/pitch) | Interactive 10-slide CIO demo presentation |

---

## Pages & Features

### Control Tower Dashboard (`/`)
- **Interactive Map** — Fleet visualization with live truck markers on dark CARTO tiles; click a shipment to see its route drawn on the map with origin/destination markers
- **KPI Cards** — 6 key metrics (total shipments, in-transit, delivered, delayed, on-time rate, avg transit time) with animated counters
- **Shipment List** — Filterable/searchable list; click any tracking ID to open the detail panel
- **Detail Side Panel** — Slides in with route progress bar, shipment info, driver card, vehicle info, checkpoint timeline, event history; details scroll independently above the pinned question panel and Recent Events footer
- **AI Chat** — Always-visible question panel with a taller multiline input and thin cyan/pink borders separated by a gap; ask questions like *"Why is this shipment delayed?"*. Press Enter or click Ask to send, and Shift+Enter for a new line. Long AI responses scroll within the question panel.
- **Notification Panel** — Bell icon with unread count; slide-out panel with severity-coded alerts
- **Event Ticker** — Scrolling bar at the bottom showing latest tracking events

### CIO Pitch (`/pitch`)

Open **Pitch** from the Dashboard or Analytics navigation for a self-contained,
10-slide executive presentation. The deck uses system fonts and local assets; it
does not call AI APIs, request microphone access, or load third-party presentation
libraries.

- **Story:** operational challenge, five agents, control tower, animated
  architecture, request flow, workflow intelligence, driver co-pilot, readiness
  gates, and a proposed pilot.
- **Visual theme:** alternating deep-violet and complementary teal gradients
  across all ten slides, with coordinated text accents, diagrams, animations,
  controls, and slide-overview thumbnails.
- **Interaction:** select agent cards and architecture nodes, play/pause or step
  through the six-stage request flow, and preview scripted driver scenarios.
- **Presenting:** use the on-screen arrows, Left/Right, Page Up/Down, or Space.
  Home/End jump to the first/last slide. **G** opens the slide overview, **N**
  opens presenter notes, and **F** requests fullscreen. Escape closes dialogs.
  Presenter notes appear on the shared screen, not in a private presenter window.
- **Annotations:** press **A** to toggle a thin red freehand pen, then drag with
  a mouse, touch, or stylus to draw or handwrite. Press **C** to clear annotations
  on all slides. The floating Pen/Clear controls offer the same actions. Marks
  stay on their own slide when navigating and remain visible with the pen off;
  normal slide interactions resume when disabled. Annotations last until cleared
  or the page is reloaded and are excluded from printing. Shortcuts do not run
  while typing in editable fields or while a presentation dialog is open.
- **Deep links:** use `/pitch#slide-5` for architecture and `/pitch#slide-6`
  for request flow. Live-demo links open the existing app pages in new tabs.
- **Accessibility:** keyboard controls, labeled interactions, scrollable content
  on smaller screens, reduced-motion support (manual request-flow stepping), and
  a print layout that includes all ten slides.
- **Demo boundaries:** illustrations, driver previews, and the request-flow
  animation are explicitly illustrative. Production controls and pilot
  measurements are presented as proposed work, not completed capabilities or
  quantified business results.

### Driver Interface (`/driver`)
- **Shipment Selector** — Dropdown to switch between assigned shipments
- **Next Stop Card** — Shows upcoming checkpoint with distance and ETA
- **Voice Button** — Hold-to-record voice commands; animated pulse ring while recording
- **Quick Actions** — 6 buttons: Check ETA, Get Route, Report Delay, Check Weather, Find Rest Stop, Contact Dispatch
- **Status Updates** — 4 buttons: Picked Up, In Transit, Arrived, Delivered
- **Text Input** — Fallback for typing commands when voice isn't available

### Analytics (`/analytics`)
- **Summary Cards** — Total shipments, on-time rate, active drivers, average transit hours
- **Status Distribution** — Doughnut chart of shipment statuses
- **Priority Breakdown** — Bar chart by priority level
- **Hourly Trend** — Line chart of shipment activity over 24 hours
- **Cargo Distribution** — Polar area chart by cargo type

---

## Azure Services Integration

Azure services support **role-based authentication** through the shared credential helper. Azure Maps also supports a server-side subscription key, which takes precedence when configured.

| Service | Auth Method | Fallback When Disabled |
|---------|-------------|----------------------|
| **Azure OpenAI** | `DefaultAzureCredential` → Bearer token provider | Context-aware mock responses based on query keywords |
| **Azure AI Search** | `DefaultAzureCredential` | Local SQLite `LIKE` full-text search |
| **Azure Maps** | Server-side subscription key, or Maps account client ID + Azure credentials | Estimated routes/weather; basemap displays an explicit unavailable message |
| **Azure Speech** | `DefaultAzureCredential` | Keyword-based intent classification + Web Speech API |

### Enabling Azure Services

1. Ensure you're logged in with `az login` or have a service principal configured
2. Assign appropriate RBAC roles on each Azure resource:
   - **Azure OpenAI**: `Cognitive Services OpenAI User`
   - **Azure AI Search**: `Search Index Data Reader`
   - **Azure Maps**: `Azure Maps Data Reader`
   - **Azure Speech**: `Cognitive Services Speech User`
3. Update `.env` with your resource endpoints
4. Set `ENABLE_AZURE_*=true` for each service you want to activate

### Dashboard basemap (Azure Maps, no CARTO account needed)

The Leaflet dashboard uses Azure Maps dark-grey raster tiles. Existing fleet markers,
route overlays, and map controls are retained. Tiles and viewport attribution are
requested through `/api/maps/tiles/{zoom}/{x}/{y}.png` and `/api/maps/attribution`;
keys and bearer tokens stay on the server, never in browser URLs or JavaScript.

- Set `ENABLE_AZURE_MAPS=true` and use the existing `AZURE_MAPS_SUBSCRIPTION_KEY`.
- Alternatively, leave the key empty and set `AZURE_MAPS_CLIENT_ID` to the **Azure
   Maps account's client ID**, not an app registration or managed-identity ID. The
   server identity/local Azure login needs **Azure Maps Data Reader** on that account.
- Restart the application after configuration or backend changes, then reload the
   dashboard. No CARTO key is required. Basemap tile requests incur Azure Maps usage.
- Attribution updates when the map moves or zooms. If authentication, attribution,
   or tile loading fails, the map shows an error and **Retry map** rather than
   substituting mock tiles or silently switching providers. Fleet overlays remain.
- Before public deployment, protect these endpoints with application authentication
   and gateway rate limits. Hiding a service key does not authorize application users
   or prevent quota abuse; the current application is a prototype.

Offline regression tests: `python -m unittest discover -s tests -p test_basemap.py`.
These tests register only the map blueprint and mock Azure requests; they do not
initialize or modify the shipment database.

---

## Mock Mode vs Live Mode

| Feature | Mock Mode (`USE_MOCK_DATA=true`) | Live Mode |
|---------|----------------------------------|-----------|
| **Database** | Auto-seeded with 50 shipments across 30 US cities | Same (or connect to external DB) |
| **AI Responses** | Keyword-matched templates with realistic text | GPT-4o generated responses |
| **Route Calculation** | Haversine distance + simulated waypoints | Azure Maps real route API |
| **Voice Processing** | Browser Web Speech API + keyword intent classifier | Azure Speech Service STT/TTS |
| **Search** | SQLite `LIKE` queries on shipment fields | Azure AI Search with vector/semantic ranking |

> **Tip:** Start in mock mode for demos and development. Toggle services individually via feature flags — each operates independently.

---

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/my-feature`)
3. Commit changes (`git commit -m "Add my feature"`)
4. Push to branch (`git push origin feature/my-feature`)
5. Open a Pull Request

---

## License

This project is licensed under the MIT License.

---

<div align="center">

**NEXUS** — *Supply Chain Intelligence Platform*

Built with Python · Flask · Azure AI · Leaflet.js · Chart.js

</div>
