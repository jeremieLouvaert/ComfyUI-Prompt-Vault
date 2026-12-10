"""
ComfyUI Prompt Vault - Photographic prompt arsenal for high-end image generation.

Three nodes:
  - Prompt Vault Browse: Filter, pick, and edit from curated template library
  - Prompt Vault Build: Assemble prompts from photographic components (camera, lighting, film, mood)
  - Prompt Vault Favorites: Load, list, and manage saved favorite prompts across sessions
"""

import hashlib
import json
import os
import tempfile

try:
    import folder_paths
except ImportError:
    folder_paths = None

from .vault_data import (
    CAMERAS, LIGHTING, FILM_STOCKS, MOODS,
    QUALITY_DIRECTIVES, COMPOSITIONS, CATEGORIES, TEMPLATES,
)

CATEGORY = "AKURATE/Prompt Vault"

# ---------------------------------------------------------------------------
# FAVORITES PERSISTENCE
# ---------------------------------------------------------------------------


def _favorites_path():
    if folder_paths and hasattr(folder_paths, "get_user_directory"):
        return os.path.join(
            folder_paths.get_user_directory(),
            "akurate",
            "prompt_vault_favorites.json",
        )
    if folder_paths and hasattr(folder_paths, "get_output_directory"):
        root = os.path.dirname(folder_paths.get_output_directory())
        return os.path.join(root, "prompt_vault_favorites.json")
    return os.path.join(os.path.dirname(__file__), "prompt_vault_favorites.json")


def _legacy_favorites_path():
    if folder_paths and hasattr(folder_paths, "get_output_directory"):
        root = os.path.dirname(folder_paths.get_output_directory())
        return os.path.join(root, "prompt_vault_favorites.json")
    return None


def _write_favorites_atomic(path, favorites):
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=parent,
            prefix=".prompt_vault_favorites.",
            suffix=".tmp",
            delete=False,
        ) as tmp_file:
            tmp_path = tmp_file.name
            json.dump(favorites, tmp_file, indent=2, ensure_ascii=False)
            tmp_file.flush()
        os.replace(tmp_path, path)
    except Exception:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
        raise


def _read_favorites_file(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        return []
    return [
        item for item in data
        if isinstance(item, dict) and isinstance(item.get("prompt"), str)
    ]


def _load_favorites():
    primary = _favorites_path()
    if os.path.exists(primary):
        try:
            return _read_favorites_file(primary)
        except Exception:
            return []

    legacy = _legacy_favorites_path()
    if legacy and legacy != primary and os.path.exists(legacy):
        try:
            favorites = _read_favorites_file(legacy)
        except Exception:
            return []
        try:
            _write_favorites_atomic(primary, favorites)
        except Exception:
            pass
        return favorites

    return []


def _favorites_fingerprint():
    candidates = [_favorites_path()]
    legacy = _legacy_favorites_path()
    if legacy and legacy not in candidates:
        candidates.append(legacy)

    for path in candidates:
        if os.path.exists(path):
            try:
                st = os.stat(path)
                raw = f"{path}:{st.st_mtime_ns}:{st.st_size}"
                return hashlib.sha256(raw.encode("utf-8")).hexdigest()
            except OSError:
                continue
    return "empty"


def _save_favorite(prompt_text, source="custom"):
    favorites = _load_favorites()
    entry = {
        "id": hashlib.sha256(prompt_text.encode("utf-8")).hexdigest()[:12],
        "prompt": prompt_text,
        "source": source,
    }
    # Deduplicate
    if not any(f.get("id") == entry["id"] for f in favorites):
        favorites.append(entry)
        try:
            _write_favorites_atomic(_favorites_path(), favorites)
            print(f"[Prompt Vault] Saved to favorites ({len(favorites)} total)")
        except Exception as e:
            print(f"[Prompt Vault] Failed to save favorite: {e}")


# ---------------------------------------------------------------------------
# NODE: Prompt Vault Browse
# ---------------------------------------------------------------------------

class PromptVaultBrowse:
    """Browse, filter, and edit prompts from the curated template library."""

    @classmethod
    def INPUT_TYPES(cls):
        # Build template list per category
        all_names = ["-- select a template --"]
        for t in TEMPLATES:
            all_names.append(f"[{t['category']}] {t['name']}")

        categories_with_all = ["all"] + CATEGORIES

        return {
            "required": {
                "category_filter": (categories_with_all, {
                    "default": "all",
                    "tooltip": "Scopes category metadata in prompt_dna and error hints. The template dropdown lists all templates prefixed with [category].",
                }),
                "template": (all_names, {
                    "default": all_names[0],
                    "tooltip": "Pick a curated template (prefixed with [category]). Overridden if edit_prompt is non-empty.",
                }),
                "edit_prompt": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "placeholder": "Optional custom prompt override. Leave empty to output the selected template.",
                    "tooltip": "Optional manual override. Leave empty to use the selected template; enter text here to replace it.",
                }),
            },
            "optional": {
                "save_to_favorites": ("BOOLEAN", {"default": False}),
                "append_text": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "placeholder": "Additional text appended to the prompt...",
                }),
            }
        }

    RETURN_TYPES = ("STRING", "STRING",)
    RETURN_NAMES = ("prompt", "prompt_dna",)
    FUNCTION = "browse"
    CATEGORY = CATEGORY

    def browse(self, category_filter, template, edit_prompt,
               save_to_favorites=False, append_text=""):

        # If edit_prompt is provided it overrides the template; otherwise load the selected template
        edited_text = (edit_prompt or "").strip()
        final_prompt = edited_text

        if not final_prompt and template != "-- select a template --":
            # Find the template
            for t in TEMPLATES:
                display = f"[{t['category']}] {t['name']}"
                if display == template:
                    final_prompt = t["prompt"]
                    break

        if not final_prompt:
            available = TEMPLATES if category_filter == "all" else [
                t for t in TEMPLATES if t["category"] == category_filter
            ]
            raise ValueError(
                f"[Prompt Vault Browse] No template selected and edit_prompt is empty "
                f"({len(available)} template(s) available in '{category_filter}'). "
                f"Select a template or enter a custom prompt in edit_prompt."
            )

        # Append extra text
        extra = (append_text or "").strip()
        if extra:
            final_prompt = final_prompt + " " + extra

        # Save to favorites
        if save_to_favorites:
            _save_favorite(final_prompt, source="browse")

        # Build DNA
        dna = {
            "source": "browse",
            "template": template,
            "category_filter": category_filter,
            "edited": edited_text != "",
            "char_count": len(final_prompt),
        }

        print(f"[Prompt Vault] Browse output: {final_prompt[:80]}...")
        return (final_prompt, json.dumps(dna, indent=2),)


# ---------------------------------------------------------------------------
# NODE: Prompt Vault Build
# ---------------------------------------------------------------------------

class PromptVaultBuild:
    """Assemble prompts from photographic components."""

    @classmethod
    def INPUT_TYPES(cls):
        camera_list = ["none"] + list(CAMERAS.keys())
        lighting_list = ["none"] + list(LIGHTING.keys())
        film_list = ["none"] + list(FILM_STOCKS.keys())
        mood_list = ["none"] + list(MOODS.keys())
        quality_list = ["none"] + list(QUALITY_DIRECTIVES.keys())
        composition_list = ["none"] + list(COMPOSITIONS.keys())

        return {
            "required": {
                "subject": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "placeholder": "Describe your subject and scene...",
                }),
                "camera_lens": (camera_list, {"default": camera_list[0]}),
                "lighting": (lighting_list, {"default": lighting_list[0]}),
                "film_stock": (film_list, {"default": film_list[0]}),
                "mood": (mood_list, {"default": mood_list[0]}),
                "quality_directive": (quality_list, {"default": "Ultra-realism (anti-AI)"}),
                "composition": (composition_list, {"default": composition_list[0]}),
            },
            "optional": {
                "extra_details": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "placeholder": "Additional specific details...",
                }),
                "save_to_favorites": ("BOOLEAN", {"default": False}),
            }
        }

    RETURN_TYPES = ("STRING", "STRING",)
    RETURN_NAMES = ("prompt", "prompt_dna",)
    FUNCTION = "build"
    CATEGORY = CATEGORY

    def build(self, subject, camera_lens, lighting, film_stock, mood,
              quality_directive, composition, extra_details="", save_to_favorites=False):

        clean_subject = (subject or "").strip()
        if not clean_subject:
            raise ValueError("[Prompt Vault Build] Subject description is required.")

        # Assemble the prompt from components
        parts = [clean_subject]

        components_used = {"subject": clean_subject}

        if camera_lens != "none":
            val = CAMERAS.get(camera_lens, "")
            if val:
                parts.append(val)
                components_used["camera_lens"] = camera_lens

        if lighting != "none":
            val = LIGHTING.get(lighting, "")
            if val:
                parts.append(val)
                components_used["lighting"] = lighting

        if film_stock != "none":
            val = FILM_STOCKS.get(film_stock, "")
            if val:
                parts.append(val)
                components_used["film_stock"] = film_stock

        if mood != "none":
            val = MOODS.get(mood, "")
            if val:
                parts.append(val)
                components_used["mood"] = mood

        if composition != "none":
            val = COMPOSITIONS.get(composition, "")
            if val:
                parts.append(val)
                components_used["composition"] = composition

        if quality_directive != "none":
            val = QUALITY_DIRECTIVES.get(quality_directive, "")
            if val:
                parts.append(val)
                components_used["quality_directive"] = quality_directive

        clean_extra = (extra_details or "").strip()
        if clean_extra:
            parts.append(clean_extra)
            components_used["extra_details"] = clean_extra

        cleaned_parts = [p.strip().rstrip(".") for p in parts if p and p.strip().rstrip(".")]
        final_prompt = ". ".join(cleaned_parts)

        # Save to favorites
        if save_to_favorites:
            _save_favorite(final_prompt, source="build")

        # Build DNA - full recipe for reproducibility
        dna = {
            "source": "build",
            "components": components_used,
            "component_count": len(components_used),
            "char_count": len(final_prompt),
        }

        print(f"[Prompt Vault] Built prompt from {len(components_used)} components ({len(final_prompt)} chars)")
        return (final_prompt, json.dumps(dna, indent=2),)


# ---------------------------------------------------------------------------
# NODE: Prompt Vault Favorites
# ---------------------------------------------------------------------------

class PromptVaultFavorites:
    """Load and manage saved favorite prompts."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "action": (["list", "load_latest", "clear_all"], {"default": "list"}),
            },
            "optional": {
                "favorite_index": ("INT", {
                    "default": 0, "min": 0, "max": 999,
                    "tooltip": "Index of the favorite to load (0 = most recent)",
                }),
            }
        }

    RETURN_TYPES = ("STRING", "STRING",)
    RETURN_NAMES = ("prompt", "info",)
    FUNCTION = "manage"
    CATEGORY = CATEGORY

    @classmethod
    def IS_CHANGED(cls, action, favorite_index=0):
        if action == "clear_all":
            return float("NaN")
        return _favorites_fingerprint()

    def manage(self, action, favorite_index=0):
        favorites = _load_favorites()

        if action == "clear_all":
            try:
                paths = [_favorites_path()]
                legacy = _legacy_favorites_path()
                if legacy and legacy not in paths:
                    paths.append(legacy)
                for path in paths:
                    if os.path.exists(path):
                        os.remove(path)
                return ("Favorites cleared.", f"Deleted {len(favorites)} favorites.")
            except Exception as e:
                return ("", f"Error: {e}")

        if not favorites:
            return ("No favorites saved yet.", "Use 'save_to_favorites' on Browse or Build nodes.")

        if action == "list":
            lines = [f"=== Prompt Vault Favorites ({len(favorites)}) ===", ""]
            for i, fav in enumerate(reversed(favorites)):
                lines.append(f"[{i}] ({fav.get('source', '?')}) {fav['prompt'][:100]}...")
            return ("\n".join(lines), f"{len(favorites)} favorites stored")

        if action == "load_latest":
            idx = max(0, min(int(favorite_index), len(favorites) - 1))
            fav = list(reversed(favorites))[idx]
            return (fav["prompt"], f"Loaded favorite #{idx} ({fav.get('source', '?')})")

        return ("", "Unknown action")


# ---------------------------------------------------------------------------
# MAPPINGS
# ---------------------------------------------------------------------------

NODE_CLASS_MAPPINGS = {
    "PromptVaultBrowse": PromptVaultBrowse,
    "PromptVaultBuild": PromptVaultBuild,
    "PromptVaultFavorites": PromptVaultFavorites,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "PromptVaultBrowse": "Prompt Vault - Browse",
    "PromptVaultBuild": "Prompt Vault - Build",
    "PromptVaultFavorites": "Prompt Vault - Favorites",
}
