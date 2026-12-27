// Run the scripts of a page with an imitation of a page: node page.js HEAD_SCRIPT BODY_SCRIPT
// The imitation has only the parts of a browser that the scripts use. The output is JSON: what the
// scripts did in each scene. test_assets.py reads it.
const fs = require("node:fs");
const vm = require("node:vm");

const [head, body] = process.argv.slice(2).map((path) => fs.readFileSync(path, "utf8"));

class Element {
  constructor() {
    this.dataset = {};
    this.attributes = {};
    this.listeners = {};
    this.names = new Set();
    this.children = {};
    this.properties = {};
    this.textContent = "";
    this.hidden = true;
    const { names, properties } = this;
    this.classList = {
      add: (name) => names.add(name),
      toggle: (name) => (names.delete(name) ? false : Boolean(names.add(name))),
    };
    this.style = { setProperty: (name, value) => (properties[name] = value) };
  }
  querySelector(selector) {
    return this.children[selector] ?? null;
  }
  setAttribute(name, value) {
    this.attributes[name] = value;
  }
  addEventListener(type, listener) {
    this.listeners[type] = listener;
  }
  fire(type) {
    this.listeners[type]();
  }
}

// One page: the stored mode, the mode of the system, the target in the address, and a store that fails.
function page({ stored = null, systemDark = false, hash = "", noStore = false }) {
  const root = new Element();
  const button = Object.assign(new Element(), { textContent: "Dark mode" });
  button.dataset.light = "Light mode";
  const map = new Element();
  const toggle = new Element();
  const range = new Element();
  const items = Object.assign(new Element(), { textContent: '[["One","one.html"],["Two","two.html"]]' });
  const position = Object.assign(new Element(), { textContent: "Notes · 1 / 2" });
  position.dataset.name = "Notes";
  map.children = { ".mp-toggle": toggle, ".mp-range": range, ".mp-items": items, ".mp-head": position };
  const header = Object.assign(new Element(), { offsetHeight: 86 });
  header.querySelector = (selector) => (selector === ".mp.is-open" && map.names.has("is-open") ? map : null);
  const metas = [new Element(), new Element()];
  const target = { shown: 0, scrollIntoView: () => (target.shown += 1) };
  const system = Object.assign(new Element(), { matches: systemDark });
  const store = new Map(stored === null ? [] : [["mode", stored]]);
  const fail = () => {
    throw new Error("the browser does not permit the store");
  };
  const background = { light: "#ffffff", dark: "#000000" };
  const window = {
    document: {
      documentElement: root,
      getElementById: (id) => ({ "mode-toggle": button, part: target })[id] ?? null,
      querySelector: (selector) => ({ ".mp": map, "body>header": header })[selector] ?? null,
      querySelectorAll: (selector) => (selector === "meta[name=theme-color]" ? metas : []),
    },
    localStorage: {
      getItem: (key) => (noStore ? fail() : (store.get(key) ?? null)),
      setItem: (key, value) => (noStore ? fail() : store.set(key, String(value))),
      removeItem: (key) => (noStore ? fail() : store.delete(key)),
    },
    matchMedia: () => system,
    getComputedStyle: (element) =>
      element === root
        ? { getPropertyValue: () => ` ${background[root.dataset.mode ?? (system.matches ? "dark" : "light")]} ` }
        : { position: "sticky" },
    location: { hash, href: "start.html" },
    addEventListener: () => {},
    ResizeObserver: class {
      constructor(measure) {
        this.measure = measure;
      }
      observe(element) {
        element.resize = this.measure;
      }
    },
    JSON,
    String,
    decodeURIComponent,
  };
  window.window = window;
  vm.createContext(window);
  const state = () => ({
    mode: root.dataset.mode ?? null,
    stored: store.get("mode") ?? null,
    button: button.hidden ? null : button.textContent,
    colours: metas.map((meta) => meta.content ?? null),
    height: root.properties["--mp-height"] ?? null,
    open: map.names.has("is-open"),
    expanded: toggle.attributes["aria-expanded"] ?? null,
    position: position.textContent,
    value: range.attributes["aria-valuetext"] ?? null,
    address: window.location.href,
    target: target.shown,
  });
  const run = (code) => vm.runInContext(code, window);
  return { root, button, toggle, range, header, system, state, run };
}

const scenes = {};

// A first visit: the mode button, the path button and the slider.
let it = page({});
it.run(head);
scenes.head = { ...it.state(), marked: it.root.names.has("mp-js") };
it.run(body);
scenes.body = it.state();
it.button.fire("click");
scenes.dark = it.state();
it.button.fire("click");
scenes.system = it.state();
it.toggle.fire("click");
it.header.resize();
scenes.open = it.state();
it.toggle.fire("click");
it.header.resize();
scenes.closed = it.state();
it.range.value = "2";
it.range.fire("input");
scenes.moved = it.state();
it.range.value = "9";
it.range.fire("input");
it.range.fire("change");
scenes.outside = it.state();
it.range.value = "2";
it.range.fire("change");
scenes.stopped = it.state();

// A visit with a stored mode and a target in the address. Then the system changes its mode.
it = page({ stored: "dark", hash: "#part" });
it.run(head);
scenes.storedHead = it.state();
it.run(body);
scenes.storedBody = it.state();
it.system.matches = true;
it.system.fire("change");
scenes.systemDark = it.state();
it.button.fire("click");
scenes.light = it.state();

// A stored value that is not a mode, and a browser that does not permit the store.
it = page({ stored: "blue" });
it.run(head);
it.run(body);
scenes.notAMode = it.state();
it = page({ noStore: true, systemDark: true });
it.run(head);
it.run(body);
it.button.fire("click");
scenes.noStore = it.state();

console.log(JSON.stringify(scenes));
