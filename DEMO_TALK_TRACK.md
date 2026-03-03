# NEXUS — Demo Talk Track & Flow

> **Audience:** Senior leadership  
> **Duration:** 18–24 minutes  
> **Tone:** Executive-friendly, use business language, minimize jargon  
> **Pre-requisites:** Application running at `http://localhost:5000`

---

## Pre-Demo Checklist

- [ ] Application running (`python app.py`)
- [ ] Database seeded (auto on first run — 50 shipments, 30 drivers)
- [ ] Browser open at `http://localhost:5000` in full screen (F11)
- [ ] Second browser tab ready at `http://localhost:5000/driver` (resize to phone width or use DevTools mobile emulation)
- [ ] Third tab at `http://localhost:5000/analytics`
- [ ] Microphone enabled (for voice demo)
- [ ] `.env` configured: Azure OpenAI enabled, Azure Maps enabled

---

## Demo Flow Overview

```
┌──────────────────────────────────────────────────────────────┐
│  1. OPENING (2 min)                                          │
│     Set the business context & problem statement             │
├──────────────────────────────────────────────────────────────┤
│  2. CONTROL TOWER DASHBOARD (5 min)                          │
│     KPIs → Map → Shipment list → Detail drill-down           │
├──────────────────────────────────────────────────────────────┤
│  3. AI SHIFT BRIEFING (2 min)  ★ NEW                          │
│     One-click AI-generated shift handoff summary             │
├──────────────────────────────────────────────────────────────┤
│  4. AI-POWERED INTELLIGENCE (3 min)                          │
│     Ask the AI agent natural language questions               │
├──────────────────────────────────────────────────────────────┤
│  5. LIVE WEATHER (2 min)                                     │
│     Real-time Azure Maps weather on route                    │
├──────────────────────────────────────────────────────────────┤
│  6. AI ROUTE PLANNER (3 min)                                 │
│     Route Planner → Select shipment → AI analysis            │
├──────────────────────────────────────────────────────────────┤
│  7. AI NOTIFICATION TRIAGE (2 min)  ★ NEW                     │
│     AI groups & prioritizes unread alerts                    │
├──────────────────────────────────────────────────────────────┤
│  8. DRIVER CO-PILOT (3 min)                                  │
│     Mobile view → Voice commands → Quick actions             │
├──────────────────────────────────────────────────────────────┤
│  9. ANALYTICS (2 min)                                        │
│     Status charts, trends, cargo distribution                │
├──────────────────────────────────────────────────────────────┤
│ 10. ARCHITECTURE & CLOSE (3 min)                             │
│     Multi-agent architecture, Azure services, next steps     │
└──────────────────────────────────────────────────────────────┘
```

---

## Detailed Talk Track

### 1. OPENING — Set the Stage (2 min)

> **[No screen sharing yet — or show a title slide]**

**Say:**

> *"Thank you for your time today. I'd like to walk you through NEXUS — our Supply Chain Intelligence Platform.*
>
> *Today, supply chain operators juggle multiple screens, phone calls, and spreadsheets to track shipments. Drivers have no intelligent assistant to help them on the road. When exceptions happen — delays, weather, route issues — it takes too long for the information to reach the right people.*
>
> *NEXUS solves this by bringing five AI agents together into a single pane of glass. Each agent specializes in a different part of the supply chain, and they collaborate in real time. Let me show you what that looks like."*

**Transition:** Switch to the browser with the dashboard open.

---

### 2. CONTROL TOWER DASHBOARD (5 min)

> **[Screen: `http://localhost:5000`]**

#### 2a. First Impression — The Big Picture

**Say:**

> *"This is the Control Tower — the operational nerve center. Let me orient you to what you're seeing."*

**Point to KPI cards at the top:**

> *"These six cards give leadership an at-a-glance view of operations:*
> - *Active shipments currently in motion*
> - *On-time delivery rate — the metric that matters most*
> - *Delayed shipments and exceptions that need attention*
> - *Delivered count and active drivers on the road*
>
> *These numbers refresh automatically every 30 seconds."*

#### 2b. Interactive Map

**Point to the map:**

> *"The map shows every truck in our fleet as a live marker. The dark theme isn't just aesthetic — it's designed for operations centers where you want easy-on-the-eyes visibility during long shifts.*
>
> *Notice the filter buttons at the top of the map — I can filter by status: All, In Transit, Delayed, or Delivered."*

**Click the "Delayed" filter button:**

> *"Now I'm seeing only the delayed shipments. Let me quickly switch back to All."*

**Click "All" filter button.**

#### 2c. Shipment List — Search & Select

**Point to the shipment list panel on the right:**

> *"Every shipment is listed here with its tracking ID, route, progress percentage, and status. I can search by tracking ID, city name, or shipper."*

**Type "SHP" in the search box to show filtering works, then clear it.**

> *"Let me click on a specific shipment to see what happens."*

**Click on a shipment (preferably one showing "In Transit" around 40-70% progress).**

#### 2d. Drill-Down Detail Panel

> *"A detail panel slides in from the right. This is where NEXUS really shines."*

**Walk through the panel top to bottom:**

> *"At the top — the tracking ID and live status badge.*
>
> *The route progress bar shows visually how far the truck has traveled, with the origin and destination cities and miles remaining.*
>
> *Below that, a detailed info grid: priority, total distance, cargo type, weight, pickup date, estimated delivery, shipper, and receiver. For temperature-controlled cargo, you'll also see required temperature vs. current readings.*
>
> *Next — the assigned driver with name, phone, rating, and status. And the vehicle details including plate number, type, and ELD device ID.*
>
> *Then we have something exciting — real-time weather. Let me talk about that in a moment.*
>
> *Further down — a checkpoint timeline showing each stop along the route: which have been cleared, which is current, and what's upcoming.*
>
> *And finally, the event log — a chronological record of everything that's happened to this shipment."*

**Pause and let the audience absorb.**

---

### 3. AI SHIFT BRIEFING — Start-of-Shift Intelligence (2 min) ★ NEW

> **[Screen: Dashboard — click 📋 button in the header OR "📋 Shift Briefing" in the sidebar]**

**Say:**

> *"Before we dive into individual shipments, let me show you a brand-new capability — the AI Shift Briefing. In any operations center, shift handoffs are critical. Information gets lost, priorities get missed, and the incoming team spends the first 30 minutes just figuring out where things stand."*

**Click the 📋 button in the header (or the sidebar item). The Shift Briefing panel slides in from the right.**

> *"NEXUS can generate a complete shift briefing with one click. Watch this."*

**Click the "Generate Briefing" button. Wait for the response (2-3 seconds).**

> *"Behind the scenes, the Dashboard Agent just gathered every operational metric — fleet KPIs, all delayed and exception shipments, high-priority in-transit loads, and unread alert counts — then sent that entire operational snapshot to Azure OpenAI with a structured prompt."*

**Walk through the briefing card top to bottom:**

> *"The result is a structured shift briefing:*
>
> *At the top — a headline and overall status badge (green for stable, yellow for caution, red for critical). This tells the incoming shift lead exactly where things stand in one glance.*
>
> *Critical Actions — these are the items that need immediate attention. The AI has analyzed all the data and prioritized what matters most right now.*
>
> *Risk Watch — emerging risks that aren't critical yet but need monitoring. This is the kind of proactive intelligence that prevents problems before they escalate.*
>
> *High-Priority Shipments — a table of the most important loads with their status and what specifically needs attention for each one.*
>
> *And finally, Performance Notes and Driver Notes — the AI summarizes fleet performance and any driver-related items for the incoming team."*

**Pause for impact.**

> *"This replaces a manual process that typically takes 20-30 minutes of reading logs and checking screens. Now it's one click and five seconds. And because it's generated fresh each time, it always reflects the current state of operations."*

**Press Escape or click away to close the panel.**

**Transition:** *"Now let me show you how the AI handles conversational questions..."*

---

### 4. AI-POWERED INTELLIGENCE (3 min)

> **[Still on the detail panel — scroll down to the "Ask NEXUS AI" section]**

**Say:**

> *"Here's where artificial intelligence comes in. At the bottom of every shipment detail, there's a natural language chat interface. I can ask questions in plain English, and NEXUS routes my query to the right AI agent automatically."*

**Type in the AI chat box and press Enter:**

```
Why is this shipment delayed?
```

> *"Behind the scenes, the Agent Orchestrator analyzed my question, classified it as a tracking query, and routed it to the Shipment Tracking Agent. That agent pulled the shipment data, sent it along with my question to Azure OpenAI, and generated this contextual response."*

**Wait for response, then read the key insight from it.**

**Type another question:**

```
What's the ETA for this shipment?
```

> *"This time the Orchestrator routed to the Route Optimization Agent, which calculated the remaining distance, factored in current conditions, and gave us a predicted arrival. All of this happens in seconds."*

**Type one more:**

```
Are there any other shipments at risk right now?
```

> *"Now the Orchestrator engaged the Dashboard Agent to scan across all 50 shipments and identify risks. This is the power of multi-agent architecture — five specialized agents, each an expert in their domain, working together seamlessly."*

---

### 5. LIVE WEATHER — Azure Maps Integration (2 min)

> **[Scroll up in the detail panel to the "Live Weather" section]**

**Say:**

> *"Let me scroll to the weather section. This is powered by Azure Maps Weather Service — real-time, not simulated."*

**Point to the weather card:**

> *"We're seeing the actual current conditions at the truck's location right now: temperature, weather description, wind speed and direction, humidity, and visibility.*
>
> *Below that — 'Weather Along Route.' NEXUS queries Azure Maps at five points from the truck's current position all the way to the destination. This gives the operator and the driver a heads-up about what's coming."*

**Hover over the weather points to show the tooltip:**

> *"Each point shows an icon, temperature, and position along the route. If there's rain or snow ahead, the operations team can proactively notify the driver or reroute. This is the kind of intelligence that prevents delays before they happen."*

---

### 6. AI ROUTE PLANNER — Azure OpenAI Route Intelligence (3 min)

> **[Close the detail panel. Click "Route Planner" in the left sidebar]**

**Say:**

> *"Now let me show you something that brings Azure OpenAI directly into route planning. I'll click Route Planner in the sidebar."*

**Point to the Route Planner panel that slides in:**

> *"This panel gives dispatchers a focused view of every active shipment. I can filter by status — In Transit, Delayed, or All. Each row shows the tracking ID, origin and destination, cargo type, remaining distance, and completion percentage."*

#### 5a. Select a Shipment Route

**Click on a shipment in the list (preferably one that's delayed or around 40-60%):**

> *"When I click a shipment, the route instantly renders on the map with origin, destination, and the full path. But here's where AI changes the game."*

#### 5b. AI Route Analysis

**Point to the "🤖 AI Route Analysis" section that appeared, then click the "✦ Analyze with Azure OpenAI" button:**

> *"At the bottom of the panel, there's an AI analysis button. Watch what happens when I click it."*

**Wait for the analysis to load (3-5 seconds). The loading animation shows while Azure OpenAI processes.**

> *"Behind the scenes, the Route Optimization Agent just gathered this shipment's full route data, real-time weather at the truck's location AND five points along the route, traffic conditions, checkpoint status, and alternative routes — then sent it all to Azure OpenAI for comprehensive analysis."*

**Walk through the AI analysis card top to bottom:**

> *"Let me walk through what the AI returned:*
>
> *At the top — a risk assessment badge. The AI evaluated weather, traffic, cargo type, and route complexity to determine the risk level.*
>
> *The executive summary gives a one-line status — what a dispatcher needs at a glance.*
>
> *Three key metrics: ETA Confidence — how certain the AI is about the arrival time. Fuel Estimate — calculated from remaining distance. And CO₂ Estimate — for sustainability reporting."*

**If the audience asks "How are these metrics calculated?" (or proactively explain):**

> *"Great question — let me break that down:*
>
> *The **ETA** starts with a base travel time from Azure Maps' Truck Routing API — that accounts for real road distance, speed limits, and truck-specific restrictions. Then our Route Optimization Agent applies a delay factor based on a traffic-times-weather matrix — for example, heavy traffic plus rain multiplies the base time by 1.35×. That gives us the adjusted ETA.*
>
> *If Azure Maps isn't available, the fallback uses Haversine distance — that's the straight-line calculation between two GPS coordinates — times a 1.3 road factor, divided by 55 mph average truck speed.*
>
> ***Fuel Estimate and CO₂ Estimate** are actually calculated by Azure OpenAI. We pass the remaining distance into the prompt along with two constants — 6.5 miles per gallon for trucks and 22.4 pounds of CO₂ per gallon of diesel, which is the EPA standard. The LLM does the math, but it can also adjust for context — mountain terrain, headwinds, heavy cargo — that a simple formula would miss.*
>
> ***ETA Confidence** is an AI judgment call — the LLM looks at weather severity, traffic, remaining distance, and checkpoint progress to assess how likely the ETA is to hold. It's not a statistical model; it's a contextual assessment.*
>
> *The **Route Alternatives** now use **real Azure Maps data** when Azure Maps is enabled. We call the Route Directions API with `maxAlternatives=2` and `travelMode=truck`, which returns actual alternate road-level paths with real distances, travel times, and traffic delays. Each alternative has a full polyline we can render on the map. When Azure Maps isn't available, the fallback generates synthetic variations — fastest is 5% quicker but 5% longer, shortest is 8% less distance but 8% slower — so the demo always works regardless of connectivity."*

**Continue walking through remaining sections:**

> *"Below that — Weather Impact tells us how current and forecasted weather affects this specific route. Route Recommendation says whether to stay on the current path or switch to the fastest or shortest alternative — and explains why.*
>
> *Risk Factors are tagged individually — maybe it's 'heavy traffic on I-40' or 'rain expected in 2 hours.' And Optimization Tips give the driver actionable advice.*
>
> *Finally, Route Alternatives compare the fastest and shortest options with distance, time, and toll information."*

**Pause for impact.**

> *"This is not a canned report. Every time you click Analyze, Azure OpenAI evaluates the live data and generates a fresh, contextual recommendation. The key design choice here is a hybrid approach — deterministic calculations for routing and delay factors, combined with AI for the nuanced analysis that requires judgment. This is the kind of AI-powered decision support that turns a dispatcher from reactive to proactive."*

---

### 7. AI NOTIFICATION TRIAGE — Intelligent Alert Management (2 min) ★ NEW

> **[Screen: Dashboard — click the 🔔 notification bell to open the notification panel]**

**Say:**

> *"In a busy operations center, alerts pile up fast. A typical shift might see dozens of notifications — weather warnings, delay alerts, status changes, exceptions. The question is: which ones actually need your attention right now?"*

**Point to the notification list:**

> *"Here are our unread notifications. Now watch what happens when I click the AI Triage button."*

**Click the "🤖 AI Triage" button at the top of the notification panel. Wait for the response (2-3 seconds).**

> *"The Notification Agent just gathered all unread alerts and sent them to Azure OpenAI for intelligent triage. The AI analyzed every notification, grouped them by severity, identified patterns, and produced a prioritized action plan."*

**Walk through the triage results:**

> *"At the top — severity counts with color-coded badges. You can instantly see how many critical, warning, and informational items you're dealing with.*
>
> *Below that — the AI has grouped related alerts together. Instead of reading through 30 individual notifications, you see them organized: 'there are 4 weather-related delays on I-95 corridor' or '3 temperature excursions on pharmaceutical shipments.'*
>
> *And at the bottom — numbered Recommended Actions. The AI has turned a wall of alerts into a clear to-do list: handle the critical items first, then the warnings, then the informational items."*

**Pause for impact.**

> *"This is the difference between drowning in alerts and having an intelligent assistant that tells you exactly where to focus. For a shift lead managing 50 shipments, this is transformational."*

**Transition:** *"Now let me show you the driver's perspective..."*

---

### 8. DRIVER CO-PILOT — Voice & Mobile (3 min)

> **[Switch to the Driver tab: `http://localhost:5000/driver`]**

**Say:**

> *"Now let me switch perspectives. This is what the driver sees — a mobile-optimized interface we call the Driver Co-Pilot."*

**Point to the components:**

> *"At the top, the driver's active shipment with a progress bar. Below that, the next stop with checkpoint name and city.*
>
> *The centerpiece is the voice interaction. A driver on the road needs hands-free interaction — that's a safety requirement."*

#### 5a. Voice Demo (if mic available)

**Click the microphone button:**

> *"I'll tap the microphone and speak a command."*

**Say aloud:** *"What's my next stop?"*

> *"The speech is transcribed using the Web Speech API — or Azure Speech Service when deployed to production. It gets processed by the Driver Voice Agent, which classifies the intent, routes to the right agent, and speaks the response back through text-to-speech."*

**Wait for response to appear.**

#### 5b. Quick Actions

**Point to the Quick Actions grid:**

> *"For common tasks, drivers have one-tap buttons: check next stop, get ETA, report arrival, report a delay, check weather, or request a break. Each button triggers the same AI pipeline."*

**Click "☁️ Weather":**

> *"Here the driver asked about weather on the route, and the system returned real conditions from Azure Maps."*

#### 5c. Status Updates

**Point to the Status Update section:**

> *"Drivers can update shipment status with one tap: Picked Up, In Transit, Delivered, or flag an Emergency. Each status change flows through the Notification Agent, which alerts the operations team in real time."*

**Click "🚛 In Transit":**

> *"I just updated the status. If you switch back to the dashboard, the notification bell would show a new alert."*

---

### 9. ANALYTICS — Data-Driven Insights (2 min)

> **[Switch to Analytics tab: `http://localhost:5000/analytics`]**

**Say:**

> *"The third view is Analytics — purpose-built for leadership reporting."*

**Point to the KPI summary row:**

> *"Four headline metrics: total shipments, on-time rate, average fleet progress, and total distance covered."*

**Point to each chart:**

> *"The status distribution doughnut shows how many shipments are in each state — in transit, delivered, delayed, scheduled, or in exception.*
>
> *The priority bar chart shows our workload by criticality — critical, high, medium, low.*
>
> *The hourly trend line shows shipment activity over a 24-hour period — useful for identifying peak operational windows.*
>
> *And the cargo distribution polar chart breaks down what we're moving — electronics, perishables, pharmaceuticals, automotive, and other categories."*

> *"All of these charts pull from the same real-time database that powers the dashboard, so there's a single source of truth across every view."*

---

### 10. ARCHITECTURE & CLOSING (3 min)

> **[Optional: show README.md architecture diagram or a slide]**

**Say:**

> *"Let me briefly explain what's under the hood that makes this possible."*

> *"NEXUS is built on a multi-agent architecture with five specialized AI agents:"*

| Agent | What It Does |
|-------|-------------|
| **Shipment Tracking** | Real-time visibility, ETA prediction, delay detection |
| **Driver Voice** | Hands-free interaction, intent classification, natural language responses |
| **Route Optimization** | Route planning, traffic/weather awareness, alternate routes |
| **Notification** | Proactive alerts, exception escalation, **AI triage of unread alerts** ★ |
| **Dashboard** | KPI aggregation, fleet analytics, **AI shift briefing generation** ★ |

> *"An Agent Orchestrator sits on top and routes every query to the right agent — like an AI dispatcher."*

> *"The technology stack:"*

| Layer | Technology |
|-------|-----------|
| **AI** | Azure OpenAI (GPT-4o) for natural language understanding |
| **Search** | Azure AI Search for RAG over supply chain data |
| **Weather & Routing** | Azure Maps for real-time weather and route optimization |
| **Voice** | Azure Speech Service for speech-to-text and text-to-speech |
| **Auth** | Role-based authentication — no API keys, just Azure Identity |
| **Real-time** | WebSocket (Socket.IO) for instant updates across all screens |
| **Database** | SQLite with SQLAlchemy ORM — 50 shipments, 7 data tables |

> *"Every Azure service has a built-in fallback, so the platform works in demo mode without any Azure resources, or fully live with real services — and everything in between."*

#### Close

> *"To summarize: NEXUS gives operations a single, intelligent control tower. It gives drivers a voice-powered co-pilot. And it gives leadership real-time analytics from a single source of truth. All powered by Azure AI.*
>
> *What questions do you have?"*

---

## Quick Reference — Demo Click Path

| # | Action | What to Show |
|---|--------|-------------|
| 1 | Open `localhost:5000` | KPIs, map, shipment list |
| 2 | Click "Delayed" filter on map | Filtered fleet view |
| 3 | Click "All" filter | Reset view |
| 4 | Search "SHP" in search box | Live search filtering |
| 5 | Click 📋 in header (or sidebar "Shift Briefing") | Shift Briefing panel slides in ★ NEW |
| 6 | Click "Generate Briefing" button | AI shift summary with actions, risks, priorities ★ NEW |
| 7 | Press Escape to close briefing panel | Panel closes |
| 8 | Click a shipment (in-transit, ~50%) | Detail panel slides in |
| 9 | Walk through detail sections | Route → Info → Driver → Vehicle |
| 10 | Show weather section | Live Azure Maps weather |
| 11 | Scroll to AI Chat, type "Why is this delayed?" | AI agent response |
| 12 | Type "What's the ETA?" | Route optimization response |
| 13 | Type "Any shipments at risk?" | Dashboard agent response |
| 14 | Close detail panel, click "Route Planner" in sidebar | Route Planner panel slides in |
| 15 | Click a shipment in the list | Route renders on map |
| 16 | Click "✦ Analyze with Azure OpenAI" button | AI route analysis card with risk, weather, recommendations |
| 17 | Walk through AI analysis sections | Risk level → Metrics → Weather → Tips → Alternatives |
| 18 | Click 🔔 notification bell in header | Notification panel slides open |
| 19 | Click "🤖 AI Triage" button | AI groups alerts by severity with recommended actions ★ NEW |
| 20 | Switch to `/driver` tab | Mobile driver interface |
| 21 | Click 🎤, say "What's my next stop?" | Voice interaction |
| 22 | Click "☁️ Weather" quick action | Weather via Azure Maps |
| 23 | Click "🚛 In Transit" status button | Status change + notification |
| 24 | Switch to `/analytics` tab | Charts and KPIs |
| 25 | Walk through 4 charts | Status, priority, trend, cargo |
| 26 | Close with architecture summary | Multi-agent + Azure stack |

---

## Handling Questions

| Likely Question | Suggested Answer |
|----------------|------------------|
| *"Is the data real?"* | "The shipments are seeded with realistic US routes and logistics data. Weather is live from Azure Maps. AI responses come from Azure OpenAI. In production, this would connect to your TMS or ERP." |
| *"Can this integrate with our systems?"* | "Absolutely. The API layer is RESTful with 22+ endpoints. It can ingest data from any TMS, WMS, or ERP via API integration or event streaming." |
| *"How long did this take to build?"* | "The prototype was built rapidly using Azure AI services. The multi-agent framework is modular — each agent can be enhanced independently." |
| *"What about security?"* | "We use Azure role-based authentication throughout — no API keys stored. DefaultAzureCredential integrates with your existing Azure AD tenant." |
| *"Can drivers use this on their phones?"* | "Yes — the driver interface is mobile-optimized and works in any modern mobile browser. Voice commands use the browser's speech API with Azure Speech Service as a production backend." |
| *"What if Azure services go down?"* | "Every service has an intelligent local fallback. The app degrades gracefully — weather shows estimates, AI uses template responses, routes use distance calculations." |
| *"How does the AI know which agent to use?"* | "The Agent Orchestrator uses a keyword-based intent classifier — fast, deterministic, no LLM call needed. It matches words like 'track', 'route', 'alert' to the right agent. For ambiguous queries that don't match any keyword, it falls back to Azure OpenAI. No LangChain or LangGraph — it's pure Python." |
| *"Why not use LangChain or LangGraph?"* | "By design. For a fixed set of five agents with well-defined domains, a custom approach gives us full transparency, sub-millisecond routing with zero token cost, and no framework dependencies. If the project grows to need dynamic tool discovery or complex execution graphs, we can layer in a framework then — but right now, simplicity wins." |
| *"How are the fuel and CO₂ numbers calculated?"* | "We pass the remaining distance to Azure OpenAI along with EPA constants — 6.5 mpg for trucks and 22.4 lbs CO₂ per gallon of diesel. The LLM does the math but can also factor in terrain, headwinds, and cargo weight. The ETA uses Azure Maps' truck routing with a delay factor from a traffic × weather matrix." |
| *"Are the alternate routes real?"* | "Yes — when Azure Maps is enabled, we call the Route Directions API with `maxAlternatives=2` and `travelMode=truck`. That returns real road-level alternate paths with actual distance, travel time, and traffic delay. When Azure Maps is unavailable, we fall back to synthetic variations so the demo always works." |
| *"How does the Shift Briefing work?"* | "The Dashboard Agent gathers all operational data — KPIs, delayed shipments, high-priority loads, alert counts — and sends a structured prompt to Azure OpenAI. The LLM returns a JSON document with a headline, critical actions, risk watch items, and priority shipments. It takes about 3 seconds and replaces a 20-minute manual handoff process." |
| *"What about the notification triage?"* | "Same approach — the Notification Agent collects all unread alerts and sends them to Azure OpenAI in a single prompt. The AI groups them by severity, identifies patterns across related alerts, and produces a prioritized action list. It turns 30+ individual notifications into a clear, ranked to-do list." |

---

## Pro Tips for a Great Demo

1. **Start with the dashboard in full screen** — the glassmorphism design makes a strong first impression
2. **Open Shift Briefing early** — it sets the operational context and shows AI value immediately ★ NEW
3. **Pick a shipment around 40-60% progress** — gives the best visual on the route progress bar
4. **Use the AI chat at least 3 times** — show different agents being invoked
5. **Weather section is a crowd-pleaser** — point out it's live data from Azure Maps
6. **AI Route Planner is the showstopper** — the loading animation + rich analysis card demonstrates Azure OpenAI in action on real route data
7. **Show AI Triage when notifications are piled up** — the before/after contrast of raw alerts vs. triaged summary is compelling ★ NEW
8. **Voice demo is high-impact** — even if it doesn't recognize perfectly, the flow is impressive
9. **Don't rush the detail panel** — it has the most information density; let the audience absorb
10. **End on architecture** — leadership wants to know it's built on enterprise-grade Azure services
11. **Have the README.md open** as a backup if someone asks about project structure or tech stack
