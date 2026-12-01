# Anonymous review entry example

The R2 delivery has two review items in one [ledger](ledger.json). **Sample hero** opens first. **Waypoint marker** has its own candidate and image. Both belong to the `demo-r2` baseline used in the [overview declaration](../../../panels/overview/README.md#register-prepared-tool-targets). You can open this review directly.

Copy this directory to a working folder and run the following commands there, using the path to your Gamecaden package.

```sh
python adapter.py
python /path/to/gamecaden/scripts/review_entry.py prepare --root . --manifest manifest.json
```

Open the generated launcher in `deliveries/entries/review/`.

1. Accept **Sample hero**.
2. Select **Waypoint marker** and enter “Check the marker on a light background.” in its item note. Leave its decision open.
3. With the marker still selected, reload the page (F5). Open **Export feedback** directly, download the JSON and pass it to the receiving entry.

```sh
python /path/to/gamecaden/scripts/review_entry.py preflight --entry deliveries/entries/review --feedback /path/to/downloaded-feedback.json
```

The receiver lists `sample-hero` / `sample-v1` under `eligible` and `sample-waypoint` / `waypoint-v1` under `observations`. For these unchanged files, `problems` is empty and `writtenBack` is false. The JSON retains the reviewer's note. If the hero image changes under the frozen manifest, the old hero decision fails preflight. The marker observation remains usable while its own media, the shared ledger and the manifest still match.

Run the adapter explicitly when preparing a delivery. Each candidate's `source.path` points to `ledger.json` from the project root. Its `source.sha256` identifies that ledger and the candidate's `sha256` identifies its image. The prepare step rebases media URLs for the entry directory. To refresh an existing entry, regenerate `manifest.json` and run prepare again, or run `python adapter.py --out deliveries/entries/review/review-manifest.json`. Preflight checks the format and agreement of the two exported review digest fields, the frozen manifest, the original source hash and the actual media bytes. Use the original project source and its version checks to save authorized feedback, then read back the result. See [review entry maintenance](../../../shared/delivery.md#review-entry-maintenance).
