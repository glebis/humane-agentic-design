# Secrets SOP

Keys enable a provider; they are not project settings. Keep them in the approved secret manager, then inject them into the local shell, CI job, or deployment runtime only for the process that needs them.

## ElevenLabs Sound Effects

1. Add `ELEVENLABS_API_KEY` to the approved secret store.
2. Inject it only for the generating process.
3. Confirm availability without printing it: `test -n "$ELEVENLABS_API_KEY"`.
4. Never add it to `humane.json`, source code, generated receipts, or a committed `.env` file. Rotate it in the secret store if access changes.

An agent may say which variable is missing, but must never request or echo its value.
