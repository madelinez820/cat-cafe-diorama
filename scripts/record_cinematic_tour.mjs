import { chromium } from 'playwright';
import { createServer } from 'vite';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT_DIR = path.resolve(__dirname, '..');
const RENDERS_DIR = path.join(ROOT_DIR, 'renders');
const FRAMES_DIR = path.join(RENDERS_DIR, '.tour_frames');
const OUTPUT_MP4 = path.join(RENDERS_DIR, 'cat_cafe_cinematic_tour.mp4');

function smootherstep(t) {
  const x = Math.max(0, Math.min(1, t));
  return x * x * x * (x * (x * 6 - 15) + 10);
}

function lerp(a, b, t) {
  return a + (b - a) * t;
}

function lerpVec3(a, b, t) {
  return [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];
}

// 5-shot cinematic sequence (250 frames @ 25fps = 10.0 seconds)
const SHOTS = [
  {
    name: 'Master Golden-Hour Establishing Arc',
    startFrame: 0,
    endFrame: 59,
    fromPos: [1.65, 8.15, 14.15],
    toPos: [0.55, 7.15, 12.25],
    fromTarget: [0.42, 1.38, -0.25],
    toTarget: [0.22, 1.28, -0.35],
    fromFov: 28.5,
    toFov: 27.5
  },
  {
    name: 'Barista Counter, Apothecary Hutch & Mochi (#1 Tuxedo Cat) Close-Up',
    startFrame: 60,
    endFrame: 109,
    fromPos: [-2.85, 2.05, 4.35],
    toPos: [-3.45, 1.72, 3.65],
    fromTarget: [-4.95, 1.35, 1.65],
    toTarget: [-5.12, 1.18, 2.18],
    fromFov: 28.0,
    toFov: 25.5
  },
  {
    name: 'Cat Trees, Honeycomb Wall & Skywalk: Marmalade (#2) to Earl Grey (#3)',
    startFrame: 110,
    endFrame: 159,
    fromPos: [-0.95, 2.25, 0.85],
    toPos: [2.25, 2.05, 0.65],
    fromTarget: [-0.85, 1.85, -3.12],
    toTarget: [2.45, 1.75, -3.12],
    fromFov: 29.0,
    toFov: 28.0
  },
  {
    name: 'Sunlit Window Lounge & Bookcase: Chai (#4 Donut Bed) to Yuzu (#7 Daybed)',
    startFrame: 160,
    endFrame: 204,
    fromPos: [2.45, 1.48, 0.15],
    toPos: [2.55, 1.52, 1.85],
    fromTarget: [4.28, 0.45, -1.26],
    toTarget: [4.82, 0.56, 0.16],
    fromFov: 27.5,
    toFov: 27.0
  },
  {
    name: 'Center Café Tables & Chairs: Biscuit (#5 Calico) & Nutmeg (#6 Tortie)',
    startFrame: 205,
    endFrame: 249,
    fromPos: [-0.35, 1.35, 2.25],
    toPos: [1.15, 1.58, 3.25],
    fromTarget: [-1.55, 0.44, -0.45],
    toTarget: [1.35, 0.46, 0.68],
    fromFov: 28.0,
    toFov: 28.5
  }
];

const TOTAL_FRAMES = 250;

function getCameraStateForFrame(frame) {
  const shot = SHOTS.find((s) => frame >= s.startFrame && frame <= s.endFrame) || SHOTS[SHOTS.length - 1];
  const rawT = (frame - shot.startFrame) / Math.max(1, shot.endFrame - shot.startFrame);
  const t = smootherstep(rawT);
  return {
    pos: lerpVec3(shot.fromPos, shot.toPos, t),
    target: lerpVec3(shot.fromTarget, shot.toTarget, t),
    fov: lerp(shot.fromFov, shot.toFov, t),
    shotName: shot.name
  };
}

async function recordCinematicTour() {
  fs.mkdirSync(RENDERS_DIR, { recursive: true });
  fs.rmSync(FRAMES_DIR, { recursive: true, force: true });
  fs.mkdirSync(FRAMES_DIR, { recursive: true });

  const server = await createServer({
    root: ROOT_DIR,
    server: { port: 5181, strictPort: false },
    logLevel: 'warn'
  });
  await server.listen();
  const address = server.httpServer.address();
  const url = `http://localhost:${address.port}`;
  console.log(`[record_cinematic_tour] Vite server listening at ${url}`);

  const browser = await chromium.launch({
    channel: 'chrome',
    headless: true,
    args: ['--use-angle=gl', '--enable-webgl', '--ignore-gpu-blocklist']
  });

  try {
    const context = await browser.newContext({
      viewport: { width: 1920, height: 1080 },
      deviceScaleFactor: 1
    });
    const page = await context.newPage();

    await page.goto(url, { waitUntil: 'networkidle' });
    await page.waitForFunction(
      () => window.__catCafeApp && window.__catCafeApp.isLoaded === true,
      { timeout: 60000 }
    );

    // Trigger espresso steam for extra atmosphere and warm up particles
    await page.evaluate(() => {
      window.__catCafeApp.triggerEspresso();
      // Hide floating bottom hint pill during cinematic tour for cleaner framing
      const hint = document.querySelector('.interaction-hint-pill');
      if (hint) hint.style.opacity = '0';
    });
    await page.waitForTimeout(800);

    console.log(`[record_cinematic_tour] Capturing ${TOTAL_FRAMES} frames at 1920x1080 (25fps)...`);

    for (let f = 0; f < TOTAL_FRAMES; f++) {
      const state = getCameraStateForFrame(f);
      const dataUrl = await page.evaluate(({ pos, target, fov, frameIdx }) => {
        const app = window.__catCafeApp;
        const dt = 1 / 25;
        const elapsed = frameIdx * dt;
        app.camera.position.set(pos[0], pos[1], pos[2]);
        app.controls.target.set(target[0], target[1], target[2]);
        app.camera.fov = fov;
        app.camera.updateProjectionMatrix();
        app.controls.update();
        app.animator.update(dt, elapsed);
        app.atmosphere.update(dt, elapsed);
        app.composer.render();
        return app.renderer.domElement.toDataURL('image/jpeg', 0.94);
      }, { ...state, frameIdx: f });

      const base64Data = dataUrl.replace(/^data:image\/jpeg;base64,/, '');
      const framePath = path.join(FRAMES_DIR, `frame_${String(f).padStart(4, '0')}.jpg`);
      fs.writeFileSync(framePath, Buffer.from(base64Data, 'base64'));

      if ((f + 1) % 50 === 0 || f === TOTAL_FRAMES - 1) {
        console.log(`[record_cinematic_tour] Captured ${f + 1}/${TOTAL_FRAMES} frames (${state.shotName})`);
      }
    }

    console.log('[record_cinematic_tour] Encoding MP4 via ffmpeg...');
    execFileSync(
      'ffmpeg',
      [
        '-y',
        '-framerate',
        '25',
        '-i',
        path.join(FRAMES_DIR, 'frame_%04d.jpg'),
        '-c:v',
        'libx264',
        '-pix_fmt',
        'yuv420p',
        '-crf',
        '17',
        '-preset',
        'fast',
        '-movflags',
        '+faststart',
        OUTPUT_MP4
      ],
      { stdio: 'inherit' }
    );

    fs.rmSync(FRAMES_DIR, { recursive: true, force: true });
    const stat = fs.statSync(OUTPUT_MP4);
    console.log(`[record_cinematic_tour] Saved ${OUTPUT_MP4} (${(stat.size / (1024 * 1024)).toFixed(2)} MB)`);
  } finally {
    await browser.close();
    await server.close();
  }
}

recordCinematicTour().catch((err) => {
  console.error('[record_cinematic_tour] Error:', err);
  process.exit(1);
});
