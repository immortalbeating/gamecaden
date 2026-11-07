# Modular terrain and environment inputs

Read when producing or revising reusable tiles, terrain parts or modular meshes, including a change of representation or import route. Ordinary topology/layout work uses [map materials](game-deliverables.md#maps-and-spatial-levels) directly. Apply the shared [selection steps](../../../shared/material-requirements.md#selecting-materials-and-specifications) to the actual producer and consumer.

<a id="representation-and-assembly"></a>
## Representation and assembly

Identify whether the consumer uses tiles, layered images, geometry, procedural definitions or a combination. Inspect its existing grid, coordinates, module definitions, scale and import configuration. Determine what each production source owns and what the scene/data reader derives from it.

| Current question | Inputs to select |
|---|---|
| How pieces connect | Allowed neighbors or sockets, edge/corner rules, orientation, transitions and meaningful exceptions |
| Whether pieces fit the intended space | Units, grid or module dimensions, elevation/layers and the relevant movement/occupancy relationships |
| How the surface is constructed | For tiles/images: slicing, visible edges, overlap/transparency and required layer relationships; for meshes: topology, surface/material and texture interpretation needed by the target pipeline |
| How players or systems use the result | Ownership of collision, support, navigation and interaction geometry, with correspondence to the visible pieces |
| Whether the change imports and renders correctly | Actual engine/DCC import requirements, dependencies, origins/pivots, orientation and target display conditions |

For mesh/material work, read the [model production requirements](../../assets/references/production-and-review.md#models-and-materials). Select applicable UV, texture-channel/resolution, material, level-of-detail and collision-proxy requirements from real project constraints. A switch from images to meshes changes the production questions; an existing grid value alone does not define the new representation.

## Sufficient inputs and checks

Use an assembly example that exercises the combinations affected by this delivery, such as a boundary, height transition or connection to an existing piece. State what the example covers and inspect relevant seams, orientation and spatial consistency. Existing scenes/data may provide it directly. Preserve complete delivery membership; a representative example checks the arrangement without replacing required members.

Separate visual continuity from physical reachability and runtime import behavior. Layout and ability sources own the player-space constraints; actual entrypoints and appropriate input paths verify navigation. For an authorized graybox, identify the substituted visual/physical aspects and the experiment question. Record actual production/consumer results in their original inventories and evidence.
