const test = require('node:test');
const assert = require('node:assert/strict');

function element(id) {
  return {
    id, hidden: false, attributes: {}, events: {},
    setAttribute(name, value) { this.attributes[name] = value; },
    getAttribute(name) { return this.attributes[name]; },
    addEventListener(name, handler) { this.events[name] = handler; },
    closest() { return this; },
    focus() { this.focused = true; },
  };
}

function fixture(hash = '') {
  // Deliberately place Results first: the default must name Introduction explicitly.
  const panels = ['results', 'intro', 'methods'].map(id => element('panel-' + id));
  const tabs = panels.map(panel => {
    const tab = element('tab-' + panel.id);
    tab.setAttribute('aria-controls', panel.id);
    return tab;
  });
  const nav = element('nav');
  const listeners = {};
  global.location = { hash };
  global.history = { pushState(_state, _title, value) { global.location.hash = value; } };
  global.window = { addEventListener(name, handler) { listeners[name] = handler; } };
  global.document = {
    querySelectorAll(selector) { return selector.includes('[role="tab"]') ? tabs : panels; },
    querySelector() { return nav; },
    getElementById(id) { return panels.find(panel => panel.id === id); },
    documentElement: { classList: { add() {} } },
  };
  delete require.cache[require.resolve('../../docs/report-tabs.js')];
  require('../../docs/report-tabs.js');
  return { tabs, panels, listeners };
}

test('the report opens Introduction without a section link', () => {
  const f = fixture();
  assert.deepEqual(f.panels.filter(panel => !panel.hidden).map(panel => panel.id), ['panel-intro']);
  assert.equal(f.tabs[1].getAttribute('aria-selected'), 'true');
});

test('explicit section links and tab navigation still work', () => {
  const f = fixture('#panel-methods');
  assert.equal(f.panels[2].hidden, false);
  f.tabs[0].events.click();
  assert.equal(global.location.hash, '#panel-results');
  assert.equal(f.panels[0].hidden, false);
  assert.equal(f.panels[2].hidden, true);
  global.location.hash = '';
  f.listeners.popstate();
  assert.equal(f.panels[1].hidden, false);
  assert.equal(f.panels[0].hidden, true);
});
