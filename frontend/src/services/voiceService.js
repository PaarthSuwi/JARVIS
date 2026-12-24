class VoiceService {
  constructor() {
    this.recognition = null;
    this.synth = typeof window !== 'undefined' && 'speechSynthesis' in window
      ? window.speechSynthesis
      : null;
    this.isListening = false;
    this.silenceTimer = null;
    this.SILENCE_DELAY = 1500; // 1.5s of silence = end of command
    this.onTranscriptComplete = null;
    this.onInterim = null;
    this.finalTranscript = '';

    this.initRecognition();
  }

  initRecognition() {
    if (typeof window === 'undefined') return;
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
          try {
            this.recognition.start();
          } catch {
            // ignore restart race when recognition is already active
          }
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

        clearTimeout(this.silenceTimer);

        if (currentText.length > 0) {
          this.silenceTimer = setTimeout(() => {
            this._commitTranscript();
          }, this.SILENCE_DELAY);
        }
      };

      this.recognition.onerror = (event) => {
        console.error('Speech Recognition Error', event.error);
        if (event.error === 'not-allowed') {
          this.isListening = false;
        }
      };
    }
  }

  _commitTranscript() {
    const text = this.finalTranscript.trim();
    this.finalTranscript = '';
    if (text && this.onTranscriptComplete) {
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
    } catch {
      // recognition already started
    }
  }

  stopContinuous() {
    this.isListening = false;
    this.onTranscriptComplete = null;
    this.onInterim = null;
    clearTimeout(this.silenceTimer);
    if (this.recognition) {
      try {
        this.recognition.stop();
      } catch {
        // ignore stop errors
      }
    }
  }

  pauseListening() {
    if (this.recognition) {
      try {
        this.recognition.stop();
      } catch {
        // ignore pause errors
      }
    }
  }

  resumeListening() {
    if (this.isListening && this.recognition) {
      try {
        this.recognition.start();
      } catch {
        // recognition already started
      }
    }
  }

  speak(text) {
    return new Promise((resolve) => {
      if (!this.synth || typeof SpeechSynthesisUtterance === 'undefined') {
        this.resumeListening();
        resolve();
        return;
      }

      this.synth.cancel();

      const utterance = new SpeechSynthesisUtterance(text);
      const voices = this.synth.getVoices();
      const jarvisVoice = voices.find(
        (v) => v.name.includes('Google UK English Male') || v.name.includes('Microsoft David')
      );
      if (jarvisVoice) utterance.voice = jarvisVoice;

      utterance.pitch = 0.9;
      utterance.rate = 1.05;

      const finish = () => {
        this.resumeListening();
        resolve();
      };

      utterance.onend = finish;
      utterance.onerror = finish;

      this.synth.speak(utterance);
    });
  }

  getVoices() {
    return this.synth ? this.synth.getVoices() : [];
  }
}

export const FrontendVoiceService = new VoiceService();
