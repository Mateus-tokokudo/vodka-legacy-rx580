// Run from the exact v0.10.0 reconstructed source with Node.js 24.
// Usage: node /path/to/this-file.mjs /path/to/source/launcher
import { registerHooks } from 'node:module';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
if (process.argv.length !== 3) throw new Error('Require exact source launcher directory');
registerHooks({ resolve(specifier, context, next) {
  return next(specifier === './controls' ? specifier + '.ts' : specifier, context);
}});
const { evaluateConfigFit } = await import(pathToFileURL(resolve(process.argv[2], 'src/budget.ts')));
const hw = { gpu: 'AMD Radeon RX 570', arch: 'unknown', vendorId: 0x1002, vramBytes: 4 * 2 ** 30 };
for (const resolution of ['1920x1080', '1280x720']) {
  for (const mode of ['quality', 'performance', 'ultra performance']) {
    for (const texture_detail of ['default', '2 levels down']) {
      const cfg = { launch: { console: 'series-s', resolution, dlssPreset: 'default', rrPreset: 'auto', dlssInt8: 'off' }, paths: { dataDir: 'data' } };
      const settings = { upscaler: 'fsr', upscaler_mode: mode, frame_generation: 'off', texture_detail };
      const v = evaluateConfigFit(hw, cfg, settings);
      console.log(JSON.stringify({ resolution, mode, texture_detail, estimateMiB: Math.round(v.estimated_gb * 1024), budgetMiB: Math.round(v.budget_gb * 1024), verdict: v.verdict, trim: v.trim_actions }));
    }
  }
}
