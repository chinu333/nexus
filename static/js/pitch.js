/* NEXUS executive presentation. No external dependencies or live API calls. */
(() => {
    'use strict';

    const slides = [...document.querySelectorAll('.slide')];
    const byId = id => document.getElementById(id);
    const motionPreference = matchMedia('(prefers-reduced-motion: reduce)');
    let current = 0;
    let flowStep = 0;
    let flowTimer = null;
    let statusTimer = null;
    let annotationEnabled = false;
    let activeStroke = null;

    document.body.insertAdjacentHTML('beforeend', `
        <div class="annotation-toolbar" role="group" aria-label="Annotation controls">
            <button id="annotation-toggle" type="button" aria-pressed="false" aria-keyshortcuts="A" title="Toggle red annotation pen (A)">Pen (A)</button>
            <button id="annotation-clear" type="button" aria-keyshortcuts="C" title="Clear annotations on all slides (C)" hidden>Clear (C)</button>
        </div>
        <span id="annotation-status" class="sr-only" role="status" aria-live="polite"></span>
    `);

    const annotationLayers = slides.map(slide => {
        const layer = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
        layer.classList.add('annotation-layer');
        layer.setAttribute('viewBox', '0 0 1 1');
        layer.setAttribute('preserveAspectRatio', 'none');
        layer.setAttribute('aria-hidden', 'true');
        slide.append(layer);
        return layer;
    });

    function finishStroke() {
        if (!activeStroke) return;
        const { layer, pointerId } = activeStroke;
        activeStroke = null;
        if (layer.hasPointerCapture(pointerId)) layer.releasePointerCapture(pointerId);
    }

    function resizeAnnotations() {
        slides.forEach((slide, index) => {
            if (slide.hidden) return;
            const content = slide.querySelector('.slide-content');
            const height = `${Math.max(slide.clientHeight, content.offsetTop + content.offsetHeight)}px`;
            if (annotationLayers[index].style.height !== height) {
                finishStroke();
                annotationLayers[index].style.height = height;
            }
        });
    }

    function setAnnotationMode(enabled) {
        finishStroke();
        annotationEnabled = enabled;
        document.body.classList.toggle('annotation-mode', enabled);
        byId('annotation-toggle').setAttribute('aria-pressed', String(enabled));
        byId('annotation-toggle').textContent = enabled ? 'Pen on (A)' : 'Pen (A)';
        byId('annotation-clear').hidden = !enabled;
        byId('annotation-status').textContent = enabled
            ? 'Red pen enabled. Drag to draw. Press A to disable or C to clear all slides.'
            : 'Red pen disabled. Slide interactions restored.';
        if (enabled) stopFlow();
    }

    function clearAnnotations() {
        finishStroke();
        annotationLayers.forEach(layer => layer.replaceChildren());
        byId('annotation-status').textContent = 'Annotations cleared from all slides.';
    }

    function annotationPoint(event, layer) {
        const bounds = layer.getBoundingClientRect();
        const x = Math.max(0, Math.min(1, (event.clientX - bounds.left) / bounds.width));
        const y = Math.max(0, Math.min(1, (event.clientY - bounds.top) / bounds.height));
        return `${x.toFixed(6)} ${y.toFixed(6)}`;
    }

    annotationLayers.forEach(layer => {
        layer.addEventListener('pointerdown', event => {
            if (!annotationEnabled || event.button !== 0 || !event.isPrimary) return;
            event.preventDefault();
            finishStroke();
            const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
            path.classList.add('annotation-stroke');
            const point = annotationPoint(event, layer);
            path.setAttribute('d', `M ${point} L ${point}`);
            layer.append(path);
            activeStroke = { layer, path, pointerId: event.pointerId };
            layer.setPointerCapture(event.pointerId);
        });
        layer.addEventListener('pointermove', event => {
            if (!activeStroke || activeStroke.layer !== layer || activeStroke.pointerId !== event.pointerId) return;
            event.preventDefault();
            const samples = event.getCoalescedEvents?.();
            const points = (samples?.length ? samples : [event])
                .map(sample => ` L ${annotationPoint(sample, layer)}`).join('');
            activeStroke.path.setAttribute('d', activeStroke.path.getAttribute('d') + points);
        });
        layer.addEventListener('pointerup', event => {
            if (!activeStroke || activeStroke.layer !== layer || activeStroke.pointerId !== event.pointerId) return;
            activeStroke.path.setAttribute('d', activeStroke.path.getAttribute('d') + ` L ${annotationPoint(event, layer)}`);
            finishStroke();
        });
        ['pointercancel', 'lostpointercapture'].forEach(type => {
            layer.addEventListener(type, event => {
                if (activeStroke?.layer === layer && activeStroke.pointerId === event.pointerId) finishStroke();
            });
        });
    });
    const annotationObserver = new ResizeObserver(resizeAnnotations);
    slides.forEach(slide => {
        annotationObserver.observe(slide);
        annotationObserver.observe(slide.querySelector('.slide-content'));
    });
    window.addEventListener('blur', finishStroke);

    const agents = {
        tracking: {
            name: 'Shipment Tracking', number: '01', role: 'Know where. Understand why.',
            description: 'Combines shipment records, progress, and event history to answer location, status, and ETA questions in context.',
            query: '"What is the status of this shipment?"',
            architecture: 'Shipment records and event history provide context for natural-language status answers.',
            services: 'SQLite + Azure OpenAI'
        },
        driver: {
            name: 'Driver Voice', number: '02', role: 'A connected voice from the road.',
            description: 'Interprets driver commands, supports status updates, and brings quick operational answers to the mobile co-pilot.',
            query: '"I am experiencing a delay due to traffic."',
            architecture: 'Voice or text commands reach the driver agent through a dedicated endpoint. Driver updates are shared through the event bus.',
            services: 'Azure Speech + Azure OpenAI + SQLite'
        },
        route: {
            name: 'Route Optimization', number: '03', role: 'Consider the journey ahead.',
            description: 'Brings routes, traffic, weather, and next-stop information into dispatch and driver decisions.',
            query: '"What is the weather on my route?"',
            architecture: 'Route and weather requests combine shipment coordinates with configured map services and AI analysis.',
            services: 'Azure Maps + Azure OpenAI + SQLite'
        },
        notification: {
            name: 'Notification & Exception', number: '04', role: 'Give exceptions the right attention.',
            description: 'Handles operational alerts and exceptions, with AI-assisted notification triage for operator review.',
            query: '"Which alerts need attention?"',
            architecture: 'Operational events drive notification handling. New-notification events are forwarded to browser clients through Socket.IO.',
            services: 'Event bus + SQLite + Azure OpenAI'
        },
        dashboard: {
            name: 'Dashboard', number: '05', role: 'The fleet, in perspective.',
            description: 'Aggregates fleet positions, operational KPIs, and analytics, and supports AI-generated shift briefings.',
            query: '"Give me a fleet performance summary."',
            architecture: 'Operational queries aggregate database records into fleet positions, KPIs, and dashboard summaries.',
            services: 'SQLite + Azure OpenAI'
        }
    };

    const flow = [
        { component: 'Control Tower / browser', title: 'Start with a real operational question.', description: 'The operator selects a shipment and asks for its status. The browser includes the selected tracking ID as context.', label: 'THE QUESTION', payload: '"What is the status of this shipment?"' },
        { component: 'Flask / REST API', title: 'Carry the question and its context.', description: 'The browser posts to the agent-query endpoint. Flask reads the query and context and passes them to the orchestrator.', label: 'REQUEST / ILLUSTRATIVE TRACKING ID', payload: 'POST /api/agents/query\n{\n  "query": "What is the status of this shipment?",\n  "context": { "shipment_id": "NXS-DEMO" }\n}' },
        { component: 'Agent orchestrator', title: 'Route to the right specialist.', description: 'The current implementation uses keyword-based intent routing. A status or shipment question is directed to Shipment Tracking.', label: 'ROUTING DECISION', payload: 'route_query(query, context)\n  -> _classify_target(query)\n  -> shipment_tracking.process_query(...)' },
        { component: 'Shipment Tracking / SQLite', title: 'Ground the answer in shipment records.', description: 'The agent looks up the selected shipment, including related records, and places that operational context into its prompt.', label: 'CONTEXT ASSEMBLY', payload: 'Selected tracking ID\n  -> shipment record\n  -> driver + vehicle\n  -> checkpoints + tracking events\n  -> contextual prompt' },
        { component: 'Azure OpenAI / configured integration', title: 'Turn context into an explanation.', description: 'The agent calls the shared completion service to produce a concise answer. When the integration is disabled, the demo uses its mock path.', label: 'REASONING INPUT', payload: 'System instructions\n+ operational shipment context\n+ operator question\n  -> chat_completion(messages)' },
        { component: 'Flask JSON / browser', title: 'Return intelligence to the workflow.', description: 'The response includes the agent answer and routing metadata. The browser displays it in the pinned shipment conversation, ready for operator review.', label: 'RESPONSE SHAPE / ILLUSTRATIVE', payload: '{\n  "agent": "shipment_tracking",\n  "response": "<shipment answer>",\n  "orchestrator_routed_to": "shipment_tracking"\n}' }
    ];

    const notes = [
        ['Open with the operational promise, not the technology. NEXUS brings fleet visibility, driver interaction, and specialist AI into one connected experience. Frame this as a working prototype and a pilot conversation, not a claim of enterprise readiness.', 'Set the scene, then advance to the decision gap. Allow a moment of whitespace before speaking.'],
        ['Ask the audience to think about the time between an operational signal and a confident decision. Fragmentation, reactive investigation, and disconnected handoffs are the three problems this demo addresses. Do not claim quantified savings before a measured pilot.', 'Relate one pain point to the audience: a delayed shipment, an overloaded dispatch desk, or a shift handoff.'],
        ['Five agents have focused responsibilities. The orchestrator uses keyword-based routing today; it is deliberately lightweight, not an autonomous planning framework. Click a specialist to explain its role without reading a wall of technical detail.', 'Select Route Optimization or Driver Voice to demonstrate the interactive agent cards.'],
        ['Start broad: fleet map and KPIs. Then narrow: select a shipment and show its route, driver, weather, checkpoints, and events. Finish with the pinned AI question panel. The slide illustration is not a screenshot or live data.', 'Open the live control tower in a new tab. Select a shipment, ask a question, then return to this deck.'],
        ['Read from experiences to API, orchestrator, specialists, and data/services. The event bus coordinates in-process events; Socket.IO pushes notification events to clients. Not every service is called for every question. AI Search is a separate knowledge-search capability. Integration availability is configuration-dependent.', 'Click two agent nodes. Emphasize the difference between the working prototype and future enterprise infrastructure.'],
        ['Follow one shipment-status question through the actual REST path: browser, Flask, keyword routing, database context, completion service, and JSON response. This is an explanatory animation, not a live API trace. Voice and notification push paths are separate.', 'Press Play walkthrough or step through manually. Pause on Ground to explain why selected-shipment context matters.'],
        ['Show how intelligence fits the existing workflow: shift briefings, notification triage, route analysis, and weather. Keep the distinction clear between AI recommendations and operator decisions. Demonstrate only integrations that are configured and ready.', 'In the live dashboard, show a shift briefing or notification triage. Return to the deck before moving on.'],
        ['The driver is a participant in the operational loop, not just a moving dot on a map. Voice and text provide access to next-stop information and status updates. The on-slide examples are scripted previews; no microphone or API is used.', 'Click Report delay, then open Driver Co-Pilot in a new tab. Demonstrate safely while parked.'],
        ['Be explicit about what exists and what must be added. The prototype has agents, SQLite, configurable integrations, and an event bus. SSO/RBAC, auditability, production connectors, evaluations, monitoring, and scale testing are proposed readiness gates, not completed features.', 'Align on pilot metrics and acceptable evidence. Ask who owns operational baseline, security review, and AI answer-quality evaluation.'],
        ['Close with a specific decision: sponsor a focused pilot with one operational team and a bounded workflow. Establish baselines, measure usefulness and accuracy, and expand only after readiness gates are met. Avoid invented dates, cost savings, or ROI.', 'Invite questions. Use the control tower or analytics links for a final live demonstration.']
    ];

    const driverScenarios = {
        eta: ['"What\'s my ETA?"', "Your assigned shipment's ETA and remaining distance are available in one quick interaction."],
        delay: ['"I am delayed by traffic."', 'A driver can report a delay from the co-pilot, adding operational context for dispatch to review.'],
        stop: ['"What is my next stop?"', 'The co-pilot can surface the next checkpoint and its location from the assigned shipment.']
    };

    function setPressed(selector, activeButton) {
        document.querySelectorAll(selector).forEach(button => {
            const active = button === activeButton;
            button.classList.toggle('active', active);
            button.setAttribute('aria-pressed', String(active));
        });
    }

    function stopFlow() {
        clearInterval(flowTimer);
        flowTimer = null;
        byId('flow-play').textContent = motionPreference.matches
            ? (flowStep === flow.length - 1 ? 'Restart walkthrough' : 'Step walkthrough')
            : (flowStep === flow.length - 1 ? 'Replay walkthrough' : 'Play walkthrough');
    }

    function showFlow(step) {
        flowStep = Math.max(0, Math.min(flow.length - 1, step));
        const state = flow[flowStep];
        byId('flow-component').textContent = state.component;
        byId('flow-title').textContent = state.title;
        byId('flow-description').textContent = state.description;
        byId('flow-payload-label').textContent = state.label;
        byId('flow-payload').textContent = state.payload;
        byId('flow-progress').textContent = `Stage ${flowStep + 1} of ${flow.length}`;
        document.querySelectorAll('[data-flow-step]').forEach((button, index) => {
            button.classList.toggle('active', index === flowStep);
            button.classList.toggle('completed', index < flowStep);
            button.setAttribute('aria-pressed', String(index === flowStep));
        });
        byId('flow-next').disabled = flowStep === flow.length - 1;
        if (!flowTimer || flowStep === flow.length - 1) stopFlow();
    }

    function updateNotes() {
        byId('notes-title').textContent = slides[current].dataset.title;
        byId('notes-body').textContent = notes[current][0];
        byId('notes-cue').textContent = notes[current][1];
    }

    function showSlide(index, focus = false) {
        finishStroke();
        const next = Math.max(0, Math.min(slides.length - 1, index));
        if (next !== current) stopFlow();
        current = next;
        slides.forEach((slide, i) => { slide.hidden = i !== current; });
        byId('previous-slide').disabled = current === 0;
        byId('next-slide').disabled = current === slides.length - 1;
        byId('slide-counter').textContent = `${String(current + 1).padStart(2, '0')} / ${slides.length}`;
        byId('slide-caption').textContent = slides[current].dataset.title;
        byId('deck-progress-fill').style.width = `${(current + 1) / slides.length * 100}%`;
        document.querySelectorAll('[data-slide]').forEach(button => {
            if (Number(button.dataset.slide) === current + 1) button.setAttribute('aria-current', 'step');
            else button.removeAttribute('aria-current');
        });
        history.replaceState(null, '', `#slide-${current + 1}`);
        byId('slide-announcement').textContent = `Slide ${current + 1} of ${slides.length}: ${slides[current].dataset.title}`;
        document.querySelector('.skip-link').href = `#slide-title-${current + 1}`;
        updateNotes();
        resizeAnnotations();
        if (focus) slides[current].querySelector('h1, h2').focus({ preventScroll: true });
    }

    function slideFromHash() {
        const match = /^#slide-(\d+)$/.exec(location.hash);
        return match ? Math.max(0, Math.min(slides.length - 1, Number(match[1]) - 1)) : 0;
    }

    function showDialog(id) {
        finishStroke();
        stopFlow();
        const dialog = byId(id);
        if (!dialog.open) dialog.showModal();
    }

    function announceError(message) {
        const status = byId('presentation-status');
        clearTimeout(statusTimer);
        status.hidden = false;
        status.textContent = message;
        statusTimer = setTimeout(() => { status.hidden = true; }, 7000);
    }

    async function toggleFullscreen() {
        try {
            if (document.fullscreenElement) await document.exitFullscreen();
            else if (document.documentElement.requestFullscreen) await document.documentElement.requestFullscreen();
            else announceError('Fullscreen is unavailable in this browser. Use your browser presentation or fullscreen command instead.');
        } catch (error) {
            console.error('NEXUS presentation fullscreen failed:', error);
            announceError('The browser could not enter fullscreen. Use its fullscreen command instead.');
        }
    }

    slides.forEach((slide, index) => {
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'overview-card';
        button.dataset.slide = String(index + 1);
        const number = document.createElement('span');
        number.textContent = String(index + 1).padStart(2, '0');
        const title = document.createElement('strong');
        title.textContent = slide.dataset.title;
        button.append(number, title);
        byId('overview-grid').append(button);
    });

    document.querySelectorAll('[data-slide]').forEach(button => {
        button.addEventListener('click', () => {
            byId('slide-overview').close();
            showSlide(Number(button.dataset.slide) - 1, true);
        });
    });
    byId('previous-slide').addEventListener('click', () => showSlide(current - 1));
    byId('next-slide').addEventListener('click', () => showSlide(current + 1));
    byId('overview-toggle').addEventListener('click', () => showDialog('slide-overview'));
    byId('notes-toggle').addEventListener('click', () => showDialog('presenter-notes'));
    byId('fullscreen-toggle').addEventListener('click', toggleFullscreen);
    byId('annotation-toggle').addEventListener('click', () => setAnnotationMode(!annotationEnabled));
    byId('annotation-clear').addEventListener('click', clearAnnotations);
    document.querySelector('.skip-link').addEventListener('click', event => {
        event.preventDefault();
        slides[current].querySelector('h1, h2').focus({ preventScroll: true });
    });
    document.querySelectorAll('[data-close-dialog]').forEach(button => button.addEventListener('click', () => button.closest('dialog').close()));
    window.addEventListener('hashchange', () => showSlide(slideFromHash()));

    document.querySelectorAll('[data-agent]').forEach(button => {
        button.addEventListener('click', () => {
            const agent = agents[button.dataset.agent];
            setPressed('[data-agent]', button);
            byId('agent-glyph').textContent = agent.number;
            byId('agent-role').textContent = agent.role;
            byId('agent-title').textContent = agent.name;
            byId('agent-description').textContent = agent.description;
            byId('agent-query').textContent = agent.query;
        });
    });
    document.querySelectorAll('[data-architecture-agent]').forEach(button => {
        button.addEventListener('click', () => {
            const agent = agents[button.dataset.architectureAgent];
            setPressed('[data-architecture-agent]', button);
            byId('architecture-agent-title').textContent = agent.name;
            byId('architecture-agent-description').textContent = agent.architecture;
            byId('architecture-agent-services').textContent = agent.services;
        });
    });
    document.querySelectorAll('[data-driver-scenario]').forEach(button => {
        button.addEventListener('click', () => {
            const [question, answer] = driverScenarios[button.dataset.driverScenario];
            setPressed('[data-driver-scenario]', button);
            byId('driver-question').textContent = question;
            byId('driver-answer').textContent = answer;
        });
    });
    document.querySelectorAll('[data-flow-step]').forEach(button => {
        button.addEventListener('click', () => { stopFlow(); showFlow(Number(button.dataset.flowStep)); });
    });
    byId('flow-next').addEventListener('click', () => { stopFlow(); showFlow(flowStep + 1); });
    byId('flow-reset').addEventListener('click', () => { stopFlow(); showFlow(0); });
    byId('flow-play').addEventListener('click', () => {
        if (flowTimer) { stopFlow(); return; }
        if (motionPreference.matches) {
            showFlow(flowStep === flow.length - 1 ? 0 : flowStep + 1);
            return;
        }
        if (flowStep === flow.length - 1) showFlow(0);
        byId('flow-play').textContent = 'Pause walkthrough';
        flowTimer = setInterval(() => showFlow(flowStep + 1), 3200);
    });
    motionPreference.addEventListener('change', stopFlow);
    document.addEventListener('visibilitychange', () => {
        if (document.hidden) { stopFlow(); finishStroke(); }
    });
    document.addEventListener('fullscreenchange', () => {
        byId('fullscreen-toggle').textContent = document.fullscreenElement ? 'Exit fullscreen' : 'Present \u2197';
    });
    document.addEventListener('keydown', event => {
        const openDialog = document.querySelector('dialog[open]');
        if (openDialog && event.key === 'Escape') {
            event.preventDefault();
            openDialog.close();
            return;
        }
        if (event.altKey || event.ctrlKey || event.metaKey || event.isComposing || event.target.closest('input, textarea, select, [contenteditable="true"]') || openDialog) return;
        const interactive = event.target.closest('button, a');
        if ((event.key === ' ' || event.key === 'Enter') && interactive) return;
        switch (event.key) {
            case 'a': case 'A':
                event.preventDefault();
                if (!event.repeat) setAnnotationMode(!annotationEnabled);
                break;
            case 'c': case 'C':
                event.preventDefault();
                if (!event.repeat) clearAnnotations();
                break;
            case 'ArrowRight': case 'PageDown': case ' ':
                event.preventDefault(); showSlide(current + 1, true); break;
            case 'ArrowLeft': case 'PageUp':
                event.preventDefault(); showSlide(current - 1, true); break;
            case 'Home': event.preventDefault(); showSlide(0, true); break;
            case 'End': event.preventDefault(); showSlide(slides.length - 1, true); break;
            case 'n': case 'N': showDialog('presenter-notes'); break;
            case 'g': case 'G': showDialog('slide-overview'); break;
            case 'f': case 'F': event.preventDefault(); toggleFullscreen(); break;
        }
    });
    stopFlow();
    showSlide(slideFromHash());
})();
