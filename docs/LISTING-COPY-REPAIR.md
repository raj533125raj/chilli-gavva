# Listing copy repair

The normal autolist run also repairs template or duplicate titles on the owner's live Gumroad products. It uses checked local buyer files and the title tournament. Listings with no checked local Pack are left for review. `/autolist off`, a pause, or a failed probe stops writes. There are at most three reserved copy updates per local day, including uncertain writes. A failed readback is reconciled before further repairs.

Only `name` and `description` go to the update API. Product IDs, public URLs, files, prices and published state are retained. The evening card reports the confirmed count once. Changes completed after that card, or left after a failed delivery, stay pending for the next evening. Only rows included in a delivered card are acknowledged; work completed during delivery stays pending. The local test uses a fake server; it does not alter the owner's live Store.

Before upload and immediately before enabling a product, the robot reads all pages of the live catalog. It also checks locally confirmed listings. Title overlap is the intersection of lowercase word sets divided by the larger set size. The threshold is inclusive: 0.8 blocks. Old filler phrases are removed before comparing so shortening a generic title cannot evade the check. A blocked Pack uses no upload or listing reservation; it becomes eligible when its title changes. An unreadable catalog blocks publishing.

The transport follows [Gumroad's official product API source](https://github.com/antiwork/gumroad/blob/main/app/javascript/components/ApiDocumentation/Endpoints/Products.tsx): update existing products with PUT and omit fields that should stay unchanged.
