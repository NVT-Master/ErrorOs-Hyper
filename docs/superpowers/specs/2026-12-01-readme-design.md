# ErrorOS-Hyper README Redesign

## Intent
Make the repository README feel unmistakably Error OS while helping ROM builders quickly decide whether their base package is supported and how to start a build. Keep Vietnamese and English because the current README already serves both audiences.

## Goals
- Put a copy-pasteable local quickstart and the GitHub Actions path near the top.
- Explain supported Android targets, accepted input formats, toolbox modes, and the build-to-flash path without implying universal device compatibility.
- Use the existing Error OS wordmark and restrained black/red visual language; add no fabricated screenshots or decorative banner.
- Keep clear safety guidance for flashing.

## Non-goals
- Do not change build behavior, supported-device policy, secrets, or workflows.
- Do not promise that experimental Android 17 patches are runtime-verified.
- Do not present device-registry entries as tested compatibility.

## Calibration
Sampled `TheROMMER/core` (feature-rich installation/configuration guide), `Sohil876/Build-Bot` (minimal requirements and command guide), and `vineelsai26/Custom-Rom-Builder` (older minimal quickstart). ErrorOS-Hyper is a specialized ROM build pipeline, so use a middle tier: polished hierarchy and a small real logo, but no banner or badge wall.

## Approaches considered
1. **Builder-first editorial field guide (chosen):** real wordmark, concise hero, quickstart, support matrix, short Mermaid build flow, then feature and limitation details. Best fit for a build-pipeline repository and the user's builder-first audience.
2. ROM showcase: lead with artwork and user-facing feature promotion; rejected because the repo's main deliverable is the build pipeline and current device screenshots/download releases are not established.
3. Minimal CLI manual: command-only and very short; rejected because it would not meet the request for a distinctive, polished README.

## Verified facts and writing constraints
- `LICENSE` is GNU GPL v3; `Version` contains the product label `Error OS`, not a semantic version.
- Local builds use the Arch Linux toolchain; GitHub Actions runs the build in an Arch Linux container on an Ubuntu runner.
- `build.sh` accepts ZIP archives containing `payload.bin`, `.br` transfer-list data, or split `super.img` parts. Fastboot `*_images_*.tgz` is not a supported input.
- Target config marks Android 15 and 16 stable, Android 17 experimental; the A17 target config explicitly says it has not been validated on a real Android 17 ROM.
- `devices.json` has 450 entries; describe these as device/codename detection data, not 450 tested devices.
- `toolbox_mode` supports `root` and `kaorios`.
- Existing artwork is under `artwork/examples/`; use the real `logo_dark.png` only.
- Avoid the stale version badge, unsupported claims such as guaranteed FCM delivery, and the claim that Windows cannot be used at all (GitHub Actions is a supported build path).

## Acceptance
- First screen states the project's value and has a working quickstart within 40 lines.
- Vietnamese and English navigation is clear; non-ASCII headings use explicit anchors.
- README gate reports no errors; links, badges, tables, and Mermaid obey the skill limits.
- No code, workflow, secret, or generated ROM artifacts are changed.
