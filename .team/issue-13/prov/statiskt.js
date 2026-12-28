// Kriterium 1, 2, 3, 11 och CI-jobbet web. Körs i node:20-alpine efter npm ci, build och audit.
const fs = require('fs');
const read = (f) => fs.readFileSync(f, 'utf8');
const check = (nr, ok, text) => console.log(`${ok ? 'OK ' : 'RÖD'} ${nr}: ${text}`);

const pkg = JSON.parse(read('/src/package.json'));
const lock = JSON.parse(read('/src/package-lock.json')).packages;
const bas = JSON.parse(read('/bas-lock.json')).packages;
const v = (n) => (lock[`node_modules/${n}`] || {}).version;

check(1, pkg.dependencies.next === '14.2.35', `package.json next = ${pkg.dependencies.next}`);
check(1, v('next') === '14.2.35', `låsfilen next = ${v('next')}`);
check(1, pkg.dependencies.react === '18.3.1' && v('react') === '18.3.1', `react = ${v('react')}`);
const tillatna = /^(node_modules\/(next|@next\/env|@next\/swc-[^/]+|nanoid|source-map-js))?$/;
const andrade = [...new Set([...Object.keys(lock), ...Object.keys(bas)])]
  .filter((k) => JSON.stringify(lock[k]) !== JSON.stringify(bas[k]));
const utanfor = andrade.filter((k) => !tillatna.test(k));
check(1, utanfor.length === 0, `låsfilens diff utanför next, nanoid, source-map-js: ${utanfor.join(' ') || 'inget'}`);
const rot = (o) => JSON.stringify({ ...o[''], dependencies: { ...o[''].dependencies, next: null } });
check(1, rot(lock) === rot(bas), 'övriga direkta beroenden oförändrade');

check(2, read('/tmp/ci.rc').trim() === '0', 'npm ci lyckas');
const varningar = read('/tmp/ci.log').split('\n').filter((l) => /^npm warn deprecated next@/i.test(l));
check(2, varningar.length === 0, `npm warn deprecated next@: ${varningar.length} rader`);

// Utan svar från registret saknas `vulnerabilities`: då är kontrollerna röda, inte tomt gröna.
let audit = null;
try { audit = JSON.parse(read('/tmp/audit.json')).vulnerabilities || null; } catch {}
const flaggade = Object.keys(audit || {}).sort();
check(3, audit !== null, 'audit gav ett svar');
for (const n of ['nanoid', 'source-map-js'])
  check(3, audit !== null && !flaggade.includes(n), `audit flaggar inte ${n}`);
const ovantade = flaggade.filter((n) => !['next', 'postcss', 'nanoid', 'source-map-js'].includes(n));
check(3, audit !== null && ovantade.length === 0, `flaggade: ${flaggade.join(', ')}`);

check(10, read('/tmp/build.rc').trim() === '0', 'CI-jobbet web: npm run build');

const rubriker = read('/CHANGELOG.md').split(/^## /m).slice(1);
const forsta = rubriker[0] || '';
check(11, forsta.startsWith('[Unreleased]') && /next/i.test(forsta) && forsta.includes('14.2.35'),
  `första rubriken i CHANGELOG: ${forsta.split('\n')[0]}`);
