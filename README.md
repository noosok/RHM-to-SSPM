# RHM to SSPM — website

A static, English-language RHM to SSPM converter. Conversion runs locally in a Web Worker; maps never leave the browser. Notes, music, cover art and compatible metadata are included. SSPM v2 output is compatible with legacy SoundSpacePlus: quantum notes do not set the requires-mods flag.

## Publish on GitHub Pages

Upload all files and folders from this directory to the root of your website repository, including `.github`. In Settings → Pages, select GitHub Actions as the source. Push to `main` or run Publish GitHub Pages from Actions. The deployment provides the website URL.

If replacing an earlier desktop repository, remove its old `src/`, `requirements.txt` and `.github/workflows/windows.yml`, then upload the website files at the repository root. This project has no Python dependency and builds no desktop executable.

## Run locally

Serve this directory over HTTP (for example `python -m http.server 8000`) and open http://localhost:8000. Worker scripts require HTTP/HTTPS; opening index.html directly from disk is not supported. GitHub Pages uses HTTPS.

## Limits

One RHM file at a time; maximum 200 MB, including unpacked entries. Modern browser with Web Workers and Web Crypto required. Audio must be present for legacy SoundSpacePlus playback. Fractional coordinates use float32; ratings use one decimal place, matching SSPM. The site does not generate notes for empty timing templates or invent missing audio.

## Third-party code

`vendor/fflate.js` is fflate 0.8.3, bundled locally under MIT; see `vendor/LICENSE-fflate.txt`. No external scripts, fonts, analytics or CDN are used.
