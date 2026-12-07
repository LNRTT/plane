# LNRTT/plane: what this fork changes

This fork runs `plane.lnrtdev.cz` (LNRT Coolify, NetCup VPS, service `plane`). The fork is a release
tag of `makeplane/plane` (remote `upstream`) plus the changes below, on branch `lnrt`.

Only the **web** image is built from this fork (`ghcr.io/lnrtt/plane-frontend`, workflow
`.github/workflows/lnrt-build-web.yml`, triggered by a `v<upstream>-lnrt.<n>` tag). All other services
run the official `makeplane/*` image of the same release (`APP_RELEASE` in Coolify).

## Updating to a new upstream release

1. `git fetch upstream tag vX.Y.Z`, branch off it, re-apply the changes below (they touch 5 files).
2. Back up the Postgres DB before deploying: Django migrations only go forward.
3. Tag `vX.Y.Z-lnrt.1`, wait for the image, then in Coolify set `APP_RELEASE=vX.Y.Z` and the web image tag.
4. Check `/api/instances/` (version), sign-in with 1Password, and the Plane MCP.

## Fork changes

- **Password-manager sign-in (1Password)**, ported from the agent42 Plane fork:
  - `apps/web/app/root.tsx`: `HydrateFallback` renders an empty `<div>` until mount, so document
    hydration does not fail and wipe 1Password's injected UI. See `docs/lnrt/1password-signin-hydration.md`.
  - `apps/web/components/account/auth-forms/{form-root,password,email}.tsx`: on credential-only
    instances (password on, magic code off) email and password are on one form, with `autocomplete`
    tokens and DOM-to-state sync for autofill.
- `.github/workflows/lnrt-build-web.yml`: builds and pushes the web image to GHCR.
