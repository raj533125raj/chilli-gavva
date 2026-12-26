# Source tags for Claude's publishing paths

Use `utm.product_url(gumroad_product_url, source)` at the final link-writing boundary. The helper accepts `site`, `pins`, `channel`, `video`, or `community`. It preserves product identity, existing non-UTM query fields, and fragments. Calling it again replaces the three managed UTM fields rather than adding duplicates.

| Claude-owned path | Source |
| --- | --- |
| site product buttons, article product links, sitemap-linked product pages | site |
| Pinterest destination product link | pins |
| public channel product link | channel |
| video description product link | video |
| owner-approved community answer product link | community |

Example: `product_url("https://example.gumroad.com/l/sample", "pins")`.

Apply this only to a Gumroad product link. The helper rejects other hosts, login pages, credentials and unsupported source names. Do not tag the intermediate article or site URL as a product URL. Custom domains require a separately verified product-domain policy; this helper deliberately accepts Gumroad-hosted product links only.

This task changes none of the Claude-owned publishing files. Claude should call the helper when those paths are next updated. Tags describe a link source; they do not prove a buyer clicked it, and attribution remains unknown when the official sales response does not preserve source evidence.
