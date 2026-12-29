/**
 * Hold the patched build dependencies of the native shader converter.
 *
 * milkdrop-shader-converter 0.0.8 requests cmake-js 3.7.3. That release locks
 * tar and unzipper below every patched version. package.json overrides
 * cmake-js. These tests run the overridden tool.
 */
const assert = require('node:assert/strict');
const { spawnSync } = require('node:child_process');
const crypto = require('node:crypto');
const fs = require('node:fs');
const http = require('node:http');
const os = require('node:os');
const path = require('node:path');
const test = require('node:test');
const zlib = require('node:zlib');

const lock = require('../package-lock.json');
const manifest = require('../package.json');

const REPO_ROOT = path.join(__dirname, '..');
const CMAKE_JS_BIN = path.join(REPO_ROOT, 'node_modules', 'cmake-js', 'bin', 'cmake-js');
const TAR_BLOCK_BYTES = 512;
const HEADER_TEXT = '#define NODE_MAJOR_VERSION 22\n';
// First release outside every advisory range that names the package.
const PATCHED_FLOORS = { 'cross-spawn': '7.1.1', tar: '8.0.2', unzipper: '0.12.5' };

/** Return one ustar entry with its padded body. */
function buildTarEntry(name, text) {
  const body = Buffer.from(text);
  const header = Buffer.alloc(TAR_BLOCK_BYTES);
  header.write(name, 0);
  header.write('0000644\0', 100);
  header.write('0000000\0', 108);
  header.write('0000000\0', 116);
  header.write(`${body.length.toString(8).padStart(11, '0')}\0`, 124);
  header.write('00000000000\0', 136);
  header.write('        ', 148);
  header.write('0', 156);
  header.write('ustar\0' + '00', 257);
  const checksum = header.reduce((total, byte) => total + byte, 0);
  header.write(`${checksum.toString(8).padStart(6, '0')}\0 `, 148);
  const paddingBytes = (TAR_BLOCK_BYTES - (body.length % TAR_BLOCK_BYTES)) % TAR_BLOCK_BYTES;
  return Buffer.concat([header, body, Buffer.alloc(paddingBytes)]);
}

/** Return a gzip tar archive of the name and text pairs. */
function buildTgz(entries) {
  const blocks = entries.map(([name, text]) => buildTarEntry(name, text));
  return zlib.gzipSync(Buffer.concat([...blocks, Buffer.alloc(TAR_BLOCK_BYTES * 2)]));
}

/** Serve one archive on loopback and pass its URL and a target to the action. */
async function withServedArchive(archive, action) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'converter-archive-'));
  const target = path.join(root, 'out');
  fs.mkdirSync(target);
  const server = http.createServer((request, response) => response.end(archive));
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  try {
    await action(`http://127.0.0.1:${server.address().port}/archive`, target);
  } finally {
    server.closeAllConnections();
    await new Promise(resolve => server.close(resolve));
    fs.rmSync(root, { recursive: true });
  }
}

/** Return the version of every locked copy of a package by lockfile key. */
function readLockedVersions(name) {
  const suffix = `node_modules/${name}`;
  return Object.entries(lock.packages)
    .filter(([key]) => key === suffix || key.endsWith(`/${suffix}`))
    .map(([key, entry]) => [key, entry.version]);
}

/** Return whether a dotted numeric version reaches the floor. */
function isAtLeast(version, floor) {
  const actual = version.split('.').map(Number);
  const minimum = floor.split('.').map(Number);
  const index = actual.findIndex((part, position) => part !== minimum[position]);
  return index === -1 || actual[index] > minimum[index];
}

/** Return the cmake-js options of the documented converter build command. */
function readDocumentedOptions() {
  const source = fs.readFileSync(path.join(REPO_ROOT, 'tools', 'convert-milk-presets.js'), 'utf8');
  const command = source.match(/npx cmake-js (compile .*)$/m);
  assert.ok(command, 'the converter header documents no build command');
  return command[1].match(/"[^"]*"|\S+/g).map(option => option.replaceAll('"', ''));
}

test('lockfile excludes vulnerable versions', function excludeVulnerableVersions() {
  for (const [name, floor] of Object.entries(PATCHED_FLOORS)) {
    for (const [key, version] of readLockedVersions(name)) {
      assert.ok(isAtLeast(version, floor), `${key} ${version} is below ${floor}`);
    }
  }
});

test('cmake-js override matches lock', function matchCmakeOverride() {
  assert.deepEqual(readLockedVersions('cmake-js'), [['node_modules/cmake-js', manifest.overrides['cmake-js']]]);
});

test('documented build options parse', function parseDocumentedOptions() {
  // --help validates every option and exits before any download or build.
  const result = spawnSync(process.execPath, [CMAKE_JS_BIN, ...readDocumentedOptions(), '--help'], { encoding: 'utf8' });
  assert.equal(result.status, 0, result.stderr);
  assert.doesNotMatch(result.stdout + result.stderr, /Unknown option/);
});

test('downloader extracts filtered headers', async function extractFilteredHeaders() {
  const Downloader = require('cmake-js/lib/downloader');
  const archive = buildTgz([['node-v22/include/node.h', HEADER_TEXT], ['node-v22/README.md', 'skip']]);
  const expected = crypto.createHash('sha256').update(archive).digest('hex');
  await withServedArchive(archive, async (url, target) => {
    const sum = await new Downloader().downloadTgz(url, {
      hash: 'sha256', sum: expected, cwd: target, strip: 1, filter: entry => path.extname(entry) === '.h',
    });
    assert.equal(sum, expected);
    assert.equal(fs.readFileSync(path.join(target, 'include', 'node.h'), 'utf8'), HEADER_TEXT);
    assert.equal(fs.existsSync(path.join(target, 'README.md')), false);
  });
});
