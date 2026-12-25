# The old history on GitHub: three ways

Looked at on 25 December 2026. Nothing was changed on GitHub.

**Advice in one sentence:** stop the growth now (way 3, already built: `DATABASE_MODE`), keep a full copy of the old history on the Mac, and make a
new repository (way 2) on a quiet day when the robot has worked two weeks from the release; do not choose way 1, because it will probably not make GitHub smaller.

## What is there (public pages of our own repository, read 25 December 2026)

| Fact | Number |
|---|---|
| Size field of the public API (`api.github.com/repos/...`, GitHub's page names no unit; read as KB) | 68,143,669, about 68 GB |
| Branches / tags / pull request names (`git ls-remote`) | 99 / 207 / 18 |
| Files of the release `robot-state` | 3 product archives, 305 to 335 MB; they do not count as history |

## What GitHub's pages say (all read 25 December 2026)

- Repository on disk: 10 GB is the recommended maximum ([limits](https://docs.github.com/en/repositories/creating-and-managing-repositories/repository-limits)); under 5 GB is strongly recommended and Support may write an e-mail ([large files](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)). No page names a date or a punishment.
- Release files: no limit for the total size or the traffic, under 2 GiB each, 1,000 in one release ([releases](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases)).
- After a forced push the names `refs/pull/...` stay, because they are read-only. Support takes them away only for secret data that cannot be made harmless in another way, and says it does not remove other data ([removing data](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository)). Our case is size, not secrets.
- After a rename the old address leads to the new one, but not for the website and not for actions; a new repository with the old name ends that ([renaming](https://docs.github.com/en/repositories/creating-and-managing-repositories/renaming-a-repository)).

## Measured on a small stand-in (`python3 tools/memory_history.py rehearse`)

81 saves, 4 parts, 5 old branches, 11 tags, 1 pull request name:

| State | Size |
|---|---|
| Before | 18.1 MB |
| Way 1: new short main only | 16.9 MB |
| Way 1: old branches and tags removed too | 14.3 MB |
| Way 1: if GitHub also let go of the pull request | 2.4 MB |
| Way 2: new repository | 2.2 MB |

The robot saved before and after in both ways. A run that started before the change and wanted to save after it was refused, and overwrote nothing.
The tool stopped without the typed sentence, and stopped when a robot saved between preparing and sending.

## The three ways

| | Way 1: same repository, new short history | Way 2: new repository | Way 3: leave it, stop the growth |
|---|---|---|---|
| Steps | 1 stop the alarm clock and wait for the run · 2 mirror copy to the Mac · 3 `prepare` · 4 `send` · 5 remove 98 branches and 206 tags, move the tag `robot-state` · 6 one run by hand · 7 alarm clock on | 1–3 the same · 4 rename the old one, make an empty one with the old name · 5 `send` · 6 release files of the last 30 days again · 7 keys, Pages, Actions rights · 8 one run by hand · 9 alarm clock on | 1 `DATABASE_MODE = 'both'` · 2 after six good saves `'release'` |
| Who | Lead; owner says yes and types the sentence | Lead for 1–3, 5, 6, 8; owner for 4 and 7 | Lead |
| Minutes for the owner (estimate, not measured) | 10 | 60, mostly the keys | 0 |
| Does it get small? | Probably not: 18 pull request names hold old saves | Yes | No, but it grows by about 1.6 MB a day in the rehearsal instead of about 630 MB |
| What can go wrong | A run in the middle loses its own save; old folders push old history back | A key is forgotten; the website is away until Pages is on | GitHub may still write because of the 68 GB |
| Way back | Send the mirror copy again | Give the old repository its name back | Set `'git'` again |
| Website | Stays | Same address when the name is the same; must be published once | Stays |
| Keys | Stay | GitHub never shows a key again: all must be typed in again (list: docs/Y1-NOT-IN-THE-COPY.md) | Stay |
| Open runs | Wait until none runs; caches with "last good code" name old commits and start fresh | Same | Nothing |
| Worker folders (wt-…) | Finish and merge all first; then clone again | Same | Nothing |
| Alarm clock | Same address | `REPO` in deploy/cloudflare_alarm_worker.js is the same when the name is the same; its GitHub key must be allowed for the new repository | Nothing |

## Before way 1 or 2

- The database must be proven in the release, otherwise the old history is the only second copy. `prepare` checks that and stops.
- The mirror copy needs about 70 GB on the Mac. On 25 December 90 GB were free, so it needs an external disk or a cleaned Mac.
- All six work folders must be merged, no pull request may be open.

Not checked: how GitHub counts size after way 1 on a real repository, how long GitHub needs to clean up, how many of the 18 pull requests are open.
