# Glowsill for Home Assistant

Glowsill is a digital photo frame. This add-on lets Home Assistant look after one or more frames, so you can
change things from your phone or computer without walking over to the frame.

## What it gives you

For each frame, Home Assistant shows one device with:

- **A picture of the screen**, so you can see what the frame is showing right now.
- **Buttons** for the next photo, the previous photo and restarting the frame.
- **Switches** to pause or resume the slideshow, turn the screen on or off, and to turn captions, sleeping at night,
  paired photos, skipping junk photos, seasonal photos and automatic updates on or off.
- **Brightness**, how long each photo stays, the clock size and whether photos fill the screen or are shown whole.
- **When night starts and ends**, so the frame sleeps while everyone else does.
- **Information**: how many photos there are, how strong the Wi-Fi is, and how long the frame has been running.
- **Software updates**: Home Assistant tells you when a new version is available and can install it.

## Installing

You need [HACS](https://hacs.xyz) already set up in Home Assistant.

1. In Home Assistant, open **HACS**.
2. Press the three dots at the top right and choose **Custom repositories**.
3. Paste `https://github.com/NuvolaOps/glowsill-ha`, choose **Integration** as the type, and press **Add**.
4. Find **Glowsill** in HACS, press **Download**, then restart Home Assistant when it asks.

## Adding a frame

Switch the frame on and make sure it is on the same Wi-Fi as Home Assistant.

1. Open **Settings > Devices & services**. Home Assistant normally shows the frame as **Discovered**. Press
   **Add**. (If it doesn't appear, press **Add integration**, choose **Glowsill** and type in the frame's address.)
2. Press **Submit**.
3. **Look at the frame's screen.** It asks whether Home Assistant may look after the frame. Tap **Allow**.
   This has to be done on the frame itself, so whoever is at the frame can do it.
4. Home Assistant adds the frame. Done.

If the frame's screen shows nothing, or you tapped **Not now** by mistake, just press **Submit** again.
If nobody taps within about a minute and a half, Home Assistant tells you and you can try again.

Home Assistant can be removed from the frame under Settings > Home Assistant on the frame. If that happens, Home
Assistant will show a notice asking you to allow it again: open it, press **Submit** and tap **Allow** on the frame.

## Trouble

- *Could not reach the frame*: check it is switched on and on the same Wi-Fi as Home Assistant.
- *The picture of the screen is old or missing*: the frame cannot draw it while its photo browser is open. It comes
  back by itself.

Problems or ideas: <https://github.com/NuvolaOps/glowsill-ha/issues>

## For developers

```
python3.13 -m venv .venv && .venv/bin/pip install pytest-homeassistant-custom-component
.venv/bin/pytest
```

The frame's HTTP API is described in the Glowsill firmware repository (`docs/api.md`). Licence: MIT.
