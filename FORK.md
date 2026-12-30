# LNRTT/plane: what this fork changes

This fork runs `plane.lnrtdev.cz` (LNRT Coolify, NetCup VPS, service `plane`). The fork is a release
tag of `makeplane/plane` (remote `upstream`) plus the changes below, on branch `lnrt`.

The **web** and **backend** images are built from this fork (`ghcr.io/lnrtt/plane-frontend`,
`ghcr.io/lnrtt/plane-backend`, workflow `.github/workflows/lnrt-build-web.yml`, triggered by a
`v<upstream>-lnrt.<n>` tag). The backend image serves `api`, `worker`, `beat-worker` and `migrator`, so
all of them run the same code. All other services run the official `makeplane/*` image of the same
release (`APP_RELEASE` in Coolify).

## Updating to a new upstream release

1. `git fetch upstream tag vX.Y.Z`, branch off it, re-apply the changes below (drop any that upstream merged).
2. Back up the Postgres DB before deploying: Django migrations only go forward.
3. Tag `vX.Y.Z-lnrt.1`, wait for both images, then in Coolify set `APP_RELEASE=vX.Y.Z` and the web and
   backend image tags.
4. Check `/api/instances/` (version), sign-in with 1Password, and the Plane MCP.
5. Keep the old state as branch `lnrt-vOLD` (e.g. `lnrt-v1.5.1`), then move `lnrt` to the new one. This is a
   force-push, because each release starts from a new upstream tag: use `--force-with-lease` with the old SHA.

## Fork changes

- **Password-manager sign-in (1Password)**, ported from the agent42 Plane fork:
  - `apps/web/app/root.tsx`: `HydrateFallback` renders an empty `<div>` until mount, so document
    hydration does not fail and wipe 1Password's injected UI. See `docs/lnrt/1password-signin-hydration.md`.
  - `apps/web/components/account/auth-forms/{form-root,password,email}.tsx`: on credential-only
    instances (password on, magic code off) email and password are on one form, with `autocomplete`
    tokens and DOM-to-state sync for autofill.
- `.github/workflows/lnrt-build-web.yml`: builds and pushes the web and backend images to GHCR.
  It passes `APP_VERSION` (the upstream tag without `-lnrt.N`) to the backend image: since v1.5.2 the API reads the
  instance version only from there, and without it `/api/instances/` shows an empty version.
- **"No module" work item filter**: the Module filter offers "No module", sent as `module_id__in=None`.
  - `apps/api/plane/utils/filters/filterset.py`: `module_id` / `module_id__in` accept `None` (no active
    module link), alone or OR-ed with module IDs. Test: `apps/api/plane/tests/unit/utils/test_issue_module_filters.py`.
  - `packages/utils/src/work-item-filters/configs/filters/module.ts` and
    `apps/web/hooks/work-item-filters/use-work-item-filters-config.tsx`: the "No module" option.
  - "No module" = no link to a module that is neither archived nor deleted (what the Module property shows).
  - Proposed upstream; drop these changes once a release contains them. Views saved with `module_id__in=None`
    return 400 on a backend without this change (e.g. the official image), so migrate them if upstream ships a
    different encoding.
- **"Unassigned" work item filter**: the Assignees filter offers "Unassigned", sent as `assignee_id__in=None`.
  - `apps/api/plane/utils/filters/filterset.py`: `assignee_id` / `assignee_id__in` accept `None` (no assignee
    link), alone or OR-ed with user IDs. Test: `apps/api/plane/tests/unit/utils/test_issue_assignee_filters.py`.
  - `packages/utils/src/work-item-filters/configs/filters/user.ts` and
    `apps/web/hooks/work-item-filters/use-work-item-filters-config.tsx`: the "Unassigned" option.
  - "Unassigned" = no assignee link at all, the rule the list, board and group-by use (assignees who left the
    project still count). Same 400 caveat as "No module" for views saved with `assignee_id__in=None`.
