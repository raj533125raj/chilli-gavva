# Once-ever real sale moment

Only a positive paid sale from the official watcher can reserve the first-sale moment. Free/test downloads, manual notes and refunded or charged-back sales do not take it. The private first_sale_moment row is reserved transactionally before Telegram transport; it is never reset by refunds. Previously notified real history initializes it as historical, without calling a later sale the first.

The existing sale message carries one celebration line with the product and canonical source, followed by three owner steps: ask for an honest rating through Gumroad's own content/reviews pages without rewards, make a similar product, and promote the niche. It has five lines and one Next. There is no automatic buyer contact, incentive or extra daily message.

An uncertain or failed transport keeps the reservation to prevent a duplicate celebration. The ordinary sale receipt remains retryable. This favors once-ever delivery attempts over repeating an uncertain first-sale notice; a failed celebration is not claimed delivered. The private state must survive the normal encrypted save/restore for this guarantee to survive a restart.

Gumroad documents its own [rating/review flow](https://gumroad.com/help/article/344-rate-and-review-your-purchase). The [receipt](https://gumroad.com/help/article/204-get-to-know-your-gumroad-receipt) links to purchased content; an account holder can also open content through the [Library](https://gumroad.com/help/article/247-what-your-customers-see).
