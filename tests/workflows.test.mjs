import { strict as assert } from 'node:assert';
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { convertInput, validateInput } from '../migrations/convert_input.mjs';

const root = dirname(dirname(fileURLToPath(import.meta.url)));
const read = (path) => readFileSync(resolve(root, path), 'utf8');
const json = (path) => JSON.parse(read(path));
const contracts = json('migrations/actor-input-contracts.json');
const upstream = process.env.TIKTOK_ACTOR_SOURCE_ROOT;
const suffix = process.env.TIKTOK_ACTOR_SOURCE_SUFFIX || '';
const local = upstream
  ? Object.fromEntries(Object.keys(contracts).map((actor) => [
    actor, JSON.parse(readFileSync(resolve(upstream, actor.split('/')[1] + suffix, '.actor', 'input_schema.json'), 'utf8')),
  ]))
  : contracts;
const videoId = '7655004069190192398';
const videoUrl = 'https://www.tiktok.com/@zachking/video/' + videoId;

function fromDocs() {
  const pattern = /\x60\x60\x60json\n(.*?)\n\x60\x60\x60\s*To [^\n]+profile \x60(.*?)\x60:\s*\x60\x60\x60json\n(.*?)\n\x60\x60\x60/gs;
  return ['clockworks', 'apidojo'].flatMap((name) =>
    [...read('migrations/from-' + name + '.md').matchAll(pattern)],
  );
}

test('all documented migrations match the Node CLI and real Actor inputs', () => {
  const tested = new Set();
  for (const [, before, profile, after] of fromDocs()) {
    const { actor, input, warnings } = convertInput(profile, JSON.parse(before), { strict: true });
    assert.deepEqual(input, JSON.parse(after), profile);
    assert.deepEqual(warnings, []);
    validateInput(actor, input, local);
    tested.add(profile);
  }
  assert.deepEqual(tested, new Set(Object.keys(json('migrations/profiles.json').profiles)));
  const output = execFileSync(process.execPath, ['migrations/convert_input.mjs', 'apidojo-search', '-', '--strict'], {
    input: '{"keywords":["coffee"],"maxItems":10}', cwd: root, encoding: 'utf8', stdio: ['pipe', 'pipe', 'pipe'],
  });
  assert.deepEqual(JSON.parse(output), { keywords: ['coffee'], maxVideosPerKeyword: 20, maxVideosTotal: 10 });
});

test('converter does not hide unsupported filters, broaden strict replies, or trust URL lookalikes', () => {
  assert.throws(() => convertInput('apidojo-search', { keywords: ['coffee'], dateRange: 'YESTERDAY' }, { strict: true }), /no equivalent/);
  assert.throws(() => convertInput('clockworks-search', { searchQueries: ['coffee'], videoSearchSorting: 'MOST_LIKED' }, { strict: true }), /no equivalent/);
  assert.throws(() => convertInput('apidojo', { startUrls: [{ url: 'https://www.tiktok.com.attacker.example/@nasa' }] }), /HTTPS TikTok/);
  assert.throws(() => convertInput('clockworks-hashtag', { hashtags: ['coffeetok'], resultsPerPage: 5001 }), /input schema/);
  const draft = convertInput('apidojo-comments', { postURLs: [videoUrl], includeReplies: true, maxCommentsPerPost: 5, maxRepliesPerComment: 2 });
  assert.deepEqual(draft.input, { videos: [videoUrl], includeReplies: true, maxCommentsPerVideo: 5, maxRepliesPerComment: 2 });
  assert.match(draft.warnings[0], /counts replies/);
  validateInput(draft.actor, draft.input, local);
});

const trend = json('n8n/tiktok-trend-alerts-slack-sheets.json');
const creator = json('n8n/tiktok-creator-tracker-notion.json');
const node = (workflow, name) => workflow.nodes.find((item) => item.name === name);

function evaluate(workflow, name, { body, linked = {}, current, state = {}, configureNotion = false } = {}) {
  let src = node(workflow, name).parameters.jsCode;
  if (configureNotion) src = src.replace('REPLACE_WITH_NOTION_DATA_SOURCE_ID', '00000000-0000-4000-8000-000000000001');
  const first = (value) => ({ json: value });
  const lookup = (label) => ({ first: () => first(linked[label]), item: first(linked[label]), all: () => linked[label].map(first) });
  const run = new Function('$input', '$', '$json', '$getWorkflowStaticData', src);
  return run({ first: () => first({ body }) }, lookup, current, () => state);
}

test('templates are inactive, wired to existing nodes, credential-free, and use schema inputs', () => {
  for (const workflow of [trend, creator]) {
    assert.equal(workflow.active, false);
    assert.equal(workflow.settings.timezone, 'UTC');
    const names = new Set(workflow.nodes.map((item) => item.name));
    assert.equal(names.size, new Set(workflow.nodes.map((item) => item.id)).size);
    for (const [source, edges] of Object.entries(workflow.connections)) {
      assert.ok(names.has(source));
      for (const edge of edges.main.flat()) assert.ok(names.has(edge.node), edge.node);
    }
    for (const item of workflow.nodes) {
      assert.equal(item.credentials, undefined);
      if (item.type.endsWith('.code')) new Function(item.parameters.jsCode);
      if (!item.parameters.url?.includes('api.apify.com')) continue;
      const url = new URL(item.parameters.url);
      assert.equal(url.searchParams.get('maxTotalChargeUsd'), '0.10');
      const slug = url.pathname.split('/')[3].replace('~', '/');
      const body = item.name === 'Read TikTok Transcripts'
        ? new Function('$json', 'return (' + item.parameters.jsonBody.slice(3, -2) + ')')({ videos: [videoUrl] })
        : JSON.parse(item.parameters.jsonBody);
      validateInput(slug, body, local);
    }
  }
  validateInput('deepmine/tiktok-search-api', json('examples/search-input.json'), local);
});

test('trend filter rejects unqualified and spoofed rows, and Slack skips sent IDs', () => {
  const raw = [
    { id: videoId, url: videoUrl + '?track=foo', plays: 200_000, matchedKeywords: ['coffee', '#coffeetok'] },
    { id: videoId, url: videoUrl, plays: 100_000 },
    { url: videoUrl.replace(videoId, '1111111111111111111'), plays: 99_999 },
    { url: videoUrl.replace('tiktok.com', 'tiktok.com.invalid'), plays: 800_000 },
    { url: videoUrl.replace(videoId, '1111111111111111111'), plays: 300_000, id: videoId },
  ];
  const [row, extra] = evaluate(trend, 'Select Viral Videos', { body: raw });
  assert.equal(extra, undefined);
  assert.equal(row.json.tiktok_url, videoUrl);
  assert.equal(row.json.plays, 200_000);
  assert.equal(row.json.search_terms, 'coffee, #coffeetok');
  const linked = { 'Select Viral Videos': [row.json] };
  const [digest] = evaluate(trend, 'Build Slack Digest', { linked });
  assert.deepEqual(digest.json.videoIds, [videoId]);
  const state = {};
  evaluate(trend, 'Remember Sent Videos', { state, linked: { 'Build Slack Digest': digest.json } });
  assert.deepEqual(evaluate(trend, 'Build Slack Digest', { linked, state }), []);
});

test('creator tracker preserves uncaptured transcripts and prepares create and update requests', () => {
  const [selection] = evaluate(creator, 'Pick Videos for Captions', {
    body: [{ videoUrl: 'https://invalid.example' }, { videoId, videoUrl, plays: 0 }, { videoId, videoUrl }],
  });
  assert.deepEqual(selection.json.videos, [videoUrl]);
  const linked = { 'Pick Videos for Captions': selection.json };
  const [missing] = evaluate(creator, 'Build Notion Rows', { body: [], linked, configureNotion: true });
  assert.equal(missing.json.properties.Transcript, undefined);
  assert.equal(missing.json.properties.Plays.number, 0);
  assert.equal(missing.json.properties['Caption Status'].rich_text[0].text.content, 'Not returned this run');
  const [found] = evaluate(creator, 'Build Notion Rows', {
    body: [{ videoId, videoUrl, language: 'en', transcript: '🎵'.repeat(4000) }], linked, configureNotion: true,
  });
  const transcript = found.json.properties.Transcript.rich_text;
  assert.ok(transcript.every((part) => part.text.content.length <= 2000));
  assert.equal(transcript.map((part) => part.text.content).join(''), '🎵'.repeat(4000));

  const references = { 'Build Notion Rows': found.json };
  const created = evaluate(creator, 'Prepare Notion Upsert', { current: { results: [] }, linked: references }).json;
  assert.equal(created.method, 'POST');
  assert.equal(created.body.parent.data_source_id, found.json.dataSourceId);
  const id = '00000000-0000-4000-8000-000000000002';
  const updated = evaluate(creator, 'Prepare Notion Upsert', { current: { results: [{ id }] }, linked: references }).json;
  assert.equal(updated.method, 'PATCH');
  assert.equal(updated.pagePath, 'pages/' + id);
  assert.equal(updated.body.parent, undefined);
  assert.throws(() => evaluate(creator, 'Prepare Notion Upsert', { current: { results: [{ id }, { id }] }, linked: references }), /duplicate/);
});
