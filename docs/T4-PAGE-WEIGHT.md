# Page weight: before and after

Measured on 23 December 2026 on a demo site with 10 real packs, built on this Mac. Before = shop look off, after = shop
look on. Every picture on the page is counted, also the ones that load only while scrolling. Loading time on a real phone: not checked.

| Page | Files before | Files after | KB before | KB after |
|---|---|---|---|---|
| Home | 11 | 19 | 1461 | 795 |
| Product | 5 | 6 | 315 | 215 |
| Topic | 11 | 11 | 877 | 533 |
| Printable | 3 | 3 | 242 | 91 |
| Tool | 2 | 2 | 181 | 59 |

- Largest picture shown on these pages: 193 KB before, 82 KB after. The limit for a picture on a page is 120 KB, and a test checks it.
- Every picture has a width and a height, so the text does not jump while the page loads. Before, 4 pictures on the product page had none.
- All pictures below the first one load only while scrolling.
