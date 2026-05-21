# Figma Linux Plugin Bridge Compatibility Notes

Use this reference when developing or debugging the Hermes Canvas Bridge plugin in `figma-linux` on Arch/Hyprland.

## Syntax compatibility

`figma-linux` / Figma's plugin parser can reject modern JavaScript syntax even when local `node --check` passes.

Known failing syntax from this session:

```js
{ ...solid(stop.color).color, a: stop.opacity ?? 1 }
```

Observed Figma console error:

```text
Syntax error on line 72: Unexpected token ...
```

Avoid in plugin `code.js` and module sources:

- object spread (`{ ...x }`)
- nullish coalescing (`??`)
- rely-on-latest-runtime syntax unless verified in Figma console

Prefer older-compatible code:

```js
var color = solid(stop.color).color;
return {
  position: stop.position,
  color: {
    r: color.r,
    g: color.g,
    b: color.b,
    a: stop.opacity !== undefined ? stop.opacity : 1,
  },
};
```

For cloning/defaulting objects, use a helper instead of spread:

```js
function withDefaults(spec, defaults) {
  var out = {};
  var key;
  for (key in spec) out[key] = spec[key];
  for (key in defaults) {
    if (out[key] === undefined || out[key] === null) out[key] = defaults[key];
  }
  return out;
}
```

## WebSocket + command transport best practice

Figma Plugin API access belongs in main plugin code (`code.js`), not in the UI iframe. The UI iframe can open WebSocket connections, but it should not pop commands and execute canvas mutations.

Recommended split:

```text
UI iframe:
  - opens WebSocket
  - forwards plugin events to bridge
  - receives `wake` messages from bridge
  - posts `{type:"pollNow"}` to code.js

code.js:
  - polls/fetches `/commands/next`
  - executes Figma canvas commands
  - posts `/results`
```

Pitfall: if the UI iframe fetches `/commands/next`, it can remove the command from the queue but fail to execute it because it does not have the Figma Plugin API context. Symptom: `/health` shows `queued:0`, events arrive, but `/results/<id>` stays null.

Use a lease-based queue on the bridge: `/commands/next` moves work into `inFlight`, and if no `/results` arrives within `COMMAND_LEASE_MS`, requeue the command and broadcast another `wake`. This prevents command loss during plugin reloads, stale UI code, or runtime errors.

## Defensive event listeners

Some Figma event names/API behavior can differ across environments. Wrap `figma.on(...)` in a `safeOn` helper so unsupported event listeners do not crash plugin startup.

```js
function safeOn(eventName, handler) {
  try {
    figma.on(eventName, handler);
    log("event listener enabled: " + eventName);
  } catch (error) {
    log("event listener skipped: " + eventName + " (" + error.message + ")");
  }
}
```

Useful events to attempt defensively:

- `selectionchange`
- `currentpagechange`
- `documentchange`

## Manifest and reload notes

- Figma manifest `networkAccess.allowedDomains` accepts `localhost`; do not use `127.0.0.1`.
- Include both `http://localhost:3131` and `ws://localhost:3131` when using HTTP commands + WS events.
- If `manifest.json` changes, remove/re-import the dev plugin or restart Figma if the old manifest appears cached.
- If only `plugin/src/code.js` changes, usually close and rerun the plugin. Re-import is not required unless manifest changed.

## Debug sequence

1. Check bridge:

```bash
curl -s http://localhost:3131/health
```

2. Check Figma console for syntax/runtime errors; syntax errors in Figma override local `node --check` success.
3. If `wsClients:1` and `selectionChanged` events arrive but commands time out, inspect whether UI is popping commands instead of `code.js`.
4. Send a lightweight command first:

```bash
FIGMA_BRIDGE_URL=http://localhost:3131 npm run send -- examples/inspect-selection.json
```

5. Read result:

```bash
curl -s http://localhost:3131/results/<command-id>
```
