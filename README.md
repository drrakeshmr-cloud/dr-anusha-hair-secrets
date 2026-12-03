# Dr Anusha's Hair Secrets

Home-made hair oil, 100 ml, ₹250. Palakkad, Kerala.
Orders: WhatsApp +91 94972 82456

## Contents

- `index.html` – shop website (product details, ingredients, directions, order form with UPI QR, online-payment placeholder and WhatsApp ordering).
- `reel/dr_anusha_hair_oil_reel_30s.mp4` – 30-second 1080×1920 promo reel.
- `reel/make_reel.py` – script that renders the reel (Python + Pillow + ffmpeg).
- `reel/fonts/` – fonts used by the reel (Google Fonts, SIL Open Font License).

## Before going live

In `index.html`, edit the `CONFIG` block near the end of the file:

- `upiId` – UPI ID payments go to (`9497282456@okbizaxis`, Google Pay for Business).
- `payee` – name on the UPI account (`RK Homeopathy`).
- `delivery` – delivery charge per order (0 = free).

The "Card / Netbanking" option is a placeholder until a payment gateway (Razorpay, Cashfree or PhonePe PG) account is connected.

## Publish the website free with GitHub Pages

Settings → Pages → Source: "Deploy from a branch" → Branch: `main`, folder `/ (root)` → Save.
The site appears at `https://<username>.github.io/<repo-name>/`.

## Re-render the reel

```bash
cd reel
python3 make_reel.py              # drawn bottle
python3 make_reel.py bottle.png   # use a real product photo (transparent PNG)
```

To use the original Dreaming Outloud Sans font, copy its `.ttf` into `reel/fonts/` as `DreamingOutloudSans-Regular.ttf`.
