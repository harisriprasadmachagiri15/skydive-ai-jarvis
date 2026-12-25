WINDOWS QUICK START (NO DOCKER REQUIRED)

1. Install Python 3.11 or 3.12: https://www.python.org/downloads/windows/
   During installation tick: Add python.exe to PATH.
2. Install Node.js 20 LTS: https://nodejs.org/
3. Extract this ZIP to a normal folder, e.g. C:\SKYDIVE-AI.
4. Open PowerShell in that folder.
5. Run:
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   .\START-WINDOWS.ps1
6. Wait for the two service windows to start. Open http://localhost:3000
7. Use latest Google Chrome or Microsoft Edge. Click the microphone button and allow microphone permission. Speak; the agent transcribes, sends the message, and reads the response aloud. Use the Voice on/off control to mute speech.

If PowerShell says python/node/npm is not recognized:
- Install the missing program from the links above.
- Close ALL PowerShell windows and open a new one.
- Run: python --version ; node --version ; npm --version
- Then run .\START-WINDOWS.ps1 again.

OpenAI setup:
- Edit the root .env file and set OPENAI_API_KEY and a long random JWT_SECRET.
- Restart the backend window after editing .env.
- Without an API key, the app runs with its local fallback; it is not an AI model.

Voice limitations:
- Browser speech recognition and speech synthesis work best in Chrome/Edge on localhost with microphone permission.
- This build is push-to-talk / one utterance at a time. It is not an always-listening wake-word assistant or a realtime telephone-grade full-duplex voice agent.

Safety and live-service limitations:
- Demo operator data is fictional. No actual operator availability or real booking is connected.
- Booking submissions are enquiries only, not confirmed reservations.
- No medical suitability, weather, aircraft, equipment, instructor, or jump authorization decisions are made by this software.
- Do not use the demo catalogue to book or pay. Real launch requires contracted operator APIs, real verified data, payment and messaging integrations, security review, and regulatory/legal review.
