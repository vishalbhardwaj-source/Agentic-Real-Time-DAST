"""
Automated Video Production Script for Agentic Real-Time DAST
Using Playwright, Windows SAPI TTS, and FFmpeg to generate an executive-grade walkthrough video.
"""

import os
import sys
import time
import wave
import json
import threading
import subprocess
import uvicorn
from playwright.sync_api import sync_playwright

# 1. Script Narration Chapters
CHAPTERS = [
    {
        "id": "intro",
        "title": "1. System Overview · Agentic Real-Time DAST",
        "subtitle": "VoyageHack 4.0 · Autonomous B2B Travel Security Intelligence with Zero False Positives",
        "narration": (
            "Welcome to VoyageHack 4.0. In modern B2B travel platforms, pricing rules, booking states, "
            "and APIs change continuously. Conventional scanners miss stateful business flaws and inundate "
            "developers with noise. We present Agentic Real-Time DAST: an autonomous, event-driven security "
            "intelligence engine designed specifically for production-like B2B travel ecosystems."
        ),
        "scene_lead_in": 1.0,
        "scene_lead_out": 1.5,
    },
    {
        "id": "safety",
        "title": "2. Safety by Construction · Unbypassable Gateway",
        "subtitle": "Strict Host Allowlists · Rate Limiting · Synthetic Vault Protection · Canary Blocker",
        "narration": (
            "Safety is guaranteed by design. Every agent request is intercepted by our deterministic safety "
            "gateway. It strictly enforces host allowlists, token-bucket rate limiting, and synthetic vault "
            "balance preservation. Out-of-scope callbacks like Burp Collaborator are dropped immediately, "
            "while the live audit stream immutably logs every single egress decision."
        ),
        "scene_lead_in": 1.0,
        "scene_lead_out": 1.5,
    },
    {
        "id": "recon",
        "title": "3. Spec-Free Discovery · Dynamic Trie Collapsing",
        "subtitle": "Autonomous API Inventory · Active, Zombie & Shadow API Classification",
        "narration": (
            "Our system requires zero OpenAPI specifications to begin testing. The Recon agent crawls "
            "multi-role user flows and parses JavaScript AST routes, while our dynamic Trie collapser "
            "normalizes high-volume traffic logs. Endpoints are automatically classified into active routes, "
            "stale zombie APIs, and undocumented shadow services."
        ),
        "scene_lead_in": 1.0,
        "scene_lead_out": 1.5,
    },
    {
        "id": "two_speed",
        "title": "4. Two-Speed Execution · Fast-Lane <20s SLA",
        "subtitle": "Event-Driven CI/CD Deploy Webhook · Sub-Second Differential Security Scan",
        "narration": (
            "Our two-speed architecture divides testing into an instant Fast Lane and an asynchronous Deep Lane. "
            "When a CI/CD deploy webhook arrives, the Fast Lane immediately executes targeted differential "
            "security checks under a strict 20-second SLA. Let us trigger a live deployment simulation."
        ),
        "scene_lead_in": 1.0,
        "scene_lead_out": 2.0,
    },
    {
        "id": "oracle",
        "title": "5. Zero False Positives · 4-Stage Semantic Oracle",
        "subtitle": "Transport 200 · Inverted Schema Clean · Canary Proof Found · Negative Control 404",
        "narration": (
            "To eliminate false positives completely, every suspected flaw must pass a deterministic 4-stage "
            "semantic oracle: verifying HTTP transport, validating inverted response schemas, extracting "
            "canary proof tokens, and executing negative control checks against nonexistent resources. "
            "Notice all three confirmed critical flaws: cross-agency BOLA IDOR, client-side fare tampering, "
            "and step-skipping payment bypass."
        ),
        "scene_lead_in": 1.0,
        "scene_lead_out": 2.0,
    },
    {
        "id": "retest",
        "title": "6. Retest Agent · Automated Auto-Close Loop",
        "subtitle": "Autonomous Patch Verification · Automatic Ticket Resolution without Manual Re-Scans",
        "narration": (
            "When developers push bug fixes, the orchestrator triggers our automated Retest Agent. "
            "By clicking Auto-Retest Patch, the engine autonomously replays the exact exploit sequences "
            "against the updated routes, confirming remediation and auto-closing verified tickets."
        ),
        "scene_lead_in": 1.0,
        "scene_lead_out": 2.0,
    },
    {
        "id": "deliverables",
        "title": "7. Deliverables & Hackathon Criteria Alignment",
        "subtitle": "OASIS SARIF v2.1.0 · OpenAPI 3.1 with x-dast-* Extensions · 100% Criteria Guarantee",
        "narration": (
            "Finally, the platform exports standardized deliverables for DevSecOps pipelines: OASIS SARIF "
            "version 2.1.0 and OpenAPI 3.1 enriched with custom x-dast security metadata. "
            "Agentic Real-Time DAST proves that autonomous security can be fast, safe, and completely noise-free."
        ),
        "scene_lead_in": 1.0,
        "scene_lead_out": 2.5,
    }
]

TEMP_DIR = os.path.join(os.path.dirname(__file__), "video_build")
os.makedirs(TEMP_DIR, exist_ok=True)

# 2. TTS Voice Generation
def generate_speech_for_chapter(voice_name: str, text: str, output_wav: str) -> float:
    if os.path.exists(output_wav):
        with wave.open(output_wav, "r") as w:
            return w.getnframes() / float(w.getframerate())

    safe_text = text.replace('"', '`"').replace("'", "''")
    ps_content = f'''Add-Type -AssemblyName System.Speech
$speaker = New-Object System.Speech.Synthesis.SpeechSynthesizer
$speaker.SelectVoice("{voice_name}")
$speaker.Rate = 0
$speaker.SetOutputToWaveFile("{output_wav}")
$speaker.Speak("{safe_text}")
$speaker.Dispose()
'''
    ps_path = os.path.join(TEMP_DIR, f"synth_{os.path.basename(output_wav)}.ps1")
    with open(ps_path, "w", encoding="utf-8") as f:
        f.write(ps_content)
    
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps_path], check=True)
    if os.path.exists(ps_path):
        os.remove(ps_path)
    
    with wave.open(output_wav, "r") as w:
        frames = w.getnframes()
        rate = w.getframerate()
        return frames / float(rate)

def build_narration_audio():
    print("\n[1/4] Preparing Voiceover Audio Tracks...")
    voice = "Microsoft David Desktop"
    master_wav = os.path.join(TEMP_DIR, "master_narration.wav")
    
    for i, ch in enumerate(CHAPTERS):
        wav_path = os.path.join(TEMP_DIR, f"chap_{i}_{ch['id']}.wav")
        duration = generate_speech_for_chapter(voice, ch["narration"], wav_path)
        ch["audio_path"] = wav_path
        ch["audio_duration"] = duration
        ch["total_duration"] = ch["scene_lead_in"] + duration + ch["scene_lead_out"]
        print(f"  ✓ Chapter {i+1} [{ch['id']}]: Speech {duration:.2f}s (Total Scene: {ch['total_duration']:.2f}s)")
    
    lead_in_silence = os.path.join(TEMP_DIR, "silence_1s.wav")
    lead_out_silence_15 = os.path.join(TEMP_DIR, "silence_1_5s.wav")
    lead_out_silence_2 = os.path.join(TEMP_DIR, "silence_2s.wav")
    lead_out_silence_25 = os.path.join(TEMP_DIR, "silence_2_5s.wav")
    
    if not os.path.exists(lead_in_silence):
        subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", "1.0", lead_in_silence], capture_output=True, check=True)
        subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", "1.5", lead_out_silence_15], capture_output=True, check=True)
        subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", "2.0", lead_out_silence_2], capture_output=True, check=True)
        subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", "2.5", lead_out_silence_25], capture_output=True, check=True)

    concat_txt_path = os.path.join(TEMP_DIR, "audio_concat.txt")
    with open(concat_txt_path, "w", encoding="utf-8") as f:
        for ch in CHAPTERS:
            f.write(f"file '{lead_in_silence}'\n")
            f.write(f"file '{ch['audio_path']}'\n")
            if ch["scene_lead_out"] >= 2.4:
                f.write(f"file '{lead_out_silence_25}'\n")
            elif ch["scene_lead_out"] >= 1.9:
                f.write(f"file '{lead_out_silence_2}'\n")
            else:
                f.write(f"file '{lead_out_silence_15}'\n")
                
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_txt_path, "-c", "copy", master_wav], capture_output=True, check=True)
    
    with wave.open(master_wav, "r") as w:
        master_dur = w.getnframes() / float(w.getframerate())
    print(f"  ✓ Master Audio Track Ready: {master_dur:.2f} seconds ({master_dur/60:.2f} minutes)")
    return master_wav, master_dur

# 3. Background Web Server
server_instance = None
def run_uvicorn():
    from dashboard.server import dashboard_app
    config = uvicorn.Config(dashboard_app, host="127.0.0.1", port=8765, log_level="warning")
    global server_instance
    server_instance = uvicorn.Server(config)
    server_instance.run()

def start_server_in_thread():
    print("\n[2/4] Verifying Voyage Mission Control Dashboard on http://127.0.0.1:8765...")
    import httpx
    try:
        r = httpx.get("http://127.0.0.1:8765/api/dashboard/stats", timeout=0.5)
        if r.status_code == 200:
            print("  ✓ Mission Control Dashboard is already active and responding!")
            return
    except Exception:
        pass

    t = threading.Thread(target=run_uvicorn, daemon=True)
    t.start()
    
    for _ in range(50):
        try:
            r = httpx.get("http://127.0.0.1:8765/api/dashboard/stats", timeout=0.5)
            if r.status_code == 200:
                print("  ✓ Mission Control Dashboard started and responding!")
                return
        except Exception:
            time.sleep(0.1)
    raise RuntimeError("Server failed to start")

# 4. Playwright Video Recorder & Interaction Workflow
def record_ui_walkthrough(raw_video_dir: str):
    print("\n[3/4] Driving UI Workflow & Recording with Playwright (1080p)...")
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            record_video_dir=raw_video_dir,
            record_video_size={"width": 1920, "height": 1080},
            viewport={"width": 1920, "height": 1080}
        )
        page = context.new_page()
        page.goto("http://127.0.0.1:8765/")
        page.wait_for_selector("#metricLatency")
        time.sleep(1.0)
        
        # Inject Presentation HUD and Smooth Cursor Visualizer
        hud_inject_script = """
        () => {
            // Virtual animated cursor
            const cursor = document.createElement('div');
            cursor.id = 'demo-cursor';
            cursor.style.position = 'fixed';
            cursor.style.width = '24px';
            cursor.style.height = '24px';
            cursor.style.borderRadius = '50%';
            cursor.style.background = 'radial-gradient(circle, rgba(99, 102, 241, 0.9) 0%, rgba(79, 70, 229, 0.4) 70%, transparent 100%)';
            cursor.style.border = '2px solid rgba(255, 255, 255, 0.9)';
            cursor.style.boxShadow = '0 0 20px rgba(99, 102, 241, 0.8), 0 0 40px rgba(99, 102, 241, 0.4)';
            cursor.style.pointerEvents = 'none';
            cursor.style.zIndex = '999999';
            cursor.style.transition = 'transform 0.4s cubic-bezier(0.25, 1, 0.5, 1), opacity 0.3s ease, width 0.2s, height 0.2s';
            cursor.style.transform = 'translate(960px, 540px)';
            document.body.appendChild(cursor);

            // Click ripple effect helper
            window.animateCursorClick = () => {
                cursor.style.transform += ' scale(0.7)';
                const ripple = document.createElement('div');
                ripple.style.position = 'fixed';
                ripple.style.left = cursor.style.left;
                ripple.style.top = cursor.style.top;
                ripple.style.width = '40px';
                ripple.style.height = '40px';
                ripple.style.borderRadius = '50%';
                ripple.style.border = '2px solid #6366f1';
                ripple.style.transform = cursor.style.transform + ' scale(1)';
                ripple.style.opacity = '1';
                ripple.style.pointerEvents = 'none';
                ripple.style.zIndex = '999998';
                ripple.style.transition = 'all 0.5s ease-out';
                document.body.appendChild(ripple);
                setTimeout(() => {
                    ripple.style.transform += ' scale(2.5)';
                    ripple.style.opacity = '0';
                    setTimeout(() => ripple.remove(), 500);
                }, 20);
                setTimeout(() => {
                    cursor.style.transform = cursor.style.transform.replace(' scale(0.7)', '');
                }, 200);
            };

            window.moveCursorTo = (x, y) => {
                cursor.style.transform = `translate(${x}px, ${y}px)`;
            };

            // Floating Presentation HUD Card
            const hud = document.createElement('div');
            hud.id = 'presentation-hud';
            hud.style.position = 'fixed';
            hud.style.top = '16px';
            hud.style.left = '50%';
            hud.style.transform = 'translateX(-50%)';
            hud.style.width = '1100px';
            hud.style.maxWidth = '92vw';
            hud.style.backgroundColor = 'rgba(15, 23, 42, 0.94)';
            hud.style.backdropFilter = 'blur(16px)';
            hud.style.border = '1px solid rgba(99, 102, 241, 0.4)';
            hud.style.borderRadius = '16px';
            hud.style.padding = '14px 24px';
            hud.style.boxShadow = '0 20px 40px -15px rgba(0, 0, 0, 0.7), 0 0 30px rgba(99, 102, 241, 0.2)';
            hud.style.zIndex = '99999';
            hud.style.fontFamily = 'Inter, system-ui, sans-serif';
            hud.style.transition = 'all 0.3s ease';

            hud.innerHTML = `
                <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 6px;">
                    <div style="display: flex; align-items: center; gap: 8px;">
                        <span style="background: linear-gradient(135deg, #4f46e5, #06b6d4); color: white; font-size: 10px; font-weight: 800; padding: 2px 8px; border-radius: 9999px; letter-spacing: 0.05em; text-transform: uppercase;">VOYAGEHACK 4.0</span>
                        <h2 id="hud-chapter-title" style="color: #ffffff; font-size: 14px; font-weight: 700; margin: 0; letter-spacing: -0.01em;">Agentic Real-Time DAST Engine</h2>
                    </div>
                    <div style="display: flex; align-items: center; gap: 6px;">
                        <span style="width: 8px; height: 8px; border-radius: 50%; background-color: #10b981; box-shadow: 0 0 8px #10b981;"></span>
                        <span style="color: #94a3b8; font-size: 11px; font-family: monospace;">TBO Security Hackathon 2026</span>
                    </div>
                </div>
                <div id="hud-subtitle" style="color: #cbd5e1; font-size: 12.5px; line-height: 1.45; font-weight: 400; border-top: 1px solid rgba(255,255,255,0.08); padding-top: 6px;">
                    Initializing Autonomous Security Mission Control...
                </div>
            `;
            document.body.appendChild(hud);

            window.updateHud = (title, subtitle) => {
                document.getElementById('hud-chapter-title').innerText = title;
                document.getElementById('hud-subtitle').innerText = subtitle;
            };

            const headerElem = document.querySelector('header');
            if (headerElem) {
                headerElem.style.marginTop = '90px';
            }
        }
        """
        page.evaluate(hud_inject_script)
        time.sleep(0.5)

        # Robust Hover & Cursor Animation
        def hover_element(selector: str, duration: float = 0.5):
            try:
                loc = page.locator(selector).first
                if loc.count() > 0:
                    loc.scroll_into_view_if_needed()
                    box = loc.bounding_box()
                    if box:
                        target_x = box["x"] + box["width"] / 2
                        target_y = box["y"] + box["height"] / 2
                        page.evaluate("(pos) => window.moveCursorTo(pos.x, pos.y)", {"x": target_x, "y": target_y})
                        time.sleep(duration)
            except Exception as e:
                print(f"  [Notice] hover_element: {e}")

        def click_element(selector: str):
            hover_element(selector, duration=0.4)
            page.evaluate("window.animateCursorClick()")
            time.sleep(0.2)
            try:
                page.locator(selector).first.click()
            except Exception as e:
                print(f"  [Notice] click_element: {e}")

        def highlight_element(selector: str, border_color="#6366f1"):
            try:
                page.locator(selector).first.evaluate(
                    "(el, color) => { el.style.outline = `2px solid ${color}`; el.style.boxShadow = `0 0 20px ${color}88`; el.style.transition = 'all 0.4s ease'; }",
                    border_color
                )
            except Exception:
                pass

        def clear_highlight(selector: str):
            try:
                page.locator(selector).first.evaluate(
                    "el => { el.style.outline = 'none'; el.style.boxShadow = 'none'; }"
                )
            except Exception:
                pass

        # ----------------- SCENE 1: INTRO -----------------
        print("  ▶ Executing Scene 1: Introduction & Architecture Overview...")
        ch1 = CHAPTERS[0]
        page.evaluate("([t, s]) => window.updateHud(t, s)", [ch1["title"], ch1["subtitle"]])
        hover_element("header h1", duration=1.0)
        highlight_element("header", "#6366f1")
        time.sleep(ch1["audio_duration"] * 0.4)
        hover_element("header span:has-text('VoyageHack 4.0')", duration=1.0)
        time.sleep(ch1["audio_duration"] * 0.6)
        clear_highlight("header")
        time.sleep(ch1["scene_lead_out"])

        # ----------------- SCENE 2: SAFETY BY CONSTRUCTION -----------------
        print("  ▶ Executing Scene 2: Deterministic Safety Gateway...")
        ch2 = CHAPTERS[1]
        page.evaluate("([t, s]) => window.updateHud(t, s)", [ch2["title"], ch2["subtitle"]])
        hover_element("header span:has-text('ACTIVE (Default-Deny)')", duration=1.2)
        highlight_element("header", "#10b981")
        time.sleep(3.0)
        clear_highlight("header")
        
        # Safety Enforcement Card
        hover_element("#metricVaultBal", duration=1.0)
        highlight_element("#metricVaultBal", "#06b6d4")
        time.sleep(3.5)
        clear_highlight("#metricVaultBal")

        # Scroll to Audit Stream
        hover_element("#auditLogStream", duration=1.0)
        highlight_element("#auditLogStream", "#10b981")
        time.sleep(max(1.0, ch2["audio_duration"] - 7.5))
        clear_highlight("#auditLogStream")
        time.sleep(ch2["scene_lead_out"])

        # ----------------- SCENE 3: SPEC-FREE RECON & INVENTORY -----------------
        print("  ▶ Executing Scene 3: Autonomous Discovery & Dynamic Trie Collapsing...")
        ch3 = CHAPTERS[2]
        page.evaluate("([t, s]) => window.updateHud(t, s)", [ch3["title"], ch3["subtitle"]])
        hover_element("#metricActive", duration=1.0)
        highlight_element("#metricActive", "#10b981")
        time.sleep(2.0)
        hover_element("#metricZombie", duration=0.8)
        time.sleep(1.5)
        hover_element("#metricShadow", duration=0.8)
        time.sleep(2.0)
        clear_highlight("#metricActive")

        # Highlight Inventory List
        hover_element("#inventoryList", duration=1.0)
        highlight_element("#inventoryList", "#a855f7")
        time.sleep(max(1.0, ch3["audio_duration"] - 7.3))
        clear_highlight("#inventoryList")
        time.sleep(ch3["scene_lead_out"])

        # ----------------- SCENE 4: TWO-SPEED FAST LANE & DEPLOY TRIGGER -----------------
        print("  ▶ Executing Scene 4: Fast Lane <20s SLA & Live CI/CD Webhook Trigger...")
        ch4 = CHAPTERS[3]
        page.evaluate("([t, s]) => window.updateHud(t, s)", [ch4["title"], ch4["subtitle"]])
        hover_element("header span:has-text('< 20.0s (Nominal)')", duration=1.2)
        time.sleep(2.5)

        # Click Deploy Webhook
        print("    -> Triggering Simulate CI/CD Deploy button click...")
        click_element("#btnDeploy")
        time.sleep(2.5)
        
        # Hover over Fast-Lane reaction time updated metric
        hover_element("#metricLatency", duration=1.0)
        highlight_element("#metricLatency", "#10b981")
        time.sleep(max(1.0, ch4["audio_duration"] - 6.7))
        clear_highlight("#metricLatency")
        time.sleep(ch4["scene_lead_out"])

        # ----------------- SCENE 5: ZERO FALSE POSITIVES & 4-STAGE ORACLE -----------------
        print("  ▶ Executing Scene 5: Multi-Stage Semantic Oracle Verification...")
        ch5 = CHAPTERS[4]
        page.evaluate("([t, s]) => window.updateHud(t, s)", [ch5["title"], ch5["subtitle"]])
        
        hover_element("#metricFlaws", duration=1.0)
        highlight_element("#metricFlaws", "#f43f5e")
        time.sleep(2.5)
        clear_highlight("#metricFlaws")

        # Scroll to Findings Container
        hover_element("#findingsContainer", duration=1.0)
        highlight_element("#findingsContainer", "#f43f5e")
        time.sleep(2.5)

        # Highlight Finding 1 breadcrumbs
        hover_element("span:has-text('FINDING-IDOR-BOOKING-01')", duration=1.0)
        time.sleep(2.5)
        hover_element("span:has-text('✓ Stage 1: Transport 200 OK')", duration=1.0)
        time.sleep(1.5)
        hover_element("span:has-text('✓ Stage 3: Canary Proof Found')", duration=1.0)
        time.sleep(1.5)
        hover_element("span:has-text('✓ Stage 4: Negative Control 404')", duration=1.0)
        time.sleep(max(1.0, ch5["audio_duration"] - 11.0))
        clear_highlight("#findingsContainer")
        time.sleep(ch5["scene_lead_out"])

        # ----------------- SCENE 6: RETEST AUTO-CLOSE LOOP -----------------
        print("  ▶ Executing Scene 6: Automated Retest Auto-Close Loop...")
        ch6 = CHAPTERS[5]
        page.evaluate("([t, s]) => window.updateHud(t, s)", [ch6["title"], ch6["subtitle"]])
        
        # Scroll up and click Auto-Retest Patch
        print("    -> Triggering Auto-Retest Patch button click...")
        click_element("#btnRetest")
        time.sleep(2.5)
        hover_element("#btnRetest", duration=1.0)
        time.sleep(max(1.0, ch6["audio_duration"] - 3.5))
        time.sleep(ch6["scene_lead_out"])

        # ----------------- SCENE 7: SARIF, OPENAPI & SUMMARY -----------------
        print("  ▶ Executing Scene 7: Standards-Compliant Exports & Hackathon Alignment...")
        ch7 = CHAPTERS[6]
        page.evaluate("([t, s]) => window.updateHud(t, s)", [ch7["title"], ch7["subtitle"]])
        
        hover_element("a:has-text('SARIF v2.1.0')", duration=1.2)
        highlight_element("a:has-text('SARIF v2.1.0')", "#6366f1")
        time.sleep(3.0)
        clear_highlight("a:has-text('SARIF v2.1.0')")

        hover_element("a:has-text('OpenAPI 3.1 (x-dast)')", duration=1.2)
        highlight_element("a:has-text('OpenAPI 3.1 (x-dast)')", "#10b981")
        time.sleep(3.5)
        clear_highlight("a:has-text('OpenAPI 3.1 (x-dast)')")

        # Smooth Overview Pan
        page.evaluate("window.moveCursorTo(960, 540)")
        highlight_element("main", "#4f46e5")
        time.sleep(max(1.0, ch7["audio_duration"] - 8.9))
        clear_highlight("main")
        time.sleep(ch7["scene_lead_out"])

        # Finalize and close context
        print("  ✓ Playwright Walkthrough Finished! Finalizing video stream...")
        video_path = page.video.path()
        context.close()
        browser.close()
        return video_path

# 5. FFmpeg Master Video Assembly
def assemble_final_mp4(raw_webm: str, master_audio: str, output_mp4: str):
    print("\n[4/4] Assembling Master MP4 with H.264 Video and AAC Audio...")
    cmd = [
        "ffmpeg", "-y",
        "-i", raw_webm,
        "-i", master_audio,
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "19",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        output_mp4
    ]
    subprocess.run(cmd, check=True)
    size_mb = os.path.getsize(output_mp4) / (1024 * 1024)
    print(f"  ✓ FINAL VIDEO READY: {output_mp4} ({size_mb:.2f} MB)")

def main():
    print("=" * 70)
    print(" VoyageHack 4.0 · Automated Project Walkthrough Video Producer")
    print("=" * 70)
    
    # 1. Synthesize Audio
    master_wav, master_dur = build_narration_audio()
    
    # 2. Start Mission Control Server
    start_server_in_thread()
    
    # 3. Record Playwright Walkthrough
    raw_video_dir = os.path.join(TEMP_DIR, "pw_raw")
    os.makedirs(raw_video_dir, exist_ok=True)
    raw_webm = record_ui_walkthrough(raw_video_dir)
    print(f"  ✓ Raw WebM Captured: {raw_webm}")
    
    # 4. Assemble Final Video
    final_output = os.path.join(os.path.dirname(__file__), "voyage_agentic_dast_explanation.mp4")
    assemble_final_mp4(raw_webm, master_wav, final_output)
    
    print("\n" + "=" * 70)
    print(" SUCCESS! High-Definition Video Created:")
    print(f" Path: {os.path.abspath(final_output)}")
    print("=" * 70)

if __name__ == "__main__":
    main()
