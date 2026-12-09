# 12 - I Put Myself in the Avengers: Doomsday Trailer

Companion to [I Put Myself in the Avengers: Doomsday Trailer](https://www.youtube.com/watch?v=U85xhNotCe8).

Thor is replaced with me and Steve Rogers with Hasan in selected shots of the Doomsday trailer. Framing, costumes and the original trailer audio stay as they are; only the people change.

## Workflow

[`workflows/H3_Character_Swap_MDMZ_v1.json`](workflows/H3_Character_Swap_MDMZ_v1.json) is the ComfyUI graph used for every recast shot: MiniMax H3 character swap with a SAM3 target mask. Open it in ComfyUI and change only the green nodes (source clip, SAM3 target, character image, prompt). The notes inside the graph explain each one.

The graph was made by **MDMZ**. All credit for it goes to him; this is the copy we ran. For his walkthrough and the latest version, go to the source:

- Walkthrough: https://www.youtube.com/watch?v=r4P3hpoA1Is
- Workflow and written guide: https://www.patreon.com/MDMZ/posts/h3-character-172119619

## How we used it

- One full-body reference image per person. Source costumes were kept (Thor's armour and axe, Steve's jacket), so the reference only has to carry the face and hair.
- SAM3 target picks one person per pass. Two-person shots were done in two passes, the second pass using the first result as its source.
- Speaking shots: the source audio goes into the graph with `fully_copy` and the spoken line is written into the prompt, so the mouth follows the original performance.
- Silent shots: `reference` audio, and the prompt says the person does not speak and keeps the mouth closed. Writing "speaks softly" in a silent shot made the character mouth words.
- Shots ran one after another, never two at once, on an RTX 5070 Ti 16 GB.

## Problems we hit

- **Short lightning cuts:** H3 ignored heavy glare and blur in very short shots and returned clean, bright frames, sometimes with an extra weapon. Describing the glare and the flash in the prompt fixed most of them.
- **Cutting the source clip:** with MKV sources, seeking to `frame / fps` started one frame late. Seeking to `(frame - 0.5) / fps` lands on the right frame.
- **Shot ends:** when the padding frames at the end of a clip came from the next shot, the model sometimes cut to it a few frames early. We held the last good frame in the edit instead.
- **Tiny figures:** small silhouettes and hand-only inserts were left original.

Source trailer footage and the reference photos of people are not included.
