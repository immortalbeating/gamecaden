<a id="内容生产与审阅"></a>
# Content production and review

Read only current content types and actually arising batch, long-job or review parts. Matching specialized Skills/project conventions own concrete production tool calls.

<a id="1-根据消费者组织交付"></a>
## 1. Organize delivery by consumers

| Content | Focus before production and at delivery |
|---|---|
| Characters, actions and sprites | Adopted identity/proportions, directions/viewpoints, frame boundaries, anchors/root points, action timing and runtime consumers. For readability, compare [silhouettes in context](../../design/references/art-ui-and-audio.md#from-art-direction-to-a-scene). Use [structural inputs](../../design/references/character-and-prop-inputs.md#structure-and-viewpoints) or [motion inputs](../../design/references/motion-production-inputs.md#consumer-driven-motion) when choosing requirements. |
| Map images, tiles and props | Check topology, scale, layers, seams, transparency, slicing and collision/navigation ownership. For reusable pieces, use [assembly inputs](../../design/references/modular-production-inputs.md#representation-and-assembly). For landmarks or signs, compare [the view from the affected approaches](../../design/references/levels-and-routes.md#finding-the-way). Background images do not automatically become runtime geometry. |
| Models, materials and rigged animation | Units/axes, origins, topology/materials, skeletons/actions, necessary proxies and target import requirements; select applicable [model and material specifications](#models-and-materials) and distinguish static-file checks from engine display |
| Effects | Trigger/end/re-entry, timing, spatial attachment, readability and affected scope. For [impact feedback](../../design/references/actions-and-encounters.md#impact-and-camera-motion), compare the outcomes it should distinguish. For scene-dependent effects, compare [competing cues](../../design/references/controls-and-feedback.md#competing-cues) against the actual background. |
| Audio and voice | Content, duration, loop, loudness and format follow the [production specifications](#audio-production-specifications). Match [action sounds](../../design/references/actions-and-encounters.md#impact-and-camera-motion) to the event they convey. Check playback triggers and interruption in the game when in scope. For sounds lost under load, distinguish [masking from dropped playback](../../design/references/controls-and-feedback.md#competing-cues). |
| UI images, text and data content | Applicable [family/variant and production sources](../../../shared/ui-families.md#production-and-implementation), dimension/layout semantics, states/languages and [what the player needs to compare](../../design/references/art-ui-and-audio.md#information-at-the-point-of-choice). Content data and program rules have explicit separate owners. |
| Store artwork, screenshots and trailers | [Destination, source and build requirements](../../design/references/content-planning.md#promotional-and-release-assets), including the actual feature shown and applicable crop or playback constraints |

These are information responsibilities, not mandatory forms for every task. Dimensions, frame counts, directions, encoding, image counts and performance budgets follow actual use; future content unnecessary for current consumption does not block established work.

Engineering layouts and mechanism configuration retain their [data-maintenance owners](../../../profiles/common.md#data-maintenance); use asset records only for content needing independent identity, selection or review.

<a id="models-and-materials"></a>
### Models and materials

When model/material production or import requirements change, inspect the actual DCC sources, engine importer, material/shader interpretation and target consumers. Select only the specifications affected by that delivery:

- Shape and assembly: units, axes, origins/pivots, scale, topology and required variants or connections.
- For surfaces, check UVs, resolution/compression and the meaning of each texture channel in its assigned material slot. In glTF, base-color RGB is sRGB, while normals and roughness encode numerical values. Preserve those values through conversion and import. [glTF 2.0 materials](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#materials)
- Motion and runtime use: applicable rig/deformation and clips, level-of-detail behavior, collision/navigation proxies, dependencies and target budgets.

Use original project configuration or supported tool/engine contracts for concrete values and formats. Existing models and settings may fulfill them directly. For a new design, save chosen assumptions and checks in the original work; for a changed pipeline, identify which inherited specifications remain valid. Inspect representative combinations affected by the change and validate the actual delivered members and import path.

<a id="audio-production-specifications"></a>
### Audio production specifications

Choose content requirements by use: a one-shot's identity and useful duration, a music piece's sections/loop/layers, or a voice line's text, language, speaker and performance. Check the actual playback consumer for file format, channel layout, level/loop conditions and interruption behavior. Original Cue and mixing sources continue owning triggering and concurrency.

For sample variations, [preserve the identifying cue](../../design/references/art-ui-and-audio.md#mixing-and-repetition). For layered or segmented music, [try the expected transitions](../../design/references/art-ui-and-audio.md#music-through-a-state-change) before expanding the set.

When a script changes, use [line identities and versions](../../design/references/game-deliverables.md#localization-and-voice) to identify affected translations and takes.

For recording or a changed export route, establish applicable capture/editing conditions, sample rate, bit depth, channels and source-to-delivery processing from the real pipeline. For suitable existing audio, reuse its valid content and processing grounds and check the changed requirements. Production specifications guide the files; audible results and actual event playback need their corresponding checks.

<a id="2-复用生成与加工"></a>
## 2. Reuse, generation and processing

Judge whether existing content meets current inputs and use scope first. For re-export or anchor repair alone, retain still-valid identity/style grounds and fix affected steps.

For visual production, carry the [adopted visual grounds](../../design/references/game-deliverables.md#visual-direction) into actual production inputs, assigning references by shared style, identity/structure or pose/motion. Use applicable baseline images when the tool supports them, or explain the substitute and check the result against the baseline. Generated masters may carry style only while comparisons support that scope; production success or within-pack consistency does not establish it. For known drift, retain valid identity and motion intent while rebuilding divergent appearance/structure at the responsible source. Desaturating an old image retains its shape constraints; resolve conflicts with explicitly locked identity/structure through existing change handling.

After generation returns, check actual content, file usability and needed technical properties. Retain prompts, source references, production-job receipts, key processing parameters or script versions for traceability, avoiding keys or temporary access credentials in records.

Place sources, editable materials, outputs and runtime import files by actual tool/engine conventions; clear relationships matter more than a uniform physical directory. Establish or reuse the [storage and retention arrangement](../../../shared/asset-storage.md) for large inputs and retained outputs, preserving still-needed adoption grounds.

Give separate conclusions for technical checks and actual viewing/listening. Inspect transparent edges, frame drift, map routes, audio seams and other affected details. For motion, distinguish [unclear poses](../../design/references/motion-production-inputs.md#weak-or-unclear-actions) from [shifted event timing](../../design/references/motion-production-inputs.md#resampling-an-event) before redrawing or resampling.

<a id="3-批量生产"></a>
## 3. Batch production

During exploration, compare a few candidates or production methods against the brief and references. This can establish the first baseline.

For authorized production batches, choose samples that expose the differences that matter for the requested uses. A front idle pose may leave asymmetric movement untested. Before expanding a new visual family, master, style correction or materially changed reference or conversion, compare those outputs with the adopted baseline in relevant views at target display conditions. Check form/proportions, face language, contours, color/shadow grouping and material/detail density as applicable. In existing batch/Task evidence, identify compared versions, substantive matches/conflicts and the scope permitted to continue. Technical validity or agreement with the current master alone cannot establish global style consistency. Reuse still-valid comparisons for unchanged risks. For unverified conversions or other significant retry costs, test the uncertainty with representative content. Seek human approval only when the project or user requires it.

Batches must locate members, inputs and concrete versions. For local failures, retain valid outputs and repair affected members or shared root causes only; when shared references/conversions change, recheck affected scope.

Use [batch resource and retention rules](../../../shared/asset-storage.md#bound-a-batch-without-capping-the-goal) for deliverable counts, attempts, real occupancy, finite captures, changing plans and batch-end organization.

Statuses within one batch may differ: express pending review, rejected, technical failure, permitted use and integrated members separately. Success rates summarize only; a majority pass cannot become all-pass.

<a id="4-作业与恢复"></a>
## 4. Jobs and recovery

After starting long jobs, save original tool job identifiers/receipts and output-location references, waiting according to actual capability. User cost, channel and resource constraints remain effective; do not invent progress or remaining time without observation grounds.

After interruption, query original jobs and files first. Remote acceptance without local download, downloaded files without validation and other states differ; supplement missing steps only. When resubmission may charge again or have external effects, check original results and existing retry authorization first.

Budget judgment distinguishes quotations, costs that may still be incurred and confirmed costs. Check charging/refunds after failure; summed quotations are not actual spending, and failure is not assumed free. Continue confirmed safe retries covered by original authorization and budget without per-retry approvals; resolve uncertain costs/outputs first.

Local cancellation does not prove remote termination; retain unknowns honestly when sources, jobs or side effects cannot be verified. Original Task owns pause/cancellation, current progress and recoverable next steps, without another production state machine.

<a id="5-让审阅对应实际决定"></a>
## 5. Match review to actual decisions

Prepare object-fitting review: continuous animation playback and necessary frames, overall maps and key regions, necessary model angles/actions, and audible audio samples. Fixed thumbnails do not inherently suffice for every quality goal. When a project needs a browsable review entry for many images, sprites, layers or sounds, reuse its existing entry or instantiate the [review kit](../../../panels/review-kit/README.md) with a manifest generated from the project's own records; follow [review entry maintenance](../../../shared/delivery.md#review-entry-maintenance) for updating the entry and handling feedback.

Explain what acceptance is requested, such as character identity, hit-reaction appearance, adoption for a use or explicitly listed batch members. Reuse existing decisions for identical objects/scopes directly; acceptance of reference images does not automatically expand to all new actions.

Start with what changed since the relevant review. Use the existing source and member inventory. Recheck affected bindings when links change, and request a new judgment for changed content, presentation conditions, use or criteria where it matters. Keep previous gaps visible. A new catalog revision alone creates no new visual obligation.

For a large set, lead with the representative comparison, differences and exceptions, then offer the full set with stable labels. For example, show one actor's motions together and let the reviewer flag a single impact frame. Reused art may need separate readability checks in two interfaces. Keep every member inspectable where full review is required. A sample supports only its stated scope. Apply a group judgment only when authorized for the listed versions, uses and aspects, preserving individual exceptions and withholding unresolved or stale members.

See [Asset handoff and adoption](../../../shared/asset-handoff.md) for ownership of review feedback, batch decisions, new versions and withdrawal facts. Cite reports/receipts already produced by specialized tools directly, supplementing genuinely missing object/scope explanations only.
