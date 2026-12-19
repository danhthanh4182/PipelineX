#!/usr/bin/env node
import { spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { mkdir, mkdtemp, readFile, rename, rmdir, stat, unlink, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const validator = fileURLToPath(new URL('./validate_safe_zone.py', import.meta.url));
const renderer = fileURLToPath(new URL('./render_dual.sh', import.meta.url));
const manifestName = 'safezone.manifest.json';
const windows = process.platform === 'win32';
const gitBash = path.join(process.env.ProgramFiles || 'C:\\Program Files', 'Git', 'bin', 'bash.exe');
const bash = process.env.SAFEZONE_BASH || (windows && existsSync(gitBash) ? gitBash : 'bash');
const python = process.env.SAFEZONE_PYTHON || 'python3';

function run(command, args, capture = false) {
  const result = spawnSync(command, args, {
    encoding: 'utf8',
    stdio: capture ? ['ignore', 'pipe', 'pipe'] : ['ignore', 'inherit', 'inherit'],
    maxBuffer: 8 * 1024 * 1024,
    env: { ...process.env, SAFEZONE_PYTHON: python },
  });
  if (result.error) throw result.error;
  if (result.status !== 0) {
    const details = result.stderr?.trim();
    const error = new Error(details || `${command} dừng với ${result.signal || `mã ${result.status}`}.`);
    error.exitCode = result.status || 2;
    throw error;
  }
  return result.stdout;
}

function jobPath(job, key, base) {
  const value = job[key];
  if (typeof value !== 'string' || !value.trim()) throw new Error(`job.${key} cần một đường dẫn.`);
  return path.resolve(base, value);
}

const bashPath = (file) => windows ? file.replaceAll('\\', '/') : file;

async function removeFile(file) {
  try {
    await unlink(file);
  } catch (error) {
    if (error.code !== 'ENOENT') throw error;
  }
}

async function main(args) {
  if (args.length === 1 && ['--help', '-h'].includes(args[0])) {
    console.log('Usage: node scripts/pipelinex_adapter.mjs job.json [--check]');
    return;
  }
  const [file, option] = args;
  if (!file || args.length > 2 || (option && option !== '--check')) {
    throw new Error('Usage: node scripts/pipelinex_adapter.mjs job.json [--check]');
  }

  const jobFile = path.resolve(file);
  const job = JSON.parse((await readFile(jobFile, 'utf8')).replace(/^\uFEFF/, ''));
  if (!job || Array.isArray(job) || typeof job !== 'object') throw new Error('job.json cần một đối tượng JSON.');
  const base = path.dirname(jobFile);
  const input = jobPath(job, 'input', base);
  const output = jobPath(job, 'outputDir', base);

  // Validate the original JSON so that JavaScript's numeric parsing cannot round box coordinates.
  const gate = JSON.parse(run(python, [validator, '--boxes', jobFile, '--json'], true));
  console.log(`Gate PASS: ${gate.checkedBoxes} box, ${gate.platform} ${gate.size}`);
  if (option === '--check') return;

  if (!(await stat(input)).isFile()) throw new Error(`Input cần là file video: ${input}`);
  await mkdir(output, { recursive: true });
  const renderDir = await mkdtemp(path.join(output, 'render-'));
  const pendingManifest = path.join(renderDir, manifestName);
  const files = Object.fromEntries(
    ['frameless', 'framed', 'debug'].map((kind) => [kind, `${kind}_${gate.size}.mp4`]),
  );
  let published = false;
  try {
    run(bash, [bashPath(renderer), bashPath(input), bashPath(renderDir), gate.platform, '--size', gate.size]);

    for (const name of Object.values(files)) {
      const media = await stat(path.join(renderDir, name));
      if (!media.isFile() || media.size === 0) throw new Error(`Đầu ra rỗng hoặc không hợp lệ: ${name}`);
    }
    const manifest = {
      schemaVersion: 1,
      platform: gate.platform,
      size: gate.size,
      width: gate.width,
      height: gate.height,
      checkedBoxes: gate.checkedBoxes,
      outputs: Object.fromEntries(
        Object.entries(files).map(([kind, name]) => [kind, `${path.basename(renderDir)}/${name}`]),
      ),
    };
    await writeFile(pendingManifest, `${JSON.stringify(manifest, null, 2)}\n`, { flag: 'wx' });
    const manifestFile = path.join(output, manifestName);
    await rename(pendingManifest, manifestFile);
    published = true;
    console.log(manifestFile);
  } finally {
    if (!published) {
      try {
        for (const name of Object.values(files)) await removeFile(path.join(renderDir, name));
        await removeFile(pendingManifest);
        await rmdir(renderDir);
      } catch (error) {
        console.error(`Còn file tạm trong ${renderDir}: ${error.message}`);
      }
    }
  }
}

try {
  await main(process.argv.slice(2));
} catch (error) {
  console.error(`PipelineX safe-zone: ${error.message}`);
  process.exitCode = error.exitCode || 2;
}
