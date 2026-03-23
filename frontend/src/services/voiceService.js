
class VoiceService {
    constructor() {
        this.recognition = null;
        this.synth = window.speechSynthesis;
        this.isListening = false;
        this.silenceTimer = null;
        this.SILENCE_DELAY = 1500; // 1.5s of silence = end of command
        this.onTranscriptComplete = null;
        this.onInterim = null;
        this.finalTranscript = '';

        this.initRecognition();
    }

    initRecognition() {
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (SpeechRecognition) {
            this.recognition = new SpeechRecognition();
            this.recognition.continuous = true;
            this.recognition.interimResults = true;
            this.recognition.lang = 'en-US';

            this.recognition.onstart = () => {
                this.isListening = true;
            };

            this.recognition.onend = () => {
                // Auto-restart if we are supposed to be listening
                if (this.isListening) {
                    try { this.recognition.start(); } catch (e) { }
                }
            };

            this.recognition.onresult = (event) => {
                let interimTranscript = '';
                for (let i = event.resultIndex; i < event.results.length; ++i) {
                    if (event.results[i].isFinal) {
                        this.finalTranscript += event.results[i][0].transcript + ' ';
                    } else {
                        interimTranscript += event.results[i][0].transcript;
                    }
                }

                const currentText = (this.finalTranscript + interimTranscript).trim();

                if (this.onInterim) {
                    this.onInterim(currentText);
                }

                // Reset silence timer
                clearTimeout(this.silenceTimer);

                if (currentText.length > 0) {
                    this.silenceTimer = setTimeout(() => {
                        this._commitTranscript();
                    }, this.SILENCE_DELAY);
                }
            };

            this.recognition.onerror = (event) => {
                console.error("Speech Recognition Error", event.error);
                if (event.error === 'not-allowed') {
                    this.isListening = false;
                }
            };
        } else {
            console.warn("Speech Recognition not supported in this browser.");
        }
    }

    _commitTranscript() {
        const text = this.finalTranscript.trim();
        this.finalTranscript = '';
        if (text && this.onTranscriptComplete) {
            // Pause listening while JARVIS processes and speaks
            this.pauseListening();
            this.onTranscriptComplete(text);
        }
    }

    startContinuous(onComplete, onInterim) {
        this.onTranscriptComplete = onComplete;
        this.onInterim = onInterim;
        this.finalTranscript = '';
        if (!this.recognition) return;

        this.isListening = true;
        try {
            this.recognition.start();
        } catch (e) { /* already started */ }
    }

    stopContinuous() {
        this.isListening = false;
        this.onTranscriptComplete = null;
        this.onInterim = null;
        clearTimeout(this.silenceTimer);
        if (this.recognition) {
            this.recognition.stop();
        }
    }

    pauseListening() {
        if (this.recognition) {
            this.recognition.stop();
        }
    }

    resumeListening() {
        if (this.isListening && this.recognition) {
            try { this.recognition.start(); } catch (e) { }
        }
    }

    speak(text) {
        return new Promise((resolve) => {
            this.synth.cancel();

            const utterance = new SpeechSynthesisUtterance(text);
            const voices = this.synth.getVoices();
            const jarvisVoice = voices.find(v => v.name.includes('Google UK English Male') || v.name.includes('Microsoft David'));
            if (jarvisVoice) utterance.voice = jarvisVoice;

            utterance.pitch = 0.9;
            utterance.rate = 1.05; // Slightly faster for modern feel

            utterance.onend = () => {
                this.resumeListening(); // Auto-resume listening after speaking
                resolve();
            };

            this.synth.speak(utterance);
        });
    }

    getVoices() {
        return this.synth.getVoices();
    }
}

export const FrontendVoiceService = new VoiceService();
