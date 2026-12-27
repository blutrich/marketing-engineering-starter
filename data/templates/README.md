# Templates

The campaign engine copies these for you:

```sh
python3 scripts/campaign.py new my-campaign --channel email
```

| Template | Becomes | Filled by |
|---|---|---|
| [Source register](source-register.md) | `sources.md` | The lead |
| [Campaign brief](campaign-brief.md) | `brief.md` | The lead |
| [Content draft](content-draft.md) | `draft.md` | The writer |
| [Review](review.md) | `review-facts.md`, `review-voice.md`, `review-completeness.md` | Each reviewer |
| [Lesson](lesson.md) | An optional note before you add to `memory/` | You and the lead |

Every `{{MARKER}}` needs an answer. `unknown` and `none` are valid answers. An invented one is not.
