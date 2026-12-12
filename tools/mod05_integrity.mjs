// Offline validation only. Node 24+. No serial access or firmware output.
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { createHash } from 'node:crypto';
import { stripTypeScriptTypes } from 'node:module';
import assert from 'node:assert/strict';

const revision = 'b11d04fbdd1cd4612b6d02c147bf490a8688de58';
const verifierHash = '86637fd58fd00a6a6699d59ac2de2d456d007e18b8a77683e0f416789a8e3d12';
const catalogHash = '943ceeff42a524b9cb4066c4528edc6bd463279d734555652e6af64f3ff55cdf';
const stockHash = 'c502f9f2220d876cd7cfbb5a0184dc3a5f437c1aa5487dba9cc77a249c5ff4df';
const sha = bytes => createHash('sha256').update(bytes).digest('hex');

function pinned(path, expected) {
  const bytes = readFileSync(path);
  assert.equal(sha(bytes), expected, 'Unexpected input digest: ' + path);
  return bytes;
}

async function check(root, file) {
  const stock = new Uint8Array(pinned(file, stockHash));
  assert.equal(stock.length, 990848);
  const catalog = JSON.parse(pinned(join(root, 'data/update-catalog/uvl15w.json'), catalogHash));
  const source = pinned(join(root, 'modules/update-package/package-integrity.ts'), verifierHash);
  // Import the exact verified bytes without executing project setup or resolving dependencies.
  const js = stripTypeScriptTypes(source.toString('utf8'));
  const { validateFirmwareIntegrity } = await import('data:text/javascript;base64,' + Buffer.from(js).toString('base64'));
  assert.equal(validateFirmwareIntegrity(stock), true, 'Stock check failed');
  const rejected = [];
  for (const index of [0, 16, 2064, stock.length - 1]) {
    const copy = stock.slice();
    copy[index] ^= 1;
    assert.equal(validateFirmwareIntegrity(copy), false, 'Mutation unexpectedly accepted');
    rejected.push(index);
  }
  assert.equal(sha(stock), stockHash);
  const firs = catalog.packages.filter(p => p.fileType === 'fir');
  return {
    source: 'erkanercan/73kit', revision, verifier_sha256: verifierHash,
    catalog_sha256: catalogHash, stock_sha256: stockHash, stock_bytes: stock.length,
    stock_integrity_passed: true, rejected_single_bit_changes_at_file_offsets: rejected,
    catalog_firmware_versions: firs.map(p => p.version),
    stock_catalog_entry: firs.some(p => p.sha256 === stockHash),
    application_patch_location: null, modified_firmware_generated: false,
    physical_recovery_verified: false, flash_allowed: false, decision: 'NO_GO'
  };
}

try {
  if (process.argv.length !== 4) throw Error('Usage: node tools/mod05_integrity.mjs 73KIT_ROOT STOCK_FIR');
  console.log(JSON.stringify(await check(...process.argv.slice(2)), null, 2));
  process.exitCode = 1; // Completed evidence report. Release remains blocked.
} catch (error) {
  console.error(error.message);
  process.exitCode = 2;
}
