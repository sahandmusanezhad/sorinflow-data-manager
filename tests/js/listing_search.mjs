// The boxes over the lists: what they ask the server for, which page of it, and
// which answer is drawn. The real functions of frontend/js/app.js run here, on a
// page that has nothing but those boxes; tests/test_listing_search.py starts this.
import { readFileSync } from 'node:fs';
import { strict as assert } from 'node:assert';
import { Element, panel } from './panel_world.mjs';

const html = readFileSync(new URL('../../frontend/index.html', import.meta.url), 'utf8');
const page = {}, asked = [], files = [];
const app = panel(['_selectedCategoryType', '_propertyFilters', 'searchProperties', 'loadProperties', 'goToPage', 'updatePagination', 'exportPropertiesExcel', 'exportProperties', 'apiCallLatest'], {
    document: { getElementById: id => page[id] ??= new Element(), createElement: () => new Element() },
    apiCall: async (address, options) => { asked.push({ address, ...options }); return { items: [], total: 0, page: 1, pages: 0, data: [] }; },
    _downloadExport: address => files.push(address), showToast: (title, text, tone) => assert.notEqual(tone, 'danger', text),
    formatNumber: String, API_BASE: '/api', currentPage: 1, _turns: {},
});

const fill = (values, type = '') => {
    for (const id of ['search-properties', 'filter-city-hidden', 'filter-category', 'filter-min-deposit', 'filter-max-deposit', 'filter-min-rent', 'filter-max-rent'])
        Object.assign(page[id] ??= new Element(), { value: values[id] ?? '', selectedOptions: [{ dataset: { type } }] });
};
const query = address => Object.fromEntries(new URL(address, 'http://panel').searchParams);
const question = async () => { await app.loadProperties(); const { page: at, size, ...filters } = query(asked.at(-1).address); return filters; };

let passed = 0;
const check = async (what, test) => { await test(); passed++; console.log(`ok - ${what}`); };

await check('the list, the Excel file and the JSON one are asked the same', async () => {
    fill({ 'search-properties': ' پونک ', 'filter-city-hidden': 'تهران', 'filter-category': 'اجاره آپارتمان',
        'filter-min-deposit': '100', 'filter-max-deposit': '900', 'filter-min-rent': '5', 'filter-max-rent': '20' }, 'rent');
    const expected = { search: 'پونک', city: 'تهران', category: 'اجاره آپارتمان', listing_type: 'rent', min_deposit: '100', max_deposit: '900', min_rent_price: '5', max_rent_price: '20' };
    assert.deepEqual(await question(), expected);
    app.exportPropertiesExcel();
    assert.equal(files.at(-1).split('?')[0], '/api/properties/export/excel');
    assert.deepEqual(query(files.at(-1)), expected);
    await app.exportProperties();
    assert.equal(asked.at(-1).address, '/properties/export');
    assert.deepEqual(JSON.parse(asked.at(-1).body), expected);
    fill({});
    assert.deepEqual(await question(), {});
});

await check('boxes that are not on the screen narrow nothing', async () => {
    fill({ 'filter-category': 'فروش ویلا', 'filter-min-deposit': '100', 'filter-max-rent': '20' }, 'buy');
    assert.deepEqual(await question(), { category: 'فروش ویلا', listing_type: 'buy' });
});

await check('a new search starts at the first page, and turning a page keeps the search', async () => {
    const at = () => Number(query(asked.at(-1).address).page);
    fill({ 'search-properties': 'پونک' });
    await app.goToPage(3);
    assert.equal(at(), 3);
    await app.searchProperties();
    assert.equal(at(), 1);
    await app.goToPage(2);
    assert.deepEqual([at(), query(asked.at(-1).address).search], [2, 'پونک']);
});

await check('when nothing is found, the pages of the list before it go', async () => {
    app.updatePagination(1, 18);
    assert.ok(page['properties-pagination'].children.length > 5);
    await app.loadProperties();
    assert.equal(page['properties-pagination'].children.length, 0);
    assert.match(page['properties-table'].html, /هیچ ملکی یافت نشد/);
});

// ── every list with a box over it ─────────────────────────────────────────

const LISTS = ['loadProperties', 'loadLeads', 'loadCustomers', 'loadContacts', 'loadFilingFiles', 'loadDpa', 'loadSmsMessages'];

/** One of the lists, on an empty page. Its answers wait until the test gives them. */
function waiting(list) {
    const table = new Element(), answers = [], said = [];
    const lists = panel([list, '_fileCard', 'apiCallLatest'], {
        esc: String, _turns: {}, _filingOffset: 0, _filingShown: [], currentPage: 1, _smsOffset: 0, _leadsPage: 1, LEADS_PAGE_SIZE: 25,
        document: { getElementById: () => table, createElement: () => new Element(), querySelectorAll: () => [] },
        apiCall: () => new Promise((give, fail) => answers.push({ fail, give: text => give({ page: 1, pages: 1, total: 1, items: [new Proxy({ id: 1, tags: [] }, { get: (known, field) => known[field] ?? text })] }) })),
        showToast: (title, text) => said.push(text),
    });
    return { ask: (...how) => lists[list](...how), answers, said, table };
}

await check('an answer that comes late never takes the place of a newer one', async () => {
    for (const list of LISTS) {
        const { ask, answers, said, table } = waiting(list);
        const all = [ask(), ask(), ask()];
        answers[2].give('newest'); await all[2];
        assert.match(table.innerHTML, /newest/, list);
        answers[0].give('oldest'); await all[0];
        answers[1].fail(new Error('timeout')); await all[1];
        assert.doesNotMatch(table.innerHTML, /oldest/, list);
        assert.match(table.innerHTML, /newest/, list);
        assert.deepEqual(said, [], list);
        const failing = ask(); answers[3].fail(new Error('down')); await failing;
        assert.ok(said.length || /down/.test(table.innerHTML), `${list} is silent when its newest question fails`);
    }
});

await check('more files are added to the list they belong to, and to no other', async () => {
    const { ask, answers, table } = waiting('loadFilingFiles');
    const [first, second, third] = [ask(), ask(true), ask(true)];
    ['part one', 'part two', 'part three'].forEach((text, i) => answers[i].give(text)); await Promise.all([first, second, third]);
    assert.match(table.innerHTML, /part one.*part two.*part three/s);
    const more = ask(true), search = ask();
    answers[4].give('found'); await search; answers[3].give('part four'); await more;
    assert.match(table.innerHTML, /found/);
    assert.doesNotMatch(table.innerHTML, /part/);
});

await check('among the leads and the messages too, a new search starts at the first page', async () => {
    const tab = name => html.slice(html.indexOf(`id="${name}"`)), of = (tag, attribute) => (tag.match(new RegExp(` ${attribute}="([^"]*)"`)) ?? assert.fail(`${tag} has no ${attribute}`))[1];
    const box = id => html.match(new RegExp(`<(?:input|select)[^>]*id="${id}"[^>]*>`))[0];
    const offsets = [];
    const lists = panel(['loadLeads', 'reloadLeadsFromFilter', 'setLeadsDatePreset', 'clearLeadsDateFilter', 'loadSmsMessages', 'searchSmsMessages', 'apiCallLatest'], {
        document: { getElementById: () => new Element() }, _turns: {}, LEADS_PAGE_SIZE: 25,
        apiCall: async address => { offsets.push(Number(query(address).offset)); return { items: [], total: 0 }; }, showToast: (title, text) => assert.fail(text),
    });
    const enter = { key: 'Enter' }, narrow = {
        'Enter in the box of the leads': () => lists.run(of(box('crm-filter-search'), 'onkeydown'), enter),
        'the button of the leads': () => lists.run(of(tab('crm-tab-leads').match(/<button[^>]*>\s*<i class="bi bi-search"><\/i> جستجو/)[0], 'onclick')),
        'the days of the leads': () => lists.setLeadsDatePreset('week'), 'all days of the leads': () => lists.clearLeadsDateFilter(),
        'Enter in the box of the messages': () => lists.run(of(box('sms-search'), 'onkeydown'), enter), 'the states of the messages': () => lists.run(of(box('sms-filter-status'), 'onchange')),
    };
    for (const [what, act] of Object.entries(narrow)) {
        Object.assign(lists, { _leadsPage: 3, _smsOffset: 100 });
        const before = offsets.length; await act(); await new Promise(setImmediate);
        assert.deepEqual(offsets.slice(before), [0], what);
    }
});

await check('a member is found by a number typed with Persian digits, and whichever ی is in the name', async () => {
    const table = new Element(), box = Object.assign(new Element(), { value: '' });
    const users = panel(['renderUsers', '_fold'], { _usersAll: [{ full_name: 'علي', phone: '09120001143' }, { full_name: 'مینا', username: 'mina', phone: null }], formatNumber: String,
        document: { getElementById: id => ({ 'users-table': table, 'users-search': box })[id] ?? null }, _userRow: user => Object.assign(new Element(), { innerHTML: user.full_name }) });
    for (const [typed, found] of Object.entries({ '۰۹۱۲۰۰۰۱۱۴۳': 'علي', '1143': 'علي', 'علی': 'علي', 'علي': 'علي', ' MINA ': 'مینا', '': 'عليمینا', '۰۹۳۵': '' })) {
        box.value = typed; users.renderUsers(); assert.equal(table.innerHTML, found, typed);
    }
});

console.log(`${passed} checks passed`);
