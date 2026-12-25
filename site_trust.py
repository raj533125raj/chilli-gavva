"""Public trust pages and footer links for the owner-published site.

Pages: About, Licence, Refund, Privacy, Terms of use, Contact, FAQ (Q3-B-1 added About + Terms). No email addresses, no money
amounts, no secrets. Contact uses only the store's Gumroad profile link.
"""
from __future__ import annotations

import html
import re
from pathlib import Path
from urllib.parse import urlsplit

import selltest_site

PAGES = ('about', 'licence', 'refund', 'privacy', 'terms', 'contact', 'faq')   # Q3-B-1: + about, terms
TITLES = {
    'about': 'About',
    'terms': 'Terms of use',
    'licence': 'Licence',
    'refund': 'Refund policy',
    'privacy': 'Privacy',
    'contact': 'Contact',
    'faq': 'FAQ',
}


def _e(value):
    return html.escape(str(value), quote=True)


def _gumroad_profile(db_path=None):
    """Derive the public Gumroad storefront/profile URL from a listed product URL."""
    try:
        import tg_listed
        for row in tg_listed.all_listed(db_path):
            url = str(row.get('url') or '')
            clean, reason = tg_listed.validate_url(url)
            if not clean:
                continue
            host = (urlsplit(clean).hostname or '').lower()
            if re.fullmatch(r'(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)?gumroad\.com', host):
                return 'https://' + host + '/'
    except Exception:
        return ''
    return ''


def footer_links_html(base, db_path=None):
    base = str(base).rstrip('/')
    links = []
    for slug in PAGES:
        links.append('<a href="' + _e(base + '/' + slug + '/') + '">' + _e(TITLES[slug]) + '</a>')
    return '<nav aria-label="Trust pages" class="trust-links">' + ' · '.join(links) + '</nav>'


def _wrap_page(title, description, body, base, db_path=None):
    import public_catalog
    url = str(base).rstrip('/') + '/' + title.lower().replace(' policy', '') .replace(' ', '-') + '/'
    # use slug-based url
    return None


def page_html(slug, base, db_path=None):
    base = str(base).rstrip('/')
    title = TITLES[slug]
    url = base + '/' + slug + '/'
    profile = _gumroad_profile(db_path)
    if slug == 'licence':
        body = (
            '<p>These digital files are for personal use by the buyer who downloaded them.</p>'
            '<h2>Allowed</h2><ul>'
            '<li>Download and save the files for your own personal use.</li>'
            '<li>Print the pages for yourself or use them on your own devices.</li>'
            '<li>Edit a copy for your own personal planning or organization.</li>'
            '</ul>'
            '<h2>Not allowed</h2><ul>'
            '<li>Do not resell, share, redistribute, or give the files to others.</li>'
            '<li>Do not upload the files to public websites, file sharing, or marketplaces.</li>'
            '<li>Do not claim the files as your own product.</li>'
            '</ul>'
            '<p>If you need a different use, contact the store through the store profile before using the files that way.</p>'
        )
        description = 'Personal-use licence for digital downloads: what is allowed and not allowed.'
    elif slug == 'refund':
        rule = __import__('refund_choice').public_text(db_path)   # T5-H-1: only once the shop itself shows the same rule
        body = (
            ('<p><strong>' + _e(rule) + '</strong></p>' if rule else '') +
            '<p>Payments and refunds are handled by Gumroad under its own policies at checkout.</p>'
            '<p>If something is wrong with your download, please contact us through the store profile first so we can help.</p>'
            '<p><a rel="noopener" href="https://gumroad.com/help/article/51-what-is-gumroads-refund-policy">Gumroad refund policy</a></p>'
        )
        description = 'Refund information: Gumroad handles payments and refunds; contact the store first for help.'
    elif slug == 'privacy' and __import__('site_launch').section_html('privacy'):   # W6-G-1: owner-cleared text
        body = __import__('site_launch').section_html('privacy', profile)
        description = 'Privacy information: this static site collects no personal data; Gumroad handles payments.'
    elif slug == 'privacy':
        body = (
            '<p>This site is a simple static website. It does not collect personal information, run accounts, or use tracking forms.</p>'
            '<p>The free apps keep what you type in your own browser, on your own device. Nothing of it is sent to us.</p>'
            '<p>When you buy or download a product, Gumroad handles the payment and download process on its own platform. Please review Gumroad\'s own privacy and checkout terms when you use their service.</p>'
            '<p>We do not receive your payment card details.</p>'
        )
        description = 'Privacy information: this static site collects no personal data; Gumroad handles payments.'
    elif slug == 'contact' and __import__('site_launch').section_html('contact', profile):   # W6-G-1
        body = __import__('site_launch').section_html('contact', profile)
        description = 'Contact the store through the Gumroad store profile.'
    elif slug == 'contact':
        contact_link = ('<p><a rel="noopener" href="' + _e(profile) + '">Store profile on Gumroad</a></p>'
                        if profile else '<p>Please use the store profile link on the product page where you purchased.</p>')
        body = (
            '<p>For questions about a download, file issue, or allowed use, please contact us through the Gumroad store profile.</p>'
            + contact_link +
            '<p>Please do not send sensitive personal or payment information by message.</p>'
        )
        description = 'Contact the store through the Gumroad store profile.'
    elif slug == 'faq' and __import__('site_launch').faq_html(profile):   # W6-G-1: owner-cleared FAQ
        body = __import__('site_launch').faq_html(profile)
        description = 'Frequently asked questions about downloads, formats, A4/US Letter, and printing.'
    elif slug == 'faq':
        body = (
            '<h2>How do I download my files?</h2>'
            '<p>After purchase, Gumroad provides your download link. Save the files to your device and keep a backup copy.</p>'
            '<h2>What formats are included?</h2>'
            '<p>Each product page lists the exact files included. Check the file list and previews before downloading.</p>'
            '<h2>Can I use A4 or US Letter?</h2>'
            '<p>If a printable pack includes A4 or US Letter versions, they will be listed in the product files. Use the file that matches your paper size.</p>'
            '<h2>How do I print?</h2>'
            '<p>Open the PDF in a PDF viewer, choose the matching paper size, and print at 100% scale (actual size) unless you prefer a different fit.</p>'
            '<h2>Can I share or resell the files?</h2>'
            '<p>No. The files are for personal use only. See the Licence page for details.</p>'
        )
        description = 'Frequently asked questions about downloads, formats, A4/US Letter, and printing.'
    elif slug == 'about':   # Q3-B-1: owner-cleared Cowork About text when kept, else the site's own short text
        body = (__import__('site_launch').section_html('about', profile) or
                '<p>We make simple digital files for people who keep their own records. Each product page shows what '
                'a file contains, so you can check it before you buy.</p>'
                '<p>We do not promise results, savings or jobs. The files help you write things down in one place.</p>')
        description = 'About this shop: simple digital files for record keeping and planning, with no promises.'
    elif slug == 'terms':   # Q3-B-1: plain terms of use; no money amounts, no promises, no refund period
        body = (
            '<p>These terms cover this website and the digital files sold through our Gumroad store.</p>'
            '<h2>Personal use</h2>'
            '<p>Each file is for personal use by the buyer. See the <a href="' + _e(base + '/licence/') + '">Licence</a> page.</p>'
            '<h2>What the files are</h2>'
            '<p>The files are tools for record keeping and planning. You type in your own entries. They are not '
            'financial, tax or legal advice, and they do not promise any result.</p>'
            '<h2>Buying and refunds</h2>'
            '<p>Payments, downloads and refunds are handled by Gumroad under its own terms. See the '
            '<a href="' + _e(base + '/refund/') + '">Refund</a> page.</p>'
            '<h2>Questions</h2>'
            '<p>Please use the <a href="' + _e(base + '/contact/') + '">Contact</a> page.</p>'
        )
        description = 'Terms of use: personal-use files, not advice, Gumroad handles payments and refunds.'
    else:
        raise ValueError('Unknown trust page')

    import public_catalog
    page = public_catalog.page(title, description, url, body, kind='website', base=base, db_path=db_path)
    selltest_site.public_check(page)
    return page


def build(site, db_path=None):
    site = Path(site)
    base = selltest_site.base_url(db_path)
    written = []
    for slug in PAGES:
        dest = selltest_site.safe_path(site, slug)
        dest.mkdir(parents=True, exist_ok=True)
        html_page = page_html(slug, base, db_path)
        selltest_site.safe_path(dest, 'index.html').write_text(html_page, encoding='utf-8')
        written.append(slug)
    return written


def urls(base):
    base = str(base).rstrip('/')
    return [base + '/' + slug + '/' for slug in PAGES]


def inject_footer_links(page_html_text, base, db_path=None):
    """Add trust-page links to an HTML page footer. Idempotent."""
    if 'class="trust-links"' in page_html_text:
        return page_html_text
    links = footer_links_html(base, db_path)
    block = '<div class="trust-links" style="margin-top:.8rem;font-size:.9rem">' + links + '</div>'
    if '</footer>' in page_html_text:
        return page_html_text.replace('</footer>', block + '</footer>', 1)
    if '</body>' in page_html_text:
        return page_html_text.replace('</body>', '<footer class="site-trust">' + block + '</footer></body>', 1)
    return page_html_text + block
