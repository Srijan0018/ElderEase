# Groq microphone demonstration

## Configure locally

Use the project's existing Python and Node environments; no Groq SDK is needed. If you do not already have a root `.env`, copy `.env.example` to `.env` without overwriting an existing file. In the root `.env` set:

```dotenv
GROQ_API_KEY=your-server-side-key
GROQ_STT_MODEL=whisper-large-v3
GROQ_CHAT_MODEL=openai/gpt-oss-20b
SPEECH_PROVIDER=groq
LLM_PROVIDER=groq
```

Use your own key, obtained through Groq; do not paste it into the extension, frontend, source control or chat. `.env` is Git-ignored. Restart the backend after changing settings. `whisper-large-v3-turbo` is an optional STT model; availability, multilingual quality and structured-output model support depend on Groq. Provider status in the extension/options and `/v1/providers/status` shows whether Groq is configured, not whether credentials, quota or model access were verified live. If Groq is selected but unavailable, the microphone reports an error; it does not silently use demo transcripts.

Build with `npm run build:extension` and reload the unpacked extension at `chrome://extensions` (or load `apps/extension/dist`). Reload the pension page. Start the existing backend and practice site, sign in via the extension, and grant it access to the practice site. Use Chrome on HTTPS or localhost, select a language, tap the microphone, allow site microphone permission, speak, then tap the microphone **again** to stop. It also stops after 30 seconds. The backend transcribes the WebM audio, then processes the displayed transcript through the existing task workflow. Review and approve the proposals to fill fields; the extension never submits the application.

## Privacy and limitations

The backend sends the recording to Groq for transcription. With Groq conversation enabled, it also sends the transcript, form labels, previous task details and proposals to Groq. Avoid using real personal data without understanding the provider's data handling. Session values are stored as unverified details in the existing backend task record, subject to its normal retention. They are not verified profile facts. Stopping or declining clears the conversation values for that task. Demo profiles can contain fictional saved facts; untick or correct values that do not belong to you.

English, Hindi and Kannada hints are sent when selected; automatic mode omits the hint. The original transcript is not translated by this application. Language accuracy, Kannada support and mixed-language behavior are **unverified**; check transcripts and rephrase ambiguous information. AI output is untrusted: candidates must cite the current transcript and pass existing mapping and validation before appearing as proposals, but these checks cannot guarantee semantic correctness. A city alone is not a complete address, and ambiguous numeric dates need clarification. No model output can bypass manual approval or submit the form. Provider failures are shown rather than silently substituted with simulated speech or chat.

Automated tests mock Groq, microphone recording and DOM controls. They do not verify a physical microphone, the live Groq endpoints, installed model access, a real browser permission policy or multilingual accuracy. Perform the full recording → transcription → review → approved fill demonstration with the actual installation and network before relying on it. Browser speech synthesis still requires a matching installed voice.
