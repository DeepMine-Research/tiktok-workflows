// Run a small TikTok keyword search and print JSON Lines (Node.js 18+).
import { readFile } from 'node:fs/promises';

const endpoint = 'https://api.apify.com/v2/actors/deepmine~tiktok-search-api/run-sync-get-dataset-items'
  + '?timeout=90&maxTotalChargeUsd=0.10&format=json&clean=true&limit=100';

async function main() {
  const token = process.env.APIFY_TOKEN;
  if (!token) throw new Error('Set APIFY_TOKEN before running this example.');
  const body = await readFile(new URL('./search-input.json', import.meta.url), 'utf8');
  let response;
  try {
    response = await fetch(endpoint, {
      method: 'POST',
      headers: { Authorization: 'Bearer ' + token, 'Content-Type': 'application/json' },
      body,
      signal: AbortSignal.timeout(110_000),
    });
  } catch {
    throw new Error('Lost contact with Apify. Check your Apify Runs page before retrying.');
  }
  if (!response.ok) throw new Error('Apify returned HTTP ' + response.status + '. Check your Apify Runs page before retrying.');
  const rows = await response.json().catch(() => null);
  if (!Array.isArray(rows)) throw new Error('Expected an Apify dataset array.');
  for (const row of rows) console.log(JSON.stringify(row));
  if (!rows.length) console.error('The Actor returned no rows.');
}

main().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
