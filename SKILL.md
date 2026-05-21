---
name: figma-canvas-design
description: "Design directly in the Figma canvas via the local Hermes Canvas Bridge plugin. Inspect frames, read color variables, generate dynamic specs, clone & modify, export PNG, and react to selection events in real time."
version: 1.0.0
author: Hermes Agent
tags: [figma, design, plugin-bridge, websocket, canvas, generation]
platforms: [linux, macos, windows]
triggers:
  - design in Figma canvas
  - generate Figma frame
  - create promo in Figma
  - inspect selected Figma frame
  - read Figma color variables
  - clone Figma frame and modify
  - export Figma node as PNG
  - watch Figma selection
  - figma plugin bridge
  - hermes canvas bridge
---

# Figma Canvas Design (Plugin Bridge)

Use this skill when the user wants the agent to design **directly in the Figma canvas** — create/move/resize layers, generate frames from a prompt, clone an example frame, read local color variables, or react to live selection events. This is for true canvas mutation, not REST/comments.

For REST-only access (read files, leave comments, inspect via API) use `creative/figma-design-workflow` instead.

## When to use

- "Buat promo MLBB 1080x1350 di Figma sekarang"
- "Pakai frame yang aku select, bikin variant Free Fire"
- "Ambil warna variables di file ini, dipakai di desain"
- "Generate carousel 5 slide"
- "Export node ini jadi PNG 2x"
- User has the Hermes Canvas Bridge plugin running in figma-linux / Figma desktop

## Architecture

```text
Agent / Hermes
  -> HTTP commands  -> bridge :3131  -> plugin code.js -> canvas mutation
  <- HTTP results   <- bridge        <- plugin code.js
  <- WS events      <- bridge :3131  <- plugin UI (push selectionChanged etc.)
```

- **HTTP** is the command channel. Reliable, request/response, retry-friendly.
- **WebSocket** is the event channel. Live selection / page / document changes flow agent-ward.
- **Best practice:** keep command polling/execution in plugin `code.js`; use the UI iframe only for WebSocket event transport because it has browser APIs. Do not let UI fetch `/commands/next` destructively.
- **The plugin must be running** in Figma with "Start" clicked. It is the hand on the canvas.

## Core workflow

1. **Verify the bridge is up.**
   - `curl -s http://localhost:3131/health`
   - Expect `{"ok":true,...,"wsClients":N}`. If `wsClients` is 0, the plugin is not connected — ask the user to open the plugin and click Start.

2. **Read context before generating.**
   - `inspectSelection` to understand what the user has selected (size, layout, fills, text).
   - `getColorVariables` to read brand tokens.
   - Use these to *ground* the design instead of inventing colors.

3. **Generate with a spec, not a free-form description.**
   - Always emit `createFromSpec` with a concrete JSON tree (FRAME / TEXT / RECTANGLE / ELLIPSE / IMAGE).
   - Reuse colors from `getColorVariables` (bind via `variableBindings` when possible) or copy fills from `inspectSelection`.

4. **Iterate via clone, not regenerate.**
   - When the user says "make a variant" or "but for Free Fire", use `cloneAndModify` on the source node id and patch children by name.
   - This preserves layout, effects, and any fine adjustments the user made.

5. **Watch events for interactive flows.**
   - When the user wants "follow what I select", subscribe to `/ws?role=subscriber` and react to `selectionChanged` events.
   - Do NOT poll. The bridge already broadcasts.

6. **Export for delivery.**
   - `exportNodes` returns PNG/JPG bytes as base64. Decode and write to disk for the user.

## Setup

```bash
# 1. Bridge
cd hermes-figma-bridge
PORT=3131 HOST=localhost npm run bridge

# 2. Plugin (one time): Plugins -> Development -> Import plugin from manifest...
#    Choose <hermes-figma-bridge>/plugin/manifest.json

# 3. Run plugin "Hermes Canvas Bridge" in Figma, set URL http://localhost:3131,
#    keep both "WebSocket events" and "HTTP poll commands" checked, click Start.

# 4. Sanity check
curl -s http://localhost:3131/health
```

## Command sending

```bash
cd hermes-figma-bridge
FIGMA_BRIDGE_URL=http://localhost:3131 npm run send -- examples/inspect-selection.json
# returns { ok:true, command:{ id:"<uuid>", ... } }

# Read result once plugin processed it
curl -s http://localhost:3131/results/<uuid>
```

Or directly with curl:

```bash
curl -s -X POST http://localhost:3131/command \
  -H 'content-type: application/json' \
  -d '{"type":"inspectSelection","payload":{"maxDepth":3}}'
```

## Subscribing to live events

```bash
cd hermes-figma-bridge
npm run subscribe -- http://localhost:3131
```

Expected stream:

```json
{ "kind": "hello", "clientId": "...", "role": "subscriber" }
{ "kind": "event", "event": { "type": "selectionChanged", "selection": [...], "receivedAt": "..." } }
{ "kind": "event", "event": { "type": "commandExecuted", "commandId": "...", "ok": true } }
```

## Command reference (cheat sheet)

- `inspectSelection {maxDepth}` — read selected node tree
- `inspectNode {nodeId, maxDepth}` — read specific node
- `getColorVariables {}` — local color variables
- `createFromSpec {spec}` — generate FRAME/TEXT/RECTANGLE/ELLIPSE/IMAGE tree
- `createPromoFrame {title, subtitle, badge, cta, accent, background, ...}` — preset
- `createFrame {name, width, height, background, x, y}` — empty frame
- `cloneAndModify {sourceNodeId, x, y, name, changes:[{target:{byName|nodeId}, patch}]}`
- `patchNode {nodeId, patch}` — modify existing node
- `moveNode {nodeId, x, y}`
- `resizeNode {nodeId, width, height}`
- `setText {nodeId?, characters, fontName?}`
- `deleteNode {nodeId}`
- `exportNodes {nodeIds, settings:{format:"PNG"|"JPG"|"SVG", constraint:{type:"SCALE",value:2}}}`

Spec node fields:

- `type` (FRAME, TEXT, RECTANGLE, ELLIPSE, IMAGE), `name`, `width`, `height`, `x`, `y`
- `fill` (hex string) or `fills` (array of paints, supports SOLID and GRADIENT_LINEAR/RADIAL/ANGULAR/DIAMOND with `stops`)
- `strokes`, `strokeWeight`
- `effects` (drop shadow, inner shadow, blur — full Figma effect objects)
- `cornerRadius`, `opacity`, `rotation`
- `autoLayout {layoutMode, primaryAxisSizingMode, counterAxisSizingMode, primaryAxisAlignItems, counterAxisAlignItems, itemSpacing, paddingTop/Right/Bottom/Left}`
- `variableBindings: [{field:"fills", variableId:"VariableID:1:9"}]`
- TEXT: `text`/`characters`, `fontName`, `fontSize`, `bold`, `lineHeight`, `letterSpacing`, `textAlignHorizontal`, `textAlignVertical`, `textCase`
- IMAGE: `imageBytes` (base64) or `imageHash`, `scaleMode`

## Design quality rules

1. **Sample before generating.** Always run `inspectSelection` first if user references "this frame" or "the selected one". Do not invent dimensions when a reference is on canvas.
2. **Bind variables, don't hardcode.** If `getColorVariables` returns brand tokens, prefer `variableBindings` over raw hex so future brand updates propagate.
3. **Use auto-layout.** Frames without `autoLayout` look brittle. Default to VERTICAL with sensible padding (72) and itemSpacing (24-32).
4. **Resize text width explicitly.** Otherwise long copy overflows the frame. Set `width: frameWidth - 2*padding`.
5. **Position out of the way.** When generating a new frame next to existing work, set `x: existingFrame.x + existingFrame.width + 200` so it does not overlap.
6. **Clone for variants.** "Same layout, different game" -> `cloneAndModify`, not `createFromSpec` from scratch.
7. **Export at 2x for social.** Default `constraint:{type:"SCALE",value:2}` for Instagram/feed, 3x for hero shots.

## Pitfalls

- **Figma Linux plugin compatibility.** If the plugin crashes in `figma-linux`, check `references/figma-linux-plugin-compat.md`. Figma's plugin parser may reject modern JS syntax (`...`, `??`) even when `node --check` passes; WebSocket should live in the UI iframe, but HTTP command polling/execution must stay in `code.js`.
- **Screenshot paste / vision routing.** If the user pastes a Figma screenshot from Hyprland/cliphist but the model says no image was attached, check `references/hermes-vision-provider-debug.md` before asking them to paste repeatedly. If the image file exists and logs show base64 conversion, the provider/gateway likely dropped multimodal payloads.
- **Plugin must be running.** If `wsClients=0` in `/health`, no command will execute. Ask the user to click Start in the plugin UI.
- **`127.0.0.1` is NOT allowed in Figma manifest.** Always use `localhost`. Manifest already pins `http://localhost:3131` and `ws://localhost:3131`.
- **Font load needed for text.** All text creators in the plugin already call `figma.loadFontAsync`. If the user's design uses a custom font and it is not available, fall back to Inter Regular/Bold.
- **Image needs base64.** When inserting images from disk, read with `fs.readFileSync(path).toString('base64')` first, then send via `imageBytes`.
- **Rebuild after editing modules.** The plugin loads `plugin/src/code.js` which is auto-generated. Run `npm run build` after editing anything in `plugin/src/modules/`. Then re-run the plugin in Figma (no re-import needed unless manifest changed).
- **Do not poll for events.** Use the WebSocket subscriber. Polling `/events` repeatedly is wasteful.
- **Selection events fire often.** Throttle reactions on the agent side; do not auto-generate on every selectionChanged.
- **commandResult event mirrors `/results/<id>`.** Either path works to confirm completion.
- **Long-running batch?** Send commands sequentially and watch `commandExecuted` events in order. The bridge queue is FIFO.

## Patterns

### Generate from a referenced frame

```text
1. inspectSelection -> note size, fills, font, layout
2. getColorVariables -> note brand tokens
3. createFromSpec with matching geometry + variableBindings
```

### Make N variants

```text
1. inspectSelection -> capture sourceNodeId
2. For each variant copy { title, accent, ... }:
     cloneAndModify { sourceNodeId, x: i*1200, changes: [...] }
```

### Live "design as I select"

```text
1. open WS subscriber
2. on selectionChanged -> debounce 500ms
3. inspectNode of selection[0].id -> reason -> generate next variant beside it
```

### Export deliverables

```text
1. exportNodes { nodeIds, settings:{format:"PNG", constraint:{type:"SCALE",value:2}} }
2. for each export: write base64 -> disk in /tmp/figma-out/<name>.png
```

## Files in the bridge repo

- `bridge/server.js` — HTTP + WS server
- `bridge/ws.js` — minimal WebSocket implementation (no deps)
- `bridge/send-command.js` — CLI to enqueue commands
- `bridge/subscribe.js` — CLI WS subscriber
- `plugin/manifest.json` — Figma plugin manifest (allowlist localhost:3131 http+ws)
- `plugin/src/code.js` — auto-generated bundle, loaded by Figma
- `plugin/src/modules/*.js` — modular handlers (utils, inspect, creators, clone, exportOps, events, dispatcher, runtime)
- `plugin/src/ui.html` — plugin iframe; opens WS, polls HTTP commands
- `scripts/build-plugin.js` — concatenates modules into code.js
- `examples/*.json` — ready-to-send command payloads

## Do not

- Do not pretend a frame was created if `commandExecuted.ok` was false. Read `error` and report.
- Do not call REST Composio Figma tools for canvas creation; that path can only leave comments.
- Do not bypass the plugin and call Figma REST for write operations — Figma REST is read-only for layers.
- Do not cache `nodeId` across sessions; ids are per-document and stable, but selection ids are not.
