const test = require('node:test');
const assert = require('node:assert/strict');

// One dialog script serves method dialogs and annotation dialogs alike.
function fixture() {
  const heading = { focus() { this.focused = true; } };
  const closeButton = { addEventListener(name, handler) { this.click = handler; } };
  const panel = {
    id: 'annotation-benchmark-targeting', open: false, events: {},
    showModal() { this.open = true; },
    close() { this.open = false; this.events.close(); },
    addEventListener(name, handler) { this.events[name] = handler; },
    querySelector(selector) {
      if (selector === 'h2') return heading;
      if (selector === '.technique-close') return closeButton;
      return null;
    },
  };
  const opener = {
    dataset: { technique: panel.id },
    closest() { return this; },
    focus() { this.focused = true; },
  };
  const listeners = {};
  global.document = {
    addEventListener(name, handler) { listeners[name] = handler; },
    getElementById(id) { return id === panel.id ? panel : null; },
    querySelectorAll() { return [panel]; },
  };
  delete require.cache[require.resolve('../../docs/techniques.js')];
  require('../../docs/techniques.js');
  return { panel, opener, heading, closeButton, click: listeners.click };
}

function click(target, extra = {}) {
  const event = { target, button: 0, prevented: false, preventDefault() { this.prevented = true; }, ...extra };
  return event;
}

test('an annotation link opens its dialog inside the report and focuses the title', () => {
  const f = fixture();
  const event = click(f.opener);
  f.click(event);
  assert.equal(f.panel.open, true);
  assert.equal(event.prevented, true);
  assert.equal(f.heading.focused, true);
});

test('closing the dialog returns focus to the link that opened it', () => {
  const f = fixture();
  f.click(click(f.opener));
  f.closeButton.click();
  assert.equal(f.panel.open, false);
  assert.equal(f.opener.focused, true);
});

test('a modified click keeps the ordinary link behaviour', () => {
  const f = fixture();
  const event = click(f.opener, { metaKey: true });
  f.click(event);
  assert.equal(f.panel.open, false);
  assert.equal(event.prevented, false);
});
