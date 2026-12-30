"""Build the MAGNHIFFIC static site on the mhongoose (Nicepage 5.2.4) framework.

Run:  python build_site.py
Output: magnhiffic_site/*.html   (CSS/JS/images are copied in beforehand)

Everything user-visible lives in this file. To change the wordmark, the nav,
the footer acknowledgement, or any page's prose, edit here and re-run.
"""
import math
import os, re, hashlib, shutil
from urllib.parse import quote_plus

SITE = "../docs"   # GitHub Pages publishing root

# ---------------------------------------------------------------------- theme
# EVERY font, size and colour of the site is set here, and nowhere else.
# Change a value, run `python3 build_site.py`, and it applies to all 17 pages:
# the build writes docs/theme.css from this dict, and every page loads that
# file last, so its rules win over nicepage.css and over the page stylesheets.
#
# Do NOT edit fonts in nicepage.css — that file is the framework and is meant
# to stay untouched.
THEME = {
    # --- fonts.  Any family that is not websafe must ALSO be listed in
    #     GOOGLE_FONTS below, or the browser falls back silently.
    #     Same fonts as the newsletter and the project policy (user,
    #     2026-12-30): Josefin Sans only for MAGNHIFFIC and the black band,
    #     Lato for everything else.
    "body_font":      "Lato, sans-serif",             # paragraphs, tables
    "heading_font":   "Lato, sans-serif",             # h1-h6
    "display_font":   "'Josefin Sans', sans-serif",   # Home hero title + strapline
    "wordmark_font":  "'Josefin Sans', sans-serif",   # MAGNHIFFIC in the black bar
    "nav_font":       "'Josefin Sans', sans-serif",   # menu in the black bar

    # --- sizes.  root_size scales the entire site (everything else is rem).
    "root_size":      "16px",
    "body_size":      "1.125rem",
    "body_leading":   "1.7",        # line spacing of the text
    "nav_size":       "1.5rem",     # menu in the black bar
    "hero_size":      "4.5rem",     # Home hero title, desktop
    "wordmark_size":  "2rem",

    # --- weight and letter-spacing of the display elements
    "heading_weight": "700",
    "hero_weight":    "600",
    "wordmark_weight": "600",
    "hero_tracking":  "4px",

    # --- colours
    "accent":     "#478ac9",   # links, inline buttons, star hover fill
    "text_color": "#3e3e3e",   # body copy
    "dark_bg":    "#000000",   # header bar, More Info band, footer

    # --- Sample-table subsample fills.  The table sits on the black band, so
    #     these are dark tints that keep white text readable.  Blue vs orange
    #     is the colour-blind-safe pair; change the hexes, not the pairing.
    "magnum_bg":     "#14395c",   # MAGNUM (Venturi et al. 2017) subsample rows
    "radio_loud_bg": "#7a3d00",   # Ruffa et al. 2019 subsample rows (dark orange)
    "other_bg":      "#2b2b2b",   # Additional sources group-label row (neutral)

    # Additional sources are not from either reference sample, so their rows
    # are tinted by AGN type instead of getting the group's own flat colour:
    # lighter blue for Seyferts, lighter red for radio-loud sources.
    "other_seyfert_bg":   "#3d6d92",   # lighter blue
    "other_radioloud_bg": "#8a4646",   # lighter red
}

# Google Fonts to load, in the API's own syntax (family, then the weights you
# actually use — loading fewer weights makes the page faster).  Spaces are "+".
GOOGLE_FONTS = [
    "Lato:300,400,400i,700,700i",
    "Josefin+Sans:400,600",
]

# Back-compatible aliases: the rest of the script reads these two names.
ACCENT = THEME["accent"]
HERO_FONT = THEME["display_font"]

# Radius of the Home-page star, in percent of its box. Bigger = wider star.
STAR_RADIUS = 34.0   # node distance from centre, % of the star box
STAR_BOX = 480       # side of the square the star is drawn in, px
STAR_NODE = 136      # diameter of each round button, px

# ---------------------------------------------------------------- site chrome

NAV = [
    ("Home.html",                "Home",        []),
    ("Science.html",             "Project",     [("Science.html", "Science"),
                                                 ("Sample.html",  "Sample"),
                                                 ("Observations.html", "Observations"),
                                                 ("Public-Data-Release.html", "Data")]),
    ("Publications.html",        "Publications",[]),
    ("Team.html",                "Team",        []),
    ("Join-Us.html",             "Join Us",     []),
    ("Gallery.html",             "Gallery",     []),
]
# Contact.html and Public-Data-Release.html are still built (build_contact,
# build_public_data) but no longer linked from the nav -- Contact isn't
# linked from anywhere else either (reachable only by direct URL); Public
# Data is reachable via the "Data" dropdown item above, which points at it.
# Team Data, Releases and Projects are no longer linked from the Team nav
# dropdown either (Team now points straight at Team.html); they stay
# reachable via the cards on the Team Data page (see DATA_CARDS). The
# "Gallery" nav item is the PUBLIC gallery (build_public_gallery); the
# team's password-gated one lives at Team-Gallery.html (build_gallery).

WORDMARK_FULL = "MeerKAT AGN HI Feeding &amp; Feedback Investigation Close-by"

# Drop-in logo: put a file at images/magnhiffic_logo.png and set this to its
# name; the header/hero will use the image instead of the text wordmark.
LOGO_IMAGE = None

# NOTE FOR REVIEW: the template credited ERC grant 882793 "MeerGas", which is the
# MHONGOOSE-side grant. Replace the text below with MAGNHIFFIC's own funding
# acknowledgement if the funder differs. The ERC/EU flag logo has been removed
# from the footer (see footer()).
FUNDING = 'MAGNHIFFIC is supported by INAF \u2013 Istituto Nazionale di Astrofisica.&nbsp;'

NAV_LINK = ("u-button-style u-nav-link u-text-active-palette-1-base "
            "u-text-hover-palette-2-base")


def _nav_items(link_cls, sub_cls_of, collapsed=False):
    out = []
    for href, label, subs in NAV:
        sub = ""
        if subs:
            inner = "".join(
                '<li class="u-nav-item"><a class="%s" href="%s">%s</a>\n</li>'
                % ("u-button-style u-nav-link" if collapsed
                   else "u-black u-button-style u-nav-link", h, l)
                for h, l in subs)
            sub = ('<div class="u-nav-popup"><ul class="u-h-spacing-20 u-nav '
                   'u-unstyled u-v-spacing-10 u-nav-%d">%s</ul>\n</div>\n'
                   % (sub_cls_of[href], inner))
        style = "" if collapsed else ' style="padding: 10px 20px;"'
        out.append('<li class="u-nav-item"><a class="%s" href="%s"%s>%s</a>%s</li>'
                   % (link_cls, href, style, label, sub or "\n"))
    return "".join(out)


def header():
    """Sticky black header: wordmark (or logo) + dropdown nav + offcanvas nav."""
    if LOGO_IMAGE:
        brand = ('<a href="Home.html" class="u-image u-logo u-image-1">\n'
                 '          <img src="images/%s" class="u-logo-image u-logo-image-1">\n'
                 '        </a>' % LOGO_IMAGE)
    else:
        brand = ('<a href="Home.html" class="u-logo u-wordmark">'
                 '<span class="u-wordmark-text">MAGNHIFFIC</span></a>')

    main = _nav_items(NAV_LINK, {"Science.html": 2, "Team.html": 3})
    coll = _nav_items("u-button-style u-nav-link",
                      {"Science.html": 5, "Team.html": 6}, collapsed=True)
    return """<!-- ==== SHARED HEADER: identical on all pages. Edit here, then run sync_chrome.py (or rebuild). ==== -->
<header class="u-black u-clearfix u-header u-sticky u-sticky-2694 u-header" id="sec-fe27"><div class="u-clearfix u-sheet u-sheet-1">
        %s
        <nav class="u-menu u-menu-dropdown u-offcanvas u-menu-1" data-responsive-from="MD">
          <div class="menu-collapse" style="font-size: 1rem; letter-spacing: 0px;">
            <a class="u-button-style u-custom-left-right-menu-spacing u-custom-padding-bottom u-custom-top-bottom-menu-spacing u-nav-link u-text-active-palette-1-base u-text-hover-palette-2-base" href="#">
              <svg class="u-svg-link" viewBox="0 0 24 24"><use xmlns:xlink="http://www.w3.org/1999/xlink" xlink:href="#menu-hamburger"></use></svg>
              <svg class="u-svg-content" version="1.1" id="menu-hamburger" viewBox="0 0 16 16" x="0px" y="0px" xmlns:xlink="http://www.w3.org/1999/xlink" xmlns="http://www.w3.org/2000/svg"><g><rect y="1" width="16" height="2"></rect><rect y="7" width="16" height="2"></rect><rect y="13" width="16" height="2"></rect>
</g></svg>
            </a>
          </div>
          <div class="u-custom-menu u-nav-container">
            <ul class="u-nav u-unstyled u-nav-1">%s</ul>
          </div>
          <div class="u-custom-menu u-nav-container-collapse">
            <div class="u-black u-container-style u-inner-container-layout u-opacity u-opacity-95 u-sidenav">
              <div class="u-inner-container-layout u-sidenav-overflow">
                <div class="u-menu-close"></div>
                <ul class="u-align-center u-nav u-popupmenu-items u-unstyled u-nav-4">%s</ul>
              </div>
            </div>
            <div class="u-black u-menu-overlay u-opacity u-opacity-70"></div>
          </div>
        </nav>
      </div></header>
<!-- ==== END SHARED HEADER ==== -->""" % (brand, main, coll)


def footer():
    return """<!-- ==== SHARED FOOTER: identical on all pages. Edit here, then run sync_chrome.py (or rebuild). ==== -->
<footer class="u-align-center u-black u-clearfix u-footer u-footer" id="sec-2012"><div class="u-clearfix u-sheet u-sheet-1">
        <div class="u-border-3 u-border-grey-dark-1 u-line u-line-horizontal u-line-1"></div>
        <p class="u-align-left u-small-text u-text u-text-variant u-text-1"> %s<br>
        </p>
      </div></footer>
<!-- ==== END SHARED FOOTER ==== -->""" % FUNDING


def google_fonts_url():
    """The single <link> that loads every family named in GOOGLE_FONTS."""
    return ("https://fonts.googleapis.com/css?family="
            + "|".join(GOOGLE_FONTS) + "&display=swap")


def head(title, css, description=""):
    return """<!DOCTYPE html>
<html style="font-size: THEME_ROOT_SIZE;" lang="en"><head>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta charset="utf-8">
    <meta name="keywords" content="MAGNHIFFIC, MeerKAT, AGN, neutral hydrogen, HI, AGN feeding, AGN feedback, radio galaxies, nearby galaxies, radio astronomy">
    <meta name="description" content="%s">
    <title>%s</title>
    <link rel="stylesheet" href="nicepage.css" media="screen">
<link rel="stylesheet" href="%s" media="screen">
    <link rel="stylesheet" href="theme.css" media="screen">
    <script class="u-script" type="text/javascript" src="jquery.js" defer=""></script>
    <script class="u-script" type="text/javascript" src="nicepage.js" defer=""></script>
    <meta name="generator" content="Nicepage 5.2.4, nicepage.com">
    <link id="u-theme-google-font" rel="stylesheet" href="%s">
    <script type="application/ld+json">{
\t\t"@context": "http://schema.org",
\t\t"@type": "Organization",
\t\t"name": "MAGNHIFFIC"
}</script>
    <meta name="theme-color" content="%s">
    <meta property="og:title" content="%s">
    <meta property="og:description" content="%s">
    <meta property="og:type" content="website">
  </head>""".replace("THEME_ROOT_SIZE", THEME["root_size"]) % (
        description, title, css, google_fonts_url(), ACCENT, title, description)


def page(title, css, sections, description="", body_class="u-body u-xl-mode"):
    """Wrap sections in the shared head/header/footer.

    u-xl-mode is load-bearing, not decoration: nicepage sizes the content
    sheet from --theme-sheet-width-* variables, but above 1199px every rule
    that sets a width is either gated behind .u-xl-mode or reads
    --theme-sheet-width-xxl, which the framework never defines.  Without the
    class the sheet has no width at all on a desktop screen and the content
    runs edge to edge with no gutter.  The gated pages already carry it (see
    gate_body_attrs), which is why only the public pages were affected.
    """
    return "%s\n  <body class=\"%s\">\n    %s\n    %s\n    %s\n  \n</body></html>\n" % (
        head(title, css, description), body_class, header(),
        "\n    ".join(sections), footer())


def write(name, html):
    with open(os.path.join(SITE, name), "w", encoding="utf-8") as fh:
        fh.write(html)
    return name


TPL = "template_css"


def tpl_css(name):
    with open(os.path.join(TPL, name), encoding="utf-8") as fh:
        return fh.read()


def write_css(name, text):
    with open(os.path.join(SITE, name), "w", encoding="utf-8") as fh:
        fh.write(text)
    return name


def tint(hex_colour, frac):
    """Mix a #rrggbb colour with white.  frac=0 -> unchanged, 1 -> white."""
    h = hex_colour.lstrip("#")
    rgb = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    return "#%02x%02x%02x" % tuple(
        int(round(v + (255 - v) * frac)) for v in rgb)


def write_theme_css():
    """Render THEME into docs/theme.css.

    Every page links this file AFTER nicepage.css and after its own
    stylesheet, so these rules decide the site's typography and accent
    colour.  Nicepage's two font hooks (.u-custom-font.u-text-font and
    .u-custom-font.u-heading-font) carry !important in the framework sheet,
    which is why the overrides for those two selectors need it as well; the
    rest win on ordering alone.
    """
    t = dict(THEME)
    t["display_font"] = t.get("display_font") or t["heading_font"]
    t["accent_light"] = tint(t["accent"], 0.27)
    for k in ("magnum", "radio_loud", "other"):
        t[k + "_head"] = tint(t[k + "_bg"], 0.22)
    css = """/* theme.css -- GENERATED by tools/build_site.py from the THEME dict.
   Do not hand-edit: the next build overwrites this file.  To change a font,
   a size or the accent colour, edit THEME at the top of build_site.py and
   re-run it. */

/* ------------------------------------------------------------------ fonts */

.u-body {
  font-family: %(body_font)s;
  font-size: %(body_size)s;
  line-height: %(body_leading)s;
  color: %(text_color)s;
  /* White on black looks bolder than it is: draw it thinner and slightly
     spaced, or the letters run together. */
  letter-spacing: 0.01em;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

/* Short pages: black down to the bottom of the window, footer at the end. */
body.u-body {
  background-color: %(dark_bg)s;
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}

body.u-body > * { flex-shrink: 0; }
body.u-body > .u-footer { margin-top: auto; }

/* Password prompt: its section has no colours of its own. */
section:has(> .u-sheet .u-password-control) { color: #ffffff; }
.u-password-control .u-input { color: #ffffff; background-color: transparent; }
.u-password-control .u-input::placeholder { color: #b3b3b3; opacity: 1; }

h1, h2, h3, h4, h5, h6 {
  font-family: %(heading_font)s;
  font-weight: %(heading_weight)s;
}

.u-custom-font.u-text-font    { font-family: %(body_font)s !important; }
.u-custom-font.u-heading-font { font-family: %(heading_font)s !important; }

/* Header wordmark (the black bar) */
.u-header .u-wordmark .u-wordmark-text {
  font-family: %(wordmark_font)s;
  font-size: %(wordmark_size)s;
  font-weight: %(wordmark_weight)s;
}

/* Menu, in the same bar (and its phone version) */
.u-header .u-nav-link,
.u-sidenav .u-nav-link { font-family: %(nav_font)s; }

.u-header .u-nav-1 > .u-nav-item > .u-nav-link,
.u-sidenav .u-nav-link { font-size: %(nav_size)s; }

/* Larger letters, same total width: less space between the items. The
   padding is an inline style in the markup, hence !important. */
.u-header .u-nav-1 > .u-nav-item > .u-nav-link {
  padding: 8px 13px !important;
  letter-spacing: 0;
}

.u-header .u-nav-popup .u-nav-link {
  font-size: 1.25rem;
  padding-left: 13px !important;
}

/* Home hero */
.u-hero-wordmark {
  font-family: %(display_font)s;
  font-weight: %(hero_weight)s;
  letter-spacing: %(hero_tracking)s;
}

.u-hero-subtitle { font-family: %(display_font)s; }

/* --------------------------------------------------------------- colours */

/* Accent: inline links and active nav items. */
.u-text-palette-1-base,
li.active > a.u-button-style.u-text-palette-1-base,
a.u-button-style.u-text-palette-1-base { color: %(accent)s !important; }

/* Accent as a fill: palette swatches 1 and 3, and the star's hover state. */
.u-palette-1-base,
.u-palette-3-base,
section.u-palette-1-base:before,
section.u-palette-3-base:before,
.u-section-2 a.u-star-node:hover,
.u-section-2 a.u-star-node:focus { background-color: %(accent)s; }

.u-border-palette-3-base { border-color: %(accent)s; }

/* Hover/active states use the framework's lighter step of the same ramp,
   derived here from the accent so one edit recolours both. */
a.u-link.u-hover-palette-1-light-1:hover,
.u-active-palette-1-light-1:active { color: %(accent_light)s !important; }

.u-border-hover-palette-1-light-1:hover,
.u-border-active-palette-1-light-1:active { border-color: %(accent_light)s; }

.u-palette-1-light-1,
section.u-palette-1-light-1:before { background-color: %(accent_light)s; }

/* The dark bands: header bar, More Info section, footer. */
.u-black,
section.u-black:before,
.u-black.u-sidenav:before { background-color: %(dark_bg)s; }

/* Footer divider: the template sized this to leave room for the ERC/EU
   logo beside it. The logo is gone (see footer() in build_site.py), so
   the line now spans the full sheet width instead of the old fixed
   pixel widths, and the funding text no longer indents to clear it. */
.u-footer .u-line-1 {
  width: 100%%;
  margin: 4px 0 0;
}

.u-footer .u-text-1 {
  margin: 12px 24px 17px 0;
}

/* ------------------------------------------- Sample table, by subsample */

tr.u-sample-magnum         > td { background-color: %(magnum_bg)s; }
tr.u-sample-radio_loud     > td { background-color: %(radio_loud_bg)s; }
tr.u-sample-other          > td { background-color: %(other_bg)s; }
tr.u-sample-other-seyfert  > td { background-color: %(other_seyfert_bg)s; }
tr.u-sample-other-radioloud > td { background-color: %(other_radioloud_bg)s; }

/* Group label rows: same hue, one step lighter, left-aligned. */
tr.u-sample-group.u-sample-magnum     > td { background-color: %(magnum_head)s; }
tr.u-sample-group.u-sample-radio_loud > td { background-color: %(radio_loud_head)s; }
tr.u-sample-group.u-sample-other      > td { background-color: %(other_head)s; }

tr.u-sample-group > td {
  font-family: %(heading_font)s;
  font-weight: %(heading_weight)s;
  text-align: left;
  letter-spacing: 1px;
  padding-top: 10px;
  padding-bottom: 10px;
}

tr.u-sample-group .u-sample-ref   { color: #ffffff; text-decoration: underline; }
tr.u-sample-group .u-sample-count { font-weight: 400; opacity: 0.75; }

/* Legend swatches in the intro paragraph. */
.u-sample-key {
  display: inline-block;
  width: 0.9em;
  height: 0.9em;
  vertical-align: -0.05em;
  border: 1px solid rgba(255, 255, 255, 0.5);
}

.u-sample-key-magnum         { background-color: %(magnum_bg)s; }
.u-sample-key-radio_loud     { background-color: %(radio_loud_bg)s; }
.u-sample-key-other          { background-color: %(other_bg)s; }
.u-sample-key-other-seyfert  { background-color: %(other_seyfert_bg)s; }
.u-sample-key-other-radioloud { background-color: %(other_radioloud_bg)s; }

/* Links set inside a sentence. The template's .u-btn base is a padded
   button (display: table; padding: 10px 30px; white-space: nowrap), which
   opens a ~30px gap either side of a link in running prose and stops it
   wrapping with the text. link() and meerkat() add this class to undo that
   without touching .u-btn itself, which real buttons still use. */
a.u-inline-link {
  display: inline;
  padding: 0;
  margin: 0;
  white-space: normal;
  vertical-align: baseline;
  text-align: inherit;
}
""" % t
    return write_css("theme.css", css)


def btn(href, label, n, external=False):
    """Inline text link styled like the template's borderless accent links."""
    tgt = ' target="_blank"' if external else ""
    return ('<a href="%s" class="u-active-none u-border-none u-btn u-button-link '
            'u-button-style u-hover-none u-none u-text-palette-1-base u-btn-%d"%s>%s</a>'
            % (href, n, tgt, label))


def card(icon, title, blurb, href, label, i):
    """One tile of a card repeater (used by the Data page)."""
    return """<div class="u-align-center u-container-style u-list-item u-repeater-item">
              <div class="u-container-layout u-similar-container u-valign-top u-container-layout-%d"><span class="u-file-icon u-icon u-icon-circle u-palette-3-base u-text-white u-icon-%d"><img src="images/%s" alt=""></span>
                <h5 class="u-text u-text-%d">%s</h5>
                <p class="u-text u-text-grey-40 u-text-%d">%s</p>
                <a href="%s" class="u-border-2 u-border-palette-3-base u-btn u-btn-round u-button-style u-hover-palette-3-base u-none u-radius-25 u-text-hover-white u-text-palette-3-base u-btn-%d">%s</a>
              </div>
            </div>""" % (i, i, icon, 2 * i + 1, title, 2 * i + 2, blurb, href, i, label)


def star_points(n=5, radius=STAR_RADIUS, cx=50.0, cy=50.0, start=-90.0):
    """Centres of n nodes on a circle, in percent of the container box.

    start=-90 puts node 1 at the top; nodes then run clockwise.
    """
    out = []
    for k in range(n):
        a = math.radians(start + k * 360.0 / n)
        out.append((cx + radius * math.cos(a), cy + radius * math.sin(a)))
    return out


def star_nav(items, radius=STAR_RADIUS):
    """The five section buttons arranged as a star.

    items: list of (icon, title, blurb, href, label) - the same tuples the old
    card grid used, so labels and links stay declared in one place (HOME_STAR).
    Geometry is computed here: change STAR_RADIUS to resize the star and the
    connecting pentagram follows automatically.
    """
    pts = star_points(len(items), radius)

    # Pentagram: visit every second vertex (0-2-4-1-3), closing the path.
    order = [(2 * k) % len(items) for k in range(len(items))]
    lines = " ".join("%.2f,%.2f" % pts[k] for k in order)

    nodes = []
    for i, (icon, title, blurb, href, label) in enumerate(items, 1):
        x, y = pts[i - 1]
        nodes.append(
            '<a href="%s" title="%s" class="u-star-node u-star-node-%d" '
            'style="left: %.2f%%; top: %.2f%%;">'
            '<span class="u-star-icon"><img src="images/%s" alt=""></span>'
            '<span class="u-star-label">%s</span></a>'
            % (href, title, i, x, y, icon, label))

    return ('<div class="u-star-nav">\n'
            '                  <svg class="u-star-lines" viewBox="0 0 100 100" '
            'preserveAspectRatio="none" aria-hidden="true" focusable="false">\n'
            '                    <polygon points="%s"></polygon>\n'
            '                  </svg>\n                  %s\n'
            '                </div>'
            % (lines, "\n                  ".join(nodes)))


def home_sec2_css():
    """CSS for the Home "More Info" + star section (was section 3, now 2).

    The star itself is driven by three numbers:
      STAR_BOX   - side of the square the star is drawn in (px, desktop)
      STAR_NODE  - diameter of each round button (px, desktop)
      STAR_RADIUS (top of file) - node distance from the centre, in %% of the box
    The nodes' left/top come from star_nav(); everything below is presentation.
    """
    return """

.u-section-2 {
  background-image: none;
}

.u-section-2 .u-sheet-1 {
  min-height: 984px;
}

.u-section-2 .u-layout-wrap-1 {
  margin-top: 38px;
  margin-bottom: 0;
}

.u-section-2 .u-layout-cell-1 {
  min-height: 564px;
}

.u-section-2 .u-container-layout-1 {
  padding: 30px;
}

.u-section-2 .u-text-1 {
  font-weight: 700;
  font-size: 2.25rem;
  margin: 6px 0 0;
}

.u-section-2 .u-text-2 {
  line-height: 1.6;
  margin: 20px 0 0;
}

.u-section-2 .u-btn-1 {
  background-image: none;
  padding: 0;
}

.u-section-2 .u-layout-cell-2 {
  min-height: 564px;
}

.u-section-2 .u-container-layout-2 {
  padding: 10px;
}

/* ---------------------------------------------------------------- the star */

.u-section-2 .u-star-nav {
  position: relative;
  width: %(box)dpx;
  height: %(box)dpx;
  max-width: 100%%;
  margin: 20px auto 0;
}

.u-section-2 .u-star-lines {
  position: absolute;
  left: 0;
  top: 0;
  width: 100%%;
  height: 100%%;
  overflow: visible;
  pointer-events: none;
}

.u-section-2 .u-star-lines polygon {
  fill: none;
  stroke: %(accent)s;
  stroke-width: 1.5;
  stroke-opacity: 0.55;
  vector-effect: non-scaling-stroke;
}

.u-section-2 a.u-star-node {
  position: absolute;
  transform: translate(-50%%, -50%%);
  width: %(node)dpx;
  height: %(node)dpx;
  border-radius: 50%%;
  /* The nodes carry no framework colour/button tokens on purpose: u-none
     forces background-color transparent !important on .u-button-style, which
     would strip the fill. Everything a node needs is declared here. */
  border: 2px solid %(accent)s;
  margin: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 4px;
  padding: 0;
  cursor: pointer;
  white-space: nowrap;
  text-decoration: none;
  color: %(accent)s;
  background-color: rgba(0, 0, 0, 0.85);
  background-image: none;
  text-align: center;
  line-height: 1.1;
  transition: background-color 0.25s, color 0.25s, transform 0.25s;
}

.u-section-2 a.u-star-node:hover,
.u-section-2 a.u-star-node:focus {
  background-color: %(accent)s;
  color: #ffffff;
  transform: translate(-50%%, -50%%) scale(1.08);
}

.u-section-2 .u-star-icon {
  display: block;
  width: %(icon)dpx;
  height: %(icon)dpx;
}

.u-section-2 .u-star-icon img {
  width: 100%%;
  height: 100%%;
  object-fit: contain;
}

.u-section-2 .u-star-label {
  font-size: 0.875rem;
  font-weight: 700;
  letter-spacing: 0.5px;
  text-transform: lowercase;
}

/* ------------------------------------------------------------ the gallery */

.u-section-2 .u-home-gallery-title {
  font-weight: 700;
  font-size: 1.125rem;
  margin: 82px 0 0;
}

/* Each image keeps the size the framework gallery gave it; the title is a
   plain line above the picture rather than an overlay on top of it. */
.u-section-2 .u-home-gallery {
  display: flex;
  gap: 10px;
  width: 1140px;
  margin: 14px auto 60px 0;
}

.u-section-2 .u-home-gallery-item {
  flex: 1;
  min-width: 0;
  margin: 0;
}

.u-section-2 .u-home-gallery-label {
  font-size: 0.875rem;
  font-weight: 600;
  margin: 0 0 6px;
}

/* The link wraps the image only so it can be clicked through to the full-size
   file; it must stay transparent to the flex layout, or it would change the
   rendered image size the breakpoints below are pinned to. */
.u-section-2 .u-home-gallery-link {
  display: block;
  line-height: 0;
}

.u-section-2 .u-home-gallery-img {
  display: block;
  width: 100%%;
  height: 240px;
  object-fit: cover;
}

/* Breakpoints follow the framework's own layout grid: the two cells sit side
   by side down to 768px and stack at 767px and below (nicepage.css). The star
   box is sized to fit the cell it lands in at each step. */
@media (max-width: 1199px) {
  .u-section-2 .u-sheet-1 {
    min-height: 900px;
  }

  .u-section-2 .u-layout-cell-1 {
    min-height: %(cell1199)dpx;
  }

  .u-section-2 .u-layout-cell-2 {
    min-height: %(cell1199)dpx;
  }

  .u-section-2 .u-star-nav {
    width: %(box1199)dpx;
    height: %(box1199)dpx;
  }

  .u-section-2 a.u-star-node {
    width: %(node1199)dpx;
    height: %(node1199)dpx;
  }

  .u-section-2 .u-star-icon {
    width: %(icon1199)dpx;
    height: %(icon1199)dpx;
  }

  .u-section-2 .u-home-gallery {
    width: 940px;
  }

  .u-section-2 .u-home-gallery-img {
    height: 198px;
  }
}

/* Cells are still side by side here but only ~360px wide, so the star shrinks
   hard and the labels drop a step. */
@media (max-width: 991px) {
  .u-section-2 .u-sheet-1 {
    min-height: 1000px;
  }

  .u-section-2 .u-layout-cell-1 {
    min-height: %(cell991)dpx;
  }

  .u-section-2 .u-layout-cell-2 {
    min-height: %(cell991)dpx;
  }

  .u-section-2 .u-container-layout-2 {
    padding: 4px;
  }

  .u-section-2 .u-star-nav {
    width: %(box991)dpx;
    height: %(box991)dpx;
  }

  .u-section-2 a.u-star-node {
    width: %(node991)dpx;
    height: %(node991)dpx;
  }

  .u-section-2 .u-star-icon {
    width: %(icon991)dpx;
    height: %(icon991)dpx;
  }

  .u-section-2 .u-star-label {
    font-size: 0.625rem;
  }

  .u-section-2 .u-home-gallery {
    width: 720px;
  }

  .u-section-2 .u-home-gallery-img {
    height: 222px;
  }
}

/* Cells stack: the star gets the full sheet width back. */
@media (max-width: 767px) {
  .u-section-2 .u-sheet-1 {
    min-height: 1900px;
  }

  .u-section-2 .u-container-layout-1 {
    padding-left: 10px;
    padding-right: 10px;
  }

  .u-section-2 .u-layout-cell-2 {
    min-height: %(cell767)dpx;
  }

  .u-section-2 .u-star-nav {
    width: %(box767)dpx;
    height: %(box767)dpx;
  }

  .u-section-2 a.u-star-node {
    width: %(node767)dpx;
    height: %(node767)dpx;
  }

  .u-section-2 .u-star-icon {
    width: %(icon767)dpx;
    height: %(icon767)dpx;
  }

  .u-section-2 .u-star-label {
    font-size: 0.8125rem;
  }

  .u-section-2 .u-home-gallery {
    width: 540px;
    flex-direction: column;
  }

  .u-section-2 .u-home-gallery-img {
    height: 335px;
  }
}

/* Phones: a 340px sheet leaves no room for a star, so the buttons become a
   plain centred row. Once they are static the inline left/top is ignored. */
@media (max-width: 575px) {
  .u-section-2 .u-sheet-1 {
    min-height: 1680px;
  }

  .u-section-2 .u-layout-cell-2 {
    min-height: 100px;
  }

  .u-section-2 .u-star-nav {
    width: 100%%;
    height: auto;
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 14px;
  }

  .u-section-2 .u-star-lines {
    display: none;
  }

  .u-section-2 a.u-star-node {
    position: static;
    transform: none;
    width: %(node575)dpx;
    height: %(node575)dpx;
  }

  .u-section-2 .u-star-icon {
    width: %(icon575)dpx;
    height: %(icon575)dpx;
  }

  .u-section-2 a.u-star-node:hover,
  .u-section-2 a.u-star-node:focus {
    transform: scale(1.08);
  }

  /* The sheet is 340px here; without this the strip keeps the 540px width
     from the 767 breakpoint and overflows the screen. Height follows the
     same 540x335 proportion. */
  .u-section-2 .u-home-gallery {
    width: 340px;
  }

  .u-section-2 .u-home-gallery-img {
    height: 211px;
  }
}
""" % dict(
        {"accent": ACCENT, "box": STAR_BOX, "node": STAR_NODE},
        # box/node at each breakpoint, as a fraction of the desktop size
        **{k % bp: int(v * f) for bp, (bf, nf) in
           {1199: (0.85, 0.95), 991: (0.65, 0.74),
            767: (0.83, 0.86), 575: (0.80, 0.80)}.items()
           for k, v, f in (("box%d", STAR_BOX, bf), ("node%d", STAR_NODE, nf))},
        **{"icon": int(STAR_NODE * 0.34)},
        **{"icon%d" % bp: int(STAR_NODE * nf * 0.34) for bp, nf in
           {1199: 0.95, 991: 0.74, 767: 0.86, 575: 0.80}.items()},
        # the cell must clear the star box plus its 20px top margin and the
        # container padding, or the star pushes the cell taller than the row
        **{"cell%d" % bp: int(STAR_BOX * bf) + 20 + 2 * pad for bp, bf, pad in
           [(1199, 0.85, 10), (991, 0.65, 4), (767, 0.83, 10)]})


# The framework's gallery() widget - a grid of images with the heading and
# caption painted over each one and revealed on hover - used to live here. It
# lost its last caller when Team-Gallery moved to home_gallery_strip(), so it
# was removed; see git history if a hover gallery is ever wanted again.


# ---------------------------------------------------------------------- Home

HOME_BLURB = (
    'MAGNHIFFIC ("MeerKAT AGN HI Feeding &amp; Feedback Investigation Close-by") '
    'is a project studying 22 nearby Active Galactic Nuclei (AGN) through sensitive '
    'observations of their neutral hydrogen (HI). MAGNHIFFIC investigates the '
    'typical column densities of the HI inflows and outflows involved in AGN '
    'feedback (10<sup>18-19</sup> cm<sup>-2</sup>) with kilo-parsec resolution, '
    'or better, using {MEERKAT} and ancillary observations of the multi-phase gas.')

HOME_MORE = (
    'MAGNHIFFIC probes part of the parameter space in AGN studies that has not '
    'yet been observed with any radio telescope. The {MEERKAT} observations provide '
    'at least 10 times deeper HI column density sensitivity than existing data, '
    'while improving the spatial and spectral resolution by at least a factor 3. '
    'MAGNHIFFIC will be the benchmark study of the distribution and kinematics of '
    'the HI in galaxies hosting an AGN.&nbsp;<br>The sample of nearby AGN is '
    'divided between radiative AGN and radio-jetted AGN and spans different '
    'energetic outputs, ages, host galaxies and environments.&nbsp;Combining the '
    'HI with the molecular and ionised gas, MAGNHIFFIC will infer the physical '
    'conditions and the total mass of the multi-phase outflows, and investigate '
    'their impact on the star formation of the host galaxies.&nbsp;')

# Gallery images, shown both as the Home strip and on Gallery.html. Swap in
# the three new science images once the files are in docs/images/ -
# gallery_items() falls back per-slot (or drops the slot, if a fallback isn't
# given) until they are. Titles show as an always-on caption over each image.
HOME_GALLERY = [
    "NGC3100_group_opt_hi.jpg",
    "cenA_axes.jpg",
    "NGC_1316_apod.jpg",
]
HOME_GALLERY_TITLES = [
    "NGC3100",
    "Centaurus A",
    "Fornax A",
]
HOME_GALLERY_FALLBACK = [
    "2017_meerkat_01-1030x578.jpg",
    None,
    "fornaxAcontHI.jpg",
]


def gallery_items(announce=False):
    """(image, title) pairs for the slots whose image exists on disk."""
    items = []
    missing = []
    for target, fallback, title in zip(HOME_GALLERY, HOME_GALLERY_FALLBACK,
                                       HOME_GALLERY_TITLES):
        if os.path.exists(os.path.join(SITE, "images", target)):
            items.append((target, title))
        elif fallback:
            items.append((fallback, title))
            missing.append(target)
        else:
            missing.append(target)
    if missing and announce:
        print("  note: gallery has no image yet for %s" % ", ".join(missing))
    return items


def home_gallery_strip(items):
    """items: (image, title) pairs, or (image, title, caption) triples.

    The title is a plain line above the picture. A caption, where given, is a
    plain line below it - that is how Team-Gallery shows the descriptions the
    framework gallery() widget used to paint over the image on hover. The Home
    strip and the public Gallery pass pairs and so emit no caption at all;
    their markup must stay byte-identical, so nothing is added for a pair.
    """
    figs = ""
    for item in items:
        img, title = item[0], item[1]
        figs += (
            '\n          <figure class="u-home-gallery-item">'
            '\n            <figcaption class="u-home-gallery-label">%s</figcaption>'
            '\n            <a class="u-home-gallery-link" href="images/%s" '
            'target="_blank" rel="noopener" title="%s \u2014 view full size">'
            '\n              <img class="u-home-gallery-img" src="images/%s" alt="%s">'
            '\n            </a>' % (title, img, title, img, title))
        if len(item) > 2:
            figs += ('\n            <figcaption class="u-home-gallery-caption">'
                     '%s</figcaption>' % item[2])
        figs += '\n          </figure>'
    return '<div class="u-home-gallery">%s\n        </div>' % figs


MEERKAT_LINK_ATTRS =('class="u-active-none u-border-none u-btn u-button-link '
                      'u-button-style u-hover-none u-none u-inline-link '
                      'u-text-palette-1-base u-btn-%d" target="_blank"')


def meerkat(n):
    return ('<a href="https://www.sarao.ac.za/science/meerkat/" ' +
            (MEERKAT_LINK_ATTRS % n) + '>MeerKAT</a>')


# The five section buttons of the Home star. Order is the drawing order:
# node 1 sits at the top, the rest run clockwise.
HOME_STAR = [
    ("860766-ab3e1c93.png",  "The Team",   "A list of MAGNHIFFIC team members",
     "Team.html", "team"),
    ("1534069-91ba2df8.png", "The Sample", "The 22 AGN of MAGNHIFFIC and their properties",
     "Sample.html", "sample"),
    ("1087927-e922035e.png", "The Science", "The science behind MAGNHIFFIC",
     "Science.html", "science"),
    ("4675731-c24b0e52.png", "The Observations", "The MAGNHIFFIC observations",
     "Observations.html", "observations"),
    ("1822940-3e8f21d7.png", "The Data",   "A link to MAGNHIFFIC data (team only)",
     "Data.html", "data"),
]


def build_home():
    hero = """<section class="skrollable u-align-center u-clearfix u-image u-parallax u-section-1" id="carousel_c016" data-image-width="671" data-image-height="582">
      <div class="u-clearfix u-sheet u-sheet-1">
        <h1 class="u-hero-wordmark u-text u-text-body-alt-color u-text-1">MAGNHIFFIC</h1>
        <h5 class="u-hero-subtitle u-text u-text-body-alt-color u-text-2">%s</h5>
        <p class="u-text u-text-body-alt-color u-text-3"> %s<br>
        </p>
      </div>
    </section>""" % (WORDMARK_FULL, HOME_BLURB.replace("{MEERKAT}", meerkat(1)))

    gal = home_gallery_strip(gallery_items(announce=True))

    # Section 2 of the old layout (the "Information on MAGNHIFFIC" card grid) is
    # gone: its five buttons now live in the star, in the right-hand cell here.
    more = """<section class="u-black u-clearfix u-section-2" id="carousel_d920">
      <div class="u-clearfix u-sheet u-sheet-1">
        <div class="u-clearfix u-expanded-width u-layout-wrap u-layout-wrap-1">
          <div class="u-layout">
            <div class="u-layout-row">
              <div class="u-container-style u-layout-cell u-size-30 u-layout-cell-1">
                <div class="u-container-layout u-container-layout-1">
                  <h2 class="u-text u-text-1">More Info</h2>
                  <p class="u-custom-font u-text u-text-font u-text-2"> %s
                  </h6>
                </div>
              </div>
              <div class="u-container-style u-layout-cell u-size-30 u-layout-cell-2">
                <div class="u-container-layout u-container-layout-2">
                  %s
                </div>
              </div>
            </div>
          </div>
        </div>
        <h4 class="u-text u-home-gallery-title">Gallery</h4>
        %s
      </div>
    </section>""" % (HOME_MORE.replace("{MEERKAT}", meerkat(1)),
                     star_nav(HOME_STAR), gal)

    desc = ("MAGNHIFFIC: a MeerKAT project studying neutral hydrogen in 22 nearby "
            "active galactic nuclei, probing AGN feeding and feedback.")
    html = page("Home", "Home.css", [hero, more], desc)
    write("Home.html", html)
    write("index.html", html)

    # ---- Home.css
    hero_font = ("\n  font-family: %s;" % HERO_FONT) if HERO_FONT else ""
    sec1 = """ .u-section-1 {
  background-image: url("images/fornaxAcontHI.jpg");
}

.u-section-1 .u-sheet-1 {
  min-height: 700px;
}

.u-section-1 .u-text-1 {
  font-size: %(hs)s;
  width: 894px;
  margin: 170px auto 0;%(hf)s
}

.u-section-1 .u-text-2 {
  font-size: 1.25rem;
  width: 894px;
  margin: 18px auto 0;
}

.u-section-1 .u-text-3 {
  font-size: 1.125rem;
  width: 894px;
  font-weight: normal;
  margin: 46px auto 60px;
}

.u-section-1 .u-btn-1 {
  background-image: none;
  padding: 0;
}

@media (max-width: 1199px) {
   .u-section-1 {
    background-position: 50%% 50%%;
  }

  .u-section-1 .u-sheet-1 {
    min-height: 620px;
  }
}

@media (max-width: 991px) {
  .u-section-1 .u-sheet-1 {
    min-height: 560px;
  }

  .u-section-1 .u-text-1 {
    width: 720px;
    font-size: 3.5rem;
    margin-top: 140px;
  }

  .u-section-1 .u-text-2 {
    width: 720px;
  }

  .u-section-1 .u-text-3 {
    width: 720px;
  }
}

@media (max-width: 767px) {
  .u-section-1 .u-sheet-1 {
    min-height: 520px;
  }

  .u-section-1 .u-text-1 {
    width: 540px;
    font-size: 2.75rem;
    margin-top: 120px;
  }

  .u-section-1 .u-text-2 {
    width: 540px;
    font-size: 1.125rem;
  }

  .u-section-1 .u-text-3 {
    width: 540px;
  }
}

@media (max-width: 575px) {
  .u-section-1 .u-sheet-1 {
    min-height: 480px;
  }

  .u-section-1 .u-text-1 {
    width: 340px;
    font-size: 2rem;
    letter-spacing: 2px;
    margin-top: 100px;
  }

  .u-section-1 .u-text-2 {
    width: 340px;
    font-size: 1rem;
  }

  .u-section-1 .u-text-3 {
    width: 340px;
  }
}""" % {"hf": hero_font, "hs": THEME["hero_size"]}
    write_css("Home.css", sec1 + home_sec2_css())


# ------------------------------------------------------------------- helpers

def link(href, label, n, external=False, title=None):
    tgt = ' target="_blank"' if external else ""
    ttl = ' title="%s"' % title if title else ""
    return ('<a%s href="%s" class="u-active-none u-border-none u-btn u-button-style '
            'u-hover-none u-none u-inline-link u-text-palette-1-base u-btn-%d"%s>%s</a>'
            % (ttl, href, n, tgt, label))


def bullets(items, n=1):
    lis = "".join(
        '\n                    <li>\n                      <div class="u-list-icon">\n'
        '                        <div>\u25cb</div>\n                      </div>%s\n'
        '                    </li>' % it for it in items)
    return ('<ul class="u-custom-list u-text u-text-default u-text-%d">%s\n'
            '                  </ul>' % (n, lis))


def two_col(sec_id, sec_no, left, right, extra_sec_class="", left_class="",
            right_class="u-align-center"):
    """Template's standard alternating text/image band."""
    return """<section class="u-black u-clearfix %su-section-%d" id="%s">
      <div class="u-clearfix u-sheet u-sheet-1">
        <div class="u-clearfix u-expanded-width u-layout-wrap u-layout-wrap-1">
          <div class="u-layout">
            <div class="u-layout-row">
              <div class="%su-container-style u-layout-cell u-size-30 u-layout-cell-1">
                <div class="u-container-layout u-container-layout-1">
                  %s
                </div>
              </div>
              <div class="%s u-container-style u-layout-cell u-shape-rectangle u-size-30 u-layout-cell-2">
                <div class="u-container-layout u-valign-middle u-container-layout-2">
                  %s
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>""" % (extra_sec_class, sec_no, sec_id, left_class, left,
                     right_class, right)


def banner(sec_id, sec_no, heading, sub="", align="u-align-center"):
    """Single-column heading band used at the top of interior pages."""
    body = '<h2 class="u-text u-text-1">%s</h2>' % heading
    if sub:
        body += '\n        <p class="u-align-left u-text u-text-2">%s</p>' % sub
    return """<section class="%s u-black u-clearfix u-section-%d" id="%s">
      <div class="u-clearfix u-sheet u-sheet-1">
        %s
      </div>
    </section>""" % (align, sec_no, sec_id, body)


def circle_img(image, w, h, n=1):
    return ('<div class="u-image u-image-circle u-image-%d" data-image-width="%d" '
            'data-image-height="%d"></div>' % (n, w, h))


def plain_img(image, w, h, n=1, extra="u-image-circle u-preserve-proportions"):
    return ('<img class="u-image %s u-image-%d" src="images/%s" alt="" '
            'data-image-width="%d" data-image-height="%d">' % (extra, n, image, w, h))


# ------------------------------------------------------------------- Science

SCI_PROJECTS = [
    ("Cold gas accretion in radiative mode AGN and its effects on star formation",
     ["how is gas funneled from the IGM to the centre of radiative AGN?",
      "over which timescales can nuclear activity be sustained?",
      "to which extent are AGN outflows effective in unsettling the ISM and "
      "changing the star formation?"]),
    ("The role of cold gas in the duty-cycle of AGN",
     ["what is the origin of the cold gas found in the circum-nuclear regions of "
      "jetted AGN?",
      "how do radio jets modify the cold ISM from the circum-nuclear to the "
      "inter-galactic scales?",
      "which mechanisms sustain recursive AGN activity, and over which "
      "timescales?"]),
    ("MAGNHIFFIC results within the theoretical framework of AGN feeding and "
     "feedback",
     ["provide a detailed description of the expansion history of radiative winds "
      "and jets in radio-loud AGN",
      "determine which observational constraints identify and describe the "
      "phenomena of feeding and feedback in radiative AGN",
      "implement in hydrodynamical simulations the physical and kinematical "
      "conditions of the multi-phase ISM involved in feeding and feedback, to "
      "understand the duty-cycle of AGN"]),
]

# Caption under the sensitivity figure (beamNhiwhiteNo.jpg) on the Science page.
SCIENCE_SENS_CAPTION = (
    "HI column density sensitivity (3&sigma; over 16 km/s) of the MAGNHIFFIC "
    "MeerKAT observations as a function of spatial resolution. For comparison: "
    "HI absorption surveys (VG89: van Gorkom et al. 1989; G99: Gallimore et al. "
    "1999; G15+M17: Gereb et al. 2015, Maccagni et al. 2017), HI emission in "
    "early-type galaxies (E10: Emonts et al. 2010; A3D: ATLAS<sup>3D</sup>, "
    "Serra et al. 2012), and deep published observations of individual AGN "
    "(Centaurus A: Struve et al. 2010; IC 5063: Morganti et al. 1998; "
    "PKS 1718-649: Maccagni et al. 2014; NGC 3100: Maccagni et al. 2023; "
    "Fornax A: Horellou et al. 2001; NGC 1052: van Gorkom et al. 1986). "
    "MAGNHIFFIC reaches 10<sup>18</sup> cm<sup>&minus;2</sup> on kpc scales, "
    "so it can trace HI from the circum-nuclear regions out to the "
    "circum-galactic medium.")


def build_science():
    """One two-column band: the projects on the left, the figures stacked
    down the right.  Not two_col(), because that helper centres its right
    cell vertically -- here the figures have to start level with the text
    at the top of a much taller left column."""
    proj_html = ""
    for i, (title, qs) in enumerate(SCI_PROJECTS, 1):
        intro = ("This project will combine the results of the MAGNHIFFIC "
                 "observations with hydrodynamical simulations to:"
                 if i == 3 else "This project will investigate:")
        proj_html += """
                  <h5 class="u-text u-text-%d">%d. %s</h5>
                  <p class="u-align-left u-text u-text-%d">%s</p>
                  %s""" % (3 * i, i, title, 3 * i + 1, intro, bullets(qs, 3 * i + 2))

    left = ('<p class="u-text u-text-2">MAGNHIFFIC is organised around three '
            'complementary projects</p>%s' % proj_html)

    # (image, width, height, caption or None); the caption sits under its image.
    figs = "".join(
        '\n                  <img class="u-image u-image-contain '
        'u-image-default u-preserve-proportions u-image-%d" src="images/%s" '
        'alt="" data-image-width="%d" data-image-height="%d">%s'
        % (n, f, w, h,
           '\n                  <p class="u-text u-science-caption">%s</p>' % cap
           if cap else "")
        for n, (f, w, h, cap) in enumerate(
            [("beamNhiwhiteNo.jpg", 1600, 1600, SCIENCE_SENS_CAPTION),
             ("fornaxAcontHI.jpg", 671, 582, None)], 1))

    s1 = """<section class="u-black u-clearfix u-section-1" id="sec-d121">
      <div class="u-clearfix u-sheet u-sheet-1">
        <div class="u-clearfix u-expanded-width u-layout-wrap u-layout-wrap-1">
          <div class="u-layout">
            <div class="u-layout-row">
              <div class="u-container-style u-layout-cell u-size-30 u-layout-cell-1">
                <div class="u-container-layout u-valign-top u-container-layout-1">
                  %s
                </div>
              </div>
              <div class="u-align-center u-container-style u-layout-cell u-shape-rectangle u-size-30 u-layout-cell-2">
                <div class="u-container-layout u-valign-top u-container-layout-2">%s
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>""" % (left, figs)

    desc = ("The science of MAGNHIFFIC: HI inflows and outflows, AGN duty cycles "
            "and multi-phase feedback in 22 nearby active galaxies.")
    write("Science.html", page("Science", "Science.css", [s1], desc))

    write_css("Science.css", """ .u-section-1 {
  background-image: none;
}

.u-section-1 .u-sheet-1 {
  min-height: 1120px;
}

.u-section-1 .u-layout-wrap-1 {
  margin-top: 60px;
  margin-bottom: 60px;
}

.u-section-1 .u-layout-cell-1,
.u-section-1 .u-layout-cell-2 {
  min-height: 100px;
}

.u-section-1 .u-container-layout-1 {
  padding: 0 30px 0 0;
}

.u-section-1 .u-container-layout-2 {
  padding: 0 0 0 30px;
}

.u-section-1 .u-image-1,
.u-section-1 .u-image-2 {
  width: 100%;
  max-width: 500px;
  height: auto;
  margin: 0 auto;
}

.u-section-1 .u-image-2 {
  margin-top: 40px;
}

/* Same size as the Team Gallery captions. */
.u-section-1 .u-science-caption {
  max-width: 500px;
  font-size: 0.9375rem;
  line-height: 1.5;
  margin: 10px auto 0;
  text-align: left;
}

.u-section-1 .u-text-2 {
  font-weight: 400;
  font-size: 1.125rem;
  margin: 0;
}

.u-section-1 .u-text-3,
.u-section-1 .u-text-6,
.u-section-1 .u-text-9 {
  font-weight: 700;
  font-size: 1.25rem;
  margin: 46px 0 0;
}

.u-section-1 .u-text-4,
.u-section-1 .u-text-7,
.u-section-1 .u-text-10 {
  margin: 14px 0 0;
}

.u-section-1 .u-text-5,
.u-section-1 .u-text-8,
.u-section-1 .u-text-11 {
  line-height: 1.6;
  margin: 12px 0 0 20px;
}

@media (max-width: 1199px) {
  .u-section-1 .u-sheet-1 {
    min-height: 1180px;
  }
}

@media (max-width: 991px) {
  .u-section-1 .u-sheet-1 {
    min-height: 1430px;
  }

  .u-section-1 .u-container-layout-1 {
    padding: 0 15px 0 0;
  }

  .u-section-1 .u-container-layout-2 {
    padding: 0 0 0 15px;
  }
}

@media (max-width: 767px) {
  .u-section-1 .u-sheet-1 {
    min-height: 2060px;
  }

  .u-section-1 .u-container-layout-1,
  .u-section-1 .u-container-layout-2 {
    padding: 0;
  }

  .u-section-1 .u-image-1 {
    margin-top: 40px;
  }
}

@media (max-width: 575px) {
  .u-section-1 .u-sheet-1 {
    min-height: 2140px;
  }
}""")


# -------------------------------------------------------------------- Sample

SAMPLE_INTRO = (
    'The table below lists the {N} active galaxies in the MAGNHIFFIC sample and '
    'its reference subsamples. An '
    '{ASCII} of this table is also available. Each object name links to its entry '
    'in {NED}.&nbsp;'
    '<br><br>{GROUPS} Rows are grouped by subsample and, within each group, '
    'sorted by increasing luminosity distance. {LEGEND}')

# Subsample groups, in the order they appear in the table.  The `key` must match
# the `subsample` column of sample_table.csv; any row whose value is not one of
# these keys falls into the last group.  A group with no rows is not rendered.
SAMPLE_GROUPS = [
    ("magnum", "MAGNUM subsample", "Venturi et al. (2017)",
     "https://doi.org/10.3389/fspas.2017.00046"),
    ("radio_loud", "Radio-loud subsample", "Ruffa et al. (2019)",
     "https://ui.adsabs.harvard.edu/abs/2019MNRAS.484.4239R/abstract"),
    ("other", "Additional sources", None, None),
]


def group_rows(rows):
    """Split rows into (key, label, ref, url, rows) tuples in SAMPLE_GROUPS
    order, each sorted by ascending luminosity distance (blank distance last).
    Non-empty groups only."""
    keys = [g[0] for g in SAMPLE_GROUPS]
    out = []
    for key, label, ref, url in SAMPLE_GROUPS:
        if key == keys[-1]:      # last group also collects unknown values
            g = [r for r in rows if r.get("subsample", "") not in keys[:-1]]
        else:
            g = [r for r in rows if r.get("subsample", "") == key]

        def dist(r):
            try:
                return float(r["dl_mpc"])
            except (TypeError, ValueError):
                return float("inf")
        if g:
            out.append((key, label, ref, url, sorted(g, key=dist)))
    return out


def sample_groups_sentence(groups):
    """One sentence describing the subsample structure actually rendered, so
    the prose cannot drift from the table when rows are reassigned."""
    keys = [k for k, _l, _r, _u, _g in groups]
    main = [k for k in keys if k != "other"]
    if len(main) == 2:
        txt = ("The sample is made of two main subsamples &mdash; the MAGNUM "
               "galaxies and the radio-loud sources")
    else:
        txt = ("The sample is made of %d subsample%s"
               % (len(main), "" if len(main) == 1 else "s"))
    if "other" in keys:
        txt += " &mdash; plus additional sources."
    else:
        txt += "."
    return txt


def agn_class(agn_type):
    """Additional-sources rows are tinted by AGN type rather than by their
    (non-)membership in a reference sample: 'seyfert' for radiative-mode
    AGN, 'radioloud' for jetted ones."""
    return "seyfert" if "seyfert" in (agn_type or "").lower() else "radioloud"


def sample_legend(groups):
    """Inline colour key. Most groups get one swatch; the Additional-sources
    group is split into its Seyfert/radio-loud tints so the key matches the
    two colours actually used in its rows."""
    items = []
    for key, label, _r, _u, g in groups:
        if key == "other":
            n_sey = sum(1 for r in g if agn_class(r["agn_type"]) == "seyfert")
            n_rl = len(g) - n_sey
            if n_sey:
                items.append('<span class="u-sample-key u-sample-key-other-seyfert">'
                             '</span>&nbsp;%s, Seyfert (%d)' % (label, n_sey))
            if n_rl:
                items.append('<span class="u-sample-key u-sample-key-other-radioloud">'
                             '</span>&nbsp;%s, radio-loud (%d)' % (label, n_rl))
        else:
            items.append('<span class="u-sample-key u-sample-key-%s"></span>&nbsp;%s '
                         '(%d)' % (key, label, len(g)))
    return "&nbsp;&nbsp;&nbsp;".join(items)


def cutout_slug(name):
    """Filename stem for a source's RGB cutouts (before the _wide/_zoom
    suffix). Shared (by convention) with tools/fetch_cutouts.py, which is
    what actually populates docs/images/cutouts/ -- run that script by
    hand after editing sample_table.csv, then rebuild."""
    return re.sub(r"[^A-Za-z0-9_-]", "", name.replace(" ", "_"))


def _cutout_view_page(name, prev_name, next_name):
    """Standalone viewer page: the wide-field cutout with the zoom-in cutout
    offset beside it -- staggered and slightly rotated rather than grid-
    aligned, so the pair reads as one zoom-in motion instead of two
    unrelated thumbnails. Self-contained (no site header/footer, no shared
    CSS) since it opens in its own tab as an image viewer, not a site page.
    prev_name/next_name (always set -- the chain wraps around) drive a pair
    of fixed left/right arrow buttons so a viewer can page through every
    source's cutouts without going back to the Sample table each time."""
    slug = cutout_slug(name)
    prev_slug = cutout_slug(prev_name)
    next_slug = cutout_slug(next_name)
    return """<!DOCTYPE html>
<html lang="en"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>%(name)s — RGB cutouts</title>
<link rel="stylesheet" href="%(fonts)s">
<style>
  body { background: #000; color: #fff; font-family: %(body_font)s;
         margin: 0; }
  .back { display: inline-block; padding: 20px 24px; color: #478ac9;
          text-decoration: none; font-size: 0.9rem; }
  .back:hover { text-decoration: underline; }
  h1 { text-align: center; font-family: %(heading_font)s; font-weight: 700;
       font-size: 1.75rem; margin: 0 0 40px; }
  .wrap { display: flex; align-items: flex-start; justify-content: center;
          flex-wrap: wrap; gap: 50px; padding: 0 20px 70px; }
  figure { margin: 0; text-align: center; }
  figure img { display: block; width: 560px; max-width: 88vw; height: auto;
               border: 5px solid #fff; box-shadow: 0 10px 30px rgba(0,0,0,.6); }
  figcaption { margin-top: 10px; font-size: 0.85rem; color: #ccc;
               letter-spacing: 0.5px; text-transform: uppercase; }
  .zoom-fig { margin-top: 120px; transform: rotate(2deg); }
  .zoom-fig img { width: 400px; }
  @media (max-width: 700px) {
    .zoom-fig { margin-top: 0; transform: none; }
  }
  .nav-arrow { position: fixed; top: 50%%; transform: translateY(-50%%);
               display: flex; align-items: center; height: 90px;
               font-size: 2.5rem; line-height: 1; color: #fff;
               text-decoration: none; padding: 0 20px; opacity: 0.45;
               transition: opacity .15s, background .15s; z-index: 10; }
  .nav-arrow:hover { opacity: 1; background: rgba(255,255,255,.08); }
  .nav-prev { left: 0; }
  .nav-next { right: 0; }
  @media (max-width: 700px) {
    .nav-arrow { font-size: 1.8rem; height: 60px; padding: 0 12px; }
  }
</style>
</head><body>
  <a class="back" href="../../Sample.html">&larr; Back to Sample</a>
  <a class="nav-arrow nav-prev" href="%(prev_slug)s.html"
     title="Previous: %(prev_name)s" aria-label="Previous source">&#8249;</a>
  <a class="nav-arrow nav-next" href="%(next_slug)s.html"
     title="Next: %(next_name)s" aria-label="Next source">&#8250;</a>
  <h1>%(name)s</h1>
  <div class="wrap">
    <figure><img src="%(slug)s_wide.jpg" alt="%(name)s wide-field cutout">
      <figcaption>wide field (1&deg;)</figcaption></figure>
    <figure class="zoom-fig"><img src="%(slug)s_zoom.jpg" alt="%(name)s zoom-in cutout">
      <figcaption>zoom in (0.3&deg;)</figcaption></figure>
  </div>
</body></html>
""" % {"name": name, "slug": slug, "prev_slug": prev_slug, "next_slug": next_slug,
       "prev_name": prev_name, "next_name": next_name,
       "fonts": google_fonts_url(), "body_font": THEME["body_font"],
       "heading_font": THEME["heading_font"]}


def build_cutout_viewers(rows):
    """Write a standalone viewer page per source that has both cutouts, so
    the Sample table's Image column can link to one combined view instead of
    two separate jpgs. Must run before sample_table() -- cutout_link() below
    checks for the viewer page's existence on disk. Pages are chained in
    `rows` order (the Sample table's own display order) with wraparound, so
    the prev/next buttons on each page form one continuous loop through
    every source that has cutouts."""
    available = [r["name"] for r in rows
                 if os.path.exists(os.path.join(SITE, "images", "cutouts",
                                                 cutout_slug(r["name"]) + "_wide.jpg"))
                 and os.path.exists(os.path.join(SITE, "images", "cutouts",
                                                  cutout_slug(r["name"]) + "_zoom.jpg"))]
    for i, name in enumerate(available):
        prev_name = available[i - 1]
        next_name = available[(i + 1) % len(available)]
        out = os.path.join(SITE, "images", "cutouts", cutout_slug(name) + ".html")
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(_cutout_view_page(name, prev_name, next_name))


def ned_link(name):
    """NED "byname" URL for an object, built from its name in the CSV.

    The CSV also carries a hand-entered ned_url column, but its objname
    values had drifted -- half of them lost the space ("NGC3100" instead of
    "NGC 3100"), so NED answered with a search page instead of the object.
    Deriving the URL from the name column, which is always spelled properly,
    keeps that from happening again. The cosmology matches the H0 and
    densities quoted in the table's own intro.
    """
    return ("http://ned.ipac.caltech.edu/byname?objname=%s"
            "&hconst=67.8&omegam=0.308&omegav=0.692&wmap=4&corr_z=1"
            % quote_plus(name))


def cutout_link(name):
    """'DES Image' links to a standalone viewer combining the wide-field and
    zoom-in cutouts, if both were fetched (see build_cutout_viewers), else a
    dash. Not every source has Legacy Survey coverage (a couple of fields in
    this sample fall outside its footprint)."""
    slug = cutout_slug(name)
    page = os.path.join(SITE, "images", "cutouts", slug + ".html")
    if not os.path.exists(page):
        return "–"
    return ('<a href="images/cutouts/%s.html" target="_blank" class="u-active-none '
            'u-border-none u-btn u-button-link u-button-style u-hover-none u-none '
            'u-text-hover-palette-1-base u-text-white">view</a>' % slug)


def sample_table(groups):
    """groups: output of group_rows() — (key, label, ref, url, rows) tuples.
    Each row is a dict with name/ra/dec/dl_mpc/gal_type/agn_type/environment/
    ned_url/subsample.  Every group gets a coloured label row. Data rows
    carry the group's class so theme.css can tint them, except Additional
    sources rows, which carry an AGN-type class instead (see agn_class).
    agn_type and environment are read but not displayed -- the former still
    drives agn_class() below; the latter is kept in the CSV for provenance
    only. MeerKAT observation status lives in its own table on another page,
    not here."""
    head_cells = ["Name", "RA [J2000]", "Dec [J2000]",
                  "D<span style=\"font-size: 0.75rem;\">L</span> [Mpc]",
                  "Galaxy type", "DES Image"]
    ths = "".join('\n                <th class="u-border-1 u-border-grey-30 '
                  'u-table-cell">%s</th>' % c for c in head_cells)
    trs = ""
    for key, label, ref, url, grp in groups:
        head = label
        if ref:
            head += " &mdash; " + ('<a href="%s" target="_blank" '
                                   'class="u-sample-ref">%s</a>' % (url, ref))
        head += ' <span class="u-sample-count">(%d objects)</span>' % len(grp)
        trs += ('\n              <tr class="u-sample-group u-sample-%s">'
                '\n                <td class="u-border-1 u-border-grey-30 '
                'u-table-cell" colspan="%d">%s</td>\n              </tr>'
                % (key, len(head_cells), head))
        for r in grp:
            nm = ('<a href="%s" target="_blank" class="u-active-none '
                  'u-border-none u-btn u-button-link u-button-style '
                  'u-hover-none u-none u-text-hover-palette-1-base '
                  'u-text-white">%s</a>'
                  % (ned_link(r["name"]), r["name"]))
            cells = [nm, r["ra"], r["dec"], r["dl_mpc"] or "\u2013",
                     r["gal_type"], cutout_link(r["name"])]
            tds = "".join('\n                <td class="u-border-1 '
                          'u-border-grey-30 u-table-cell">%s</td>' % c
                          for c in cells)
            row_cls = ("other-" + agn_class(r["agn_type"])) if key == "other" else key
            trs += ('\n              <tr class="u-sample-%s" '
                    'style="height: 40px;">%s\n              </tr>' % (row_cls, tds))
    return """<table class="u-table-entity u-table-entity-1">
            <colgroup>
              <col width="20%%"><col width="16%%"><col width="16%%"><col width="10%%"><col width="18%%"><col width="20%%">
            </colgroup>
            <thead class="u-black u-table-header u-table-header-1">
              <tr style="height: 46px;">%s
              </tr>
            </thead>
            <tbody class="u-align-center u-table-body">%s
            </tbody>
          </table>""" % (ths, trs)


def write_sample_ascii(groups, total):
    """Plain-text export, same grouping, ordering and columns as the table."""
    w = (18, 12, 13, 6, 6)
    out = ["# MAGNHIFFIC sample (%d objects).  H0 = 67.8 km/s/Mpc" % total,
           "# grouped by subsample, then sorted by ascending distance",
           "# %-*s%-*s%-*s%*s %s"
           % (w[0] - 2, "name", w[1], "ra_j2000", w[2], "dec_j2000",
              w[3], "dl_mpc", "gtype")]
    for _k, label, ref, _u, grp in groups:
        out.append("#")
        out.append("# %s%s (%d objects)"
                   % (label, " -- " + ref if ref else "", len(grp)))
        for r in grp:
            out.append("  %-*s%-*s%-*s%*s %s"
                       % (w[0], r["name"], w[1], r["ra"], w[2], r["dec"],
                          w[3], r["dl_mpc"] or "-", r["gal_type"]))
    d = os.path.join(SITE, "files")
    if not os.path.isdir(d):
        os.makedirs(d)
    with open(os.path.join(d, "magnhiffic_sample.txt"), "w",
              encoding="utf-8") as fh:
        fh.write("\n".join(out) + "\n")


def build_sample(rows):
    groups = group_rows(rows)
    build_cutout_viewers([r for _k, _l, _r, _u, g in groups for r in g])
    write_sample_ascii(groups, len(rows))
    intro = (SAMPLE_INTRO
             .replace("{N}", str(len(rows)))
             .replace("{GROUPS}", sample_groups_sentence(groups))
             .replace("{LEGEND}", sample_legend(groups))
             .replace("{ASCII}", link("files/magnhiffic_sample.txt",
                                      "ascii version", 1, external=True))
             .replace("{NED}", "NED"))
    s1 = """<section class="u-align-center u-black u-clearfix u-section-1" id="carousel_ddcf">
      <div class="u-clearfix u-sheet u-sheet-1">
        <h2 class="u-align-left u-text u-text-1">Sample</h2>
        <p class="u-align-left u-text u-text-2">%s</p>
      </div>
    </section>""" % intro

    s2 = """<section class="u-align-center u-black u-clearfix u-section-2" id="sec-3fcc">
      <div class="u-clearfix u-sheet u-sheet-1">
        <div class="u-expanded-width u-table u-table-1">
          %s
        </div>
      </div>
    </section>""" % sample_table(groups)

    desc = ("The MAGNHIFFIC sample: %d nearby AGN with coordinates, distances, "
            "host morphology, AGN classification and environment." % len(rows))
    write("Sample.html", page("Sample", "Sample.css", [s1, s2], desc))

    sec2 = """ .u-section-2 {
  background-image: none;
}

.u-section-2 .u-sheet-1 {
  min-height: 1400px;
}

.u-section-2 .u-table-1 {
  margin: 20px auto 60px;
}

.u-section-2 .u-table-entity-1 {
  font-size: 0.9375rem;
}

.u-section-2 .u-table-header-1 {
  font-weight: 700;
}

@media (max-width: 1199px) {
  .u-section-2 .u-sheet-1 {
    min-height: 1300px;
  }

  .u-section-2 .u-table-entity-1 {
    font-size: 0.8125rem;
  }
}

@media (max-width: 991px) {
  .u-section-2 .u-sheet-1 {
    min-height: 1240px;
  }

  .u-section-2 .u-table-entity-1 {
    font-size: 0.75rem;
  }
}

@media (max-width: 767px) {
  .u-section-2 .u-sheet-1 {
    min-height: 1240px;
  }

  .u-section-2 .u-table-1 {
    overflow-x: auto;
  }

  .u-section-2 .u-table-entity-1 {
    font-size: 0.6875rem;
    min-width: 640px;
  }
}"""
    write_css("Sample.css", tpl_css("_sample_sec1.css") + "\n\n" + sec2)


# -------------------------------------------------------------- Publications

# Papers using MAGNHIFFIC data itself. Add entries as (auth, title, url); the
# page renders any number, as a numbered list in this order. Keep it
# chronological and append new papers at the end: numbering starts at 0
# (Santana+25), so the NGC 3100 paper is number 1. The other sections below
# are plain bullet lists.
PUB_PROJECT = [
    ("Santana et al. (2025)",
     "MeerKAT discovery of an infalling cold gas tail on to the nearby barred spiral galaxy, NGC 5643",
     "https://ui.adsabs.harvard.edu/abs/2025MNRAS.540.2396S/abstract"),
    ("Maccagni et al. (2026)",
     "A MAGNHIFFIC cold-gas filament fuelling the nuclear activity of NGC 3100",
     "https://scixplorer.org/abs/2026A%26A...716A.174M/abstract"),
]

# Papers by others that USE MAGNHIFFIC observations, as distinct from
# PUB_PROJECT (the project's own papers). Add entries as (auth, title, url);
# the page renders any number, and the section disappears if the list is
# emptied.
PUB_USING = [
    ("Marasco et al. (2025)",
     "HI within and around observed and simulated galaxy discs: Comparing "
     "MeerKAT observations with mock data from TNG50 and FIRE-2",
     "https://ui.adsabs.harvard.edu/abs/2025A%26A...697A..86M/abstract"),
]

# Earlier papers by the team that led up to MAGNHIFFIC, listed as "project
# precursor papers". Add entries as (auth, title, url); the page renders
# any number, and the section disappears if the list is emptied.
PUB_PRECURSOR = [
    ("Maccagni et al. (2026)",
     "AGN Feeding &amp; Feedback Over the Galactic Scales",
     "https://ui.adsabs.harvard.edu/abs/2026arXiv260631847M/abstract"),
    ("Maccagni et al. (2021)",
     "AGN feeding and feedback in Fornax A: kinematical analysis of the "
     "multi-phase ISM",
     "https://ui.adsabs.harvard.edu/abs/2021A%26A...656A..45M/abstract"),
    ("Maccagni et al. (2020)",
     "The flickering nuclear activity of Fornax A",
     "https://ui.adsabs.harvard.edu/abs/2020A%26A...634A...9M/abstract"),
]

# The sample-selection references cited on the Science page, listed as
# "background papers". Add entries as (auth, title, url); the page renders
# any number.
PUB_BACKGROUND = [
    ("Mingozzi et al. (2019)",
     "The MAGNUM survey: different gas properties in the outflowing and disc components in nearby active galaxies with MUSE",
     "https://ui.adsabs.harvard.edu/abs/2019A%26A...622A.146M/abstract"),
    ("Ruffa et al. (2019a)",
     "The AGN fuelling/feedback cycle in nearby radio galaxies I",
     "https://ui.adsabs.harvard.edu/abs/2019MNRAS.484.4239R/abstract"),
    ("Venturi et al. (2021)",
     "The MAGNUM survey: compact jets causing large turmoil in galaxies",
     "https://ui.adsabs.harvard.edu/abs/2021A%26A...648A..17V/abstract"),
]


def _pub_list(papers, numbered=False):
    """One <li> per paper, title then linked reference. Bullets, or numbers
    counting from 0."""
    tag, start = ("ol", ' start="0"') if numbered else ("ul", "")
    items = "".join('\n                    <li>%s, %s</li>'
                    % (title, link(url, auth, i, external=True))
                    for i, (auth, title, url) in enumerate(papers, 1))
    return ('\n                  <%s%s class="u-align-left u-text u-pub-list">%s'
            '\n                  </%s>' % (tag, start, items, tag))


def _pub_section(heading, papers):
    """Heading plus bullet list, or nothing at all when the list is empty."""
    if not papers:
        return ""
    return ('\n                  <h4 class="u-align-center u-text u-text-4">'
            '%s</h4>%s' % (heading, _pub_list(papers)))


def build_publications():
    project_entries = _pub_list(PUB_PROJECT, numbered=True)
    using_block = _pub_section("Papers using MAGNHIFFIC observations", PUB_USING)
    precursor_block = _pub_section("Project precursor papers", PUB_PRECURSOR)
    background_entries = _pub_list(PUB_BACKGROUND)

    s1 = """<section class="u-black u-clearfix u-section-1" id="carousel_0fe1">
      <div class="u-clearfix u-sheet u-sheet-1">
        <div class="u-clearfix u-expanded-width u-layout-wrap u-layout-wrap-1">
          <div class="u-layout">
            <div class="u-layout-row">
              <div class="u-container-style u-layout-cell u-size-60 u-layout-cell-1">
                <div class="u-container-layout u-container-layout-1">
                  <h2 class="u-text u-text-1">Publications</h2>
                  <h4 class="u-align-center u-text u-text-2">Project papers</h4>%s%s%s
                  <h4 class="u-align-center u-text u-text-4">Background papers</h4>
                  <p class="u-align-justify u-text u-text-5">The papers below present the molecular and ionised gas observations on which the MAGNHIFFIC sample selection is based.</p>%s
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>""" % (project_entries, using_block, precursor_block,
                     background_entries)

    desc = "Publications of the MAGNHIFFIC project and the background papers behind its sample selection."
    write("Publications.html", page("Publications", "Publications.css", [s1], desc))

    sec1 = """ .u-section-1 {
  background-image: none;
}

.u-section-1 .u-sheet-1 {
  min-height: 0;
}

.u-section-1 .u-layout-wrap-1 {
  margin-top: 10px;
  margin-bottom: 10px;
}

.u-section-1 .u-layout-cell-1 {
  min-height: 0;
}

.u-section-1 .u-container-layout-1 {
  padding: 6px 0;
}

.u-section-1 .u-text-1 {
  font-weight: 700;
  font-size: 2rem;
  margin: 0;
}

.u-section-1 .u-text-2,
.u-section-1 .u-text-4 {
  font-weight: 700;
  font-size: 1.25rem;
  margin: 28px auto 0;
}

.u-section-1 .u-text-5 {
  font-size: 1rem;
  margin: 12px 0 0;
}

/* Sized so that each title + reference fits on one line at laptop widths. */
.u-section-1 .u-pub-list {
  font-size: 1rem;
  line-height: 1.6;
  margin: 12px 0 0;
  padding-left: 24px;
}

.u-section-1 .u-pub-list li {
  margin: 4px 0 0;
}

.u-section-1 .u-btn-1,
.u-section-1 .u-btn-2,
.u-section-1 .u-btn-3,
.u-section-1 .u-btn-4 {
  background-image: none;
  padding: 0;
}

@media (max-width: 767px) {
  .u-section-1 .u-container-layout-1 {
    padding-left: 10px;
    padding-right: 10px;
  }
}"""
    write_css("Publications.css", sec1)


# ---------------------------------------------------------------------- Team

# Add team members as "Name, Institute, Country" strings; the page renders
# any number.
TEAM = [
    "Filippo M. Maccagni, INAF \u2013 Osservatorio Astronomico di Cagliari, Italy",
    "Erwin de Blok, ASTRON, the Netherlands",
    "Massimo Gaspari, Universita' di Modena, Italy",
    "Julia Healy, University of Manchester, UK",
    "Peter Kamphuis, Instituto de Astrofisica de Andalusia (IAA), Spain",
    "Alessandro Loni, INAF - Osservatorio di Capodimonte, Italy",
    "Spheshile Makhathini, University of Witswatersrand (WITS), South Africa",
    "Isabella Prandoni, INAF - Istituto di Radioastronomia, Italy",
    "Rossella Ragusa, INAF - Osservatorio di Capodimonte, Italy",
    "Karina Santana, University of Witswatersrand (WITS), South Africa",
    "Paolo Serra, INAF - Osservatorio Astronomico di Cagliari, Italy",
    "Giacomo Venturi, INAF - Osservatorio di Astrofisica di Arcetri, Italy"
]


def build_team():
    s1 = banner("carousel_ddcf", 1, "Team",
                "The list below gives the MAGNHIFFIC team members.")
    s2 = """<section class="u-align-center u-black u-clearfix u-section-2" id="sec-2c09">
      <div class="u-clearfix u-sheet u-sheet-1">
        <div class="u-clearfix u-expanded-width u-layout-wrap u-layout-wrap-1">
          <div class="u-layout">
            <div class="u-layout-row">
              <div class="u-align-left u-container-style u-layout-cell u-left-cell u-size-60 u-layout-cell-1">
                <div class="u-container-layout u-valign-top u-container-layout-1">
                  %s
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>""" % bullets(TEAM, 1)

    desc = "The MAGNHIFFIC team."
    write("Team.html", page("Team", "Team.css", [s1, s2], desc))
    write_css("Team.css", tpl_css("_team_sec1.css") + "\n\n" +
              tpl_css("_team_sec2.css"))


# ------------------------------------------------------- Public Data Release

def build_public_data(rows):
    s1 = """<section class="u-black u-clearfix u-section-1" id="carousel_0fe1">
      <div class="u-clearfix u-sheet u-sheet-1">
        <div class="u-clearfix u-expanded-width u-layout-wrap u-layout-wrap-1">
          <div class="u-layout">
            <div class="u-layout-row">
              <div class="u-container-style u-layout-cell u-size-60 u-layout-cell-1">
                <div class="u-container-layout u-container-layout-1">
                  <h2 class="u-text u-text-1">Public Data Releases</h2>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>"""

    # Every source with a programme in MEERKAT_PROGRAMME has been observed.
    observed = sum(r["name"] in MEERKAT_PROGRAMME for r in rows)
    body = (
        'MAGNHIFFIC observations are on-going: %d of the %d galaxies (%d%%) have '
        'been observed with MeerKAT so far. Public data releases \u2014 HI data '
        'cubes and moment maps of the project targets \u2014 will be announced on this '
        'page as they become available.&nbsp;<br>'
        '<br>Team members can access the internal data products via the '
        '%s page.&nbsp;'
        % (observed, len(rows), round(100 * observed / len(rows)),
           link("Data.html", "Team Data", 1)))

    s2 = """<section class="u-black u-clearfix u-section-2" id="carousel_1c2e">
      <div class="u-clearfix u-sheet u-sheet-1">
        <div class="u-clearfix u-expanded-width u-layout-wrap u-layout-wrap-1">
          <div class="u-layout">
            <div class="u-layout-row">
              <div class="u-container-style u-layout-cell u-size-60 u-layout-cell-1">
                <div class="u-container-layout u-valign-top u-container-layout-1">
                  <h4 class="u-align-center u-text u-text-1">Data releases</h4>
                  <p class="u-align-justify u-text u-text-default u-text-2"> %s
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>""" % body

    desc = "MAGNHIFFIC public data releases: HI data cubes and moment maps."
    write("Public-Data-Release.html",
          page("Public Data Release", "Public-Data-Release.css",
               [s1, s2], desc))
    write_css("Public-Data-Release.css",
              tpl_css("_public_data_release_sec1.css") + "\n\n" +
              tpl_css("_public_data_release_sec2.css"))


# ------------------------------------------------------------------- Contact

def build_contact():
    s1 = """<section class="u-align-center u-black u-clearfix u-section-1" id="sec-c819">
      <div class="u-clearfix u-sheet u-sheet-1">
        <p class="u-text u-text-default u-text-1">If you have any questions about MAGNHIFFIC please feel free to send<br>an email to the PI, Filippo M. Maccagni.<br>
          <br>
          <br>
        </p>
        <p class="u-text u-text-default u-text-2">[Contact address placeholder &ndash; see REVIEW_NOTES.md. The template showed the address as an image (images/adres.png) to deter address harvesting; drop a MAGNHIFFIC equivalent in and swap this paragraph for an &lt;img&gt; tag.]<br>
          <br>
        </p>
      </div>
    </section>"""
    desc = "Contact the MAGNHIFFIC project team."
    write("Contact.html", page("Contact", "Contact.css", [s1], desc))
    write_css("Contact.css", tpl_css("_contact_sec1.css") + """

.u-section-1 .u-text-2 {
  width: 620px;
  margin: 10px auto 60px;
}

@media (max-width: 767px) {
  .u-section-1 .u-text-2 {
    width: 340px;
  }
}""")


# Fornax-cluster members get VST Fornax Deep Survey imaging rather than the
# generic g,r,i,Halpha every other observed source has -- membership per the
# user (2026-09-17), not the CSV's own `environment` field, which is stale.
FORNAX_CLUSTER = {"NGC 1386", "NGC 1365", "NGC 1399", "Fornax A"}

# The two galaxies with dedicated VST large-programme (VEGAS) imaging.
VST_VEGAS = {"NGC 1566", "NGC 3100"}

# Sources with no VST observation at all (blank VST cell would be
# ambiguous with "not yet assigned", so these get an explicit dash).
VST_NO_OBS = {
    "Centaurus A", "IC 1459", "NGC 0289", "NGC 1371", "NGC 1672",
    "NGC 1808", "NGC 2663", "NGC 3801", "NGC 4261", "NGC 4696",
    "NGC 5090", "NGC 5506", "NGC 5793", "NGC 5903", "IC 4296",
}


# Per-filter VST completion (done, required) for the sources with tracked
# progress, from the user's own completion table (2026-09-17; NGC 1068 and
# ESO 428-G14 updated 2026-12-29). A few source
# rows in that table had a second, RA/Dec-less continuation line -- extra
# g/r-band pointings, inferred because every such stray value's denominator
# is 6, a total that (in this data) only ever belongs to g or r -- i and
# Halpha always total 4 and 15 (24 for PKS 1718-649). Those are folded into
# the g/r totals below. NGC 1052's single stray value isn't attributable to
# one filter, but its whole row is already 100% either way, so it doesn't
# change the result. "(VM)" annotations in the source table don't affect
# completion and are dropped.
VST_COMPLETION = {
    "IC 1531":      {"g": (6, 6),   "r": (6, 6),   "i": (4, 4), "halpha": (15, 15)},
    "NGC 660":      {"g": (0, 6),   "r": (6, 6),   "i": (0, 4), "halpha": (1, 15)},
    "NGC 1052":     {"g": (6, 6),   "r": (6, 6),   "i": (4, 4), "halpha": (15, 15)},
    "NGC 1068":     {"g": (6, 6),   "r": (6, 6),   "i": (4, 4), "halpha": (4, 15)},
    "NGC 1097":     {"g": (6, 8),   "r": (6, 8),   "i": (4, 4), "halpha": (15, 15)},
    "NGC 1433":     {"g": (6, 6),   "r": (6, 6),   "i": (4, 4), "halpha": (15, 15)},
    "PKS 0718-34":  {"g": (6, 6),   "r": (6, 6),   "i": (4, 4), "halpha": (15, 15)},
    "ESO 428-G14":  {"g": (6, 6),   "r": (6, 6),   "i": (4, 4), "halpha": (11, 15)},
    "NGC 2992":     {"g": (12, 12), "r": (11, 12), "i": (4, 4), "halpha": (14, 15)},
    "NGC 3557":     {"g": (12, 12), "r": (12, 12), "i": (4, 4), "halpha": (15, 15)},
    "NGC 5643":     {"g": (6, 6),   "r": (6, 6),   "i": (4, 4), "halpha": (15, 15)},
    "IC 5063":      {"g": (12, 12), "r": (12, 12), "i": (4, 4), "halpha": (15, 15)},
    "NGC 7075":     {"g": (6, 6),   "r": (6, 6),   "i": (4, 4), "halpha": (15, 15)},
    "PKS 1718-649": {"g": (6, 6),   "r": (6, 6),   "i": (4, 4), "halpha": (24, 24)},
    "NGC 3100":     {"g": (12, 12), "r": (12, 12), "i": (4, 4), "halpha": (15, 15)},
}
# IC 4296's tracked progress was 0/6, 0/6, 0/4, 0/15 across the board --
# per the user, that's shown as a plain no-observation dash (VST_NO_OBS)
# rather than a 0% breakdown.

FILTERS = [("g", "g"), ("r", "r"), ("i", "i"), ("halpha", "H&alpha;")]


def vst_breakdown(name):
    """Per-filter completion for a tracked source: each filter bolded if
    100% complete, else the filter followed by its percentage. Returns the
    four formatted pieces in g, r, i, Halpha order."""
    data = VST_COMPLETION[name]
    pieces = []
    for key, label in FILTERS:
        done, total = data[key]
        pct = round(100 * done / total) if total else 0
        pieces.append("<b>%s</b>" % label if pct == 100
                       else "%s (%d%%)" % (label, pct))
    return pieces


def vst_status(name):
    if name in VST_COMPLETION:
        g, r, i, ha = vst_breakdown(name)
        if name in VST_VEGAS:
            return "<b>VEGAS (%s,%s), %s, %s</b>" % (g, r, i, ha)
        return "%s, %s, %s, %s" % (g, r, i, ha)
    if name in FORNAX_CLUSTER:
        return "<b>FDS (g,r,i,H&alpha;)</b>"
    if name in VST_VEGAS:
        return "<b>VEGAS</b>"
    if name in VST_NO_OBS:
        return "–"
    return "g,r,i,H&alpha;"


# MeerKAT programme per source, as given by the user (2026-09-17). Sources
# not listed here have no programme assigned yet -- blank cell, not a dash,
# since they are still to be requested, in OT8 (user, 2026-12-29). Add a source
# only once it has been observed: it is then shown in bold and counted as
# observed on the Public Data Release page.
MEERKAT_PROGRAMME = {}
for _prog, _names in [
    ("MFS", ["NGC 1386", "NGC 1365", "NGC 1399", "Fornax A"]),
    ("MHONGOOSE", ["NGC 1566"]),
    ("107NE 25hrs (OT3)", ["NGC 3100", "NGC 3557", "PKS 1718-649"]),
    ("32k-5hrs (OT2)", ["NGC 5643", "NGC 1433", "ESO 428-G14", "Centaurus A"]),
    ("107NE 25hrs (OT6)", ["NGC 2992", "NGC 1052", "NGC 660", "NGC 1068"]),
    ("4k 15hrs (OT1)", ["IC 4296"]),
    ("4k 12hrs (Comm)", ["IC 5063"]),
    ("32k-5hrs (OT5)", ["NGC 1097"]),
]:
    for _n in _names:
        MEERKAT_PROGRAMME[_n] = _prog


def meerkat_status(name):
    """Bold every assigned programme: all of those observations have been
    acquired, OT6 included, per the user (2026-12-29)."""
    prog = MEERKAT_PROGRAMME.get(name, "")
    return "<b>%s</b>" % prog if prog else ""


def observations_table(groups):
    """Same shape as sample_table() -- grouped rows, same order, same
    per-group colour classes -- but the last two columns are MeerKAT
    programme and VST imaging status instead of galaxy type and Image."""
    head_cells = ["Name", "RA [J2000]", "Dec [J2000]",
                  "D<span style=\"font-size: 0.75rem;\">L</span> [Mpc]",
                  "MeerKAT", "VST"]
    ths = "".join('\n                <th class="u-border-1 u-border-grey-30 '
                  'u-table-cell">%s</th>' % c for c in head_cells)
    trs = ""
    for key, label, ref, url, grp in groups:
        head = label
        if ref:
            head += " &mdash; " + ('<a href="%s" target="_blank" '
                                   'class="u-sample-ref">%s</a>' % (url, ref))
        head += ' <span class="u-sample-count">(%d objects)</span>' % len(grp)
        trs += ('\n              <tr class="u-sample-group u-sample-%s">'
                '\n                <td class="u-border-1 u-border-grey-30 '
                'u-table-cell" colspan="%d">%s</td>\n              </tr>'
                % (key, len(head_cells), head))
        for r in grp:
            nm = ('<a href="%s" target="_blank" class="u-active-none '
                  'u-border-none u-btn u-button-link u-button-style '
                  'u-hover-none u-none u-text-hover-palette-1-base '
                  'u-text-white">%s</a>'
                  % (ned_link(r["name"]), r["name"]))
            cells = [nm, r["ra"], r["dec"], r["dl_mpc"] or "–",
                     meerkat_status(r["name"]), vst_status(r["name"])]
            tds = "".join('\n                <td class="u-border-1 '
                          'u-border-grey-30 u-table-cell">%s</td>' % c
                          for c in cells)
            row_cls = ("other-" + agn_class(r["agn_type"])) if key == "other" else key
            trs += ('\n              <tr class="u-sample-%s" '
                    'style="height: 40px;">%s\n              </tr>' % (row_cls, tds))
    return """<table class="u-table-entity u-table-entity-1">
            <colgroup>
              <col width="18%%"><col width="14%%"><col width="14%%"><col width="8%%"><col width="24%%"><col width="22%%">
            </colgroup>
            <thead class="u-black u-table-header u-table-header-1">
              <tr style="height: 46px;">%s
              </tr>
            </thead>
            <tbody class="u-align-center u-table-body">%s
            </tbody>
          </table>""" % (ths, trs)


# No subsample sentence and no colour legend here, unlike SAMPLE_INTRO: the
# table below carries its own coloured group label rows, which say the same
# thing in place.
OBSERVATIONS_INTRO = (
    'The table below lists the same {N} galaxies as the '
    '{SAMPLE_LINK}, in the same order, with each source\'s MeerKAT '
    'programme and VST optical imaging status in place of galaxy type '
    'and cutout links.&nbsp;')


def build_observations(rows):
    groups = group_rows(rows)
    intro = (OBSERVATIONS_INTRO
             .replace("{N}", str(len(rows)))
             .replace("{SAMPLE_LINK}", link("Sample.html", "Sample table", 1)))
    s1 = """<section class="u-align-center u-black u-clearfix u-section-1" id="sec-obs1">
      <div class="u-clearfix u-sheet u-sheet-1">
        <h2 class="u-align-left u-text u-text-1">Observations</h2>
        <p class="u-align-left u-text u-text-2">%s</p>
      </div>
    </section>""" % intro

    s2 = """<section class="u-align-center u-black u-clearfix u-section-2" id="sec-obs2">
      <div class="u-clearfix u-sheet u-sheet-1">
        <div class="u-expanded-width u-table u-table-1">
          %s
        </div>
      </div>
    </section>""" % observations_table(groups)

    desc = ("MeerKAT and VST observation status for the %d MAGNHIFFIC "
            "sample galaxies." % len(rows))
    write("Observations.html", page("Observations", "Observations.css", [s1, s2], desc))

    sec2 = """ .u-section-2 {
  background-image: none;
}

.u-section-2 .u-sheet-1 {
  min-height: 1400px;
}

.u-section-2 .u-table-1 {
  margin: 20px auto 60px;
}

.u-section-2 .u-table-entity-1 {
  font-size: 0.9375rem;
}

.u-section-2 .u-table-header-1 {
  font-weight: 700;
}

@media (max-width: 1199px) {
  .u-section-2 .u-sheet-1 {
    min-height: 1300px;
  }

  .u-section-2 .u-table-entity-1 {
    font-size: 0.8125rem;
  }
}

@media (max-width: 991px) {
  .u-section-2 .u-sheet-1 {
    min-height: 1240px;
  }

  .u-section-2 .u-table-entity-1 {
    font-size: 0.75rem;
  }
}

@media (max-width: 767px) {
  .u-section-2 .u-sheet-1 {
    min-height: 1240px;
  }

  .u-section-2 .u-table-1 {
    overflow-x: auto;
  }

  .u-section-2 .u-table-entity-1 {
    font-size: 0.6875rem;
    min-width: 640px;
  }
}"""
    write_css("Observations.css", tpl_css("_observations_sec1.css") + "\n\n" + sec2)


# ------------------------------------------------------- password-gated pages
#
# The gate is client-side (Nicepage's scheme, unchanged from the template):
#   * the public page (e.g. Data.html) shows only a password form;
#   * the real content lives at Data_<sha256(password)>.html;
#   * the body carries data-salt and data-salted-password = sha256(password+salt),
#     which nicepage.js checks before redirecting.
# This keeps unlisted URLs out of search engines but is NOT real access control:
# anyone who knows the hashed filename can open the content directly. Do not put
# anything genuinely confidential behind it.
#
# To change the password: edit TEAM_PASSWORD and re-run this script. Every gated
# page is renamed accordingly.

TEAM_PASSWORD = "magnhiffic"
GATE_SALTS = {"Data": "0f41", "Team-Gallery": "0912",
              "Releases": "37f1", "Projects": "37f1"}


def _sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def gate_body_attrs(pagename):
    salt = GATE_SALTS[pagename]
    return ('data-home-page="%s.html" data-salt="%s" data-salted-password="%s" '
            'class="u-body u-xl-mode" data-lang="en"'
            % (pagename, salt, _sha(TEAM_PASSWORD + salt)))


def gate_section():
    return tpl_css("_gate_section.html")


def build_gate(pagename, title):
    """The public, password-prompt half of a gated page."""
    html = "%s\n  <body %s>\n    %s\n    %s\n    %s\n  \n</body></html>\n" % (
        head(title, "Page-Password-Template.css",
             "%s \u2014 MAGNHIFFIC team area (password protected)." % title),
        gate_body_attrs(pagename), header(), gate_section(), footer())
    write("%s.html" % pagename, html)


def build_protected(pagename, title, css, sections, description=""):
    """The content half, served at <page>_<sha256(password)>.html."""
    fname = "%s_%s.html" % (pagename, _sha(TEAM_PASSWORD))
    write(fname, page(title, css, sections, description))
    return fname


# ---- Team Data hub

DATA_CARDS = [
    ("1822940-3e8f21d7.png", "Releases",
     "Link to the page containing information on the MAGNHIFFIC data releases",
     "Releases.html", "Releases"),
    ("860766-ab3e1c93.png", "Gallery",
     "Link to the page containing MAGNHIFFIC images and posters",
     "Team-Gallery.html", "Gallery"),
    ("1087927-e922035e.png", "Projects",
     "Link to the page describing on-going papers and projects",
     "Projects.html", "Projects"),
]


def build_data():
    build_gate("Data", "Team Data")

    cards = "".join("\n            " + card(ic, t, b, h, l, i)
                    for i, (ic, t, b, h, l) in enumerate(DATA_CARDS, 1))
    s1 = banner("carousel_ddcf", 1, "Data",
                "Internal MAGNHIFFIC data products, images and project list.")
    s2 = """<section class="u-align-center u-black u-clearfix u-section-2" id="sec-team-data">
      <div class="u-clearfix u-sheet u-sheet-1">
        <div class="u-expanded-width u-list u-list-1">
          <div class="u-repeater u-repeater-1">%s
          </div>
        </div>
      </div>
    </section>""" % cards
    build_protected("Data", "Team Data", "Data.css", [s1, s2],
                    "MAGNHIFFIC internal data area.")
    write_css("Data.css", tpl_css("_data_sec1.css") + "\n\n" +
              tpl_css("_data_sec2.css"))


# ---- Gallery (public): the two project images, also shown on the Home strip

def build_public_gallery():
    s1 = banner("carousel_ddcf", 1, "Gallery", "MAGNHIFFIC project images.")

    # Same markup as the Home strip: the title is a plain line above each
    # picture rather than the framework gallery's heading painted over it.
    # (The classes are still named u-home-gallery-*; the CSS below is this
    # page's own, laying them out as a grid instead of a single row.)
    gal = home_gallery_strip(gallery_items())
    s2 = """<section class="u-align-center u-black u-clearfix u-section-2" id="sec-gal">
      <div class="u-clearfix u-sheet u-sheet-1">
        %s
      </div>
    </section>""" % gal

    write("Gallery.html", page("Gallery", "Gallery.css", [s1, s2],
                               "MAGNHIFFIC project images."))

    sec2 = """ .u-section-2 {
  background-image: none;
}

.u-section-2 .u-sheet-1 {
  min-height: 510px;
}

/* A grid rather than the Home strip's single flex row, so a third image
   wraps onto a second row instead of squeezing the first. */
.u-section-2 .u-home-gallery {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 24px 10px;
  width: 1140px;
  margin: 40px auto 60px;
}

.u-section-2 .u-home-gallery-item {
  min-width: 0;
  margin: 0;
}

.u-section-2 .u-home-gallery-label {
  font-size: 0.875rem;
  font-weight: 600;
  margin: 0 0 6px;
  text-align: left;
}

.u-section-2 .u-home-gallery-link {
  display: block;
  line-height: 0;
}

.u-section-2 .u-home-gallery-img {
  display: block;
  width: 100%;
  height: 380px;
  object-fit: cover;
}

@media (max-width: 1199px) {
  .u-section-2 .u-sheet-1 {
    min-height: 440px;
  }

  .u-section-2 .u-home-gallery {
    width: 940px;
  }

  .u-section-2 .u-home-gallery-img {
    height: 310px;
  }
}

@media (max-width: 991px) {
  .u-section-2 .u-sheet-1 {
    min-height: 370px;
  }

  .u-section-2 .u-home-gallery {
    width: 720px;
  }

  .u-section-2 .u-home-gallery-img {
    height: 240px;
  }
}

@media (max-width: 767px) {
  .u-section-2 .u-sheet-1 {
    min-height: 700px;
  }

  .u-section-2 .u-home-gallery {
    width: 540px;
    grid-template-columns: 1fr;
  }

  .u-section-2 .u-home-gallery-img {
    height: 300px;
  }
}

@media (max-width: 575px) {
  .u-section-2 .u-sheet-1 {
    min-height: 590px;
  }

  .u-section-2 .u-home-gallery {
    width: 340px;
  }

  .u-section-2 .u-home-gallery-img {
    height: 200px;
  }
}"""
    # Deliberately not _gallery_sec1.css: that one paints the old Fornax A
    # HI image as a non-covering background, which tiles down the banner.
    sec1 = """ .u-section-1 {
  background-image: none;
}

.u-section-1 .u-sheet-1 {
  min-height: 180px;
}

.u-section-1 .u-text-1 {
  margin: 60px auto 0;
}

.u-section-1 .u-text-2 {
  margin: 14px auto 40px;
}

@media (max-width: 767px) {
  .u-section-1 .u-sheet-1 {
    min-height: 150px;
  }
}"""
    write_css("Gallery.css", sec1 + "\n\n" + sec2)


# ---- Team Gallery (password protected, linked from the Team Data hub)

def build_gallery():
    build_gate("Team-Gallery", "Team Gallery")

    s1 = banner("carousel_ddcf", 1, "Image Gallery",
                "MAGNHIFFIC images and sample posters.")

    items = [
        ("fornaxAcontHI.jpg", "Fornax A",
         "MeerKAT HI (contours) overlaid on the radio continuum of Fornax A "
         "(NGC 1316), showing the cold gas around the restarted radio source."),
        ("2018-MeerKAT-1-1030x557.jpg", "MeerKAT",
         "The MeerKAT array in the Karoo, South Africa. Image credit: SARAO."),
    ]
    # Same markup as the public Gallery and the Home strip: the title is a
    # plain line above the picture and the description a plain line below it,
    # rather than the framework gallery() widget's heading and text painted
    # over the image and shown only on hover.
    s2 = """<section class="u-align-center u-black u-clearfix u-section-2" id="sec-gal">
      <div class="u-clearfix u-sheet u-sheet-1">
        <h4 class="u-align-center u-text u-text-1">Project images</h4>
        <p class="u-align-justify u-text u-text-2">The images below may be used for
        presentations and outreach with credit to the MAGNHIFFIC project and SARAO/MeerKAT.
        [Placeholder &ndash; add sample posters and per-target images as they are produced.]</p>
        %s
      </div>
    </section>""" % home_gallery_strip(items)

    build_protected("Team-Gallery", "Team Gallery", "Team-Gallery.css", [s1, s2],
                    "MAGNHIFFIC image gallery.")

    sec2 = """ .u-section-2 {
  background-image: none;
}

.u-section-2 .u-sheet-1 {
  min-height: 640px;
}

.u-section-2 .u-text-1 {
  font-weight: 700;
  margin: 40px auto 0;
}

.u-section-2 .u-text-2 {
  width: 940px;
  margin: 14px auto 0;
}

/* Three across, as the hover gallery was - but each cell is now title,
   picture, description stacked, so the row height is the picture plus
   however tall the description runs. */
.u-section-2 .u-home-gallery {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 24px 10px;
  width: 1140px;
  margin: 30px auto 60px;
}

.u-section-2 .u-home-gallery-item {
  min-width: 0;
  margin: 0;
}

.u-section-2 .u-home-gallery-label {
  font-size: 0.875rem;
  font-weight: 600;
  margin: 0 0 6px;
  text-align: left;
}

.u-section-2 .u-home-gallery-link {
  display: block;
  line-height: 0;
}

/* contain, not cover: one of these is the sensitivity plot, and cropping it
   loses the axis labels at its edges. Photos letterbox against the section's
   black instead, which is the cheaper cost. */
.u-section-2 .u-home-gallery-img {
  display: block;
  width: 100%;
  height: 300px;
  object-fit: contain;
}

.u-section-2 .u-home-gallery-caption {
  font-size: 0.9375rem;
  line-height: 1.5;
  margin: 8px 0 0;
  text-align: left;
}

@media (max-width: 1199px) {
  .u-section-2 .u-sheet-1 {
    min-height: 590px;
  }

  .u-section-2 .u-text-2 {
    width: 940px;
  }

  .u-section-2 .u-home-gallery {
    width: 940px;
  }

  .u-section-2 .u-home-gallery-img {
    height: 250px;
  }
}

@media (max-width: 991px) {
  .u-section-2 .u-sheet-1 {
    min-height: 575px;
  }

  .u-section-2 .u-text-2 {
    width: 720px;
  }

  .u-section-2 .u-home-gallery {
    width: 720px;
  }

  .u-section-2 .u-home-gallery-img {
    height: 190px;
  }
}

@media (max-width: 767px) {
  .u-section-2 .u-sheet-1 {
    min-height: 1425px;
  }

  .u-section-2 .u-text-2 {
    width: 540px;
  }

  .u-section-2 .u-home-gallery {
    width: 540px;
    grid-template-columns: 1fr;
  }

  .u-section-2 .u-home-gallery-img {
    height: 300px;
  }
}

@media (max-width: 575px) {
  .u-section-2 .u-sheet-1 {
    min-height: 1235px;
  }

  .u-section-2 .u-text-2 {
    width: 340px;
  }

  .u-section-2 .u-home-gallery {
    width: 340px;
  }

  .u-section-2 .u-home-gallery-img {
    height: 200px;
  }
}"""
    write_css("Team-Gallery.css", tpl_css("_gallery_sec1.css") + "\n\n" + sec2)


# ---- Join Us (public)

# Source: MAGNHIFFIC/newsletter/policy/ (LaTeX). Copy the new PDF here by hand.
POLICY_PDF = "files/MAGNHIFFIC_project_policy.pdf"

JOIN_US = [
    ("How to join",
     'MAGNHIFFIC is a small and informal project, and new ideas are welcome. '
     'All team members can join the on-going projects or propose new ones. New '
     'projects are announced in the team newsletter, which asks team members to '
     'express their interest in joining.&nbsp;<br>'
     '<br>If you are not in the team and would like to work with us, write to '
     'the PI (F. Maccagni).&nbsp;'),
    ("On-going projects",
     'Before you start a project, check the {PROJECTS} (team password needed) '
     'to see what others are working on.&nbsp;'),
    ("Project policy",
     'The {POLICY} explains which data are available, how to start or join a '
     'project, and how we deal with papers, authorship and acknowledgements. '
     'Please read it before you use the data.&nbsp;'),
]


def build_join_us():
    blocks = "".join(
        '\n        <h4 class="u-text u-join-title">%s</h4>'
        '\n        <p class="u-align-justify u-text u-join-text"> %s\n        </p>'
        % (t, b) for t, b in JOIN_US)
    blocks = blocks.replace(
        "{PROJECTS}", link("Projects.html", "list of on-going projects", 1)
    ).replace(
        "{POLICY}", link(POLICY_PDF, "MAGNHIFFIC project policy", 2,
                         external=True))
    s1 = """<section class="u-black u-clearfix u-section-1" id="sec-join-us">
      <div class="u-clearfix u-sheet u-sheet-1">
        <h2 class="u-text u-text-1">Join Us</h2>%s
      </div>
    </section>""" % blocks
    write("Join-Us.html",
          page("Join Us", "Join-Us.css", [s1],
               "How to join MAGNHIFFIC projects, and the project policy."))
    write_css("Join-Us.css", """.u-section-1 .u-sheet-1 {
  min-height: 526px;
  padding: 60px 0;
}

.u-section-1 .u-text-1 {
  font-weight: 700;
  font-size: 2.25rem;
  margin: 0;
}

.u-section-1 .u-join-title {
  font-weight: 700;
  margin: 44px 0 0;
}

.u-section-1 .u-join-text {
  line-height: 1.8;
  margin: 18px 0 0;
}

.u-section-1 .u-btn {
  background-image: none;
  padding: 0;
}""")


# ---- Releases

RELEASE_POLICY = (
    'This page contains information on the MAGNHIFFIC project data and links to '
    'the data repositories. If you are planning to use these MAGNHIFFIC data '
    'please familiarise yourself with the project policy document first. Using '
    'the data implicitly assumes you agree with these policies.&nbsp;<br>'
    '<br>%s&nbsp;' % link(POLICY_PDF, "MAGNHIFFIC project policy (PDF)", 1,
                          external=True))

RELEASES = [
    ("Internal Data Release 1",
     'Full-depth MeerKAT HI cubes and moment maps of the first MAGNHIFFIC '
     'targets.&nbsp;<br>'
     '<br>[Placeholder \u2014 list the galaxies included and add the repository '
     'link. Please see the {SAMPLE} webpage for further details on the global '
     'properties of these galaxies.]&nbsp;'),
    ("Continuum Data Release",
     'Radio continuum images of the MAGNHIFFIC targets, produced alongside the '
     'HI cubes.&nbsp;<br>'
     '<br>[Placeholder \u2014 add repository link and reduction notes.]&nbsp;'),
    ("Ancillary Data",
     'Molecular (CO) and ionised gas observations of the MAGNHIFFIC sample used '
     'for the multi-phase analysis.&nbsp;<br>'
     '<br>[Placeholder \u2014 add the list of ancillary datasets and their '
     'provenance.]&nbsp;'),
]


def build_releases():
    build_gate("Releases", "Releases")

    def band(sec_no, sec_id, heading, body, btn_no):
        return """<section class="u-black u-clearfix u-section-%d" id="%s">
      <div class="u-clearfix u-sheet u-sheet-1">
        <div class="u-clearfix u-expanded-width u-layout-wrap u-layout-wrap-1">
          <div class="u-layout">
            <div class="u-layout-row">
              <div class="u-container-style u-layout-cell u-size-60 u-layout-cell-1">
                <div class="u-container-layout u-container-layout-1">
                  %s
                  <p class="u-align-justify u-text u-text-2"> %s
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>""" % (sec_no, sec_id, heading, body)

    h1 = ('<h2 class="u-text u-text-1">Data Releases</h2>\n'
          '                  <h4 class="u-align-center u-text u-text-3">Project Policies</h4>')
    secs = [band(1, "carousel_0fe1", h1, RELEASE_POLICY, 1)]
    for i, (title, body) in enumerate(RELEASES, 2):
        body = body.replace("{SAMPLE}", link("Sample.html", "sample", i))
        secs.append(band(i, "sec-rel-%d" % i,
                         '<h4 class="u-align-center u-text u-text-1">%s</h4>' % title,
                         body, i))

    build_protected("Releases", "Releases", "Releases.css", secs,
                    "MAGNHIFFIC data releases.")

    blocks = tpl_css("_releases_sec1.css") + """

.u-section-1 .u-text-3 {
  font-weight: 700;
  margin: 24px auto 0;
}
"""
    for k in (2, 3, 4):
        blocks += "\n\n" + tpl_css("_releases_sec%d.css" % k)
    write_css("Releases.css", blocks)


# ---- Projects

# The list is a password-protected PDF on the Drive (source: newsletter/projects/,
# outside this repository), because this page and this repository are public.
PROJECTS_URL = ("https://drive.google.com/file/d/"
                "1DhXT0yDWgB-b3cGSIkgHanBUVAnd02hN/view?usp=sharing")


def build_projects():
    build_gate("Projects", "Projects")

    body = ('The %s is on the Drive. To open it, ask F. Maccagni for the '
            'password.<br><br>To join a project, write to its leading authors. '
            'To start a new one, see %s.'
            % (link(PROJECTS_URL, "list of on-going MAGNHIFFIC projects", 1),
               link("Join-Us.html", "Join Us", 2)))
    s1 = """<section class="u-black u-clearfix u-section-1" id="carousel_0fe1">
      <div class="u-clearfix u-sheet u-sheet-1">
        <h2 class="u-text u-text-default u-text-1">Papers and Projects in Progress</h2>
        <p class="u-align-justify u-text u-text-2"> %s
        </p>
      </div>
    </section>""" % body
    build_protected("Projects", "Projects", "Projects.css", [s1],
                    "MAGNHIFFIC papers and projects in progress.")
    write_css("Projects.css", tpl_css("_projects_sec1.css") + """

.u-section-1 .u-btn {
  background-image: none;
  padding: 0;
}

.u-section-1 .u-text-2 {
  width: 940px;
  margin: 20px 6px 60px;
}

@media (max-width: 1199px) {
  .u-section-1 .u-text-2 {
    width: 940px;
  }
}

@media (max-width: 991px) {
  .u-section-1 .u-text-2 {
    width: 720px;
  }
}

@media (max-width: 767px) {
  .u-section-1 .u-text-2 {
    width: 540px;
  }
}

@media (max-width: 575px) {
  .u-section-1 .u-text-2 {
    width: 340px;
  }
}""")


def build_all():
    write_theme_css()
    build_home()
    build_science()
    import csv as _csv
    with open("sample_table.csv") as fh:
        rows = list(_csv.DictReader(fh))
    build_sample(rows)
    build_publications()
    build_team()
    build_public_data(rows)
    build_contact()
    build_observations(rows)
    build_data()
    build_public_gallery()
    build_gallery()
    build_join_us()
    build_releases()
    build_projects()
    shutil.copy2(os.path.join(TPL, "Page-Password-Template.css"),
                 os.path.join(SITE, "Page-Password-Template.css"))


if __name__ == "__main__":
    build_all()
