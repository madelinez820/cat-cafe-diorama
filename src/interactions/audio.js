export class CafeAudioSynthesizer {
  constructor() {
    this.ctx = null;
    this.muted = false;
  }

  ensureContext() {
    if (this.muted) return null;
    if (!this.ctx) {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (!AudioCtx) return null;
      this.ctx = new AudioCtx();
    }
    if (this.ctx.state === 'suspended') {
      this.ctx.resume().catch(() => {});
    }
    return this.ctx;
  }

  toggleMute() {
    this.muted = !this.muted;
    return this.muted;
  }

  playPurrAndChime() {
    try {
      const ctx = this.ensureContext();
      if (!ctx) return;

      const now = ctx.currentTime;

      // 1. Soft warm chime (two gentle major-seventh notes)
      [523.25, 659.25, 783.99].forEach((freq, idx) => {
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.type = 'sine';
        osc.frequency.setValueAtTime(freq, now + idx * 0.07);

        gain.gain.setValueAtTime(0.0001, now + idx * 0.07);
        gain.gain.exponentialRampToValueAtTime(0.055, now + idx * 0.07 + 0.03);
        gain.gain.exponentialRampToValueAtTime(0.0001, now + idx * 0.07 + 0.55);

        osc.connect(gain);
        gain.connect(ctx.destination);
        osc.start(now + idx * 0.07);
        osc.stop(now + idx * 0.07 + 0.6);
      });

      // 2. Warm rumbling feline purr (low 26Hz + 52Hz AM-modulated low-pass oscillator)
      const purrDuration = 1.9;
      const carrier = ctx.createOscillator();
      const sub = ctx.createOscillator();
      const lfo = ctx.createOscillator();
      const lfoGain = ctx.createGain();
      const filter = ctx.createBiquadFilter();
      const masterGain = ctx.createGain();

      carrier.type = 'sawtooth';
      carrier.frequency.setValueAtTime(26.5, now);
      sub.type = 'triangle';
      sub.frequency.setValueAtTime(53.0, now);

      lfo.type = 'sine';
      lfo.frequency.setValueAtTime(24.0, now);
      lfoGain.gain.setValueAtTime(0.04, now);

      filter.type = 'lowpass';
      filter.frequency.setValueAtTime(145, now);

      masterGain.gain.setValueAtTime(0.0001, now);
      masterGain.gain.linearRampToValueAtTime(0.09, now + 0.25);
      masterGain.gain.setValueAtTime(0.075, now + 1.1);
      masterGain.gain.exponentialRampToValueAtTime(0.0001, now + purrDuration);

      lfo.connect(lfoGain);
      lfoGain.connect(masterGain.gain);

      carrier.connect(filter);
      sub.connect(filter);
      filter.connect(masterGain);
      masterGain.connect(ctx.destination);

      carrier.start(now);
      sub.start(now);
      lfo.start(now);
      carrier.stop(now + purrDuration);
      sub.stop(now + purrDuration);
      lfo.stop(now + purrDuration);
    } catch {
      // Ignore audio errors in restricted headless environments
    }
  }

  playEspressoSteam() {
    try {
      const ctx = this.ensureContext();
      if (!ctx) return;

      const now = ctx.currentTime;
      const duration = 1.65;
      const bufferSize = Math.floor(ctx.sampleRate * duration);
      const noiseBuffer = ctx.createBuffer(1, bufferSize, ctx.sampleRate);
      const output = noiseBuffer.getChannelData(0);

      for (let i = 0; i < bufferSize; i++) {
        output[i] = Math.random() * 2 - 1;
      }

      const whiteNoise = ctx.createBufferSource();
      whiteNoise.buffer = noiseBuffer;

      const bandpass = ctx.createBiquadFilter();
      bandpass.type = 'bandpass';
      bandpass.frequency.setValueAtTime(1400, now);
      bandpass.frequency.exponentialRampToValueAtTime(2400, now + 0.6);
      bandpass.frequency.exponentialRampToValueAtTime(1100, now + duration);
      bandpass.Q.setValueAtTime(1.4, now);

      const gain = ctx.createGain();
      gain.gain.setValueAtTime(0.0001, now);
      gain.gain.linearRampToValueAtTime(0.08, now + 0.12);
      gain.gain.setValueAtTime(0.065, now + 0.9);
      gain.gain.exponentialRampToValueAtTime(0.0001, now + duration);

      whiteNoise.connect(bandpass);
      bandpass.connect(gain);
      gain.connect(ctx.destination);

      whiteNoise.start(now);
      whiteNoise.stop(now + duration);
    } catch {
      // Ignore audio errors in restricted headless environments
    }
  }
}
