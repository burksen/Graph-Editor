# Learn Mode steps

A lesson item is a slideshow. Each step is one move: the sentence being read, and the graph objects that sentence is about, come from the same list of spans.

## Span

```json
{
  "source": "statement",
  "start": 0,
  "end": 42,
  "role": "context",
  "group": "yellow",
  "vertices": ["u", "v"],
  "edges": ["uv"]
}
```

`source` is `statement` or `proof`. `start` and `end` are a half-open range in that text. Proof ranges are in the proof body, without a leading "Proof." label. The player adds its own label when it draws the box.

`role` is `context` or `focus`.

- **context** is the sentence being read. The player walks a yellow cursor through it, one word at a time, at the same pace on every slide.
- **focus** is a phrase that names something on the graph ("vertex w", "a u, v-path", "the edge"). Nothing is colored at the start of the step. When the cursor enters the phrase, the phrase and the objects it names take that object's color, and they keep it for the rest of the step. A path or a cycle is drawn as its edges. The endpoints stay plain unless a phrase names them as vertices.

Every step has one context span that covers the sentence. A focus span lies inside that sentence. A step may have several focus spans. A span always names at least one vertex or edge that is on the board at the end of the step.

The colors are the text chip and the graph stroke:

- vertex, or a set of vertices: `#2A62D0`
- edge, path, walk, trail, cycle: `#0E7A32`
- tree or forest: `#5A7800`
- matching: `#8450DC`
- face: `#C25404`
- cut, bond, or bridge: `#D02040`
- component: `#C21878`
- flow: `#00809A`

Highlights do not carry over. The next step starts uncolored. Rewind and the previous step drop whatever the cursor has not reached. Zoom and pan keep the colors that are already showing. Pause holds them. Leaving the lesson clears them. Quiz mode does not use this cursor.

## Color groups

The stored group keeps one object in one group for as long as it stays in the picture. The player does not paint that group. The colors above come from the words in the focus phrase.

`highlight_edges`, `highlight_vertices`, and `clear_highlight` are not used on a step that has spans. Painting them as well would let the picture drift away from the words.

## Picture steps

A step may set `"picture"` to an earlier step index and leave `canvas_actions` empty. The board shown is the board after that earlier step, with this step's spans painted on it. Proof sentences that look back at an earlier frame use this. The referred step is a drawn step (it has no `picture` of its own).

## Older files

A step may still use `highlight_ranges` instead of `spans`. One script does not mix the two. The player paints a span script as one slide per step.
