# Vendored third-party Claude Code skills

These skills are copied verbatim from open-source repositories so that every
Claude Code session on this repository loads them automatically. Do not edit
them in place; to update one, re-copy it from upstream and bump the commit below.
Shalav-specific rules live in the repository root `CLAUDE.md`, not here.

| Directory | Skill name (frontmatter) | Upstream | Commit | License |
| --- | --- | --- | --- | --- |
| `manimce-best-practices/` | `manimce-best-practices` | https://github.com/adithya-s-k/manim_skill (`skills/manimce-best-practices`) | `cef045011722d285692e3381d12d4d637da56e18` | MIT, © 2026 Adithya S Kolavi (`LICENSE.txt`) |
| `manim-composer/` | `manim-composer` | https://github.com/adithya-s-k/manim_skill (`skills/manim-composer`) | `cef045011722d285692e3381d12d4d637da56e18` | MIT, © 2026 Adithya S Kolavi (`LICENSE`) |
| `3brown1blue/` | `manim` | https://github.com/AmitSubhash/3brown1blue (`src/three_b1b/skill`) | `fd9bf9c69ac33519acc00dc7faa21bd14b241e54` | MIT, © 2026 Amit T Subhash (`LICENSE`) |
| `manim-video/` | `manim-video` | https://github.com/Z43L/zeus-agent (`skills/creative/manim-video`) | `22c14f3273c8013eafc423216added0fb4d07b13` | MIT, © 2025 Nous Research (`LICENSE`) |

Not vendored: `manimgl-best-practices` from `adithya-s-k/manim_skill`, because
Shalav standardizes on Manim Community Edition (ManimCE), not ManimGL.

Equivalent install commands (for reference; this repository uses the vendored copies):

```bash
npx skills add adithya-s-k/manim_skill
npx skills add https://github.com/Z43L/zeus-agent --skill manim-video-z43l
# 3brown1blue: copy src/three_b1b/skill into .claude/skills/
```
