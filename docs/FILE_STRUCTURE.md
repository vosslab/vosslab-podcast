# File structure

## Top-level layout

```text
AGENTS.md                  repository workflow and runtime rules
README.md                  product overview and onboarding routes
make_blog.py               public daily-publication command
automation/                command implementations and operational helpers
deploy/                    systemd service and timer definitions
docs/                      durable documentation, plans, and reports
pipeline/                  reusable content and daily-blog modules
tests/                     offline unit, hygiene, and direct E2E checks
settings.yaml              local GitHub, model-route, and daily-blog settings
source_me.sh               Bash Python 3.1x environment setup
```

`docs/PUBLICATION_FLOW.md` owns the A1-through-G6 human step and durable-filename map.

## Daily-blog modules

```text
pipeline/daily_blog/
  acquisition_workflow.py           Step-0 inventory, roster, mirror, activity, evidence ownership
  activity.py                       account-wide commit discovery and report-day Git activity
  agents.py                         bounded parallel editorial route execution
  artifacts.py                      typed editorial artifact identities
  bounded_artifact_context.py       stage-neutral bounded artifact prompt projections
  complete_post_editor_prompts.py   Stage-6 editor prompt rendering
  config.py                         settings and role-route configuration
  daily_outline_workflow.py         Stage-5 ranking, outline, review, and promotion
  editorial.py                      prompt rendering and editorial packet preparation
  editorial_stage_config.py         validated stage-local route and limit configuration
  evidence.py                       exact-object evidence collection
  final_synthesis_config.py         Stage-7 settings contract
  final_synthesis_prompts.py        Stage-7 prompt resource loader
  io_utils.py                       atomic bounded file and hash helpers
  json_contracts.py                 canonical JSON contract validation
  locks.py                          date lock and resumable phase cache
  mirrors.py                        owner-qualified Git mirror refresh and inspection
  model_cache_contract.py           semantic editorial packet projection for route reuse
  multi_repository_coordinator.py   shared Stage-3/4 repository scheduling and joins
  observability.py                  bounded lifecycle events and terminal summaries
  orchestrator.py                   lifecycle composition only
  prompt_registry/                  central immutable prompt declarations and issued loads
    definitions.py                   registered Stage 3-7 prompt-set declarations
    loader.py                        allowlisted, pinned resource loading and rendering
    editorial_contracts.py           V4 editorial contract and example declarations
  publication_contract.py           bundle-v9 identity, safety binding, and manifest writer
  publication_admission.py          frozen survivor surface and final-post policy admission
  publication_surface_contract.py   portable survivor authority and surface-ID validation
  publication_source_safety.py      portable Markdown source-safety policy
  publication_article_projection.py canonical source and reader-body projection
  publication_finalization.py       selected-post bundle/import/page owner
  publication_state.py              local committed-publication state classification
  publication_storage.py            descriptor-owned no-follow bundle storage
  publication_validation.py         Stage-8 publication validation
  private_artifacts.py              run-owned private artifact confinement
  publisher.py                      publisher CLI and receipt validation boundary
  publisher_contract.py             bounded validation, result, and failure subprocess protocol
  recovery.py                       typed editorial recovery and fault digest
  replication.py                    independent review and promotion primitives
  repositories.py                   authoritative owner-roster acquisition
  repository_editorial_workflow.py  Stage-3/4 repository editorial coordination
  repository_contracts.py           typed repository editorial handoff contracts
  repository_outline_workflow.py    Stage-3 outline candidates and review
  repository_story_workflow.py      Stage-4 story candidates and review
  roster_snapshots.py               immutable verified roster storage
  route_cache.py                    route-result cache serialization
  routes.py                         isolated stdin command execution for editorial routes
  run_contracts.py                  clean-break current run record
  run_state.py                      RunStore persistence and recovery
  schema.py                         evidence, projection, and bounded-context types
  stage6.py                         Stage-6 author/editor path and typed input boundary
  stage6_attempt_plan.py            maximum topology and dependency-closed materialization
  stage6_attempt_reliability.py     execution observations to editorial reliability facts
  stage6_cache_identity.py          closed digest-only materialized cache witness
  stage6_context.py                 bounded Stage-6 artifact and evidence frames
  stage6_execution.py               shared plan-bound request and candidate-pair mechanics
  stage6_primary.py                 primary fresh-batch execution
  stage6_recovery.py                lower-rung whole-post author, editor, and review work
  stage7.py                         Stage-7 incumbent-preserving synthesis
  stage_recovery_coordinator.py     serial typed recovery-state coordination
```

[`pipeline/prompts/`](../pipeline/prompts/) stores versioned prompt resources. The active contract
and its immutable activation receipt select resources through the `prompt_registry/` package,
rather than through experiment or calibration executables. Stage owners import the direct registry
leaf they need: declarations from `definitions.py`, issued resource views from `loader.py`, and the
V4 editorial contract from `editorial_contracts.py`.

[`pipeline/podlib/`](../pipeline/podlib/) contains shared support for the established content path.
Its runtime credential helper is the GitHub credential boundary; credentials do not enter evidence,
run state, or publication bundles.

## Command and deployment files

```text
automation/
  capture_daily_blog_repository_roster.py  roster snapshot helper
  preflight_daily_blog_producer.py         producer configuration preflight
  publish_daily_blog.py                    daily-publication command implementation
  report_blog_reliability.py               bounded reliability summary report
  run_local_pipeline.py                    established GitHub-to-content runner
deploy/
  ...                                      systemd service and timer assets
```

`make_blog.py --yesterday` is the scheduled public entry point. It selects yesterday in the
configured timezone and automatically replaces an existing result for that date in unattended use.
An interactive request retains its explicit overwrite confirmation behavior.

The producer validates and seals the publication, sends it to the sibling's `--bundle-stdin`
rendering endpoint, and verifies the returned delivery receipt. `publication_admission.py` owns the one survivor-scoped
surface shared by Stage 6, Stage 7, Stage 8, and bundle finalization; `publisher_contract.py` owns the
bounded delivery-result and text-free failure protocol at that cross-repository boundary.

## Generated daily-blog data

The configured `output_root` and output owner place generated data below `output-pipeline/<owner>/` by default.
The exact paths are configuration-dependent; durable records use logical paths where appropriate.

```text
output-pipeline/<owner>/
+- daily_blog/YYYY-MM-DD/
|  +- summary.jsonl                       bounded terminal receipts for this date
|  +- post.md                             trusted selected-post handoff during finalization
|  +- run_state.json                      authoritative current run record and phase state
|  +- runlog-YYYY-MM-DD.jsonl             bounded lifecycle diagnostics
|  +- stage-owned JSON artifacts          including recovery journals while unresolved
|  `- publication/                        atomically promoted sealed bundle
|     +- bundle.json
|     +- evidence.json
|     +- repository_roster.json
|     +- daily_active_roster.json
|     +- editorial_projection.json
|     +- publication_surface.json             portable survivor-scoped publication authority
|     +- post.md
|     `- assets/                          manifest-declared evidence assets only
+- daily_blog_cache/
+- daily_blog_locks/
`- daily_blog_repository_rosters/ROSTER_ID/
   +- repository_roster.json
   `- manifest.json
```

The current handoff manifest contains the validated
Stage-8 selected post and `best_artifact_id`, with evidence, roster, projection, portable
`daily_active_roster.json` provenance, `publication_surface.json`, selected assets, prompt and activation bindings, source-safety policy
identity, and integrity digest. The portable surface is the immutable authority for allowed evidence
IDs, repository coverage, and screenshot evidence/asset/publish-path mappings; the asset directory
contains exactly its allowed screenshots. Its active
`publication_source_safety.v1` identity seals the executable 35-case corpus digest
`d50166736d79be7f7715cc0f7585fac71dfb2aecc1c631b10e01aeca2fb63c6b`. Candidate and referee
records remain run-owned editorial history, not publisher inputs. The producer sends a bounded immutable byte transfer to the sibling
publisher's standard input after its descriptor validation. The publisher records
publication state and the producer keeps an import receipt with the reader-body digest.
Older bundle directories are not reusable current input, and obsolete publication-record shapes have
no runtime reader.

## Generated artifacts

`output-pipeline/` holds local generated content, date-owned daily-blog records, caches, and locks; its exact
location is configured by `output_root`. `graphify-output-pipeline/` is an ignored orientation map generated
from source. Python bytecode, build outputs, virtual environments, local reports, and generated or
local-only directories are also ignored by [`.gitignore`](../.gitignore). Do not treat an ignored
path as authoritative source or runtime proof.

## Tests

```text
tests/
  test_daily_blog_*.py                    offline behavior and contract coverage
  e2e/
    e2e_bandit_security.py                explicit repository-wide security check
    e2e_daily_publication.py              controlled producer-to-publisher publication behavior
    e2e_daily_blog_evidence_git.py        Git evidence infrastructure boundary
    e2e_daily_blog_mirror_refresh.py      mirror-refresh infrastructure boundary
    e2e_indentation.py                    explicit repository-wide indentation check
    e2e_make_blog.py                      public command boundary
    run_all.sh                            aggregate direct-E2E runner
```

The controlled publication E2E uses disposable local roots and deterministic local responses. It
does not call a model provider or the network. Other E2Es retain their distinct source and command
scope; they are not alternate editorial-promotion suites.

## Documentation map

- [`README.md`](../README.md): reader-oriented overview and first routes.
- [`INSTALL.md`](INSTALL.md): prerequisites and local setup.
- [`USAGE.md`](USAGE.md): supported commands.
- [`DAILY_BLOG_OPERATIONS.md`](DAILY_BLOG_OPERATIONS.md): publishing, schedule, recovery, and
  investigation.
- [`CODE_ARCHITECTURE.md`](CODE_ARCHITECTURE.md): component ownership and trust boundaries.
- [`FILE_FORMATS.md`](FILE_FORMATS.md): durable formats and publication schemas.
- [`OUT_DIRECTORY_ORGANIZATION_SPEC.md`](OUT_DIRECTORY_ORGANIZATION_SPEC.md): output ownership.
- [`PYTEST_STYLE.md`](PYTEST_STYLE.md): permanent-test policy and commands.
- [`LLM_GATE_STYLE.md`](LLM_GATE_STYLE.md): audit checklist for keeping editorial LLM preferences
  out of publication control flow.
- [`active_plans/`](active_plans/): in-flight plans, reports, decisions, and workstreams.

## Where to add work

- Add an evidence source beside [`pipeline/daily_blog/evidence.py`](../pipeline/daily_blog/evidence.py)
  and extend the typed schema/provenance boundary.
- Add a stage mechanism beside its phase owner, preserving independent candidates and typed
  promotion rather than extending the orchestrator.
- Add prompt resources in [`pipeline/prompts/`](../pipeline/prompts/) and register identity changes
  in `prompt_registry/`; prompt prose requires separate editorial approval.
- Add permanent behavior tests under [`tests/`](../tests/) only when they meet
  [`PYTEST_STYLE.md`](PYTEST_STYLE.md); keep one-time demonstration evidence out of the suite.
- Add operational documentation under [`docs/`](.) with relative links and ASCII Markdown.
