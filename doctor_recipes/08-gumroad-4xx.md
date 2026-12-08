id: gumroad-4xx
class: gumroad_4xx
match: gumroad 400, gumroad 401, gumroad 403, gumroad 404, gumroad 409, gumroad 422, gumroad token
auto: log_only

# 08. Gumroad 4Xx

The store refused the request (token, permission or a field it does not accept).

1. The listing robot already turns /autolist off on 401/403/404; nothing is retried blindly.
2. Owner checks the Gumroad token in GitHub Secrets, then /autolist on.
3. A 422 field problem goes to the lead.
