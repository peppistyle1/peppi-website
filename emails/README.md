# Peppi's launch-list emails (Brevo)

Two templates for the "Notify me" form's double opt-in (list "Peppi launch"),
sent from Peppi <support@peppi.style>:

- `confirm.html` — the double opt-in email. Brevo needs the template tagged
  `optin` and the button's link `{{ doubleoptin }}`.
- `welcome.html` — the final confirmation, after the link is clicked: a short
  personal note with no slogan and no unsubscribe link (a reply takes you off),
  so Gmail files it in Primary like the confirmation (the owner, 2026-12-31).
  The launch announcement itself, a marketing email, must carry Brevo's
  unsubscribe link.

Both use table layout and inline styles for email apps, Georgia and Helvetica
(email apps don't load the website's fonts), and two images served by the site:
`src/assets/img/email/peppi-brand-v2.gif` (the P logo and Peppi, the name 6 px lower so its top meets the logo's (the owner, 2026-12-31), with the hanger swinging, 20 frames at 90 ms on one palette, the first frame hanging straight for email apps that don't animate; `peppi-brand.png` is its still version) and
`peppi-signoff.png` ("Your friends at Peppi" in Courgette), both rendered at 3x
on the card's ivory so they stay right in dark mode.
