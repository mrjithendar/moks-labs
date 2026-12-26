# Skill frontmatter checker from the vendor-neutral harness article

Compares the commands and code of one article with what it says about them:

- The Step 1 commands create the skill directory and the check prints exactly 'ok: review-terraform-plan' and exits 0
- The check flags a name that does not match the directory name
- The check flags a name longer than 64 characters
- The check flags a name with characters other than lowercase letters, numbers and hyphens
- The check flags the reserved words anthropic and claude in a name
- The check flags an XML tag in the description
- The check flags a description over 1024 characters
- The check exits with status 1 when a problem is found

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
