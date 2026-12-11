# Dairy de Goa

Marketing website for Dairy de Goa, a farm-fresh dairy delivering milk, curd, paneer and ghee across Goa.

- Single-page site (`index.html`) with a 3D glass milk bottle (three.js), product shelf, subscription calculator, farms page and an app-download QR code.
- Pages load on click from the top menu (hash routing); mobile friendly.

## Run locally

```
python -m http.server 4180
```

Then open http://localhost:4180. Internet access is needed for three.js, the QR library and fonts (loaded from CDNs).

## To do before launch

- Replace the placeholder app link (`APP_URL` in `index.html`) with the real Play Store / App Store link.
- Replace sample prices, testimonials, stats and contact details.
