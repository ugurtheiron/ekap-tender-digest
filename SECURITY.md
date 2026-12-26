# Security Policy

## Supported versions

This project has no tagged releases. Only the latest commit on `main` receives security fixes.

## Reporting a vulnerability

Please do not report security problems in a public issue or pull request.

- Preferred: use GitHub's private vulnerability reporting. Open the **Security** tab of this repository
  and choose **Report a vulnerability**.
- If that option is not available, open a public issue titled "Security contact request" that contains
  no technical details. The maintainer will then arrange a private channel.

Please include the affected file or command, the steps to reproduce, and the impact you expect. You can
expect an initial reply within a week; this is a personal project maintained on a best-effort basis.

## Scope and handling of secrets

The tool talks to two external services using keys you provide in a local `.env` file
(`FIRECRAWL_API_KEY`, `SENDGRID_API_KEY`). Relevant reports include, for example, a way for those keys or
recipient addresses to leak into logs, generated files or emails, or injection through scraped tender text
into the generated HTML dashboard or email.

If you accidentally committed a key, revoke it at the provider first, then remove it from the repository.
Never post keys in issues, pull requests or logs.
