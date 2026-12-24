# Anonymous response review example

This self-contained sample demonstrates five answer modes, a request topic, a document and two data candidates bound to the single-choice question. It contains no real project assets. Copy this directory to a working folder, then run these commands there with your installed Gamecaden package.

```sh
python adapter.py
python /path/to/gamecaden/scripts/review_entry.py prepare --root . --report review.md --manifest manifest.json --entry entry --language en
```

Open the generated launcher in `entry/`. In Q1, inspect both candidates and choose one. Previewing the other does not change your answer. Q2 distinguishes agreement from agreement with adjustments. Q3 supports combinations and an exclusive option. Q4 records judgments for individual rows. Q5 accepts an observation. Open `scene.md` in the question reader, select a paragraph and add a comment. It remains tied to the document version. Reload to inspect the draft, then submit only if you want a receipt in this working copy. A receipt does not adopt a change or authorize release. Exported feedback remains available for preflight and original-source writeback in a real project.

The two candidates use inline data. Add real versioned images or other media when an actual visual decision requires them. For full preparation and feedback semantics see the [review kit](../../../panels/review-kit/README.md#response-modes-and-candidates).
