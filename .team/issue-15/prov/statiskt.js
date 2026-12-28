// Kriterium 1, 2, 3 och 13. Körs i node:20-alpine efter npm ci, build och audit.
const fs = require('fs');
const read = (f) => fs.readFileSync(f, 'utf8');
const check = (nr, ok, text) => console.log(`${ok ? 'OK ' : 'RÖD'} ${nr}: ${text}`);

const pkg = JSON.parse(read('/src/web/package.json'));
const lock = JSON.parse(read('/src/web/package-lock.json')).packages;
const v = (n) => (lock[`node_modules/${n}`] || {}).version;
const next165 = (s) => /^16\.5\.(\d+)$/.test(s || '') && Number(s.split('.')[2]) >= 3;

check(1, next165(pkg.dependencies.next), `package.json next = ${pkg.dependencies.next}`);
check(1, v('next') === pkg.dependencies.next && next165(v('next')), `låsfilen next = ${v('next')}`);
for (const n of ['react', 'react-dom'])
  check(1, pkg.dependencies[n] === '19.3.1' && v(n) === '19.3.1', `${n}: package.json ${pkg.dependencies[n]}, låsfilen ${v(n)}`);
check(1, /^19\./.test(v('@types/react') || ''), `@types/react = ${v('@types/react')}`);

check(3, read('/tmp/ci.rc').trim() === '0', 'npm ci lyckas');
check(3, read('/tmp/build.rc').trim() === '0', 'CI-jobbet web: npm run build');
const andrade = read('/sparade').split('\n').filter(Boolean).filter((f) => {
  const efter = `/w/${f.slice('web/'.length)}`;
  return !fs.existsSync(efter) || !fs.readFileSync(efter).equals(fs.readFileSync(`/src/${f}`));
});
check(3, andrade.length === 0, `bygget ändrar spårade filer: ${andrade.join(' ') || 'inga'}`);
for (const l of read('/tmp/build.log').split('\n').filter((l) => /warn|deprecat|⚠/i.test(l)).slice(0, 8))
  console.log(`NOT byggloggen: ${l.trim()}`);

// Utan svar från audit-tjänsten saknas `metadata`: då är kontrollen röd, inte tomt grön.
let a = null;
try { const j = JSON.parse(read('/tmp/audit.json')); if (j.metadata && j.vulnerabilities) a = j; } catch {}
const flaggade = a ? Object.keys(a.vulnerabilities).sort() : [];
check(2, a !== null && flaggade.length === 0,
  a ? `audit ${new Date().toISOString().slice(0, 10)}: ${flaggade.length} flaggade ${flaggade.join(', ')}` : 'audit gav inget svar');

const readme = read('/README.md');
check(13, /Next\.js 16\b/.test(readme) && /React 19\b/.test(readme), 'README säger Next.js 16 och React 19');
const forsta = read('/CHANGELOG.md').split(/^## /m)[1] || '';
const platt = forsta.replace(/\s+/g, ' ');
check(13, forsta.startsWith('[Unreleased]') && /Next\.js 16\b/.test(platt) && /React 19\b/.test(platt), 'CHANGELOG [Unreleased]: Next.js 16 och React 19');
check(13, /Safari[^.]{0,20}16\.4/.test(platt), 'CHANGELOG [Unreleased]: webbläsarkravet (Safari 16.4)');
check(13, /bygg(as|a|er|s)? om|byggas? .{0,30}på nytt|ombygg/i.test(platt), 'CHANGELOG [Unreleased]: web-imagen måste byggas om');
