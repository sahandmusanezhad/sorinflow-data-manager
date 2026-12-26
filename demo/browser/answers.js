/* Stands in for the server of the live demo: takes the question a page would send
 * to /api and answers it from the files demo/record.py wrote. A list was recorded
 * whole, so searching, filtering and turning pages happen here, by the rules of
 * app/api/routes; demo/check.py compares the outcome with the real answers.
 *
 * No page and no network in here: demo.js brings both, and
 * tests/js/demo_answers.mjs runs the same file under Node. */
(function () {
    'use strict';

    const SAVED_NOTHING = 'این نسخهٔ نمایشی است و چیزی ذخیره یا فرستاده نمی‌شود. برای کار واقعی، برنامه را روی سرور خودتان اجرا کنید.';
    const NOT_FOUND = 'پیدا نشد';

    // ── the filters of the lists ───────────────────────────────────────────

    const western = text => String(text).replace(/[۰-۹٠-٩]/g, d => d.charCodeAt(0) & 15);

    /** ILIKE '%typed%': «%» is any text, «_» any one letter, a backslash takes the next one literally. */
    function like(typed) {
        const pattern = String(typed).replace(/\\([\s\S])|[%_]|[.*+?^${}()|[\]\\/]/g, (sign, literal) =>
            literal ? literal.replace(/[.*+?^${}()|[\]\\/]/, '\\$&') : sign === '%' ? '.*' : sign === '_' ? '.' : '\\' + sign);
        const found = new RegExp(pattern, 'isu');
        return text => text != null && found.test(String(text));
    }

    /** A filter takes what was typed and gives back the test for one row. `more` is
     *  the listing behind the row, for the columns a list leaves out. */
    const is = field => typed => row => row[field] === typed;
    const has = (...fields) => typed => { const found = like(typed); return row => fields.some(f => found(row[f])); };
    const truth = field => typed => row => row[field] === (typed === 'true');
    const onlyWhenTrue = field => typed => typed === 'true' ? (row, more) => more[field] === true : () => true;
    const from = value => typed => (row, more) => value(row, more) != null && value(row, more) >= Number(typed);
    const upTo = value => typed => (row, more) => value(row, more) != null && value(row, more) <= Number(typed);
    const either = (...filters) => typed => { const tests = filters.map(filter => filter(typed)); return (row, more) => tests.some(test => test(row, more)); };
    const behind = filter => typed => { const test = filter(typed); return (row, more) => test(more); };
    /** The box also takes a کد ملک: digits, in any script. */
    const code = typed => /^\d+$/.test(western(typed).trim()) ? row => row.serial_no === Number(western(typed)) : () => false;
    /** … and a phone number, by the rules of with_the_number() in app/models/property.py. */
    const number = (...fields) => typed => {
        const digits = /\p{L}/u.test(typed) ? '' : western(typed).replace(/\D/g, '').replace(/^(?:00)?980?(?=[1-9]\d{9}$)/, '0');
        return digits.length < 4 ? () => false : row => fields.some(field => western(row[field] ?? '').includes(digits));
    };
    const trimmed = filter => typed => filter(typed.trim());

    const headline = (row, more) => more.total_price ?? more.price ?? more.deposit ?? more.rent_price;
    const needs = (filter, file = 'one/files') => Object.assign(filter, { file });

    const LISTS = {
        '/properties': {
            file: 'properties', cut: 'page',
            filters: {
                search: trimmed(either(has('title', 'description', 'district', 'neighborhood'), number('phone_number'), code)),
                city: has('city_name'), category: has('category_name'), listing_type: is('listing_type'),
                min_deposit: from(r => r.deposit), max_deposit: upTo(r => r.deposit), min_rent_price: from(r => r.rent_price), max_rent_price: upTo(r => r.rent_price),
            },
        },
        '/crm/leads': {
            file: 'leads', behind: 'property_id',
            filters: {
                status: is('status'), city: is('city_name'), category: has('category_name'), notified: truth('notified'),
                price_min: from(r => r.price), price_max: upTo(r => r.price),
                search: needs(trimmed(either(has('property_title', 'notes', 'phone_number', 'seller_name'), number('phone_number'), code, behind(has('address', 'district', 'neighborhood', 'description'))))),
                advertiser: needs(typed => {
                    const agency = more => more.agency_suspected === true || more.advertiser_type === 'agency';
                    return typed === 'agency' ? (row, more) => agency(more) : typed === 'personal' ? (row, more) => !agency(more) : () => true;
                }, 'lists/properties'),
                property_kind: needs((typed, { kinds }) => {
                    if (!kinds[typed]) return () => true;
                    const [stored, any, none] = [kinds[typed].values.map(v => v.toLowerCase()), kinds[typed].title_any.map(like), kinds[typed].title_none.map(like)];
                    return (row, more) => more.property_type != null ? stored.includes(more.property_type.toLowerCase())
                        : any.some(found => found(more.title)) && !none.some(found => found(more.title));
                }),
                date_from: typed => row => row.created_at >= typed,
                date_to: typed => row => typed.length === 10 ? row.created_at.slice(0, 10) <= typed : row.created_at < typed,
            },
        },
        '/crm/customers': {
            file: q => ({ oldest: 'customers-oldest', name: 'customers-name' })[q.sort] || 'customers', chooses: ['sort'],
            filters: { search: trimmed(either(has('full_name', 'mobile1', 'mobile2', 'desired_district', 'consultant_name'), number('mobile1', 'mobile2'))), temperature: is('temperature'), source: is('source') },
        },
        '/crm/contacts': { file: 'contacts', filters: { search: either(has('name', 'phone', 'phone2'), number('phone', 'phone2')), contact_type: is('contact_type'), category: is('category') } },
        '/crm/deals': { file: 'deals', filters: { status: is('status'), deal_type: is('deal_type') } },
        '/crm/tasks': { file: 'tasks', filters: { status: is('status'), priority: is('priority') } },
        '/crm/reminders': { file: 'reminders', filters: { is_sent: truth('is_sent') } },
        '/crm/notes': { file: 'notes', filters: {} },
        '/crm/dpa': { file: 'scores', filters: { search: has('agent_name') } },
        '/crm/calendar': {
            file: 'calendar',
            filters: { date_from: typed => row => row.start_at >= typed, date_to: typed => row => row.start_at < typed, event_type: typed => row => row.kind === 'event' && row.event_type === typed },
        },
        '/filing/files': {
            file: q => q.archived === 'true' ? 'archive' : 'files', chooses: ['archived'], behind: 'id',
            filters: {
                unfiled: typed => typed === 'true' ? row => row.binder_id == null : () => true,
                binder_id: (typed, { folders }, q) => q.unfiled === 'true' ? () => true : row => row.binder_id === Number(typed) || (folders[typed] || []).includes(row.binder_id),
                tag: typed => { const found = like(typed); return row => row.tags.length > 0 && found(row.tags.join('، ')); },
                search: needs(trimmed(either(has('title', 'district', 'seller_name', 'phone_number'), number('phone_number'), code, typed => {
                    const found = like(typed);
                    return (row, more) => found(more.address) || (row.tags.length > 0 && found(row.tags.join('، ')));
                }))),
                price_min: needs(from(headline)), price_max: needs(upTo(headline)), area_min: from(r => r.area), area_max: upTo(r => r.area), rooms_min: from(r => r.rooms),
                district: needs(trimmed(behind(has('district', 'neighborhood', 'address')))), property_type: needs(trimmed(behind(has('property_type', 'category_name', 'title')))),
                listing_type: is('listing_type'), has_elevator: needs(onlyWhenTrue('has_elevator')), has_parking: needs(onlyWhenTrue('has_parking')), has_storage: needs(onlyWhenTrue('has_storage')),
            },
        },
        '/scraper/jobs': { file: 'runs', filters: { status: is('status'), category: is('category_name') } },
        '/sms/messages': {
            file: 'sms',
            filters: {
                campaign: is('campaign'), status: is('status'),
                search: typed => { const phone = western(typed).replace(/[\s\-()]/g, '').match(/^(?:\+?98|0)?(9\d{9})$/); return phone ? row => row.to_number === '0' + phone[1] : has('message')(typed); },
            },
        },
        '/sms/events': { file: q => q.stage === 'inbound' ? 'inbox' : 'events', as: 'events', count: 'count', filters: { stage: is('stage'), level: is('level') } },
        '/email/messages': { file: 'emails', filters: { template: is('template'), status: is('status') } },
        '/ai/log': { file: 'calls-to-ai', count: null, filters: { agent: is('agent'), failed_only: typed => typed === 'true' ? row => row.ok === false : () => true } },
        '/portal/admin/requests': { file: 'requests', filters: { status: is('status') } },
        '/stats/logs': {
            file: 'log', as: 'lines', count: 'total_returned', cut: 'lines',
            filters: { grep: typed => line => line.toLowerCase().includes(typed.toLowerCase()), level: typed => line => line.toUpperCase().includes(`| ${typed.toUpperCase()}`) },
        },
    };
    const CUTS = { offset: ['limit', 'offset'], page: ['page', 'size'], lines: ['lines'] };

    // ── what is never read ─────────────────────────────────────────────────

    /** Files to download, and questions whose answer depends on what was typed. */
    const FOR_A_REAL_SERVER = [/\/export(\/|$)/, /^\/scraper\/estimate$/];

    const escaped = text => String(text).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#x27;' })[c]).replace(/\r?\n/g, '<br />');

    function written(letter, { subject, message, cta_label: label, cta_url: link }) {
        const button = label && /^https?:\/\//i.test(link || '');
        const blanks = { '{{subject}}': subject || 'موضوع ایمیل', '{{message}}': message || 'متن ایمیل اینجا می‌آید.', '{{label}}': label, 'https://example.com/{{link}}': link };
        return Object.entries(blanks).reduce((text, [blank, typed]) => text.split(blank).join(escaped(typed ?? '')), letter[button ? 'button' : 'plain']);
    }

    // ── the server ─────────────────────────────────────────────────────────

    const json = (body, status = 200) => ({ status, type: 'application/json', body });
    const nobody = () => json({ detail: NOT_FOUND }, 404);

    /** load(name) → the recorded file; seconds() → how long the visitor has been here. */
    function createServer({ load, seconds }) {
        const files = new Map();
        const missed = [];

        /** Every file once. One that didn't arrive is forgotten, so that the page's own «try again» works. */
        function file(name) {
            if (!files.has(name)) files.set(name, load(name).catch(problem => { files.delete(name); throw problem; }));
            return files.get(name);
        }
        const rowsOf = async name => (await file(`lists/${name}.json`)).rows;

        async function fromList(list, q, meta) {
            const { file: which, chooses = [], cut = 'offset', as = 'items', count = 'total', filters } = list;
            const used = Object.keys(q).filter(name => q[name] !== '' && !chooses.includes(name) && !CUTS[cut].includes(name));
            if (used.some(name => !(name in filters))) return null;

            const known = { kinds: meta.kinds, folders: used.includes('binder_id') ? await foldersOf() : {} };
            const tests = used.map(name => filters[name](q[name], known, q));
            const listings = await listingsFor(used.map(name => filters[name].file).filter(Boolean), meta);
            const { rows, rest } = await file(`lists/${typeof which === 'function' ? which(q) : which}.json`);
            const found = rows.filter(row => { const more = list.behind ? listings(row[list.behind]) : {}; return tests.every(test => test(row, more)); });

            if (cut === 'lines') {
                const last = found.slice(-Number(q.lines || 200));
                return { lines: last, total_returned: last.length };
            }
            if (cut === 'page') {
                const [page, size] = [Number(q.page || 1), Number(q.size || 20)];
                return { items: found.slice((page - 1) * size, page * size), total: found.length, page, size, pages: Math.ceil(found.length / size) };
            }
            const start = Number(q.offset || 0);
            const shown = found.slice(start, q.limit ? start + Number(q.limit) : undefined);
            return { ...rest, [as]: shown, ...(count && { [count]: count === 'count' ? shown.length : found.length }) };
        }

        /** id → every column of a listing, from the files that have the ones asked for. */
        async function listingsFor(sources, meta) {
            const [details, whole] = await Promise.all([
                sources.includes('one/files') ? file(meta.one['/filing/files/{id}']) : {}, sources.includes('lists/properties') ? rowsOf('properties') : []]);
            const byId = new Map(whole.map(row => [row.id, row]));
            return id => ({ ...byId.get(id), ...details[id] });
        }

        async function foldersOf() {
            const cabinets = (await file('fixed.json'))['/filing/cabinets'].items;
            return Object.fromEntries(cabinets.flatMap(c => c.binders).map(b => [b.id, b.folders.map(f => f.id)]));
        }

        /** «/crm/leads/12» → the template it fits and the 12 */
        function oneOf(address, meta) {
            for (const [template, name] of Object.entries(meta.one)) {
                const [before, after] = template.split('{id}');
                const id = address.startsWith(before) && address.endsWith(after) ? address.slice(before.length, address.length - after.length) : '';
                if (/^[\w-]+$/.test(id)) return { name, id };
            }
            return null;
        }

        async function read(address) {
            const [meta, fixed] = await Promise.all([file('meta.json'), file('fixed.json')]);
            const [path, query = ''] = address.split('?');
            if (FOR_A_REAL_SERVER.some(kind => kind.test(path))) return json({ detail: SAVED_NOTHING }, 403);
            if (path === '/monitoring/live' && fixed[path]) return json(later(fixed[path], seconds()));
            if (address in fixed) return json(fixed[address], meta.refused[address]);
            if (address in meta.texts) return { status: 200, type: meta.texts[address].endsWith('.html') ? 'text/html' : 'text/plain', body: await file(meta.texts[address]) };

            const listing = path.match(/^\/properties\/(\d+)$/);
            if (listing) { const row = (await rowsOf('properties')).find(r => r.id === Number(listing[1])); return row ? json(row) : nobody(); }
            const lead = path.match(/^\/crm\/match\/lead\/(\d+)$/);
            if (lead) { const row = (await file(meta.one['/crm/leads/{id}']))[lead[1]]; return row?.property_id ? read(`/crm/match/property/${row.property_id}?${query}`) : nobody(); }

            const one = oneOf(address, meta);
            if (one) { const answers = await file(one.name); return one.id in answers ? json(answers[one.id]) : nobody(); }
            const answer = LISTS[path] && await fromList(LISTS[path], Object.fromEntries(new URLSearchParams(query)), meta);
            if (answer) return json(answer);
            missed.push(address);
            return nobody();
        }

        async function answer(method, address, body) {
            if (method === 'GET') return read(address);
            const meta = await file('meta.json');
            if (method === 'POST' && address in meta.doors) return json(meta.doors[address]);
            if (method === 'POST' && address === '/email/broadcast/preview') return { status: 200, type: 'text/html', body: written(meta.letter, JSON.parse(body)) };
            return json({ detail: SAVED_NOTHING }, 403);
        }
        return { answer, missed };
    }

    /** The live chart draws the difference between two readings, so the counters have to move. */
    function later(live, seconds) {
        const requests = Math.round(seconds * 0.6);
        const wave = 1 + Math.sin(seconds / 40) / 3;
        return {
            ...live, ts: live.ts + seconds, uptime_seconds: live.uptime_seconds + Math.round(seconds), requests: live.requests + requests, latency_count: live.latency_count + requests,
            latency_sum: live.latency_sum + requests * 0.043 * wave, cpu_usage_usec: live.cpu_usage_usec + seconds * 140000 * wave,
        };
    }

    // ── where the pages live ───────────────────────────────────────────────

    /** The recording knows one server, with the pictures at its root. The site is a
     *  folder of somebody's GitHub Pages, and the panel shows no picture whose
     *  address isn't whole (safeUrl in app.js), so the folder is put in front here. */
    const rooted = (text, site) => text.replaceAll('"/images/', `"${new URL(site).pathname}images/`).replace(/https:\/\/panel\.example\.com\/?/g, site);

    // ── the clock and the links ────────────────────────────────────────────

    /** A Date for which the visit begins at the moment of the recording: «today» and
     *  «three minutes ago» stay right however old the recording is. The moment has
     *  no zone, so a visit at 17:00 is at 17:00 in Berlin too. */
    function clock(RealDate, moment) {
        const ahead = new RealDate(moment).getTime() - RealDate.now();
        const now = () => RealDate.now() + ahead;
        return new Proxy(RealDate, {
            construct: (target, given, asked) => Reflect.construct(target, given.length ? given : [now()], asked),
            apply: target => new target(now()).toString(),
            get: (target, name) => name === 'now' ? now : Reflect.get(target, name),
        });
    }

    /** Why a link isn't followed, or null when it may be. The people are invented, their numbers may not be. */
    function staysHere(href) {
        if (/^(tel|sms|mailto):/i.test(href) || /^https?:\/\/(wa\.me|api\.whatsapp\.com|t\.me)\//i.test(href)) return 'آدم‌ها و شماره‌های این نسخهٔ نمایشی ساختگی‌اند؛ تماسی گرفته نمی‌شود.';
        if (/^https?:\/\/([\w-]+\.)*divar\.ir\//i.test(href)) return 'این آگهی ساختگی است و صفحه‌ای در دیوار ندارد.';
        if (/\.apk$|\/releases\//i.test(href) || /^sorinflow:/i.test(href) || /^https?:\/\/([\w-]+\.)*example\.com/i.test(href)) return SAVED_NOTHING;
        return null;
    }

    globalThis.SorinDemo = { createServer, rooted, clock, staysHere, like, SAVED_NOTHING };
})();
