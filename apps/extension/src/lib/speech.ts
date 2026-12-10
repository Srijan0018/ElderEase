/** Explicit user-initiated microphone capture. Audio stays in memory. */
export interface RecorderHooks {
  onStart: () => void;
  onProcessing: () => void;
  onRecording: (audio: Blob) => void;
  onError: (message: string) => void;
}

export class VoiceRecorder {
  private recorder: MediaRecorder | null = null;
  private stream: MediaStream | null = null;
  private chunks: Blob[] = [];
  private generation = 0;
  private timer: ReturnType<typeof setTimeout> | null = null;
  private pending = false;
  private stopping = false;
  constructor(private hooks: RecorderHooks) {}
  get active(): boolean { return this.pending || this.recorder !== null; }

  async start(): Promise<void> {
    if (this.active) return;
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
      this.hooks.onError("Microphone recording is not available on this page. Use Chrome on HTTPS or localhost."); return;
    }
    const mime = ["audio/webm;codecs=opus", "audio/webm"].find(type => MediaRecorder.isTypeSupported(type));
    if (!mime) { this.hooks.onError("This browser cannot record supported WebM audio."); return; }
    const generation = ++this.generation;
    this.pending = true;
    try {
      const stream = await navigator.mediaDevices.getUserMedia({audio: true});
      if (generation !== this.generation) { stream.getTracks().forEach(track => track.stop()); return; }
      this.pending = false;
      this.stream = stream; this.chunks = []; this.stopping = false;
      const recorder = new MediaRecorder(stream, {mimeType: mime});
      this.recorder = recorder;
      recorder.ondataavailable = (event) => { if (event.data.size) this.chunks.push(event.data); };
      recorder.onerror = () => { this.abort(); this.hooks.onError("Microphone recording failed. Please try again."); };
      recorder.onstop = () => {
        const blob = new Blob(this.chunks, {type: recorder.mimeType || mime});
        this.cleanup();
        if (blob.size === 0) this.hooks.onError("The recording was empty. Please try again.");
        else this.hooks.onRecording(blob);
      };
      recorder.start();
      this.hooks.onStart();
      this.timer = setTimeout(() => this.stop(), 30_000);
    } catch (error) {
      if (generation !== this.generation) return;
      this.cleanup();
      const name = error instanceof Error ? error.name : "";
      this.hooks.onError(name === "NotAllowedError" || name === "SecurityError"
        ? "Microphone permission denied. Allow microphone access for this site in Chrome."
        : name === "NotFoundError" || name === "NotReadableError"
        ? "Microphone unavailable. Check that it is connected and not in use."
        : "Could not start microphone recording. Please check permissions and try again.");
    }
  }
  stop(): void {
    if (this.pending) { this.abort(); this.hooks.onError("Microphone request cancelled. Please try again."); return; }
    if (!this.recorder || this.stopping) return;
    this.stopping = true;
    this.hooks.onProcessing();
    try { this.recorder.stop(); } catch { this.abort(); this.hooks.onError("Could not finish the recording. Please try again."); }
  }
  abort(): void {
    ++this.generation;
    const recorder = this.recorder;
    if (recorder) {
      recorder.ondataavailable = null; recorder.onstop = null; recorder.onerror = null;
      try { if (recorder.state !== "inactive") recorder.stop(); } catch { /* already stopped */ }
    }
    this.cleanup();
  }
  private cleanup(): void {
    if (this.timer) clearTimeout(this.timer);
    this.timer = null;
    this.stream?.getTracks().forEach(track => track.stop());
    this.stream = null; this.recorder = null; this.pending = false; this.stopping = false; this.chunks = [];
  }
}

export async function blobToBase64(blob: Blob): Promise<string> {
  const bytes = new Uint8Array(await blob.arrayBuffer());
  let binary = "";
  for (let i = 0; i < bytes.length; i += 0x8000) binary += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(binary);
}
