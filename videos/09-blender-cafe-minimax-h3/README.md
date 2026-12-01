# 09 - A Blender Cafe Into a Real Shot With MiniMax H3

Companion to [I Turned a Blender Cafe Into a Real Shot With MiniMax H3](https://www.youtube.com/watch?v=xqRHKUBqsD8).

A 32 s two-person dialogue at a cafe on Poznan's Old Market Square: Blender (Cycles, golden hour) location, FLUX 3 Image Klein characters, MiniMax H3 with **Motion Context V2** for one continuous take.

The graphs are not ours:
- **Motion Context V2 - H3 Infinite Long Take** is a free pack by Prompt Mastery: https://www.youtube.com/@PromptMastery (link in the video "Best MiniMax H3 Long Video Latent Context Workflow").
- **FLUX 3 Image Klein** text-to-image and image-edit graphs are the official ComfyUI templates (Templates -> Image -> FLUX 3 Klein).

Our settings on an RTX 5070 Ti 16 GB:
- 4 segments x 8 s, 1184x672, 24 fps (about 78 min total)
- 4 references: two character faces, the Blender plate, and one real photo of the town hall
- single mode, 8 steps, turbo step600 EMA + MiniMax H3 People LoRA

Lesson from the video: one real photo of the building fixed the grey-block town hall that the Blender plate alone produced (photo: Igor123121, CC BY 4.0, Wikimedia Commons).

Our chaining/runner script is not published yet.
