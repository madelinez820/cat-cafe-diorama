import { chromium } from 'playwright';
import { createServer } from 'vite';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT_DIR = path.resolve(__dirname, '..');
const RENDERS_DIR = path.join(ROOT_DIR, 'renders');

const iterArg = process.argv[2] || '1';
const saveFinal = process.argv.includes('--final');

async function runVerification() {
  fs.mkdirSync(RENDERS_DIR, { recursive: true });

  const glbPath = path.join(ROOT_DIR, 'public', 'models', 'cat_cafe.glb');
  if (!fs.existsSync(glbPath)) {
    console.error(`ERROR: ${glbPath} does not exist yet.`);
    process.exit(1);
  }
  const glbStat = fs.statSync(glbPath);
  console.log(`[verify_threejs] Found cat_cafe.glb (${(glbStat.size / (1024 * 1024)).toFixed(2)} MB, mtime: ${glbStat.mtime.toISOString()})`);

  // Start Vite programmatically on an available port
  const server = await createServer({
    root: ROOT_DIR,
    server: { port: 5179, strictPort: false },
    logLevel: 'warn'
  });
  await server.listen();
  const address = server.httpServer.address();
  const url = `http://localhost:${address.port}`;
  console.log(`[verify_threejs] Vite server listening at ${url}`);

  const consoleErrors = [];
  const pageErrors = [];

  const browser = await chromium.launch({
    channel: 'chrome',
    headless: true,
    args: ['--use-angle=metal', '--enable-webgl', '--ignore-gpu-blocklist']
  });

  try {
    const context = await browser.newContext({
      viewport: { width: 1920, height: 1080 },
      deviceScaleFactor: 1
    });
    const page = await context.newPage();

    page.on('console', (msg) => {
      if (msg.type() === 'error') {
        consoleErrors.push(msg.text());
        console.error('[Browser Console Error]:', msg.text());
      }
    });

    page.on('pageerror', (err) => {
      pageErrors.push(err.message);
      console.error('[Browser Page Error]:', err.message);
    });

    await page.goto(url, { waitUntil: 'networkidle' });

    // Wait for GLB model and textures to finish loading in Three.js
    await page.waitForFunction(
      () => window.__catCafeApp && window.__catCafeApp.isLoaded === true,
      { timeout: 60000 }
    );

    // Warm up particle systems (steam + golden dust) for 1.2s
    await page.waitForTimeout(1200);

    // Inspect scene stats
    const stats = await page.evaluate(() => {
      const app = window.__catCafeApp;
      let meshCount = 0;
      const topNames = [];
      if (app.loadedRoot) {
        app.loadedRoot.children.forEach((c) => topNames.push(c.name));
        app.loadedRoot.traverse((n) => {
          if (n.isMesh) meshCount++;
        });
      }
      return {
        meshCount,
        catNodesBound: Array.from(app.catNodes.keys()),
        interactiveMeshCount: app.interactiveMeshes.length,
        steamCloudCount: app.atmosphere.steamClouds.length,
        sampleTopNames: topNames.slice(0, 20)
      };
    });
    console.log('[verify_threejs] Scene Diagnostics:', JSON.stringify(stats, null, 2));

    // 1. Master Overview (Option C Master Framing)
    await page.evaluate(() => {
      window.__catCafeApp.setPreset('master', true);
    });
    await page.waitForTimeout(450);
    const masterPath = path.join(RENDERS_DIR, `threejs_iter_${iterArg}_master.png`);
    await page.screenshot({ path: masterPath });
    console.log(`[verify_threejs] Saved ${masterPath}`);

    // 2. Barista Counter & Tuxedo Cat Closeup
    await page.evaluate(() => {
      window.__catCafeApp.setPreset('counter', true);
      window.__catCafeApp.triggerEspresso();
    });
    await page.waitForTimeout(550);
    const counterPath = path.join(RENDERS_DIR, `threejs_iter_${iterArg}_counter.png`);
    await page.screenshot({ path: counterPath });
    console.log(`[verify_threejs] Saved ${counterPath}`);

    // 3. Cat Trees & Back Wall Art Closeup
    await page.evaluate(() => {
      window.__catCafeApp.setPreset('cattrees', true);
    });
    await page.waitForTimeout(450);
    const cattreesPath = path.join(RENDERS_DIR, `threejs_iter_${iterArg}_cattrees.png`);
    await page.screenshot({ path: cattreesPath });
    console.log(`[verify_threejs] Saved ${cattreesPath}`);

    // 4. Sunlit Window Lounge & Floor Donut Bed Closeup
    await page.evaluate(() => {
      window.__catCafeApp.setPreset('window', true);
    });
    await page.waitForTimeout(450);
    const windowPath = path.join(RENDERS_DIR, `threejs_iter_${iterArg}_window.png`);
    await page.screenshot({ path: windowPath });
    console.log(`[verify_threejs] Saved ${windowPath}`);

    // 5. Interactive Cat Biography Card Active (clicking Yuzu #7 or Mochi #1)
    await page.evaluate(() => {
      window.__catCafeApp.selectCat('Cat_1_Mochi_Tuxedo', true);
    });
    await page.waitForTimeout(550);
    const interactionPath = path.join(RENDERS_DIR, `threejs_iter_${iterArg}_interaction.png`);
    await page.screenshot({ path: interactionPath });
    console.log(`[verify_threejs] Saved ${interactionPath}`);

    // 6. Master Overview with Interactive Lighting Studio Panel Open
    await page.evaluate(() => {
      window.__catCafeApp.setPreset('master', true);
      window.__catCafeApp.toggleLightingPanel(true);
    });
    await page.waitForTimeout(500);
    const lightingUiPath = path.join(RENDERS_DIR, `threejs_iter_${iterArg}_lighting_ui.png`);
    await page.screenshot({ path: lightingUiPath });
    console.log(`[verify_threejs] Saved ${lightingUiPath}`);

    if (saveFinal) {
      fs.copyFileSync(masterPath, path.join(RENDERS_DIR, 'threejs_final_master.png'));
      fs.copyFileSync(counterPath, path.join(RENDERS_DIR, 'threejs_final_counter.png'));
      fs.copyFileSync(cattreesPath, path.join(RENDERS_DIR, 'threejs_final_cattrees.png'));
      fs.copyFileSync(windowPath, path.join(RENDERS_DIR, 'threejs_final_window.png'));
      fs.copyFileSync(interactionPath, path.join(RENDERS_DIR, 'threejs_final_interaction.png'));
      fs.copyFileSync(lightingUiPath, path.join(RENDERS_DIR, 'threejs_final_lighting_ui.png'));
      console.log('[verify_threejs] Copied all 6 renders to renders/threejs_final_*.png');
    }

    if (consoleErrors.length > 0 || pageErrors.length > 0) {
      console.error(`[verify_threejs] FAILED with ${consoleErrors.length} console errors and ${pageErrors.length} page errors.`);
      process.exitCode = 1;
    } else {
      console.log('[verify_threejs] SUCCESS: 0 console errors, 0 page errors.');
    }
  } finally {
    await browser.close();
    await server.close();
  }
}

runVerification().catch((err) => {
  console.error('[verify_threejs] Unhandled Error:', err);
  process.exit(1);
});
