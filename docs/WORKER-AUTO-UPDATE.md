# Alarm Worker automatic updates

The robot reads the existing Worker settings and source before uploading a
changed alarm script. It refuses a missing STATE KV binding or unsupported
binding type. Upload metadata keeps secret_text, plain_text and kv_namespace
bindings and explicitly retains STATE. The cron API is never changed.

The previous module source is stored in the private database. On GitHub the
ledger is encrypted and saved before upload, using the existing guarded state
save. The root health response must match the clock's fixed greeting. A failed
health check re-uploads the previous modules. A refused write sends the fixed
permission notice once per day and does not attempt another upload.

This uses Cloudflare's official
[Worker upload API](https://developers.cloudflare.com/api/resources/workers/subresources/scripts/methods/update/),
[raw source download API](https://developers.cloudflare.com/api/resources/workers/subresources/scripts/methods/get/)
and [multipart metadata](https://developers.cloudflare.com/workers/configuration/multipart-upload-metadata/).
No Cloudflare credential is sent to the public health endpoint or printed.

If the owner receives the permission notice, open Cloudflare dashboard → profile
icon → My Profile → API Tokens → the token used by CF_API_TOKEN → Edit. Add
Account → Workers Scripts → Edit for the existing clock's account, keeping its
other required permissions. Save the token settings. If a new token is required,
copy it privately to GitHub repository Settings → Secrets and variables → Actions
→ CF_API_TOKEN → Update secret. The next ordinary run retries; no manual code
paste or workflow run is required.

The public HTTP endpoint `GET https://clock.example/version` returns only a twelve-character code hash. The
normal clock status includes that same hash, and the private daily report compares
it with current source. Deployment runs after the ordinary state save; an outage
is allowed to fail without blocking the rest of the workflow. Deployment credentials
are scoped to the step, with no job-wide deployment environment.
