/* The first script of every page of the live demo, before any of the page's own.
 * It puts demo/browser/answers.js where the server would be, and stops what would
 * leave the page: calls, invented links, the service worker. */
(function () {
    'use strict';
    const { createServer, rooted, clock, staysHere, SAVED_NOTHING } = window.SorinDemo;
    const { moment, version, page } = document.currentScript.dataset;
    const site = new URL('..', document.currentScript.src).href;
    const outside = window.fetch.bind(window);

    // ── the server ─────────────────────────────────────────────────────────

    // On a bad line a file gets lost now and then, and a panel that isn't told who
    // is there shows its sign-in page.
    async function patiently(ask) {
        for (const pause of [300, 1000, 3000]) {
            try { return await ask(); } catch (_) { await new Promise(done => setTimeout(done, pause)); }
        }
        return ask();
    }

    const server = createServer({
        seconds: () => performance.now() / 1000,
        load: name => patiently(async () => {
            const file = await outside(`${site}demo/data/${name}?v=${version}`);
            if (!file.ok) throw new Error(`${name}: ${file.status}`);
            const text = rooted(await file.text(), site);
            return name.endsWith('.json') ? JSON.parse(text) : text;
        }),
    });
    window.SorinDemo.server = server;

    window.fetch = async function (asked, options = {}) {
        const address = new URL(asked.url || asked, location.href);
        if (address.origin !== location.origin || !address.pathname.startsWith('/api/')) return outside(asked, options);
        const { status, type, body } = await server.answer((options.method || 'GET').toUpperCase(), address.pathname.slice(4) + address.search, options.body);
        return new Response(typeof body === 'string' ? body : JSON.stringify(body), { status, headers: { 'Content-Type': `${type}; charset=utf-8` } });
    };

    // Reports of errors in the browser have nowhere to go, and a copy of the panel
    // kept by a service worker would outlive the next recording.
    navigator.sendBeacon = () => true;
    if ('serviceWorker' in navigator) navigator.serviceWorker.register = () => Promise.reject(new Error('not in the demo'));

    // ── the visit ──────────────────────────────────────────────────────────

    window.Date = clock(Date, moment);

    // The door is open to whoever comes, also to somebody who went out before. «خروج»
    // shows the sign-in page then and there, and it takes any name and password.
    const [key, pocket] = { panel: ['sf_token', () => sessionStorage], portal: ['sf_portal_token', () => localStorage] }[page] || [];
    try {
        if (key) pocket().setItem(key, 'demo');
    } catch (_) { /* no storage in this browser: the sign-in page is what they get */ }

    // ── the way out ────────────────────────────────────────────────────────

    function follow(event) {
        const link = event.target.closest && event.target.closest('a[href]');
        const why = link && staysHere(link.href);
        if (!why) return;
        event.preventDefault();
        event.stopPropagation();
        say(why);
    }
    document.addEventListener('click', follow, true);
    document.addEventListener('auxclick', follow, true);

    let quiet;
    function say(text) {
        if (window.showToast) return window.showToast('نسخهٔ نمایشی', text, 'info');
        const note = document.querySelector('.demo-note') || document.body.appendChild(document.createElement('div'));
        note.className = 'demo-note';
        note.setAttribute('role', 'status');
        note.textContent = text;
        clearTimeout(quiet);
        quiet = setTimeout(() => note.remove(), 6000);
    }

    document.addEventListener('DOMContentLoaded', () => {
        // The panel shows a refusal as an error. This one isn't.
        const toast = window.showToast;
        if (toast) window.showToast = (title, text, type) => text === SAVED_NOTHING ? toast('نسخهٔ نمایشی', text, 'info') : toast(title, text, type);

        // The menu of the first page is fixed to the top, where the strip is until somebody scrolls.
        const [strip, menu] = [document.querySelector('.demo-strip'), document.querySelector('nav.nav')];
        if (!strip || !menu) return;
        const top = parseFloat(getComputedStyle(menu).top);
        const place = () => { menu.style.top = `${top + Math.max(0, strip.offsetHeight - window.scrollY)}px`; };
        window.addEventListener('scroll', place, { passive: true });
        window.addEventListener('resize', place);
        place();
    });
})();
