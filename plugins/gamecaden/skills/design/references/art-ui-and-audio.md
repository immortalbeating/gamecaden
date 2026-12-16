# Art, interfaces and sound in play

Choose a moment and a job for the presentation. A player might need to recognize a character in a crowd, decide whether to confirm an exchange, or enjoy the stillness of a harbor. Use the [adopted visual direction](game-deliverables.md#visual-direction) and the actual listening or display conditions. Select the relevant comparison before expanding production.

## From art direction to a scene

Suppose a night market should feel warm and busy while a courier remains easy to follow. A lantern prop, a shopkeeper and the courier can all look appealing in isolation. If each has the brightest light, crispest edges and fastest motion in the assembled scene, which attracts the eye when a crowd crosses?

Try a small grouping at the target camera. Keep the warmth but group the stalls into broader light and shadow shapes, or give the courier a distinctive outline that survives against both bright and dark stalls. Compare a still and a moving approach. A strong rim light may help on the quay and disappear against the shop windows. For a quiet scene, reducing movement in the background might serve the atmosphere better than adding a permanent outline.

For a new costume, decide what identifies the character and what can change. Try the front, the common play angle and a pose that hides the signature feature. Compare against the nearest lookalike at gameplay size. If players should mistake two characters until a reveal, preserve the resemblance and check the intended tell at that moment. [Riot describes silhouette and emphasis in crowded scenes](https://www.leagueoflegends.com/en-us/news/dev/clarity-in-league/).

## Information at the point of choice

For a new HUD or panel, identify what the player needs while watching the world, what they compare before committing, and what they can inspect later. A tide clock on the harbor wall can help players learn the space. If a crossing depends on its reading after the wall leaves the frame, try a local signal near the crossing or a compact HUD reminder. A persistent duplicate can distract from the crossing itself.

For a trade, try showing the offered item, the full cost and the resulting balance together. Move background lore into inspection if it crowds out the consequence. If the lore contains the clue needed to decide, keep that clue available before confirmation. Compare a normal offer, an unavailable one and one whose terms change while the panel is open. Check that the displayed commitment and the actual transaction still agree.

Exercise the combinations that strain the layout. A longer translation and larger text together may push the final cost outside a narrow viewport. Reflow, shorten a redundant label or allow inspection before reducing legibility. Check that scrolling still exposes the selected item and the action it affects. [Xbox guidance on text display](https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/101) gives platform examples.

## Focus when a list changes

Follow the active selection through opening, filtering, confirmation and return with the supported inputs. Tie the action to the intended item. If the selected item moves, keeping the old row index can buy a different item. If it disappears, a nearby valid item or the list heading may be a useful place to resume. Moving focus onto another purchase while a button is held can cause a second transaction. Check [presses across a refresh](controls-and-feedback.md#presses-during-a-refresh), cancellation and the last item disappearing.

For an overlay, check which controls can respond behind it and where input goes when it closes. A modal confirmation and a map meant to stay open during movement need different handling. Reuse [shared navigation behavior](../../../shared/ui-families.md#when-to-apply) where it fits. [Xbox covers navigation order and focus](https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/112).

## Mixing and repetition

Compare a quiet occurrence with the busiest expected combination. First distinguish [a missing sound from one that gets masked](controls-and-feedback.md#competing-cues). For crowded playback, compare which voices survive when sounds overlap. Limiting repeated splashes may leave space for a ferry bell. Cutting the oldest sound indiscriminately can remove a line in progress. [This mixing example covers voice allocation](https://splice.com/blog/dynamic-game-audio-mix/).

If dialogue lowers the music, try two overlapping speakers, interruption of the first, a volume adjustment during speech and a scene change. One option is to apply temporary attenuation relative to the current setting. Check [how requests combine](systems-and-progression.md#mechanic-interactions) and that releasing one leaves the other and the player's latest setting intact. Repeated level changes between short phrases can be more distracting than modest, sustained reduction.

For frequent steps or pickups, compare a small family of variations at the actual repetition rate. Keep the feature that identifies the surface, item or event. Varying pitch may undermine a musical clue. Test the [remaining distinctions](controls-and-feedback.md#losing-a-cue) under supported alternatives such as reduced motion or silent play.

## Music through a state change

For a rising tide, adding a synchronized layer can preserve the melody. A new section can mark a more decisive change. [Winifred Phillips illustrates musical transitions](https://www.gamedeveloper.com/audio/horizontal-resequencing-and-dynamic-transitions-for-game-music-composers). Waiting for a phrase boundary may sound natural and still miss the player's last chance to act. If a warning is promised, place it before that decision and check [what remains with music muted](controls-and-feedback.md#losing-a-cue). The musical change can follow later.

Try entering and leaving the state before the scheduled transition, then entering it again. Should the queued change still happen? A musical recap may intentionally acknowledge a past event. A layer reporting the current tide should follow the latest state. Check the transition, loop seam, pause and restart where affected. For file and playback requirements, use [audio production specifications](../../assets/references/production-and-review.md#audio-production-specifications).
