# A release pipeline that knows what it shipped

Code for [GitHub Actions CI/CD Explained: 12 Jobs, 5 Images and What Really Gates a Release](https://jithendar.com/blog/moks-sre-github-actions-ci-cd-pipeline).
The article's pipeline has 12 jobs for five images. This one keeps its ideas in four jobs for one tiny service, so that you can
read it in a few minutes.

| File | What it holds |
| --- | --- |
| `pipeline.yml` | The workflow: `check`, `image`, `release`, `deploy` |
| `app.py`, `Dockerfile`, `tests/` | A service of 40 lines that reports the commit it was built from |
| `scripts/smoke.sh` | Is it up, and is it this commit? Used on the image and again on the live address |
| `scripts/release-record.sh` | Which commit became which digest |
| `scripts/rollback.sh` | Points `latest` back at an earlier digest |
| `scripts/no-outside-symlinks.sh` | Stops a symlink that would break every Argo CD sync |

## Try it without GitHub

```bash
python3 -m unittest discover -s tests
GIT_COMMIT=abc123 python3 app.py &
scripts/smoke.sh http://localhost:8080 abc123    # passes
scripts/smoke.sh http://localhost:8080 def456    # fails: another commit runs
kill %1
```

## Use it

1. Put these files at the top of a repository, and `pipeline.yml` in `.github/workflows/`.
2. Push. The image goes to GitHub's own registry, with the token that the job gets.
3. Protect the default branch, and require `check` and `image`.
4. For `deploy`, create an Argo CD Application called `app` whose Deployment is also called `app` and pulls `latest` with
   `imagePullPolicy: Always`. Set the variables `DEPLOY`, `ARGOCD_SERVER` and `APP_ADDRESS`, and the secret
   `ARGOCD_AUTH_TOKEN`. Leave `DEPLOY` unset to stop after the release.

## What differs from the article

- `release` waits for the image scan as well as the tests. In the article's pipeline it waited only for the tests, and the
  article shows what slipped through.
- The images are built for amd64 here. The article's cluster runs arm64.
- One tag, `latest`, keeps the article's trade-off: a release needs no change in Git, but only the release record and
  `/api/health` tell you what runs. If you'd rather see it in Git, deploy by digest.
