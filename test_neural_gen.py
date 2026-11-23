import asyncio
import edge_tts
import subprocess
import os

SCRIPT_STEPS = [
    {
        "step": "STEP 1 OF 6",
        "title": "Agentic Real-Time DAST Mission Control",
        "text": "Welcome to the Agentic Real-Time DAST Mission Control, built for VoyageHack 4.0. In modern B2B travel platforms, pricing rules and booking states change constantly. Our system provides continuous, autonomous security testing with zero false positives.",
        "file": "step1_intro.mp3"
    },
    {
        "step": "STEP 2 OF 6",
        "title": "Safety by Construction · Deterministic Gateway",
        "text": "Safety comes first. All testing traffic passes through our unbypassable deterministic gateway. It enforces strict host allowlists, token-bucket rate limits, and protects our synthetic vault balance of 15,000 dollars while logging every request.",
        "file": "step2_safety.mp3"
    },
    {
        "step": "STEP 3 OF 6",
        "title": "Spec-Free Discovery & API Inventory",
        "text": "Next, the Recon engine discovers APIs without needing any documentation. By analyzing live traffic logs, it automatically classifies endpoints into 10 active APIs, one stale zombie API, and one undocumented shadow service.",
        "file": "step3_inventory.mp3"
    },
    {
        "step": "STEP 4 OF 6",
        "title": "Trigger CI/CD Deploy Webhook (Fast Lane < 20s SLA)",
        "text": "Now, let us simulate a developer deployment. Clicking 'Simulate CI/CD Deploy' triggers our Fast Lane differential scan. Notice how it completes in just 0.05 seconds, far below the 20-second SLA target.",
        "file": "step4_deploy.mp3"
    },
    {
        "step": "STEP 5 OF 6",
        "title": "Zero False Positives via 4-Stage Semantic Oracle",
        "text": "To guarantee zero false positives, every finding is validated through a four-stage semantic oracle. Three critical business flaws are confirmed: cross-agency BOLA IDOR, fare tampering, and payment bypass, all backed by canary token proofs.",
        "file": "step5_oracle.mp3"
    },
    {
        "step": "STEP 6 OF 6",
        "title": "Autonomous Retest Auto-Close & Standard Deliverables",
        "text": "Finally, when fixes are pushed, the Retest Agent replays exploit sequences to verify remediation and auto-close security tickets. Full reports can be exported directly to OASIS SARIF v2.1.0 and OpenAPI 3.1.",
        "file": "step6_retest.mp3"
    }
]

async def generate_all():
    voice = "en-US-GuyNeural"
    os.makedirs("neural_audio", exist_ok=True)
    for s in SCRIPT_STEPS:
        p = os.path.join("neural_audio", s["file"])
        print(f"Generating {s['step']} with {voice}...")
        comm = edge_tts.Communicate(s["text"], voice, rate="-4%")
        await comm.save(p)
        # Convert to WAV and get duration
        wav_p = p.replace(".mp3", ".wav")
        subprocess.run(["ffmpeg", "-y", "-i", p, "-ac", "1", "-ar", "44100", wav_p], capture_output=True, check=True)
        # get duration
        res = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", wav_p], capture_output=True, text=True, check=True)
        dur = float(res.stdout.strip())
        s["duration"] = dur
        s["wav"] = wav_p
        print(f"  ✓ {s['step']}: {dur:.2f}s")

asyncio.run(generate_all())
