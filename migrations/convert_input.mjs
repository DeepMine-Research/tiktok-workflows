// Convert a saved TikTok Actor input locally (Node.js 18+).
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

function load(name) {
  return JSON.parse(readFileSync(new URL(name, import.meta.url), 'utf8'));
}
const { groups, profiles } = load('profiles.json');
const contracts = load('actor-input-contracts.json');
const tiktokUrl = /^https:\/\/(?:(?:www|m|vm|vt)\.)?tiktok\.com\/[^\s]+$/i;
const videoPath = /^\/@[^/]+\/(?:video|photo)\/[0-9]+\/?$/;
const profilePath = /^\/@[^/]+\/?$/;
const unset = {
  scrapeRelatedVideos: false, shouldDownloadVideos: false,
  shouldDownloadCovers: false, shouldDownloadSlideshowImages: false,
  shouldDownloadAvatars: false, shouldDownloadMusicCovers: false,
  scrapeRelatedSearchWords: false, scrapeAdditionalAuthorMeta: false,
  aiVideoDescription: false, aiVideoSummary: false,
  maxFollowersPerProfile: 0, maxFollowingPerProfile: 0,
  maxRepliesPerComment: 0, proxyCountryCode: 'None',
  downloadSubtitlesOptions: 'NEVER_DOWNLOAD_SUBTITLES',
};
const has = (object, key) => Object.hasOwn(object, key);
const object = (value) => value !== null && typeof value === 'object' && !Array.isArray(value);
const integer = Number.isSafeInteger;

function check(value, spec) {
  switch (spec.type) {
    case 'integer':
      return integer(value) && value >= (spec.minimum ?? value) && value <= (spec.maximum ?? value);
    case 'boolean':
      return typeof value === 'boolean';
    case 'string':
      return typeof value === 'string'
        && (!spec.enum || spec.enum.includes(value))
        && (!spec.pattern || new RegExp(spec.pattern).test(value))
        && [...value].length >= (spec.minLength ?? 0)
        && [...value].length <= (spec.maxLength ?? Infinity);
    case 'array':
      return Array.isArray(value) && value.length >= (spec.minItems ?? 0)
        && value.length <= (spec.maxItems ?? Infinity)
        && (!spec.uniqueItems || new Set(value).size === value.length)
        && (!spec.items || value.every((item) => check(item, spec.items)));
    case 'object':
      return object(value);
    default:
      return false;
  }
}

export function validateInput(actor, payload, schemas = contracts) {
  const contract = schemas[actor];
  const missing = (contract.required ?? []).filter((key) => !has(payload, key));
  if (missing.length) throw new Error('Missing required field(s): ' + missing.join(', ') + '.');
  for (const [key, value] of Object.entries(payload)) {
    if (!has(contract.properties, key) || !check(value, contract.properties[key])) {
      throw new Error('Field ' + key + ' does not fit the input schema for ' + actor + '.');
    }
  }
}

function convertValue(key, value, kind, warn) {
  if (object(kind)) {
    if (typeof value === 'string' && has(kind, value)) return kind[value];
    throw new Error(key + ' has no equivalent setting.');
  }
  if (['list', 'mixedUrls', 'videoUrls', 'profileUrls'].includes(kind) && Array.isArray(value)) {
    return [...new Set(value.flatMap((item) => {
      if (kind !== 'list' && object(item)) {
        if (!has(item, 'url') || Object.keys(item).length !== 1) {
          throw new Error(key + ' URL objects must contain only url.');
        }
        item = item.url;
      }
      if (typeof item !== 'string' || !item.trim()) throw new Error(key + ' must contain nonempty strings.');
      item = item.trim();
      if (kind !== 'list') {
        if (!tiktokUrl.test(item)) throw new Error(key + ' must contain HTTPS TikTok URLs.');
        const url = new URL(item);
        const path = url.pathname.replace(/\/+$/, '');
        const short = ['vm.tiktok.com', 'vt.tiktok.com'].includes(url.hostname) || path.startsWith('/t/');
        const video = short || videoPath.test(path);
        const profile = profilePath.test(path);
        const mixed = path.startsWith('/tag/') || path.startsWith('/music/')
          || (['/search', '/search/top', '/search/video'].includes(path) && url.searchParams.getAll('q').some(Boolean));
        if ((kind === 'videoUrls' && !video) || (kind === 'profileUrls' && !profile)
          || (kind === 'mixedUrls' && !video && !profile && !mixed)) {
          warn(key + ' contains a TikTok URL type with no equivalent.');
          return [];
        }
      }
      return [item];
    }))];
  }
  if (kind === 'text' && typeof value === 'string') return value.trim();
  if ((kind === 'integer' && integer(value)) || (kind === 'boolean' && typeof value === 'boolean')) return value;
  throw new Error(key + ' must be a ' + kind + '.');
}

export function convertInput(profile, source, { strict = false } = {}) {
  if (!object(source)) throw new Error('Input must be a JSON object.');
  if (!has(profiles, profile)) throw new Error('Unknown conversion profile.');
  const spec = profiles[profile];
  const { actor, special } = spec;
  const fields = Object.assign({}, ...(spec.groups ?? []).map((name) => groups[name]), spec.fields);
  const input = {};
  const ignored = new Set();
  const warnings = [];

  if (special === 'clockworksVideo') {
    ignored.add('scrapeRelatedVideos').add('resultsPerPage');
    if (source.scrapeRelatedVideos === true) {
      const count = has(source, 'resultsPerPage') ? source.resultsPerPage : 1;
      if (!integer(count) || count < 1) throw new Error('resultsPerPage must be a positive integer.');
      input.relatedVideos = Math.min(count, 30);
      if (count > 30) warnings.push('Related video count was reduced to 30 per post.');
    } else if (has(source, 'scrapeRelatedVideos') && source.scrapeRelatedVideos !== false) {
      throw new Error('scrapeRelatedVideos must be a boolean.');
    }
  }

  if (special === 'clockworksComments' || special === 'apidojoComments') {
    const clockworks = special === 'clockworksComments';
    const total = clockworks ? 'commentsPerPost' : 'maxCommentsPerPost';
    const top = 'topLevelCommentsPerPost';
    const replies = source.maxRepliesPerComment;
    if (has(source, 'maxRepliesPerComment') && (!integer(replies) || replies < 0)) {
      throw new Error('maxRepliesPerComment must be a nonnegative integer.');
    }
    const include = clockworks ? replies > 0 : has(source, 'includeReplies') ? source.includeReplies : false;
    if (typeof include !== 'boolean') throw new Error('includeReplies must be a boolean.');
    input.includeReplies = include;
    if (include && replies) input.maxRepliesPerComment = replies;
    else if (include) warnings.push('Set a per-thread reply limit; the destination uses its own default.');
    ignored.add(clockworks ? top : 'includeReplies').add(total).add('maxRepliesPerComment');
    for (const key of clockworks ? [total, top] : [total]) {
      if (has(source, key) && (!integer(source[key]) || source[key] < 1)) {
        throw new Error(key + ' must be a positive integer.');
      }
    }
    if (include && has(source, total)) {
      warnings.push(total + ' counts replies; maxCommentsPerVideo counts top-level comments only.');
    }
    const cap = clockworks && !include && has(source, top) && has(source, total)
      ? Math.min(source[top], source[total])
      : clockworks ? source[top] ?? source[total] : source[total];
    if (cap !== undefined) input.maxCommentsPerVideo = cap;
  }

  for (const key of Object.keys(source).sort()) {
    const value = source[key];
    if (ignored.has(key) || value === null || (Array.isArray(value) && !value.length)) continue;
    if (has(fields, key)) {
      let [target, kind] = fields[key];
      if (key === 'searchSection' && value === '/user') throw new Error('Creator search needs the TikTok User Search Actor.');
      if (value === '' && kind === 'text') continue;
      let converted;
      try {
        converted = convertValue(key, value, kind, (message) => warnings.push(message));
      } catch (error) {
        if (object(kind) && typeof value === 'string') {
          warnings.push(error.message);
          continue;
        }
        throw error;
      }
      if (target === null || converted === null || converted === '') continue;
      if (spec.rename && has(spec.rename, target)) target = spec.rename[target];
      input[target] = Array.isArray(converted) ? [...new Set([...(input[target] ?? []), ...converted])] : converted;
    } else if (value !== '' && !(has(unset, key) && value === unset[key])) {
      warnings.push(key + ' was not mapped; review it before switching.');
    }
  }

  if (!spec.sources.some((key) => input[key]?.length)) {
    throw new Error('No supported TikTok source found for this conversion profile.');
  }
  const completed = { ...spec.defaults, ...(input.profiles?.length ? spec.defaultForProfile : {}), ...input };
  validateInput(actor, completed);
  if (strict && warnings.length) throw new Error(warnings.join(' '));
  return { actor, input: completed, warnings };
}

function main(args) {
  const strict = args.includes('--strict');
  const [profile, file, extra] = args.filter((arg) => arg !== '--strict');
  if (!profile || !file || extra || args.includes('--help') || args.includes('-h')) {
    console.error('Usage: node migrations/convert_input.mjs PROFILE FILE|- [--strict]');
    console.error('Profiles: ' + Object.keys(profiles).join(', '));
    return args.includes('--help') || args.includes('-h') ? 0 : 2;
  }
  try {
    const { actor, input, warnings } = convertInput(profile, JSON.parse(readFileSync(file === '-' ? 0 : file, 'utf8')), { strict });
    console.error('Target: ' + actor);
    for (const warning of warnings) console.error('Warning: ' + warning);
    console.log(JSON.stringify(input, null, 2));
    return 0;
  } catch (error) {
    // Recent Node releases can include input fragments in JSON parse errors.
    console.error('Error: ' + (error instanceof SyntaxError ? 'Could not parse the JSON input.' : error.message));
    return 1;
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  process.exitCode = main(process.argv.slice(2));
}
