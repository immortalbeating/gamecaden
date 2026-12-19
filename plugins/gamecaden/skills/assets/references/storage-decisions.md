# Asset storage decisions

Choose a comparison when setting up storage or checking what the [existing arrangement](../../../shared/asset-storage.md#establish-the-current-arrangement) actually preserved. Keep project-specific limits and permissions with the project.

## Choosing what to version

Ask what someone would need to reproduce, edit, review or roll back this version. A useful test is to imagine the current working folder gone.

| Situation | A proportionate choice | What could change it |
|---|---|---|
| A local sketch has one hand-painted correction | Keep the corrected file and identify its use. Protect unique work through the existing backup route. | A repeatable export can become scratch once its inputs, tools and result are verified. A prompt alone cannot reproduce a particular image. |
| A large, rarely changed sound bank fits the existing Git host | Keep the current arrangement if checkout, sharing and recovery work well. | Check license terms, host limits and actual transfer cost before adding destinations. |
| Many small animation frames change together each week | Compare the bytes replaced per revision with the cost of distributing and restoring a set. Consider scoped LFS or the team's existing versioned store. | If every frame can be regenerated exactly, versioning the master and exporter may suffice. Check whether the game or review kit must open without that build step. |
| A release needs a particular render that is expensive to recreate | Keep the selected version accessible to the release process. An immutable archive can serve older builds if retrieval meets their needs. | A live reader requiring an exact path or a disconnected workstation may need a local copy. |

For example, replacing 2,000 distinct drawings with new 250 KiB drawings changes about 488 MiB of file content. Replacing only ten changes about 2.44 MiB. Neither figure predicts packed Git size, provider charges or space recovered. Use the actual change pattern before adopting a file type rule.

## Deciding about Git LFS

Consider [Git LFS](https://git-lfs.com/) where retained binary changes make normal Git transfers or history costly, or the intended host cannot accept an ordinary blob. Check the intended contributors, build machines and offline needs. Who can obtain the exact revision, under what rights, at what storage and transfer cost? A separate store can work if a durable reference binds the revision to recoverable bytes. A project without Git can keep producing locally.

Suppose sketches, final tiles and disposable lighting tests all use PNG. If only the tiles need LFS, select that production area. Keep the sketches on their existing policy and exclude the lighting runs where allowed. See the [path example](../../../profiles/references/project-layout-examples.md#version-control-example). Check a representative path on either side of the boundary, including a nested variant if the rule should cover it.

For a first setup, an unexpected file or an affected delivery, separate these questions. Stop when the evidence answers the requested question.

| Question | Useful evidence |
|---|---|
| Is this path included? | Inspect the index and relevant ignore rules. [Git's ignore check](https://git-scm.com/docs/git-check-ignore) normally omits tracked files. An ignore match alone cannot remove an existing entry. |
| Which rule applies? | Compare [working and staged attributes](https://git-scm.com/docs/git-check-attr) if they differ. For example, compare `git check-attr filter -- <path>` with `git check-attr --cached filter -- <path>`. Neither result identifies the stored bytes. |
| What was recorded? | Inspect the raw blob at the relevant commit or index entry. For an [LFS pointer](https://github.com/git-lfs/git-lfs/blob/main/docs/spec.md), the Git blob ID identifies the pointer itself. A zero-byte file stays empty under LFS. Check whether a placeholder was intended before diagnosing a missing pointer or accepting a texture. |
| Are the local bytes correct? | Compare the SHA-256 and length of the actual local object with the pointer's OID and size. Check the file used by the consumer against the intended version. A matching length alone can hide corruption. |
| Can another reader use it? | For a recovery claim, use an authorized independent restore that cannot silently reuse this working copy or cache. Verify the recovered content and its actual reader. A sample covers only those objects. |

For strictly read-only requests, inspect locally available bytes. Report missing evidence. Avoid implicit downloads, repairs and commands that can move objects, such as [a default Git LFS integrity check](https://github.com/git-lfs/git-lfs/blob/main/docs/man/git-lfs-fsck.adoc).

Adding a rule for future work leaves prior commits intact. Keep any conversion of existing files, [history migration](https://github.com/git-lfs/git-lfs/blob/main/docs/man/git-lfs-migrate.adoc), remote transfer and pruning within their respective [permissions](../../../shared/git-policy.md). If code and media have different destinations, check [both delivery paths](../../../shared/asset-storage.md#hosting-and-backups).

## Estimating peak space

Use a comparable run or a small authorized sample. Separate what accumulates from what exists at the same time. Suppose eight new characters each retain 75 MiB of source and 5 MiB for play. Each also needs 180 MiB of scratch until its export is checked. On one volume, with scratch released after each group and no other costs:

| Characters processed together | Retained after all eight | Scratch at the last full group | Peak additional space if both coexist |
|---|---:|---:|---:|
| Eight | 640 MiB | 1,440 MiB | 2,080 MiB |
| Two | 640 MiB | 360 MiB | 1,000 MiB |

If only 1,100 MiB is available after reserves, pairs fit these assumptions. If review requires every extraction at once, the saving disappears. Compare the busiest group on each volume, including any simultaneous copies, caches, retries and recovery space. Count a shared input once where stored once. Exclude existing files from new writes when available space already accounts for them.

Recalculate if the sample or overlap changes. If the retained set alone will not fit, smaller groups cannot solve that constraint. Try another approved destination or an agreed restore arrangement. Preserve the [complete production goal](../../../shared/asset-storage.md#bound-a-batch-without-capping-the-goal).

## Reusing a measurement

Use the last applicable result in the conversation, producer inventory or existing report. Check [what has changed](../../../shared/verification.md#2-assess-whether-existing-evidence-still-applies) since that observation. Keep its date, measured scope and gaps visible. A limited list of examples may omit a path even when the totals cover it.

| Question | Smallest sufficient check |
|---|---|
| How much space should we plan for? | A complete 8 GiB path total plus 200 MiB of known additions and no other changes gives an estimate of about 8.20 GiB. Reuse it. Account for replacements and removals when relevant. |
| Which directory grew? | Compare like-for-like totals. Inspect the affected output list or directory if the changes are uncertain. Keep other still-applicable observations. |
| Did new copies appear? | Include earlier files that could match the new ones. Checking only recent exports misses cross-directory copies. A byte delta cannot update a duplicate count. |
| Is this the right file for delivery? | Check the required version, actual bytes and trusted digest or equivalent evidence for that file. A replacement can preserve length and timestamp. A duplicate search can skip a unique-size file entirely. For recovery, verify [independent retrieval and use](#deciding-about-git-lfs). |

## Measuring working files

If [existing results](#reusing-a-measurement) leave a gap, the optional [inventory script](../../../scripts/asset_inventory.py) runs with standard-library Python 3.12+ and prints JSON. Use the actual bundle, absolute local root and requested paths. Choose the command that answers the question. Each invocation enumerates the selection afresh and keeps no persistent cache.

```powershell
# Size or comparison cost only
& $python -I -B "$bundle/scripts/asset_inventory.py" --project-root $gameRoot --scope art --scope captures
# Compare a known selection directly
& $python -I -B "$bundle/scripts/asset_inventory.py" --project-root $gameRoot --scope captures --duplicates
# Compare both in one traversal under an example 256 MiB content-read budget
& $python -I -B "$bundle/scripts/asset_inventory.py" --project-root $gameRoot --scope art --scope captures --duplicates --max-hash-bytes 268435456
```

Each `--scope` is a distinct, non-overlapping project-relative path. Two spellings of the same directory overlap. When selecting separate hard links, use their actual entry names. Use `--scope .` only for a requested whole-tree measurement. Hidden and ignored working files count. The scan excludes `.git` entries, symbolic links, Windows reparse points and offline files, special files and entries on another device. It does not inspect Git history, query LFS, contact remotes or inspect game references. Treat names and hashes as local project data.

The first command reads metadata. Check scope totals, folder and extension rankings and the largest paths. Each selected directory groups its direct files together and each immediate child subtree separately. A selected file contributes to its parent row. A hard link adds a path to `path_bytes` but an identified file contributes only once to `identified_bytes`.

Every report estimates SHA-256 input from the same metadata. `duplicate_plan.candidate_files` counts distinct nonempty files with a size peer across the selection. `estimated_bytes` sums their logical lengths, even if the contents differ. A few large recordings can dominate this cost. With multiple scopes, each `standalone_estimate` shows the cost if selected alone. These estimates need not add up. One 80 MiB file in each of two directories can cost zero bytes separately and 160 MiB together.

When the cost could change the approach, use an applicable estimate first. Narrow paths only if the question still gets answered. With a known budget, use `--duplicates --max-hash-bytes N` directly. The script checks the combined cost before opening any candidate. If it exceeds N, `duplicate_plan.over_limit` is true, `duplicates` stays null and the result is `partial` (exit 2). Report the gap. Do not retry without the limit or split the job to bypass it.

The optional limit covers logical file content read by this invocation, excluding metadata and filesystem overhead. `hashed_bytes` counts only successful hashes. A failed read can consume budget too. Account for earlier attempts before any retry.

For a requested comparison with no read limit, `--duplicates` alone uses the same traversal and then hashes eligible files. A null `duplicates` means no comparison ran. `--top` limits displayed rows and examples, with at least two representative paths per shown group. It leaves totals and reads unchanged.

For example, a 10 MiB clip, a hard link to it and a separate identical copy give 30 MiB across paths, 20 MiB across file identities and 10 MiB of `repeated_bytes`. All are logical lengths. Neither physical allocation nor safe cleanup follows from them. Before proposing a change, [check the actual readers](../../../shared/asset-storage.md#review-retention-at-actual-boundaries), the required versions and recovery options.

Read `skipped` even on `ok` (exit 0). A `partial` report (exit 2) preserves observations alongside errors such as unreadable paths or changes detected during hashing. An invalid selection fails with exit 2. The timestamps delimit a scan of live files. Recheck changing inputs before relying on the results.

## When evidence dominates

If a small game has a large repository, separate assets used by the game from review media, frozen builds and test output. A report may show the same movie at several paths. Match identities and digests before estimating duplication. The same content can occupy one Git object, several working files and a separate cache.

For a concluded comparison, a compact result and selected frames can support a specific observation. For a disputed transition, preserve enough of the sequence and its timing to reproduce it. If a frozen report verifies every frame, a contact sheet cannot replace that set. Check the [actual readers and restore route](../../../shared/asset-storage.md#review-retention-at-actual-boundaries) before proposing any move. Separate a missing historical path, an intentional retirement and a broken current dependency.

For advice alone, identify the largest relevant contributor, what must remain available, one change worth making and what is still unknown. State the [measurement scope](../../../shared/asset-storage.md#measure-the-scope-honestly). A smaller next batch, less growth in future commits and space freed today are different outcomes.
