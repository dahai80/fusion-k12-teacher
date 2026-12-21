---
doc_id: fusion-k12-teacher/changelog
product: fusion-k12-teacher
class: app
entry: guided-ui
doc_type: changelog
title: { zh: "Fusion-K12-Teacher 变更记录", en: "Fusion-K12-Teacher changelog" }
audience: engineer
status: draft
version: 2.2.17
updated: 2026-12-21
owner: "@dahai"
source_of_truth:
  - CHANGELOG.md
  - pyproject.toml
---

# Changelog

## 2.2.17

Fixed: issue #54 — digital human avatar plugin now imports `MuseTalkPipeline` via `fusion_mlx.public_api` instead of internal submodules; `sys.path` source-tree injection only happens when `FUSION_MLX_SOURCE` is explicitly set (no silent home-directory probing). New test gate fails on non-public `fusion_mlx` imports inside the package. `scripts/convert_musetalk_native.py` uses the public pipeline export; `save_native` promotion requested upstream (fusion-mlx#2056).

## 2.2.16

- feat(web): drop the standalone login page — direct access to the module now whole-page redirects to the union shell k12 deep link (`/shell/fusion-k12-teacher/`), which is fronted by the fusion-site login; removed the `/login` route, `Login.vue`, and the header "教师登录" button. In-shell (iframe) behavior unchanged: the host owns the login state (issue #30). `?standalone=1` remains as a dev escape hatch.
- chore: switch the local deployment default model to `glm-5` via fusion-gateway (runtime `.env` only; the packaged fallback stays a local offline model).

## 2.2.15

- feat: one-click "动画演示" (animated demo) for any math problem (web) — new `MathSceneDialog.vue` modal (editable problem text + compile-and-play) wrapping the existing `SceneCanvas` renderer; wired into `ResultViewer` quiz and exercise blocks so every generated question can point straight to its scene animation. Backed by the existing `POST /api/course/math/scene-compile` route, no backend surface change.
- fix: `parse_json` now repairs LaTeX-laden LLM replies — single-backslash escapes (`\(\pi\)`, `\frac`, `\times`, `\triangle`) previously failed `json.loads` (or silently loaded `\frac` as formfeed + "rac"), degrading otherwise-valid quiz/exercise generations to 502; invalid escapes are doubled and `\f`/`\b`/`\t`-followed-by-letters are treated as LaTeX fragments, with legit `\n`/`\t` control escapes preserved. 3 new parse tests.

## 2.2.14

- fix: declare runtime dependencies (PR #53, issue #51) — `click`, `fastapi`, `uvicorn`, `apscheduler` moved to `[project] dependencies`; a fresh `pip install -e .` previously produced a broken `fusion-k12` CLI (`ModuleNotFoundError: click`).
- fix: normalize `FUSION_MLX_URL` missing `/v1` (PR #53, issue #52 part 1) — append `/v1` when the configured URL has no path component instead of silently 404ing `/models`; documented the suffix requirement in `.env.example`. Part 2 (health degraded for 60s) not reproducible: `/api/health` probes live per request; closed with evidence.

## 2.2.13

- fix: unwrap envelope objects in `generate_quiz` (PR #50) — cloud models (e.g. glm-5 via fusion-gateway) wrap the requested question array in `{"quiz_title": ..., "questions": [...]}`; the engine only accepted a bare list, so every cloud-backend quiz request degraded to the error Quiz. Common envelope keys (`questions`/`items`/`data`/`题目`) are now unwrapped before the list check; found during the Ubuntu cloud-form deployment (2026-12-12).

## 2.2.12

- fix: relax the `cryptography` upper bound from `<46` to `<52` in the `test` and `cluster` extras — the old pin downgraded cryptography on install, breaking pyopenssl/service-identity in the shared root venv (both require >=47/49); found during the Ubuntu 26.04 / Python 3.13 compatibility verification (2026-12-12), where all 78 cryptography-dependent tests passed against cryptography 50.0.2.

## 2.2.11

- feat: add `MLXClient.chat_json()` response-level retry (PR #48) — retries empty/unparseable LLM replies (budget via `FUSION_K12_CHAT_JSON_RETRIES`, default 2, `0` disables) before engines degrade; migrated 25 `chat` + `_parse_json` call sites across 7 engines to the single-call pattern (fusion-core v0.16.0 #61); direct unit tests for retry semantics.

## 2.2.10

- chore: ban docstrings with an AST-based CI gate (PR #47) — `ci/check_docstrings.py` fails on any module/class/function docstring across tracked `.py` files (triple-quoted string literals exempt), wired into the CI lint job; converted the last 13 residual docstrings to `#` comments.

## 2.2.9

- chore: translate source comments/logs/exceptions to English across 157 files (PR #46); user-facing product content stays Chinese and is marked `# i18n: user-facing`.
- refactor: remove all 663 docstrings per repo convention (issue #45); click group help moved to explicit `help=`.
- chore: drop project-local Python 3.14 venv, run from shared root venv 3.12 (issue #44, workspace audit #43).

## 2.2.8

- ci: fusion#2 efficiency retrofit (PR #41, issue #40) — per-ref concurrency cancel on CI + docs workflows; pip dependency cache on lint and all test matrix legs; sharding and nightly tier assessed as not warranted (suite ~81s).

## 2.2.7

- docs: adopt fusion docs-system v1.1 contract (app x guided-ui) — add docs/product-page.md, docs/get-started.md, docs/troubleshooting.md, docs/img/web-login.png, ci/validate_docs.py, .github/workflows/docs.yml; add 12-key frontmatter to existing first-party markdown (PR #39).
- fix: resolve legacy port env through `_legacy_port_env` helper instead of inline read.

## 2.2.6

- web: align web console with union shell UI spec via SDK theme/i18n channels (issue #38).

## 2.2.5

- Register union web menu taxonomy: sort 39 in shell manifest (issue #37).

## 2.2.4

- Fail closed on cluster-mode repository misconfiguration (issue #36).

Historical versions before 2.2.4 are tracked in git history and the module sections of README.md (v0.3 standards/differentiation, v0.4 analytics, v0.5 agent, v0.6 safety, v1.0 desensitize, v2.0 enterprise infra, v2.1 course platform/classroom, v2.2 digital human, v2.3 teacher identity).
