# Peppi's launch-list emails (Brevo)

Two templates for the "Notify me" form's double opt-in (list "Peppi launch"),
sent from Peppi <support@peppi.style>:

- `confirm.html` — the double opt-in email. Brevo needs the template tagged
  `optin` and the button's link `{{ doubleoptin }}`.
- `welcome.html` — the final confirmation, after the link is clicked; its
  footer has `{{ unsubscribe }}`.

Both use table layout and inline styles for email apps, Georgia and Helvetica
(email apps don't load the website's fonts), and two images served by the site:
`src/assets/img/email/peppi-brand.png` (the P logo, Peppi and the hanger) and
`peppi-signoff.png` ("Your friends at Peppi" in Courgette), both rendered at 3x
on the card's ivory so they stay right in dark mode.
