/**
 * ═══════════════════════════════════════════════════════════
 *  NEXUS — Voice Interaction Module (Driver App)
 *  Web Speech API with Azure Speech fallback
 * ═══════════════════════════════════════════════════════════
 */

const Voice = {
    recognition: null,
    isRecording: false,
    currentShipmentId: null,

    init(shipmentId = null) {
        this.currentShipmentId = shipmentId;
        this.setupSpeechRecognition();
        this.bindEvents();
    },

    setupSpeechRecognition() {
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (!SpeechRecognition) {
            console.warn('[Voice] Web Speech API not supported');
            return;
        }
        this.recognition = new SpeechRecognition();
        this.recognition.continuous = false;
        this.recognition.interimResults = true;
        this.recognition.lang = 'en-US';

        this.recognition.onresult = (event) => {
            let transcript = '';
            for (let i = event.resultIndex; i < event.results.length; i++) {
                transcript += event.results[i][0].transcript;
            }
            this.updateTranscript(transcript);

            if (event.results[0].isFinal) {
                this.processCommand(transcript);
            }
        };

        this.recognition.onend = () => {
            this.setRecordingState(false);
        };

        this.recognition.onerror = (event) => {
            console.error('[Voice] Error:', event.error);
            this.setRecordingState(false);
            this.updateTranscript('Voice recognition error. Please try again.');
        };
    },

    bindEvents() {
        const btn = document.getElementById('voice-btn');
        if (btn) {
            btn.addEventListener('click', () => this.toggleRecording());
        }

        // Quick action buttons
        document.querySelectorAll('.quick-action-btn').forEach(b => {
            b.addEventListener('click', () => {
                const cmd = b.dataset.command;
                if (cmd) this.processCommand(cmd);
            });
        });

        // Text input fallback
        const textInput = document.getElementById('driver-text-input');
        if (textInput) {
            textInput.addEventListener('keydown', (e) => {
                if (e.key === 'Enter' && textInput.value.trim()) {
                    this.processCommand(textInput.value.trim());
                    textInput.value = '';
                }
            });
        }

        // Listen for voice responses
        document.addEventListener('nexus:voice-response', (e) => {
            this.showResponse(e.detail);
        });
    },

    toggleRecording() {
        if (this.isRecording) {
            this.stopRecording();
        } else {
            this.startRecording();
        }
    },

    startRecording() {
        if (!this.recognition) {
            this.updateTranscript('Voice recognition not available. Use text input below.');
            return;
        }
        try {
            this.recognition.start();
            this.setRecordingState(true);
            this.updateTranscript('Listening…');
        } catch (e) {
            console.error('[Voice] Start error:', e);
        }
    },

    stopRecording() {
        if (this.recognition) {
            this.recognition.stop();
        }
        this.setRecordingState(false);
    },

    setRecordingState(recording) {
        this.isRecording = recording;
        const btn = document.getElementById('voice-btn');
        if (btn) {
            btn.classList.toggle('recording', recording);
            btn.innerHTML = recording ? '⬛' : '🎤';
        }
    },

    updateTranscript(text) {
        const el = document.getElementById('voice-transcript');
        if (el) el.textContent = text;
    },

    async processCommand(text) {
        this.updateTranscript(`"${text}"`);
        this.showProcessing();

        const result = await NEXUS.voiceCommand(text, this.currentShipmentId);
        if (result) {
            this.showResponse(result);
            this.speak(result.response);
        } else {
            this.showResponse({ response: 'Unable to process command. Please try again.' });
        }
    },

    showProcessing() {
        const el = document.getElementById('voice-response');
        if (el) {
            el.innerHTML = '<div class="skeleton" style="height:60px;width:100%"></div>';
            el.style.display = 'block';
        }
    },

    showResponse(data) {
        const el = document.getElementById('voice-response');
        if (!el) return;
        const agent = (data.routed_to || data.agent || 'nexus').replace(/_/g, ' ');
        const intent = (data.intent || '').replace(/_/g, ' ');
        el.innerHTML = `
            <div class="ai-response visible">
                <div style="display:flex;gap:8px;margin-bottom:8px">
                    <span class="agent-tag">${agent}</span>
                    ${intent ? `<span class="agent-tag" style="background:rgba(123,47,247,0.15);color:#7b2ff7">${intent}</span>` : ''}
                </div>
                <div>${NEXUS.utils.esc(data.response || '')}</div>
            </div>
        `;
        el.style.display = 'block';
    },

    speak(text) {
        if (!text || !('speechSynthesis' in window)) return;
        const utter = new SpeechSynthesisUtterance(text);
        utter.rate = 1.0;
        utter.pitch = 1.0;
        utter.volume = 0.9;
        // Prefer a clear English voice
        const voices = speechSynthesis.getVoices();
        const preferred = voices.find(v => v.name.includes('Jenny') || v.name.includes('Google US') || v.lang === 'en-US');
        if (preferred) utter.voice = preferred;
        speechSynthesis.speak(utter);
    },
};
