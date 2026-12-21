# Product sharing and missing pages

Product pages now include Open Graph and Twitter title, description and image tags. Both image tags point to the cover already copied through the existing approved-cover selector. No image is generated or changed by this work.

The catalog creates `404.html` using its existing page style, with a direct store link. Product sitemap rows include the rendered file's actual modification timestamp. The stand-alone product-page sitemap also records actual file timestamps.

The launch check validates local and live product metadata, local product sitemap coverage, live sitemap dates, and the friendly 404 page. Fake-site tests remove an image tag, sitemap row, date and 404 page and verify the reported failures. Normal site switch and publishing flow remain in charge.

Validation: Ran 40 tests in 65.468s OK: built and fake-live missing metadata/404/sitemap negatives, original launch/site/shop-front and approved-cover checks, and mandatory guards.
