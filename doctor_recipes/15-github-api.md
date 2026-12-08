id: github-api
class: github_api
match: github, workflow dispatch, autofix, apierror
auto: backoff_task

# 15. Github Api

A GitHub API call (auto-fix, dispatch, reservations) failed.

1. Retry on the next run.
2. Repeated 401/403: the owner checks the GitHub token permissions.
