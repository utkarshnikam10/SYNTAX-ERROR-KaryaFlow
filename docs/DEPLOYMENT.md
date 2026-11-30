# Cloud deployment

The public demo uses Vercel's native Django runtime and a separate Neon PostgreSQL database on its Free plan. It does not expose or copy the local workshop database. Each visitor gets an isolated fictional demo workshop through the existing session flow. This is a hackathon demonstration, not production account onboarding.

**Live URL:** https://karyaflow-three.vercel.app  
**Deployed source:** `1b4eeecf6e605ce7d5f0feb31d7dc649c67e9c48`  
**Vercel deployment:** `dpl_AvPuzbiqBBoRRdUtcF96oPjP5A3M`

The GitHub fetch encountered a provider API rate limit. This release instead uploaded the runtime source and local assets through Vercel's authenticated file API, recording the Git commit in deployment metadata. Automatic Git-triggered deployment is not configured. A future code update requires a new deployment.

## Configuration

Connect Neon to the Vercel project to inject `DATABASE_URL` and `DATABASE_URL_UNPOOLED`. Generate `DJANGO_SECRET_KEY` once and store it as a sensitive project environment variable. Never commit connection strings, secret keys or pulled environment files. The cloud connection requires TLS and disables server-side cursors/prepared statements for the transaction pooler. Django uses exact deployment/production hosts from Vercel's system environment, secure cookies, HTTPS redirects and the trusted platform proxy header. CSRF remains enabled.

`pyproject.toml` identifies `config.wsgi:application`. The release build runs `docker/cloud_build.py` to apply additive migrations using the unpooled URL when available. Vercel collects and serves static assets automatically. The production deployment is public for judges. Do not connect arbitrary preview branches to production data; configure separate database branches before enabling automatic preview deployments.

The local `docker compose up --build` path still generates credentials in Docker volumes and needs no `.env` or external account. Local records and credentials are independent of the cloud deployment.

## Verification

Check `/health/`, then open a fresh browser session and exercise Job 104: review 80 made, 5 rejected, 75 accepted/reserved and the INR 18,750 draft; confirm once and retry the same confirmation. Verify the persisted receipt and unchanged totals on retry. Check CSRF denial, independent visitor sessions, static assets and responsive screenshots. Speech-event automation does not establish physical recognition or audible playback.

Vercel's [Django documentation](https://vercel.com/docs/frameworks/full-stack/django) describes the native entrypoint, build hook, static collection and environment configuration used here. Free hosting/database limits and cold starts can affect availability; inspect provider usage before the demonstration.
