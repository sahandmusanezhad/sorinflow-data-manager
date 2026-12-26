// Runs functions of frontend/js/app.js on their own. Whatever they use that a
// test doesn't give them leads to `nothing`: it can be read, called and put
// into a text, and it is always empty.
import { readFileSync } from 'node:fs';
import { strict as assert } from 'node:assert';

const source = readFileSync(new URL('../../frontend/js/app.js', import.meta.url), 'utf8');

export const taken = name => (source.match(new RegExp(`^(async )?function ${name}\\(.*?^}`, 'ms')) ?? assert.fail(`${name}() is not in app.js. Was it renamed?`))[0];

const nothing = new Proxy(function () {}, {
    get: (_, name) => (name === Symbol.toPrimitive ? () => '' : name === 'then' ? undefined : nothing),
    apply: () => nothing,
    construct: () => nothing,
});

/** An element of the page: it remembers what is put into it. */
export class Element {
    value = ''; html = ''; children = [];
    set innerHTML(html) { this.children = []; this.html = html; }
    get innerHTML() { return this.html + this.children.map(child => child.innerHTML).join(''); }
    appendChild(child) { this.children.push(child); }
    insertAdjacentHTML(where, html) { this.html += html; }
    querySelector() { return null; }
    click() {}
}

/** The named functions, among the things that are given. They change those as they would the page's own. */
export function panel(names, given) {
    const world = new Proxy(given, {
        has: () => true,
        get: (_, name) => (name === Symbol.unscopables ? undefined : given[name] ?? globalThis[name] ?? nothing),
    });
    given.run = (code, event) => { given.event = event; return new Function('world', `with (world) { ${code} }`)(world); };
    for (const name of names) given[name] = given.run(`return ${taken(name)}`);
    return given;
}
