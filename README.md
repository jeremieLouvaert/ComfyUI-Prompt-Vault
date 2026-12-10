# ComfyUI-Prompt-Vault

![ComfyUI-Prompt-Vault](assets/hero.jpg)

A photographic prompt arsenal for ComfyUI, built from real photographic knowledge rather than a text box or a wildcard roller.

Browse curated templates or build prompts from real camera gear, lighting setups, film stocks, and mood presets. Zero AI slop. Everything in here produces results indistinguishable from real photography.

## Nodes

| Node | Purpose |
|------|---------|
| **Prompt Vault - Browse** | Pick from 21 curated templates across 8 categories (prefixed by category), or supply a manual override in `edit_prompt`. |
| **Prompt Vault - Build** | Assemble prompts from 100+ photographic components: camera, lighting, film, mood, composition. |
| **Prompt Vault - Favorites** | Load, list, and manage your saved favorite prompts across sessions. |

## Component database

| Component | Count | Examples |
|-----------|-------|----------|
| **Camera + Lens** | 27 | Sony A7R V + 85mm GM, Hasselblad X2D + 80mm, Leica M11 + 35mm Summilux, ARRI Alexa 35 |
| **Lighting** | 24 | Rembrandt, butterfly, clamshell, split, golden hour, window light, neon practicals |
| **Film Stocks** | 18 | Portra 400, Ektar 100, Tri-X 400, CineStill 800T, Velvia 50, Classic Chrome |
| **Moods** | 15 | Editorial confidence, raw documentary, cinematic tension, intimate & quiet |
| **Quality Directives** | 7 | Ultra-realism (anti-AI), editorial print-ready, commercial product, documentary |
| **Compositions** | 10 | Rule of thirds, golden ratio, environmental portrait, negative space |

## Template categories

- Portrait (studio, film, dramatic, medium format, B&W, timeless)
- Fashion / Editorial (Vogue, location, backstage, film noir)
- Beauty Close-Up (macro skin detail)
- Product (hero shot, luxury, commercial)
- Food & Drink (commercial plating)
- Architecture (brutalist, interior natural light)
- Landscape (vast, stormy coastal)
- Street / Documentary (market, cinematic)

## Workflow

### Quick draw: browse → generate
Pick a template, edit if needed, connect to any generation node.

### Full pipeline: browse → build → Prompt Studio → generate
1. **Browse** picks a base template for inspiration
2. **Build** swaps the camera to Hasselblad, lighting to Rembrandt, film to Portra
3. **Prompt Studio** (from ComfyUI-Gemini-Direct) refines it with AI
4. **Gemini Direct** or **Higgsfield** generates the image

### Build from scratch
Describe your subject, select components, get a structured photographic prompt.

## Favorites

Star any prompt from Browse or Build. Favorites persist in `akurate/prompt_vault_favorites.json` inside your ComfyUI user directory (with automatic fallback from the legacy ComfyUI root path) and survive restarts.

## Installation

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/jeremieLouvaert/ComfyUI-Prompt-Vault.git
```

No dependencies, pure Python. Restart ComfyUI. Nodes appear under **AKURATE/Prompt Vault**.

## What's not in here

- Anime, cartoon, 3D render, pixel art prompts
- "Trending on ArtStation" / "unreal engine" modifiers
- Generic one-line prompts
- AI influencer templates
- Anything that produces results that look like AI

## License

MIT

## Author

Jeremie Louvaert ([github.com/jeremieLouvaert](https://github.com/jeremieLouvaert))
