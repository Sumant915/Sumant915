# Profile maintenance

- Static SVGs and README are maintained on the default branch after review.
- One consolidated workflow generates the snake, 3D skyline and analytics to avoid competing writes to the output branch.
- After merging, open Actions → Update profile visualizations → Run workflow. Scheduled runs occur daily at 02:23 UTC.
- Settings → Actions → General must permit the listed actions and workflow contents writes. No personal access token is required for public metrics. Never store credentials in the repository.
- If the GitHub or LeetCode data source fails, existing output assets are retained. Inspect the Actions log. LeetCode GraphQL is not a guaranteed public API.
- GitHub statistics cover the rolling contribution year visible to the workflow token, not lifetime commits or all private activity. Language statistics are byte-based, from up to 100 public non-fork repositories and 10 languages per repository.
- Before the first successful run, the README links to the native profiles and labels dynamic images as pending.
- The old banner.svg is retained for compatibility. Project illustrations are decorative, not actual charts or screenshots.
- The profile uses fixed dark panels that remain legible in light mode; the snake has two variants.
- Review project statuses and metrics periodically. FreightIQ metrics are on synthetic research data; formal acceptance remains pending.
- Validate locally: `python -m py_compile scripts/generate_stats.py` and `python -m unittest discover -s tests -v`. The read-only Validate profile workflow runs on pull requests. Verify rendered README in GitHub and check Actions after merge.

- Both external actions are pinned to upstream commit SHAs; review and update these pins periodically.
- Publishing runs only on main. Review changes on feature branches using the validation workflow.
