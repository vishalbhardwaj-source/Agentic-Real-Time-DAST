"""
Simple, Crystal-Clear Video Walkthrough Producer for Agentic Real-Time DAST.
Focuses on visual clarity, large on-screen explanatory cards, and direct UI interaction.
"""

import os
import sys
import time
import wave
import threading
import subprocess
import uvicorn
from playwright.sync_api import sync_playwright

STEPS = [
    {
        "step_num": "1 OF 6",
        "title": "Agentic Real-Time DAST Mission Control",
        "desc": "Autonomous security intelligence platform engineered for B2B travel platforms. Discovers stateful business flaws in real time.",
        "duration": 7.0,
    },
    {
        "step_num": "2 OF 6",
        "title": "Safety by Construction · Deterministic Gateway",
        "desc": "Default-Deny proxy enforces host allowlists, token-bucket rate limits, synthetic vault balance ($15,000), and immutable JSONL audit logs.",
        "duration": 8.0,
    },
    {
        "step_num": "3 OF 6",
        "title": "Spec-Free Discovery & Dynamic Trie Collapsing",
        "desc": "Maps the entire attack surface without API specs: automatically isolates 10 Active, 1 Zombie, and 1 Shadow API from traffic logs.",
        "duration": 8.0,
    },
    {
        "step_num": "4 OF 6",
        "title": "Trigger CI/CD Deploy Webhook · Fast Lane (<20s SLA)",
        "desc": "Clicking 'Simulate CI/CD Deploy' triggers instant differential checks. Completes in 0.05 seconds — far exceeding the 20s SLA target!",
        "duration": 9.0,
    },
    {
        "step_num": "5 OF 6",
        "title": "Zero False Positives via 4-Stage Semantic Oracle",
        "desc": "3 Critical Flaws confirmed (BOLA IDOR, Fare Tampering, Payment Bypass) with 4-stage proof: Transport, Schema, Canary Token, & 404 Negative Control.",
        "duration": 10.0,
    },
    {
        "step_num": "6 OF 6",
        "title": "Autonomous Retest Auto-Close & Standard Deliverables",
        "desc": "Clicking 'Auto-Retest Patch' replays exploits to verify remediation and auto-close tickets. One-click export to SARIF v2.1.0 & OpenAPI 3.1.",
        "duration": 9.0,
    }
]

BUILD_DIR = os.path.join(os.path.dirname(__file__), "simple_video_build")
os.makedirs(BUILD_DIR, exist_ok=True)

# 1. Generate Clean, Pleasant UI Soundscape (Chimes & Clicks)
def generate_soundscape(total_duration: float, output_wav: str):
    print("\n[1/4] Generating Clean Chime & UI Interaction Soundscape...")
    
    # We will generate a gentle, subtle musical chord bed and cue chimes
    chime_c = os.path.join(BUILD_DIR, "chime_c.wav")
    chime_e = os.path.join(BUILD_DIR, "chime_e.wav")
    chime_g = os.path.join(BUILD_DIR, "chime_g.wav")
    click_sfx = os.path.join(BUILD_DIR, "click.wav")
    success_sfx = os.path.join(BUILD_DIR, "success.wav")

    # Generate soft musical tones
    subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "sine=frequency=523.25:duration=0.6", "-af", "afade=t=out:st=0.1:d=0.5,volume=0.3", chime_c], capture_output=True, check=True)
    subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "sine=frequency=659.25:duration=0.6", "-af", "afade=t=out:st=0.1:d=0.5,volume=0.3", chime_e], capture_output=True, check=True)
    subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "sine=frequency=783.99:duration=0.8", "-af", "afade=t=out:st=0.1:d=0.7,volume=0.3", chime_g], capture_output=True, check=True)
    subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "sine=frequency=1046.50:duration=0.15", "-af", "afade=t=out:st=0.03:d=0.12,volume=0.35", click_sfx], capture_output=True, check=True)
    subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "sine=frequency=880.00:duration=0.5", "-af", "afade=t=out:st=0.1:d=0.4,volume=0.35", success_sfx], capture_output=True, check=True)

    # Ambient low pad for subtle professional atmosphere
    pad_wav = os.path.join(BUILD_DIR, "ambient_pad.wav")
    subprocess.run([
        "ffmpeg", "-y", "-f", "lavfi",
        "-i", f"sine=frequency=220:duration={total_duration}",
        "-af", "volume=0.04,lowpass=f=400",
        pad_wav
    ], capture_output=True, check=True)

    # Mix audio events using amix / delay filter
    # Step 1 starts at 0.0s -> chime
    # Step 4 click at ~24.5s -> click_sfx
    # Step 4 complete at ~26.0s -> success_sfx
    # Step 6 click at ~42.0s -> click_sfx
    # Step 6 complete at ~44.0s -> success_sfx
    filter_complex = (
        "[0:a]volume=0.4[amb];"
        "[1:a]adelay=500|500,volume=0.6[c1];"
        "[2:a]adelay=700|700,volume=0.5[c2];"
        "[3:a]adelay=900|900,volume=0.5[c3];"
        "[4:a]adelay=24500|24500,volume=0.8[clk1];"
        "[5:a]adelay=26200|26200,volume=0.7[suc1];"
        "[4:a]adelay=42500|42500,volume=0.8[clk2];"
        "[5:a]adelay=44200|44200,volume=0.7[suc2];"
        "[amb][c1][c2][c3][clk1][suc1][clk2][suc2]amix=inputs=8:duration=first:dropout_transition=2[out]"
    )
    subprocess.run([
        "ffmpeg", "-y",
        "-i", pad_wav,
        "-i", chime_c,
        "-i", chime_e,
        "-i", chime_g,
        "-i", click_sfx,
        "-i", success_sfx,
        "-filter_complex", filter_complex,
        "-map", "[out]",
        output_wav
    ], capture_output=True, check=True)
    print(f"  ✓ Clean Soundscape Assembled ({total_duration:.1f}s)")

# 2. Local Server
def start_server_in_thread():
    print("\n[2/4] Verifying Voyage Mission Control Dashboard on http://127.0.0.1:8765...")
    import httpx
    try:
        r = httpx.get("http://127.0.0.1:8765/api/dashboard/stats", timeout=0.5)
        if r.status_code == 200:
            print("  ✓ Mission Control Dashboard is already active!")
            return
    except Exception:
        pass

    def run_uvicorn():
        from dashboard.server import dashboard_app
        config = uvicorn.Config(dashboard_app, host="127.0.0.1", port=8765, log_level="warning")
        srv = uvicorn.Server(config)
        srv.run()

    t = threading.Thread(target=run_uvicorn, daemon=True)
    t.start()
    
    for _ in range(50):
        try:
            r = httpx.get("http://127.0.0.1:8765/api/dashboard/stats", timeout=0.5)
            if r.status_code == 200:
                print("  ✓ Mission Control Dashboard started successfully!")
                return
        except Exception:
            time.sleep(0.1)
    raise RuntimeError("Server failed to start")

# 3. Playwright Recording with Clear Step Cards
def record_simple_walkthrough(raw_video_dir: str):
    print("\n[3/4] Recording Clean Visual Workflow with Playwright (1080p)...")
    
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
        time.sleep(0.8)

        # Inject Prominent Bottom Step Card and Animated Cursor
        page.evaluate("""
        () => {
            // Animated cursor dot
            const cursor = document.createElement('div');
            cursor.id = 'clean-cursor';
            cursor.style.position = 'fixed';
            cursor.style.width = '28px';
            cursor.style.height = '28px';
            cursor.style.borderRadius = '50%';
            cursor.style.background = 'radial-gradient(circle, #6366f1 0%, #4338ca 70%, transparent 100%)';
            cursor.style.border = '2.5px solid #ffffff';
            cursor.style.boxShadow = '0 0 25px rgba(99, 102, 241, 1), 0 0 50px rgba(99, 102, 241, 0.6)';
            cursor.style.pointerEvents = 'none';
            cursor.style.zIndex = '9999999';
            cursor.style.transition = 'transform 0.4s cubic-bezier(0.2, 1, 0.4, 1)';
            cursor.style.transform = 'translate(960px, 450px)';
            document.body.appendChild(cursor);

            window.moveCursorTo = (x, y) => {
                cursor.style.transform = `translate(${x}px, ${y}px)`;
            };

            window.animateClick = () => {
                cursor.style.transform += ' scale(0.65)';
                const ring = document.createElement('div');
                ring.style.position = 'fixed';
                ring.style.left = '0';
                ring.style.top = '0';
                ring.style.width = '36px';
                ring.style.height = '36px';
                ring.style.borderRadius = '50%';
                ring.style.border = '3px solid #10b981';
                ring.style.boxShadow = '0 0 20px #10b981';
                ring.style.pointerEvents = 'none';
                ring.style.zIndex = '9999998';
                ring.style.transform = cursor.style.transform + ' scale(1)';
                ring.style.opacity = '1';
                ring.style.transition = 'all 0.45s ease-out';
                document.body.appendChild(ring);
                setTimeout(() => {
                    ring.style.transform += ' scale(3)';
                    ring.style.opacity = '0';
                    setTimeout(() => ring.remove(), 450);
                }, 20);
                setTimeout(() => {
                    cursor.style.transform = cursor.style.transform.replace(' scale(0.65)', '');
                }, 200);
            };

            // Bottom Presentation Banner (Large, High Contrast, Crystal Clear)
            const banner = document.createElement('div');
            banner.id = 'step-banner';
            banner.style.position = 'fixed';
            banner.style.bottom = '28px';
            banner.style.left = '50%';
            banner.style.transform = 'translateX(-50%)';
            banner.style.width = '1180px';
            banner.style.maxWidth = '92vw';
            banner.style.backgroundColor = 'rgba(11, 15, 25, 0.96)';
            banner.style.backdropFilter = 'blur(20px)';
            banner.style.border = '2px solid rgba(99, 102, 241, 0.6)';
            banner.style.borderRadius = '18px';
            banner.style.padding = '18px 28px';
            banner.style.boxShadow = '0 25px 60px -15px rgba(0, 0, 0, 0.9), 0 0 40px rgba(99, 102, 241, 0.3)';
            banner.style.zIndex = '999999';
            banner.style.fontFamily = 'Inter, system-ui, sans-serif';
            banner.style.transition = 'all 0.35s ease';

            banner.innerHTML = `
                <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px;">
                    <div style="display: flex; align-items: center; gap: 12px;">
                        <span id="banner-step-pill" style="background: #4f46e5; color: #ffffff; font-size: 11px; font-weight: 800; padding: 4px 12px; border-radius: 9999px; letter-spacing: 0.08em; text-transform: uppercase; border: 1px solid rgba(255,255,255,0.2);">
                            STEP 1 OF 6
                        </span>
                        <h2 id="banner-title" style="color: #ffffff; font-size: 18px; font-weight: 800; margin: 0; letter-spacing: -0.01em;">
                            Mission Control Dashboard
                        </h2>
                    </div>
                    <div style="display: flex; align-items: center; gap: 8px;">
                        <span style="width: 10px; height: 10px; border-radius: 50%; background-color: #10b981; box-shadow: 0 0 10px #10b981;"></span>
                        <span style="color: #94a3b8; font-size: 12px; font-family: monospace; font-weight: 600;">VOYAGEHACK 4.0 · TBO 2026</span>
                    </div>
                </div>
                <div id="banner-desc" style="color: #e2e8f0; font-size: 14.5px; line-height: 1.5; font-weight: 400; border-top: 1px solid rgba(255,255,255,0.1); padding-top: 8px;">
                    Initializing Autonomous Security Mission Control...
                </div>
                <!-- Glowing progress bar -->
                <div style="margin-top: 10px; height: 3px; width: 100%; background: rgba(255,255,255,0.1); border-radius: 2px; overflow: hidden;">
                    <div id="banner-progress" style="height: 100%; width: 16%; background: linear-gradient(90deg, #6366f1, #10b981); transition: width 0.5s ease;"></div>
                </div>
            `;
            document.body.appendChild(banner);

            window.updateStepBanner = (stepNum, title, desc, progressPct) => {
                document.getElementById('banner-step-pill').innerText = stepNum;
                document.getElementById('banner-title').innerText = title;
                document.getElementById('banner-desc').innerText = desc;
                document.getElementById('banner-progress').style.width = progressPct + '%';
            };
        }
        """)
        time.sleep(0.5)

        def hover_loc(selector: str, duration: float = 0.5):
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
                print(f"  [Notice] hover: {e}")

        def click_loc(selector: str):
            hover_loc(selector, duration=0.4)
            page.evaluate("window.animateClick()")
            time.sleep(0.2)
            try:
                page.locator(selector).first.click()
            except Exception as e:
                print(f"  [Notice] click: {e}")

        def highlight_loc(selector: str, color="#6366f1"):
            try:
                page.locator(selector).first.evaluate(
                    f"(el) => {{ el.style.outline = '3px solid {color}'; el.style.boxShadow = '0 0 25px {color}aa'; el.style.transition = 'all 0.3s ease'; }}"
                )
            except Exception:
                pass

        def clear_loc(selector: str):
            try:
                page.locator(selector).first.evaluate(
                    "(el) => { el.style.outline = 'none'; el.style.boxShadow = 'none'; }"
                )
            except Exception:
                pass

        # ---------------- STEP 1: DASHBOARD OVERVIEW ----------------
        print("  ▶ Step 1: Mission Control Overview...")
        s1 = STEPS[0]
        page.evaluate("([n, t, d, p]) => window.updateStepBanner(n, t, d, p)", [s1["step_num"], s1["title"], s1["desc"], 16])
        hover_loc("header", duration=1.0)
        highlight_loc("header", "#6366f1")
        time.sleep(3.0)
        hover_loc("header span:has-text('VoyageHack 4.0')", duration=1.0)
        time.sleep(2.5)
        clear_loc("header")

        # ---------------- STEP 2: SAFETY GATEWAY ----------------
        print("  ▶ Step 2: Unbypassable Safety Gateway...")
        s2 = STEPS[1]
        page.evaluate("([n, t, d, p]) => window.updateStepBanner(n, t, d, p)", [s2["step_num"], s2["title"], s2["desc"], 33])
        hover_loc("header span:has-text('ACTIVE (Default-Deny)')", duration=1.0)
        highlight_loc("header span:has-text('ACTIVE (Default-Deny)')", "#10b981")
        time.sleep(2.5)
        clear_loc("header span:has-text('ACTIVE (Default-Deny)')")

        hover_loc("#metricVaultBal", duration=1.0)
        highlight_loc("#metricVaultBal", "#06b6d4")
        time.sleep(2.5)
        clear_loc("#metricVaultBal")

        hover_loc("#auditLogStream", duration=1.0)
        highlight_loc("#auditLogStream", "#10b981")
        time.sleep(2.0)
        clear_loc("#auditLogStream")

        # ---------------- STEP 3: API INVENTORY ----------------
        print("  ▶ Step 3: Spec-Free API Surface Inventory...")
        s3 = STEPS[2]
        page.evaluate("([n, t, d, p]) => window.updateStepBanner(n, t, d, p)", [s3["step_num"], s3["title"], s3["desc"], 50])
        hover_loc("#metricActive", duration=1.0)
        highlight_loc("#metricActive", "#10b981")
        time.sleep(1.8)
        hover_loc("#metricZombie", duration=0.8)
        time.sleep(1.5)
        hover_loc("#metricShadow", duration=0.8)
        time.sleep(1.5)
        clear_loc("#metricActive")

        hover_loc("#inventoryList", duration=1.0)
        highlight_loc("#inventoryList", "#a855f7")
        time.sleep(2.4)
        clear_loc("#inventoryList")

        # ---------------- STEP 4: TRIGGER FAST LANE DEPLOY ----------------
        print("  ▶ Step 4: Simulate CI/CD Deploy Webhook (<20s SLA)...")
        s4 = STEPS[3]
        page.evaluate("([n, t, d, p]) => window.updateStepBanner(n, t, d, p)", [s4["step_num"], s4["title"], s4["desc"], 67])
        hover_loc("#btnDeploy", duration=1.2)
        highlight_loc("#btnDeploy", "#6366f1")
        time.sleep(1.5)
        clear_loc("#btnDeploy")

        # Click Deploy Webhook
        print("    -> Clicking Simulate CI/CD Deploy button...")
        click_loc("#btnDeploy")
        time.sleep(2.8)  # Let toast appear and backend respond

        # Highlight reaction time
        hover_loc("#metricLatency", duration=1.0)
        highlight_loc("#metricLatency", "#10b981")
        time.sleep(3.0)
        clear_loc("#metricLatency")

        # ---------------- STEP 5: VERIFIED FLAWS & ZERO FP ----------------
        print("  ▶ Step 5: Confirmed Flaws & 4-Stage Semantic Oracle...")
        s5 = STEPS[4]
        page.evaluate("([n, t, d, p]) => window.updateStepBanner(n, t, d, p)", [s5["step_num"], s5["title"], s5["desc"], 84])
        hover_loc("#metricFlaws", duration=1.0)
        highlight_loc("#metricFlaws", "#f43f5e")
        time.sleep(2.0)
        clear_loc("#metricFlaws")

        # Scroll to Findings
        hover_loc("#findingsContainer", duration=1.0)
        highlight_loc("#findingsContainer", "#f43f5e")
        time.sleep(2.0)

        # Highlight stage checkmarks
        hover_loc("span:has-text('✓ Stage 1: Transport 200 OK')", duration=1.0)
        time.sleep(1.5)
        hover_loc("span:has-text('✓ Stage 3: Canary Proof Found')", duration=1.0)
        time.sleep(1.5)
        hover_loc("span:has-text('✓ Stage 4: Negative Control 404')", duration=1.0)
        time.sleep(2.0)
        clear_loc("#findingsContainer")

        # ---------------- STEP 6: RETEST PATCH & EXPORTS ----------------
        print("  ▶ Step 6: Retest Auto-Close Loop & SARIF/OpenAPI Exports...")
        s6 = STEPS[5]
        page.evaluate("([n, t, d, p]) => window.updateStepBanner(n, t, d, p)", [s6["step_num"], s6["title"], s6["desc"], 100])
        
        # Click Auto-Retest Patch
        print("    -> Clicking Auto-Retest Patch button...")
        click_loc("#btnRetest")
        time.sleep(2.8)

        # Hover SARIF & OpenAPI
        hover_loc("a:has-text('SARIF v2.1.0')", duration=1.0)
        highlight_loc("a:has-text('SARIF v2.1.0')", "#6366f1")
        time.sleep(1.8)
        clear_loc("a:has-text('SARIF v2.1.0')")

        hover_loc("a:has-text('OpenAPI 3.1 (x-dast)')", duration=1.0)
        highlight_loc("a:has-text('OpenAPI 3.1 (x-dast)')", "#10b981")
        time.sleep(2.0)
        clear_loc("a:has-text('OpenAPI 3.1 (x-dast)')")

        # Final overview center
        page.evaluate("window.moveCursorTo(960, 480)")
        time.sleep(1.5)

        print("  ✓ Playwright Simple Walkthrough Complete!")
        video_path = page.video.path()
        context.close()
        browser.close()
        return video_path

# 4. Final Assembly
def assemble_simple_mp4(raw_webm: str, soundscape_wav: str, output_mp4: str):
    print("\n[4/4] Encoding Master MP4 Video...")
    cmd = [
        "ffmpeg", "-y",
        "-i", raw_webm,
        "-i", soundscape_wav,
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "18",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        output_mp4
    ]
    subprocess.run(cmd, check=True)
    size_mb = os.path.getsize(output_mp4) / (1024 * 1024)
    print(f"  ✓ FINAL VIDEO CREATED: {output_mp4} ({size_mb:.2f} MB)")

def main():
    print("=" * 70)
    print(" VoyageHack 4.0 · Simple & Clear UI Workflow Video Generator")
    print("=" * 70)
    
    total_duration = sum(s["duration"] for s in STEPS) + 1.0
    soundscape_wav = os.path.join(BUILD_DIR, "clean_soundscape.wav")
    generate_soundscape(total_duration, soundscape_wav)
    
    start_server_in_thread()
    
    raw_dir = os.path.join(BUILD_DIR, "raw")
    os.makedirs(raw_dir, exist_ok=True)
    raw_webm = record_simple_walkthrough(raw_dir)
    
    final_output = os.path.join(os.path.dirname(__file__), "voyage_workflow_demo.mp4")
    assemble_simple_mp4(raw_webm, soundscape_wav, final_output)
    
    print("\n" + "=" * 70)
    print(" SUCCESS! Simple Workflow Video Ready:")
    print(f" Path: {os.path.abspath(final_output)}")
    print("=" * 70)

if __name__ == "__main__":
    main()
