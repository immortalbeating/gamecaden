# Motion production inputs

Read when creating or changing actions, direction coverage, animation organization or the contract between motion files and their consumers. Use [material selection](../../../shared/material-requirements.md#selecting-materials-and-specifications), the original action definitions and established production pipeline. Reuse sufficient inputs for unchanged actions.

<a id="consumer-driven-motion"></a>
## Consumer-driven motion

Establish the action's use, state entry/exit/cancellation and the actual event/time owner. Determine what must be expressed or manufactured before selecting file organization and tool parameters.

| Decision | Inputs to establish |
|---|---|
| Meaning and phases | Action intent, key poses, anticipation/contact/recovery or other phases the actual action requires; continuity into adjacent states |
| Directions and viewpoints | Directions consumed by the game, camera/perspective, side-specific equipment and which transformations are permitted |
| Spatial contract | Relevant root/anchor, scale, movement envelope, contact/attachment points and coordinate interpretation |
| Timing and repetition | Required duration or pacing, phase relationships, loop/one-shot behavior, transitions and interruption consequences |
| Gameplay and presentation events | Original event identities, their owner and the relationship to the motion timeline; an event may come from rules or animation according to the actual design |
| Output and display | Target display conditions, consumer format, packing/clip organization, alpha or rig requirements and import dependencies |

Choose the production route from available sources and actual needs: reuse/edit existing motion, make frames, extract from a motion source, or produce layered/skeletal clips. Specialist capabilities own their concrete generation, extraction and export operations. Preserve specified routes and project constraints; investigate changes affecting adopted timing, identity or event contracts.

For frame-based outputs, derive sampling, frame organization and playback timing from the required phases, continuity, display style and consumer. For layered or skeletal outputs, establish parts/bones, deformation, clip/state relationships and supported export/import. A source video's sampling rate, an output sheet's grid and the game's event clock are distinct parameters; retain their actual relationships in the production sources.

## Weak or unclear actions

Watch the action at gameplay size and speed. Compare the silhouette before contact, the contact pose and the response. If the poses read individually but the emphasis disappears in motion, try redistributing time between them. A longer hold can make a key pose legible. Too much anticipation can delay control, and extra in-between drawings can soften an intended snap. For a missing transition, a clearer breakdown pose may work better than a longer hold.

Keep agreed control and event timing fixed while comparing presentation variants. If the pose already reads, compare [impact feedback](actions-and-encounters.md#impact-and-camera-motion) against the actual event. If a hold affects control, check [which clocks advance](actions-and-encounters.md#overlapping-pauses). [Mariel Cartwright's animation examples](https://media.gdcvault.com/GDC2014/Presentations/Cartwright_Muriel_Animation_Bootcamp_Fluid.pdf) show the use of keys, spacing and holds under gameplay constraints.

## Resampling an event

For a timing-preserving conversion, locate the event on the original playback timeline. For example, with eight equally timed drawings at 12 per second, the fourth starts after three intervals, at 250 ms. Twelve drawings at 18 per second preserve the total duration but place 250 ms between drawing boundaries. Copying the frame number or rounding to a new drawing can move the event.

Keep the original rule clock or an exact time marker when supported. Holding for whole steps on a fixed 18 Hz grid cannot place contact at step 4.5. If the consumer needs a drawing boundary, try individual durations at sufficient precision where supported, or a rate that preserves both event time and total duration. Here, 16 drawings at 24 per second put contact at the start of drawing seven and keep the original duration. Check how the consumer schedules those times. An unavoidable change to agreed timing needs a design decision.

Check the visible contact and the actual event count across the boundary, including a playback step that spans it and any allowed cancellation or replay. Keep a single owner for each gameplay event.

## Coverage and handoff

Inputs are sufficient when the selected route can produce the required phases and directions with checkable spatial and temporal relationships. Reuse actual poses, models or clips that already cover them. An unchanged identity/master remains usable while a new action supplies its own missing motion information.

At delivery, bind actual action members and versions, their organization and relevant event/anchor definitions. Check content continuity and consumer use against those requirements; a valid clip or sheet establishes only its corresponding technical scope. Design diagrams, produced motion, runtime triggering and necessary acceptance retain their original [handoff responsibilities](../../../shared/asset-handoff.md).
