# Hermes Vision / Screenshot Paste Debugging

Use this when a user pastes a screenshot from Hyprland/cliphist and the chat shows an image path under `~/.hermes/images/`, but `vision_analyze` replies with a generic "I don't see any image" message.

## Symptom

- User pastes an image; Hermes stores it under `~/.hermes/images/clip_*.png`.
- The file exists and `file <path>` reports a valid PNG/JPEG.
- `vision_analyze` logs show the image was read and converted to base64.
- The model response still says no image was attached.

This usually means the problem is not cliphist, Hyprland, or the screenshot file. It is typically the configured provider/gateway not forwarding multimodal `image_url` content blocks to the model, or the auxiliary vision route using a cached/unsupported model.

## Fast checks

```bash
ls -la ~/.hermes/images/ | tail
file ~/.hermes/images/clip_*.png | tail

tail -n 80 ~/.hermes/logs/agent.log 2>/dev/null \
  | grep -iE "image|vision|attach|media|Vision auto-detect|provider|model" \
  | tail -40
```

Important log lines:

```text
tools.vision_tools: Using local image file: ...
tools.vision_tools: Image ready (... KB)
tools.vision_tools: Image converted to base64 (... KB)
agent.auxiliary_client: Vision auto-detect: using main provider ... model=...
```

If all of these appear but the answer is "I don't see an image", the provider/gateway likely dropped the image payload.

## Fix pattern

1. Do not blame cliphist or ask the user to repeatedly paste if the file exists and logs show base64 conversion.
2. Check the model/provider selected for auxiliary vision, not only the main chat model.
3. If using an OpenAI-compatible custom gateway, verify that it supports multimodal image content blocks; many text gateways silently forward only text.
4. Prefer setting `auxiliary.vision` explicitly to a known vision-capable provider/model instead of `auto` when the gateway is ambiguous.
5. Restart or refresh the Hermes session after switching models if logs show `Vision auto-detect` still using a previous model.
6. For immediate debugging of Figma/plugin screenshots, ask the user to type the visible error text while fixing provider routing in parallel.

## Config area to inspect

```yaml
auxiliary:
  vision:
    provider: auto
    model: ''
    base_url: ''
    api_key: ''
```

Set these explicitly if `auto` routes to a text-only or gateway-limited provider.

## Do not encode as a permanent limitation

Do not save "vision tool does not work" as a rule. The durable lesson is the diagnostic sequence: file exists -> logs show base64 conversion -> provider/gateway dropped multimodal payload -> set a real vision provider or fix gateway multimodal support.
