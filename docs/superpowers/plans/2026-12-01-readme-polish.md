# ErrorOS-Hyper README Polish Plan

> **For agentic workers:** Execute this plan natively in this session, task by task.

**Goal:** Replace the stale, mixed-hierarchy README with a distinctive bilingual builder guide that is fast to scan and accurate about compatibility.

**Architecture:** Keep this documentation-only. Rewrite the root `README.md` using the existing Error OS wordmark, short sections, one bounded build-flow diagram, and clear Vietnamese/English navigation. Use repository facts rather than adding new product claims.

**Tech Stack:** GitHub-flavored Markdown, native callouts, Mermaid, existing repository artwork.

**Spec:** `docs/superpowers/specs/2026-12-01-readme-design.md`

## Global Constraints

- Preserve Vietnamese and English.
- Use only existing local artwork; do not create a banner or screenshot.
- State that Android 17 is experimental and that 450 device entries are detection data, not 450 tested devices.
- Distinguish Recovery OTA ZIP inputs from unsupported fastboot `*_images_*.tgz` packages.
- Keep the scope documentation-only; do not alter source, workflows, secrets, or ROM assets.

## Review Focus

- Quickstart commands must match `setup.sh`, `build.sh`, and the GitHub workflow.
- Compatibility claims must match `bin/ddevice/targets/android*.env`.
- Device registry size must not be presented as tested-device coverage.
- Remove or replace the stale version badge and unverified runtime claims.
- Preserve the flash warning and explain the build output path accurately.

---

### Task 1: Rewrite and validate the root README

**Files:**
- Modify: `README.md`
- Reference: `docs/superpowers/specs/2026-12-01-readme-design.md`

**Interfaces:**
- Uses repository facts from `LICENSE`, `Version`, `build.sh`, `packROM.sh`, `.github/workflows/build.yml`, `bin/ddevice/targets/`, `config.env`, and `artwork/examples/`.
- Produces a bilingual, builder-first README with quickstart, support matrix, build-flow diagram, feature summary, limits, and flash safety notes.

- [ ] Rewrite `README.md` using the approved editorial field-guide structure and verified facts.
- [ ] Run the README gate: `python C:\Users\NVT-Master\.agents\skills\readme-polish\scripts\check_readme.py README.md`; fix every error and review every warning.
- [ ] Run `git diff --check` and inspect the final README diff for stale claims, broken local links, and unintended scope changes.
