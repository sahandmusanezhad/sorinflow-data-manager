// The live demo answers the panel's questions in the browser, from recorded
// files (demo/browser/answers.js). Whether it filters like the real server is
// checked with the real server's own answers by demo/check.py; here each rule is
// pinned on a handful of rows, so a mistake has a name.
//
// The addresses the front end reads come in on stdin from tests/test_demo_site.py.
import { readFileSync } from 'node:fs';
import { strict as assert } from 'node:assert';
import '../../demo/browser/answers.js';

const { createServer, like, rooted, clock, staysHere } = globalThis.SorinDemo;
const asked = JSON.parse(readFileSync(0, 'utf8'));

let passed = 0;
async function check(label, fn) {
    try { await fn(); } catch (e) { e.message = `${label}: ${e.message}`; throw e; }
    passed++;
}

// ── a small office ───────────────────────────────────────────────────────────

const HOMES = {
    1: { id: 1, serial_no: 1001, title: 'فروش آپارتمان نورگیر', description: 'لابی مجلل', district: 'پونک', neighborhood: 'گلستان', address: 'بلوار عدل',
         city_name: 'تهران', category_name: 'خرید آپارتمان', property_type: 'آپارتمان', listing_type: 'buy', total_price: 900, price: 900, deposit: null, rent_price: null,
         area: 80, rooms: 2, seller_name: 'امید', phone_number: '09120001001', has_elevator: true, has_parking: false, has_storage: true, tags: ['فوری', 'سند آماده'],
         binder_id: 1, advertiser_type: null, agency_suspected: false },
    2: { id: 2, serial_no: 1002, title: 'اجارهٔ ویلا', description: null, district: 'ونک', neighborhood: null, address: null,
         city_name: 'کرج', category_name: 'اجاره ویلا', property_type: null, listing_type: 'rent', total_price: null, price: null, deposit: 500, rent_price: 20,
         area: 200, rooms: 4, seller_name: 'Sara', phone_number: '09120001002', has_elevator: false, has_parking: true, has_storage: false, tags: [],
         binder_id: 2, advertiser_type: 'agency', agency_suspected: false },
    3: { id: 3, serial_no: 1003, title: 'زمین کلنگی', description: '', district: null, neighborhood: null, address: null,
         city_name: 'تهران', category_name: null, property_type: 'کلنگی', listing_type: 'buy', total_price: 700, price: 700, deposit: null, rent_price: null,
         area: 150, rooms: null, seller_name: null, phone_number: null, has_elevator: null, has_parking: null, has_storage: null, tags: ['فوری'],
         binder_id: null, advertiser_type: 'personal', agency_suspected: true },
};
const homes = Object.values(HOMES);
const lead = (id, home, more) => ({ id, property_id: home, phone_number: null, seller_name: null, notes: null, property_title: '', city_name: 'تهران', category_name: 'خرید آپارتمان',
                                    price: null, status: 'new', notified: false, serial_no: HOMES[home]?.serial_no ?? null, created_at: '2026-12-20T10:00:00', ...more });
const rows = (list, rest = {}) => ({ rows: list, rest });
const FILES = {
    'meta.json': {
        moment: '2026-12-25T17:00:00', refused: { '/auth/registry': 403 }, texts: { '/email/preview/welcome': 'text/welcome.html' },
        one: { '/crm/leads/{id}': 'one/leads.json', '/filing/files/{id}': 'one/files.json', '/crm/match/property/{id}?limit=12': 'one/matches.json' },
        kinds: { villa: { values: ['ویلا', 'ویلایی'], title_any: ['ویلا'], title_none: ['کلنگی'] }, old_house: { values: ['کلنگی'], title_any: ['کلنگی'], title_none: [] } },
        doors: { '/users/token': { access_token: 'demo', role: 'super_admin' } },
        letter: { plain: '<h1>{{subject}}</h1><p>{{message}}</p>', button: '<h1>{{subject}}</h1><p>{{message}}</p><a href="https://example.com/{{link}}">{{label}}</a>' },
    },
    'fixed.json': {
        '/users/me': { username: 'owner' }, '/crm/insights?days=30': { days: 30 }, '/auth/registry': { detail: 'فقط root' },
        '/monitoring/live': { ts: 1000, requests: 50, latency_sum: 5, latency_count: 50, cpu_usage_usec: 10, uptime_seconds: 7 },
        '/filing/cabinets': { items: [{ id: 1, binders: [{ id: 1, folders: [{ id: 2 }] }] }] },
    },
    'lists/properties.json': rows(homes, { page: 1 }),
    'lists/files.json': rows(homes.map(({ id, serial_no, title, district, area, rooms, listing_type, property_type, seller_name, phone_number, binder_id, tags }) =>
        ({ id, serial_no, title, district, area, rooms, listing_type, property_type, seller_name, phone_number, binder_id, tags }))),
    'lists/archive.json': rows([{ id: 9, title: 'قدیمی', tags: [] }]),
    'lists/leads.json': rows([
        lead(11, 1, { status: 'new', price: 900, property_title: 'فروش آپارتمان', phone_number: '09120001001', created_at: '2026-12-25T23:30:00', notified: true }),
        lead(12, 2, { status: 'visit', price: 500, city_name: 'کرج', category_name: 'اجاره ویلا', seller_name: 'Sara' }),
        lead(13, 3, { price: 700, created_at: '2026-12-01T00:00:00' }),
        lead(14, null, { notes: 'تماس عصر', created_at: '2026-11-01T00:00:00' }),
    ]),
    'lists/customers.json': rows([{ id: 1, full_name: 'مینا', mobile1: '0912', temperature: 'hot', source: 'portal' }, { id: 2, full_name: 'آرش', temperature: 'cold', source: 'divar' }]),
    'lists/customers-oldest.json': rows([{ id: 2 }, { id: 1 }]),
    'lists/customers-name.json': rows([{ id: 2, name: 1 }, { id: 1 }]),
    'lists/calendar.json': rows([
        { id: 1, kind: 'event', event_type: 'visit', start_at: '2026-12-24T23:59:59' }, { id: 2, kind: 'event', event_type: 'visit', start_at: '2026-12-25T00:00:00' },
        { id: 1, kind: 'task', event_type: 'task', start_at: '2026-12-25T09:00:00' }, { id: 3, kind: 'event', event_type: 'contract', start_at: '2026-12-26T00:00:00' }]),
    'lists/sms.json': rows([{ id: 1, to_number: '09120001001', message: 'کد 09120001002', status: 'sent' }, { id: 2, to_number: '09120001002', message: 'بازدید فردا', status: 'failed' }]),
    'lists/events.json': rows([{ id: 1, stage: 'send', level: 'info' }, { id: 2, stage: 'error', level: 'error' }]),
    'lists/inbox.json': rows([{ id: 7, stage: 'inbound', level: 'info' }]),
    'lists/calls-to-ai.json': rows([{ id: 1, agent: 'need', ok: true }, { id: 2, agent: 'vision', ok: false }], { agents: ['need', 'vision'] }),
    'lists/log.json': rows(['10:00 | INFO     | saved', '10:01 | WARNING  | Rotate', '10:02 | INFO     | rotate']),
    'lists/requests.json': rows([{ id: 1, status: 'new' }, { id: 2, status: 'done' }]),
    'lists/runs.json': rows([{ id: 1, job_id: 'a', category_name: 'خرید آپارتمان', category_id: 3, status: 'running' }, { id: 2, job_id: 'b', category_name: 'خرید ویلا', category_id: 4, status: 'completed' }]),
    'lists/emails.json': rows([{ id: 1, template: 'welcome', status: 'sent' }, { id: 2, template: 'login_code', status: 'failed' }]),
    'lists/contacts.json': rows([{ id: 1, name: 'مالک', phone: '0912', phone2: null, contact_type: 'owner', category: 'VIP' }, { id: 2, name: 'مستأجر', phone: null, phone2: '0935', contact_type: 'tenant', category: 'cold' }]),
    'lists/deals.json': rows([{ id: 1, status: 'new', deal_type: 'sale' }, { id: 2, status: 'closed', deal_type: 'rent' }]),
    'lists/tasks.json': rows([{ id: 1, status: 'todo', priority: 'high' }, { id: 2, status: 'done', priority: 'low' }]),
    'lists/reminders.json': rows([{ id: 1, is_sent: false }, { id: 2, is_sent: true }]),
    'lists/notes.json': rows([{ id: 1, content: 'x' }]),
    'lists/scores.json': rows([{ id: 1, agent_name: 'سارا امینی' }, { id: 2, agent_name: 'کیان' }]),
    'one/files.json': Object.fromEntries(homes.map(h => [h.id, h])),
    'one/leads.json': { 11: { id: 11, property_id: 1, property_detail: {} }, 14: { id: 14, property_id: null } },
    'one/matches.json': { 1: { matches: ['a'] } },
    'text/welcome.html': '<p>خوش آمدید</p>',
};
const opened = [];
const office = (files = FILES, more = {}) => createServer({
    load: async name => { opened.push(name); if (!(name in files)) throw new Error(`no file ${name}`); return structuredClone(files[name]); }, seconds: () => 100, ...more,
});
const server = office();
const get = async address => (await server.answer('GET', address)).body;
const ids = async (address, key = 'items') => (await get(address))[key].map(r => r.id);

// ── words ────────────────────────────────────────────────────────────────────

await check('a search is the ILIKE of the database', () => {
    const cases = [['نور', 'خیلی نورگیر', true], ['ABC', 'xabcx', true], ['abc', 'XABCX', true], ['a.c', 'abc', false], ['a_c', 'xabcx', true], ['_', '', false], ['_', 'x', true],
        ['%', '', true], ['%', null, false], ['a%z', 'a\n\nz', true], ['\\%', '100%', true], ['\\%', '100', false], ['(', 'a(b', true], ['', null, false], ['x', undefined, false]];
    for (const [typed, text, found] of cases) assert.equal(like(typed)(text), found, `${typed} in ${text}`);
});

// ── lists ────────────────────────────────────────────────────────────────────

const LISTS = {
    '/properties?page=1&size=20': { '': [1, 2, 3], 'search=گلستان': [1], 'search=ویلا': [2], 'search=1001': [1], 'search= ۱۰۰۳ ': [3], 'search= ونک ': [1, 2],
        'search=0912 000 1002': [2], 'search=۰۹۱۲۰۰۰۱۰۰۲': [2], 'search=+989120001002': [2], 'search=1002': [2], 'search=۰۰۱': [], 'search=تلفن ۰۹۱۲۰۰۰۱۰۰۲': [], 'city=تهر': [1, 3], 'category=آپارتمان': [1], 'listing_type=rent': [2],
        'min_deposit=500': [2], 'max_deposit=499': [], 'min_rent_price=10&max_rent_price=20': [2], 'city=تهران&search=زمین': [3], 'search=': [1, 2, 3] },
    '/crm/leads?limit=25&offset=0': { '': [11, 12, 13, 14], 'status=visit': [12], 'city=کرج': [12], 'city=کر': [], 'category=ویلا': [12], 'notified=true': [11], 'notified=false': [12, 13, 14],
        'search=عدل': [11], 'search=مجلل': [11], 'search=sara': [12], 'search=عصر': [14], 'search=1003': [13], 'search=۱۰۰۳': [13], 'search=09120001001': [11], 'search=۰۹۱۲ ۰۰۰ ۱۰۰۱': [11], 'search=+989120001001': [11], 'search=99999999999': [], 'search= 1002 ': [12],
        'price_min=700': [11, 13], 'price_max=700': [12, 13], 'advertiser=agency': [12, 13], 'advertiser=personal': [11, 14], 'advertiser=else': [11, 12, 13, 14],
        'property_kind=villa': [12], 'property_kind=old_house': [13], 'property_kind=else': [11, 12, 13, 14],
        'date_from=2026-12-20': [11, 12], 'date_to=2026-12-20': [12, 13, 14], 'date_to=2026-12-25': [11, 12, 13, 14], 'date_to=2026-12-25T23:30:00': [12, 13, 14] },
    '/crm/customers?limit=100': { 'sort=newest': [1, 2], '': [1, 2], 'sort=oldest': [2, 1], 'sort=name': [2, 1], 'temperature=hot': [1], 'source=divar': [2], 'search= مینا ': [1], 'search=۰۹۱۲': [1] },
    '/crm/contacts?limit=200': { '': [1, 2], 'search=0935': [2], 'search=۰۹۳۵': [2], 'contact_type=owner': [1], 'category=cold': [2] },
    '/crm/deals?limit=100': { 'status=new': [1], 'deal_type=rent': [2] },
    '/crm/tasks?limit=100': { 'status=done': [2], 'priority=high': [1] },
    '/crm/reminders?limit=100': { 'is_sent=true': [2], 'is_sent=false': [1] },
    '/crm/notes?limit=100': { '': [1] },
    '/crm/dpa?limit=100': { 'search=سارا': [1] },
    '/crm/calendar?date_from=2026-12-25T00:00:00&date_to=2026-12-26T00:00:00': { '': [2, 1], 'event_type=visit': [2], 'event_type=task': [] },
    '/filing/files?limit=60&offset=0': { 'archived=false': [1, 2, 3], '': [1, 2, 3], 'archived=true': [9], 'unfiled=true': [3], 'unfiled=true&binder_id=1': [3], 'binder_id=1': [1, 2], 'binder_id=2': [2], 'tag=فوری': [1, 3],
        'search=آماده': [1], 'search=عدل': [1], 'search=1002': [2], 'search=0912 000 1002': [2], 'price_min=600': [1, 3], 'price_max=600': [2], 'area_min=100': [2, 3], 'area_max=150': [1, 3], 'rooms_min=3': [2],
        'district=گلستان': [1], 'property_type=ویلا': [2], 'listing_type=rent': [2], 'has_elevator=true': [1], 'has_parking=true': [2], 'has_storage=true': [1], 'has_storage=false': [1, 2, 3] },
    '/scraper/jobs?limit=20': { '': [1, 2], 'category=خرید ویلا': [2], 'category=ویلا': [], 'status=running': [1] },
    '/sms/messages?limit=50&offset=0': { 'status=failed': [2], 'search=09120001002': [2], 'search=۰۹۱۲ ۰۰۰ ۱۰۰۲': [2], 'search=+989120001002': [2], 'search=بازدید': [2], 'search=کد': [1] },
    '/email/messages?limit=50': { 'template=welcome': [1], 'status=failed': [2] },
    '/ai/log?limit=60': { '': [1, 2], 'agent=vision': [2], 'failed_only=true': [2], 'failed_only=false': [1, 2] },
    '/portal/admin/requests': { '': [1, 2], 'status=done': [2] },
};
for (const [address, questions] of Object.entries(LISTS)) {
    await check(`the filters of ${address.split('?')[0]}`, async () => {
        for (const [filter, expected] of Object.entries(questions)) {
            const question = address + (filter && (address.includes('?') ? '&' : '?') + new URLSearchParams(filter.replace('+', '%2B')));
            assert.deepEqual(await ids(question), expected, filter || 'no filter');
        }
        assert.deepEqual(server.missed, []);
    });
}

await check('events and log lines have names of their own', async () => {
    assert.deepEqual(await get('/sms/events?limit=100'), { events: FILES['lists/events.json'].rows, count: 2 });
    assert.deepEqual(await ids('/sms/events?limit=100&stage=inbound', 'events'), [7]);
    assert.deepEqual(await ids('/sms/events?limit=100&stage=error', 'events'), [2]);
    const [saved, warning, last] = FILES['lists/log.json'].rows;
    assert.deepEqual(await get('/stats/logs?lines=2'), { lines: [warning, last], total_returned: 2 });
    assert.deepEqual((await get('/stats/logs?lines=200&grep=ROTATE')).lines, [warning, last]);
    assert.deepEqual((await get('/stats/logs?lines=200&level=INFO&grep=saved')).lines, [saved]);
});

await check('pages are cut the way the server cuts them', async () => {
    const page = await get('/properties?page=2&size=2');
    assert.deepEqual([page.items.map(r => r.id), page.total, page.page, page.size, page.pages], [[3], 3, 2, 2, 2]);
    assert.deepEqual([(await get('/properties?page=1&size=20&search=هیچ')).pages, (await get('/properties?page=9&size=20')).items], [0, []]);
    assert.deepEqual([await ids('/crm/leads?limit=2&offset=1'), (await get('/crm/leads?limit=2&offset=1')).total], [[12, 13], 4]);
    assert.deepEqual((await get('/ai/log?limit=1')).agents, ['need', 'vision']);
});

// ── single records and fixed answers ─────────────────────────────────────────

await check('one record is found by its number', async () => {
    assert.equal((await get('/properties/2')).title, 'اجارهٔ ویلا');
    assert.equal((await get('/crm/leads/11')).property_id, 1);
    assert.deepEqual(await get('/crm/match/property/1?limit=12'), { matches: ['a'] });
    assert.deepEqual(await get('/crm/match/lead/11?limit=12'), { matches: ['a'] }, 'a lead is matched through its listing');
    for (const nobody of ['/crm/leads/999', '/properties/999', '/crm/match/lead/999?limit=12', '/crm/match/lead/14?limit=12']) assert.equal((await server.answer('GET', nobody)).status, 404, nobody);
    assert.deepEqual(server.missed, [], 'a record that does not exist is an answer, not a gap');
});

await check('fixed answers are given word for word, and a refusal stays one', async () => {
    assert.deepEqual(await get('/crm/insights?days=30'), { days: 30 });
    assert.deepEqual(await server.answer('GET', '/auth/registry'), { status: 403, type: 'application/json', body: { detail: 'فقط root' } });
    assert.deepEqual(await server.answer('GET', '/email/preview/welcome'), { status: 200, type: 'text/html', body: '<p>خوش آمدید</p>' });
});

await check('the counters of the live chart go up', async () => {
    const live = await get('/monitoring/live');
    assert.ok(live.requests > 50 && live.latency_sum > 5 && live.latency_count > 50 && live.cpu_usage_usec > 10);
    assert.deepEqual([live.ts, live.uptime_seconds], [1100, 107]);
});

await check('a gap is refused and remembered, never guessed', async () => {
    const other = office();
    for (const unknown of ['/crm/leads?limit=25&colour=red', '/crm/insights?days=7', '/no/such/thing', '/crm/match/property/1?limit=99']) {
        assert.equal((await other.answer('GET', unknown)).status, 404, unknown);
    }
    assert.deepEqual(other.missed, ['/crm/leads?limit=25&colour=red', '/crm/insights?days=7', '/no/such/thing', '/crm/match/property/1?limit=99']);
});

// ── what changes something ───────────────────────────────────────────────────

await check('nothing is saved, and the visitor is told why', async () => {
    for (const [method, address] of [['POST', '/crm/leads'], ['PUT', '/crm/leads/11'], ['PATCH', '/users/3'], ['DELETE', '/crm/leads/11'], ['POST', '/no/such/thing'],
        ['GET', '/crm/leads/export/excel?status=new'], ['GET', '/crm/dpa/export/json'], ['GET', '/email/export?audience=marketing'], ['GET', '/scraper/estimate?city=1']]) {
        const { status, body } = await server.answer(method, address, '{}');
        assert.equal(status, 403, `${method} ${address}`);
        assert.match(body.detail, /نسخهٔ نمایشی/);
    }
    assert.deepEqual(server.missed, []);
});

await check('any name and password open the door', async () => {
    const { status, body } = await server.answer('POST', '/users/token', new URLSearchParams({ username: 'x', password: 'y' }));
    assert.deepEqual([status, body.access_token], [200, 'demo']);
});

await check('the preview of a mail follows the typing, and typing is only text', async () => {
    const write = async body => (await server.answer('POST', '/email/broadcast/preview', JSON.stringify(body))).body;
    assert.equal(await write({ subject: 'سلام <b>', message: 'یک\nدو & $& سه', cta_label: null, cta_url: null }), '<h1>سلام &lt;b&gt;</h1><p>یک<br />دو &amp; $&amp; سه</p>');
    assert.equal(await write({ subject: '', message: '' }), '<h1>موضوع ایمیل</h1><p>متن ایمیل اینجا می‌آید.</p>');
    assert.match(await write({ subject: 'a', message: 'b', cta_label: 'ببین', cta_url: 'https://x.ir/?a=1&b=2' }), /<a href="https:\/\/x\.ir\/\?a=1&amp;b=2">ببین<\/a>/);
    assert.doesNotMatch(await write({ subject: 'a', message: 'b', cta_label: 'ببین', cta_url: 'javascript:alert(1)' }), /<a/);
});

await check('a file is fetched once, and only when it is needed', async () => {
    opened.length = 0;
    const fresh = office();
    await Promise.all([fresh.answer('GET', '/crm/leads?limit=25&offset=0'), fresh.answer('GET', '/crm/leads?limit=5')]);
    assert.deepEqual(opened.sort(), ['fixed.json', 'lists/leads.json', 'meta.json']);
});

await check('a file that did not arrive is asked for again', async () => {
    let broken = true;
    const shaky = createServer({ seconds: () => 0, load: async name => { if (broken && name === 'fixed.json') throw new TypeError('Failed to fetch'); return structuredClone(FILES[name]); } });
    await assert.rejects(shaky.answer('GET', '/users/me'));
    broken = false;
    assert.equal((await shaky.answer('GET', '/users/me')).status, 200);
});

// ── where the pages live ─────────────────────────────────────────────────────

await check('pictures and links are found in any folder', () => {
    const text = JSON.stringify({ thumbnail_url: '/images/demo/a.webp', images: ['/images/demo/b.webp'], text: 'https://panel.example.com/dashboard/#crm', home: 'https://panel.example.com', about: 'در /images/ است' });
    assert.deepEqual(JSON.parse(rooted(text, 'https://someone.github.io/fork/')), {
        thumbnail_url: '/fork/images/demo/a.webp', images: ['/fork/images/demo/b.webp'], text: 'https://someone.github.io/fork/dashboard/#crm', home: 'https://someone.github.io/fork/', about: 'در /images/ است' });
    assert.match(rooted(text, 'http://127.0.0.1:8000/'), /"\/images\/demo\/a\.webp"/);
});

// ── the clock ────────────────────────────────────────────────────────────────

await check('the pages live at the moment of the recording', () => {
    let real = Date.UTC(2027, 3, 2, 5, 0, 0);
    class Watch extends Date { static now() { return real; } }
    const Shown = clock(Watch, '2026-12-25T17:00:00');
    assert.equal(new Shown().getTime(), new Date('2026-12-25T17:00:00').getTime(), 'five in the afternoon wherever the visitor is');
    real += 90_000;
    assert.equal(Shown.now() - new Date('2026-12-25T17:00:00').getTime(), 90_000, 'and time goes on from there');
    assert.equal(new Shown('2026-01-02T03:04:05').getFullYear(), 2026);
    assert.equal(new Shown(2026, 0, 5).getDate(), 5);
    assert.equal(new Shown(12345).getTime(), 12345);
    assert.ok(new Shown() instanceof Shown && new Shown() instanceof Date);
    assert.equal(typeof Shown(), 'string');
    assert.equal(Shown.UTC(2026, 0, 1), Date.UTC(2026, 0, 1));
});

// ── links ────────────────────────────────────────────────────────────────────

await check('no number is dialled and no invented address is opened', () => {
    for (const href of ['tel:09120001001', 'sms:09120001001?body=x', 'mailto:a@example.com', 'https://wa.me/989120001001?text=x', 'https://api.whatsapp.com/send?text=x',
        'https://t.me/share/url?url=x', 'https://divar.ir/v/sample/00346', 'https://divar.ir/my-divar', 'https://someone.github.io/fork/downloads/sorinflow-forwarder.apk',
        'https://panel.example.com/share/abc', 'sorinflow://setup?x=1', 'https://github.com/someone/phone-app/releases/latest']) assert.match(staysHere(href) || '', /نمایشی|ساختگی/, href);
    for (const href of ['https://github.com/someone/fork', 'https://www.google.com/maps?q=1,2', 'https://someone.github.io/fork/portal/', '#crm', '../portal/', '']) assert.equal(staysHere(href), null, href);
});

// ── the front end itself ─────────────────────────────────────────────────────

await check('every address the front end reads has an answer', async () => {
    const empty = { rows: [], rest: {} };
    const everything = new Proxy({}, { has: () => true, get: (_, name) => name === 'meta.json' ? { ...FILES['meta.json'], one: asked.one, texts: asked.texts }
        : name === 'fixed.json' ? { ...Object.fromEntries(asked.fixed.map(a => [a, {}])), '/filing/cabinets': { items: [] } } : String(name).startsWith('lists/') ? empty : {} });
    const whole = office(everything);
    for (const address of asked.addresses) await whole.answer('GET', address);
    assert.ok(asked.addresses.length > 90, `only ${asked.addresses.length} addresses were found in the source`);
    assert.deepEqual(whole.missed, []);
});

console.log(`${passed} checks passed`);
