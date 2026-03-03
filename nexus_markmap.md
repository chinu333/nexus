---
markmap:
  colorFreezeLevel: 3
  maxWidth: 280
---

# 🧠 NEXUS — Supply Chain Intelligence

## 🎯 User Request
- Dashboard UI
  - Search / Filter Shipments
  - Status Pills (All · In Transit · Delayed · Delivered)
  - KPI Cards & Analytics
  - Interactive Map (Leaflet)
- Voice Command
  - 🎙️ Azure Speech-to-Text
- AI Chat
  - "Where is shipment X?"
  - "Show me delayed routes"

## ⚙️ Agent Orchestrator
- Classifies intent (keyword + AI)
- Routes to the right agent
- Coordinates multi-agent workflows

### 📦 Shipment Tracking Agent
- Real-time location & status
- ETA calculation
- Checkpoint tracking
- Progress monitoring
- **Data** → SQLite (50 shipments, 30 drivers)

### 🗺️ Route Optimization Agent
- Route calculation
  - ☁️ **Azure Maps** → Directions API
- Live weather overlay
  - ☁️ **Azure Maps** → Weather API
- AI Route Analysis
  - ☁️ **Azure OpenAI** (GPT-4.1)
  - Risk assessment
  - Fuel & CO₂ estimates
  - Actionable recommendations

### 🚛 Driver Voice Agent
- Hands-free interaction
  - 🎙️ **Azure Speech** → STT
  - 🔊 **Azure Speech** → TTS
- Next-stop info
- Weather alerts via voice

### 🔔 Notification Agent
- Real-time alerts (WebSocket)
- Priority-based escalation
- Delay / Exception / Weather warnings
- Event-driven (EventBus pub/sub)
- 🤖 **AI Notification Triage** ★ NEW
  - ☁️ **Azure OpenAI** (GPT-4.1)
  - Groups unread alerts by severity
  - Prioritized recommended actions

### 📊 Dashboard Agent
- KPI aggregation
- Fleet positions (all statuses)
- Status & priority breakdowns
- Cargo distribution
- Hourly trend data
- 📋 **AI Shift Briefing** ★ NEW
  - ☁️ **Azure OpenAI** (GPT-4.1)
  - Critical actions & risk watch
  - High-priority shipment summary
  - Performance & driver notes

## ☁️ Azure Services
- **Azure OpenAI** → GPT-4.1
  - AI Chat responses
  - Route risk analysis
  - Intent classification
  - Shift Briefing generation ★ NEW
  - Notification Triage ★ NEW
- **Azure Maps**
  - Route directions & distance
  - Real-time weather (current + along route)
- **Azure AI Search**
  - Semantic shipment search
- **Azure Speech**
  - Speech-to-Text (driver input)
  - Text-to-Speech (voice responses)

## 🖥️ Tech Stack
- **Backend** → Python Flask + Flask-SocketIO
- **Database** → SQLAlchemy + SQLite
- **Frontend** → Glassmorphism UI
  - Leaflet.js (dark map)
  - Chart.js (analytics)
  - Socket.IO (real-time)
- **Architecture** → Multi-Agent + EventBus
