# Contributing evidence

Keep this repository scoped to the linked video's subjects. Use short catalogue entries and focused report pages; do not embed autoplaying GIF galleries in the main README.

For a new or corrected observation, provide the scene, workflow path, input hashes, model filenames and hashes, node versions, seed, resolution, frame count, fps, control strengths, elapsed-time definition and failure status. Distinguish measured facts, visual judgments and hypotheses.

Preserve archived workflow files. Put changed configurations in a new versioned path and describe the change. Do not silently fix an old graph and claim that it generated the old output.

Do not include credentials, machine addresses, internal logs or private reference images. Publish only reviewed, topic-relevant evidence. Keep unavailable data marked as unavailable.

Before committing:

```sh
python scripts/check_release.py
git diff --check
```
