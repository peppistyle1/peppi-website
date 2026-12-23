"""The "what to wear" guides: one page per occasion of the home page's outfit
grid (its three looks, why each works, tips, what to avoid, questions) and
the Outfit ideas page that lists them. Text in src/guides.json; build.py
renders these like the pages in src/pages/.
"""
import html
import json
import re
from pathlib import Path

LOOKS = ["Classic", "Bold", "Relaxed"]


def load(src):
    return json.loads((Path(src) / "guides.json").read_text())


def _e(text):
    return html.escape(text, quote=True)


def _credit(name, users):
    user = users.get(name)
    who = f'<a href="https://unsplash.com/@{user}">{_e(name)}</a>' if user else _e(name)
    return f'Photo: {who} on <a href="https://unsplash.com">Unsplash</a>'


def _first_sentence(text):
    """The intro's first sentence, for phones (build.py's [[long||short]])."""
    m = re.match(r"(.+?[.!?])\s", text)
    return m.group(1) if m else text


def guide_page(g, users):
    """(meta, body, structured data) for one guide."""
    looks = "\n".join(f'''          <li>
            <figure class="look">
              <div class="look-photo"><img class="is-on" src="assets/img/looks/s{g["set"]}-{name.lower()}.jpg" alt="{_e(look["caption"])}" width="600" height="900"{' fetchpriority="high"' if i == 0 else ' loading="lazy"'}></div>
              <figcaption>
                <strong class="look-name">{name}</strong>
                <span class="look-caption">{_e(look["caption"])}</span>
                <span class="guide-why m-hide">{_e(look["why"])}</span>
                <span class="guide-credit">{_credit(look["credit"], users)}</span>
              </figcaption>
            </figure>
          </li>''' for i, (name, look) in enumerate(zip(LOOKS, g["looks"])))
    # Phones show the first three tips and the first two things to avoid.
    hide = ' class="m-hide"'
    tips = "\n".join(f"            <li{hide if i >= 3 else ''}>{_e(t)}</li>" for i, t in enumerate(g["tips"]))
    avoid = "\n".join(f"            <li{hide if i >= 2 else ''}>{_e(t)}</li>" for i, t in enumerate(g["avoid"]))
    faq = "\n".join(f'''            <details>
              <summary>{_e(f["q"])}</summary>
              <div class="answer"><p>{_e(f["a"])}</p></div>
            </details>''' for f in g["faq"])
    body = f'''
    <section class="band page-hero">
      <div class="wrap">
        <nav class="crumbs small" aria-label="Breadcrumb"><a href="outfit-ideas.html">Outfit ideas</a> <span aria-hidden="true">/</span> {_e(g["occasion"])}</nav>
        <h1 style="margin-top:20px">{_e(g["h1"])}</h1>
        <p class="lede">[[{_e(g["intro"])}||{_e(_first_sentence(g["intro"]))}]]</p>
      </div>
    </section>

    <section class="band band--tight">
      <div class="wrap">
        <div class="section-head">
          <span class="temp-row"><span class="eyebrow">Three outfits · {_e(g["context"])}</span><span class="seg seg--temp" data-temp-unit hidden></span></span>
          <h2>Classic, bold or relaxed.</h2>
        </div>
        <ul class="looks-grid guide-looks">
{looks}
        </ul>
      </div>
    </section>

    <section class="band band--tint band--tight">
      <div class="wrap guide-cols">
        <div>
          <h2 class="guide-h">Tips</h2>
          <ul class="guide-list">
{tips}
          </ul>
        </div>
        <div>
          <h2 class="guide-h">What to avoid</h2>
          <ul class="guide-list guide-list--avoid">
{avoid}
          </ul>
        </div>
      </div>
    </section>

    <section class="band band--tight">
      <div class="wrap">
        <h2 class="guide-h">Questions</h2>
        <div class="faq">
{faq}
        </div>
      </div>
    </section>

    <section class="band band--night band--tight">
      <div class="wrap guide-cta">
        <div>
          <h2>Your three outfits, for <span class="script">your</span> day.</h2>
          <p class="lede">Tell Peppi where you're going, when, and how dressed up you want to be. It checks the weather there and gives you three complete outfits, each with an example photo.</p>
          <p class="guide-more m-hide">Save the looks you love and Peppi learns your taste with its <a href="style-dna.html">Style DNA</a>. With <a href="try-on.html">virtual try-on</a>, see a look on you before you get dressed. With <a href="wardrobe.html">My wardrobe</a>, Peppi builds these outfits from the clothes you already own. Compare the <a href="plans.html">plans</a>, or read the <a href="faq.html">FAQ</a>.</p>
        </div>
        <div class="btns"><a class="btn" href="index.html#get">Get the app</a><a class="btn btn--ghost" href="outfit-ideas.html">More outfit ideas</a></div>
      </div>
    </section>
'''
    occ = g["occasion"].lower()
    meta = {"title": g["title"], "description": g["description"], "nav": "ideas",
            "keywords": [g["h1"], f"{occ} outfits", f"{occ} outfit ideas", f"what to wear {occ}",
                         f"{occ} dress code", "outfit ideas", "what to wear", "AI stylist"]}
    data = [
        {"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}} for f in g["faq"]]},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Outfit ideas", "item": "https://peppi.style/outfit-ideas"},
            {"@type": "ListItem", "position": 2, "name": g["occasion"], "item": f"https://peppi.style/{g['slug']}"}]},
    ]
    return meta, body, data


def hub_page(guides):
    """(meta, body, structured data) for the Outfit ideas page."""
    cards = "\n".join(f'''          <li>
            <a class="idea" href="{g["slug"]}.html">
              <span class="idea-photo"><img src="assets/img/looks/s{g["set"]}-classic.jpg" alt="{_e(g["looks"][0]["caption"])}" width="600" height="900" loading="lazy"></span>
              <strong>{_e(g["h1"])}</strong>
              <span class="small muted">{_e(g["context"])}</span>
            </a>
          </li>''' for g in guides)
    body = f'''
    <section class="band page-hero">
      <div class="wrap">
        <span class="eyebrow">Outfit ideas</span>
        <h1 style="margin-top:20px">What to wear, for <span class="script">every</span> occasion.</h1>
        <p class="lede">[[{len(guides)} popular occasions (Peppi covers 40 in the app), three complete outfits each: a classic choice, a bold one and a relaxed one, with example photos, tips for the dress code and the weather, and what to avoid. With <a href="wardrobe.html">My wardrobe</a>, Peppi builds them from the clothes you already own.||Three outfits each for {len(guides)} popular occasions, or from <a href="wardrobe.html">your own clothes</a>.]]</p>
        <p class="temp-row small muted" style="margin-top:20px">Temperatures in <span class="seg seg--temp" data-temp-unit hidden></span></p>
      </div>
    </section>

    <section class="band band--tight">
      <div class="wrap">
        <ul class="ideas">
{cards}
        </ul>
      </div>
    </section>

    <section class="band band--night band--tight">
      <div class="wrap guide-cta">
        <div>
          <h2>Start from what you <span class="script">own.</span></h2>
          <p class="lede">[[These ideas show what works for each occasion. With My wardrobe, Peppi builds the same kind of outfits from the clothes in your closet, picks a coat when it's cold, and shows each one worn: on you, or on a model you choose.||Peppi can build these outfits from your own clothes, shown worn.]]</p>
          <p class="guide-more m-hide">Up to 10 garments on Discover, 40 with Signature and 100 with Couture. Whatever your wardrobe can't cover comes as new ideas like these.</p>
        </div>
        <div class="btns"><a class="btn" href="wardrobe.html">How My wardrobe works</a><a class="btn btn--ghost" href="plans.html">See the plans</a></div>
      </div>
    </section>
'''
    meta = {"title": "Outfit ideas for every occasion: what to wear · Peppi",
            "description": "What to wear to a wedding, a job interview, a date, a concert and more: three complete outfits for each occasion, with example photos and tips.",
            "nav": "ideas",
            "keywords": ["outfit ideas", "what to wear", "outfit ideas for every occasion", "occasion outfits", "dress code guide", "wedding guest outfits", "job interview outfits", "date night outfits", "AI stylist"]}
    data = [{"@type": "CollectionPage", "name": "Outfit ideas for every occasion", "url": "https://peppi.style/outfit-ideas",
             "hasPart": [{"@type": "WebPage", "name": g["h1"], "url": f"https://peppi.style/{g['slug']}"} for g in guides]}]
    return meta, body, data
