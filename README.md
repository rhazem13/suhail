# Suhail | سهيل

A launch page for a mechanical watch. Scroll and the watch comes apart, then every part goes back to its place. The hands show your own time.

**Open it: https://rhazem13.github.io/suhail/**

صفحة إطلاق لساعة ميكانيكية: انزل في الصفحة فتتفكك الساعة قدامك وترجع تاني، واحفر اسمك على ظهرها، واختار الألوان.

This is my own project. Suhail is an imagined brand, the price is a sample, and the order form sends nothing. It runs in the browser, on phones and desktops, in Arabic and English.

## How it is made

- The watch is modelled by Python scripts and rendered in Blender Cycles (`blender/`), with separate pictures for wide and tall screens.
- The page draws those pictures with a small WebGL layer written for this project (`src/gl.ts`). It carries each film frame along its true motion to the next one, so the scroll stays smooth.
- The hands are separate layers set to the visitor's clock.
- A visitor types a name and sees it engraved on the case back, then moves the light across the metal.
- Dial, case and strap can be changed, with a magnifier for the detail.
- The ticking, five beats a second, is made in code with the Web Audio API. There are no stock photos, models or recordings.

## Run it

```bash
npm ci
npm run dev
npm run build    # static files in dist/
npm start        # serves dist/ on http://127.0.0.1:4863
```

The finished pictures are in `public/m`, so Blender is not needed to run the site. To render them again you need Blender 5.2 as a Python module; the paths at the top of the scripts are the ones on my computer.

## Credits

Fonts: Alexandria, Aref Ruqaa and the others listed in `package.json`, all from Fontsource under the SIL Open Font License 1.1.

Code, design, renders and sound © 2026 Hazem Ragab.
