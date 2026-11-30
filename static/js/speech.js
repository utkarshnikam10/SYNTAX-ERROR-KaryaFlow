const ERRORS = {
  "not-allowed":
    "Microphone permission was denied. Allow it in browser settings or type your command.",
  "service-not-allowed":
    "The browser blocked its speech service. Type the transcript or use a supported browser.",
  "audio-capture":
    "A microphone could not be opened. Connect one or type your command.",
  "no-speech": "No speech was detected. Try again or type the transcript.",
  network:
    "The speech service could not connect. Check your connection or type the transcript.",
  "language-not-supported":
    "This speech provider does not support the selected language. Choose another language or type the transcript.",
};
export class VoiceInput {
  constructor({
    instrument,
    language,
    onStatus,
    onTranscript,
    onInterim,
    onDuration,
  }) {
    Object.assign(this, {
      instrument,
      language,
      onStatus,
      onTranscript,
      onInterim,
      onDuration,
    });
    this.Recognition =
      window.SpeechRecognition || window.webkitSpeechRecognition;
    this.recognition = null;
    this.stream = null;
    this.audioContext = null;
    this.speaking = false;
    this.pending = false;
    this.timer = 0;
    this.deadline = 0;
    this.pauseTimer = 0;
    this.generation = 0;
    this.synthesisToken = 0;
    this.disposed = false;
  }
  get supported() {
    return Boolean(this.Recognition && window.isSecureContext);
  }
  get active() {
    return Boolean(this.recognition || this.pending);
  }
  stop({ quiet = false } = {}) {
    this.generation++;
    this.pending = false;
    const rec = this.recognition;
    this.recognition = null;
    if (rec) {
      rec.onend = null;
      rec.onresult = null;
      rec.onerror = null;
      try {
        rec.abort();
      } catch {
        /*already ended*/
      }
    }
    this.releaseAudio();
    this.onInterim("");
    if (!quiet) this.onStatus("idle", "Standby");
  }
  releaseAudio() {
    clearInterval(this.timer);
    clearTimeout(this.deadline);
    clearTimeout(this.pauseTimer);
    this.onDuration(null);
    this.instrument.disconnect();
    this.stream?.getTracks().forEach((track) => track.stop());
    this.stream = null;
    if (this.audioContext && this.audioContext.state !== "closed")
      this.audioContext.close().catch(() => {});
    this.audioContext = null;
  }
  stopPlayback() {
    this.synthesisToken++;
    const interrupted = this.playbackInterrupted;
    this.playbackInterrupted = null;
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    this.speaking = false;
    interrupted?.("cancelled");
  }
  async start() {
    if (this.disposed) return;
    if (!this.supported) {
      this.onStatus(
        "error",
        "Speech unavailable",
        "Use a browser with speech recognition on localhost or HTTPS, or type your command.",
      );
      return;
    }
    if (this.active) {
      this.stop();
      return;
    }
    this.stopPlayback();
    const token = ++this.generation;
    this.pending = true;
    this.onStatus("waiting", "Opening mic");
    const rec = new this.Recognition();
    rec.lang = this.language();
    rec.continuous = true;
    rec.interimResults = true;
    rec.maxAlternatives = 1;
    let finalText = "",
      failure = "";
    const release = () => {
      this.pending = false;
      this.recognition = null;
      this.releaseAudio();
      this.onInterim("");
    };
    const timeout = () => {
      if (token !== this.generation) return;
      const detail = "The recording timed out. Try a shorter instruction.";
      this.stop({ quiet: true });
      this.onStatus("error", "Recording timed out", detail);
    };
    this.deadline = setTimeout(timeout, 20000);
    rec.onstart = () => {
      if (token !== this.generation) return;
      this.pending = false;
      this.onStatus("listening", "Listening");
      const started = Date.now();
      this.onDuration(0);
      this.timer = setInterval(
        () => this.onDuration(Math.floor((Date.now() - started) / 1000)),
        500,
      );
      clearTimeout(this.deadline);
      this.deadline = setTimeout(() => {
        if (token !== this.generation) return;
        if (!finalText) {
          timeout();
          return;
        }
        try {
          rec.stop();
        } catch {
          timeout();
        }
      }, 30000);
    };
    rec.onresult = (event) => {
      if (token !== this.generation || this.speaking) return;
      clearTimeout(this.pauseTimer);
      const interim = [];
      const finals = [];
      for (let i = 0; i < event.results.length; i++) {
        const result = event.results[i],
          text = result[0]?.transcript?.trim() || "";
        if (result.isFinal) finals.push(text);
        else interim.push(text);
      }
      finalText = finals.join(" ").trim();
      this.onInterim([finalText, ...interim].filter(Boolean).join(" "));
      if (finalText && !interim.some(Boolean)) {
        this.pauseTimer = setTimeout(() => {
          if (token !== this.generation) return;
          try {
            rec.stop();
          } catch {
            timeout();
          }
        }, 1800);
      }
    };
    rec.onspeechstart = () => clearTimeout(this.pauseTimer);
    rec.onerror = (event) => {
      if (token !== this.generation) return;
      failure =
        ERRORS[event.error] ||
        "Speech recognition stopped. Try again or type the transcript.";
    };
    rec.onend = () => {
      if (token !== this.generation) return;
      release();
      if (failure) {
        this.onStatus("error", "Input interrupted", failure);
        return;
      }
      if (finalText) {
        this.onTranscript(finalText);
        return;
      }
      this.onStatus("error", "No speech", ERRORS["no-speech"]);
    };
    try {
      if (navigator.mediaDevices?.getUserMedia) {
        const stream = await navigator.mediaDevices.getUserMedia({
          audio: true,
          video: false,
        });
        if (token !== this.generation) {
          stream.getTracks().forEach((track) => track.stop());
          return;
        }
        this.stream = stream;
        const AudioCtx = window.AudioContext || window.webkitAudioContext;
        if (AudioCtx) {
          try {
            this.audioContext = new AudioCtx();
            const analyser = this.audioContext.createAnalyser();
            analyser.fftSize = 512;
            this.audioContext.createMediaStreamSource(stream).connect(analyser);
            await this.audioContext.resume();
            if (token !== this.generation) return;
            this.instrument.connect(analyser);
          } catch {
            /* Recognition can proceed when metering is unavailable. */
          }
        }
      }
      if (token !== this.generation) return;
      this.recognition = rec;
      const input = this.stream?.getAudioTracks()[0];
      if (input?.readyState === "live") {
        try {
          rec.start(input);
        } catch (error) {
          // Older speech providers may expose only the microphone overload.
          if (!["NotSupportedError", "TypeError"].includes(error.name))
            throw error;
          rec.start();
        }
      } else {
        rec.start();
      }
    } catch (error) {
      if (token !== this.generation) return;
      release();
      const detail =
        error.name === "NotAllowedError"
          ? ERRORS["not-allowed"]
          : ERRORS["audio-capture"];
      this.onStatus("error", "Microphone unavailable", detail);
    }
  }
  speak(message, enabled, onEnd, language = "en-IN", onInterrupted) {
    this.stop({ quiet: true });
    this.stopPlayback();
    if (
      !enabled ||
      !("speechSynthesis" in window) ||
      !window.SpeechSynthesisUtterance
    ) {
      onInterrupted?.("unavailable");
      return;
    }
    const token = this.synthesisToken,
      utterance = new SpeechSynthesisUtterance(message);
    utterance.lang = language;
    const finish = (success) => {
      if (token !== this.synthesisToken) return;
      this.playbackInterrupted = null;
      this.speaking = false;
      if (success) onEnd?.();
      else onInterrupted?.("unavailable");
    };
    utterance.onend = () => finish(true);
    utterance.onerror = () => finish(false);
    this.playbackInterrupted = onInterrupted;
    this.speaking = true;
    try {
      window.speechSynthesis.speak(utterance);
    } catch {
      finish(false);
    }
  }
  dispose() {
    this.disposed = true;
    this.stop({ quiet: true });
    this.stopPlayback();
  }
}
