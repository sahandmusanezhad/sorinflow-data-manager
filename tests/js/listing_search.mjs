// The controls over the list of homes: what they ask the server for, and which
// page of it. The real functions of frontend/js/app.js run here, on a page that
// has nothing but those controls; tests/test_listing_search.py starts this.
import { readFileSync } from 'node:fs';
import { strict as assert } from 'node:assert';

const source = readFileSync(new URL('../../frontend/js/app.js', import.meta.url), 'utf8');
const taken = name => (source.match(new RegExp(`^(async )?function ${name}\\(.*?^}`, 'ms')) ?? assert.fail(`${name}() is not in app.js. Was it renamed?`))[0];
const NAMES = ['_selectedCategoryType', '_propertyFilters', 'searchProperties', 'loadProperties', 'goToPage', 'updatePagination', 'exportPropertiesExcel', 'exportProperties'];

class Element {
    value = ''; children = [];
    set innerHTML(html) { this.children = []; this.html = html; }
    appendChild(child) { this.children.push(child); }
    click() {}
}
const page = {}, asked = [], files = [];
const panel = new Function('document', 'apiCall', '_downloadExport', 'showToast', 'formatNumber', 'API_BASE',
    `let currentPage = 1;\n${NAMES.map(taken).join('\n')}\nreturn { ${NAMES} };`)(
    { getElementById: id => page[id] ??= new Element(), createElement: () => new Element() },
    async (address, options) => { asked.push({ address, ...options }); return { items: [], total: 0, page: 1, pages: 0, data: [] }; },
    address => files.push(address), (title, text, tone) => assert.notEqual(tone, 'danger', text), String, '/api');

const fill = (values, type = '') => {
    for (const id of ['search-properties', 'filter-city-hidden', 'filter-category', 'filter-min-deposit', 'filter-max-deposit', 'filter-min-rent', 'filter-max-rent'])
        Object.assign(page[id] ??= new Element(), { value: values[id] ?? '', selectedOptions: [{ dataset: { type } }] });
};
const query = address => Object.fromEntries(new URL(address, 'http://panel').searchParams);
const question = async () => { await panel.loadProperties(); const { page: at, size, ...filters } = query(asked.at(-1).address); return filters; };

let passed = 0;
const check = async (what, test) => { await test(); passed++; console.log(`ok - ${what}`); };

await check('the list, the Excel file and the JSON one are asked the same', async () => {
    fill({ 'search-properties': ' پونک ', 'filter-city-hidden': 'تهران', 'filter-category': 'اجاره آپارتمان',
        'filter-min-deposit': '100', 'filter-max-deposit': '900', 'filter-min-rent': '5', 'filter-max-rent': '20' }, 'rent');
    const expected = { search: 'پونک', city: 'تهران', category: 'اجاره آپارتمان', listing_type: 'rent', min_deposit: '100', max_deposit: '900', min_rent_price: '5', max_rent_price: '20' };
    assert.deepEqual(await question(), expected);
    panel.exportPropertiesExcel();
    assert.equal(files.at(-1).split('?')[0], '/api/properties/export/excel');
    assert.deepEqual(query(files.at(-1)), expected);
    await panel.exportProperties();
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
    await panel.goToPage(3);
    assert.equal(at(), 3);
    await panel.searchProperties();
    assert.equal(at(), 1);
    await panel.goToPage(2);
    assert.deepEqual([at(), query(asked.at(-1).address).search], [2, 'پونک']);
});

await check('when nothing is found, the pages of the list before it go', async () => {
    panel.updatePagination(1, 18);
    assert.ok(page['properties-pagination'].children.length > 5);
    await panel.loadProperties();
    assert.equal(page['properties-pagination'].children.length, 0);
    assert.match(page['properties-table'].html, /هیچ ملکی یافت نشد/);
});

console.log(`${passed} checks passed`);
