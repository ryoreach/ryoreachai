"""Generative AI service for captions, keywords, titles and more."""

import random
from typing import Dict, Any, List, Optional
from Backend.utils.logger import get_logger

logger = get_logger(__name__)


CAPTION_TEMPLATES = {
    "sunset": [
        "Chasing golden hour magic. {emoji}",
        "Nature's paintbrush at work. {emoji}",
        "Another stunning sunset captured. {emoji}",
        "Golden hour never disappoints. {emoji}",
    ],
    "landscape": [
        "Mother nature at her finest. {emoji}",
        "Breathing in the great outdoors. {emoji}",
        "Lost in the beauty of nature. {emoji}",
        "There's no Wi-Fi in the wilderness, but you'll find a better connection. {emoji}",
    ],
    "portrait": [
        "Capturing moments, one frame at a time. {emoji}",
        "Portrait of {subject}. {emoji}",
        "Eyes that tell a story. {emoji}",
        "Expressions speak louder than words. {emoji}",
    ],
    "food": [
        "Good food, good mood. {emoji}",
        "Feast for the eyes and the soul. {emoji}",
        "Because we eat with our eyes first. {emoji}",
        "Culinary art at its finest. {emoji}",
    ],
    "travel": [
        "Wanderlust and city dust. {emoji}",
        "Collecting moments, not things. {emoji}",
        "Adventure awaits around every corner. {emoji}",
        "Travel far, travel wide, travel often. {emoji}",
    ],
    "wedding": [
        "Love is in the air. {emoji}",
        "Two hearts, one love. {emoji}",
        "Happily ever after starts here. {emoji}",
        "A celebration of love and commitment. {emoji}",
    ],
    "night": [
        "When the city lights come alive. {emoji}",
        "Night time is the right time. {emoji}",
        "Stars above, city below. {emoji}",
        "The world looks different after dark. {emoji}",
    ],
    "default": [
        "Captured. {emoji}",
        "Through the lens. {emoji}",
        "Frame by frame. {emoji}",
        "Photography is the story I fail to put into words. {emoji}",
    ],
}


KEYWORD_TEMPLATES = {
    "portrait": ["portrait", "photography", "person", "model", "expression", "natural light"],
    "landscape": ["landscape", "nature", "scenery", "outdoor", "wide angle", "travel"],
    "sunset": ["sunset", "golden hour", "dusk", "evening", "sky", "colors"],
    "sunrise": ["sunrise", "dawn", "morning light", "sunrays", "new day"],
    "beach": ["beach", "ocean", "sea", "sand", "waves", "coastal"],
    "mountain": ["mountain", "peak", "alpine", "hiking", "summit", "altitude"],
    "city": ["cityscape", "urban", "architecture", "skyline", "downtown"],
    "street": ["street photography", "urban", "candid", "city life", "alley"],
    "food": ["food", "culinary", "cuisine", "restaurant", "gourmet"],
    "animal": ["wildlife", "animal", "nature", "fauna", "wild"],
    "wedding": ["wedding", "bride", "groom", "marriage", "celebration", "love"],
    "sports": ["sports", "action", "athlete", "game", "competition", "motion"],
    "night": ["night photography", "long exposure", "stars", "city lights", "dark"],
    "product": ["product", "commercial", "still life", "studio", "advertising"],
}


class ContentGenerator:
    """Generates AI content for photos including captions, keywords, and more."""

    def __init__(self):
        self.model = None
        self._model_loaded = False
        self.emoji_map = {
            "sunset": "🌅", "landscape": "🏔️", "portrait": "👤",
            "food": "🍽️", "travel": "✈️", "wedding": "💍",
            "night": "🌃", "beach": "🏖️", "mountain": "⛰️",
            "city": "🏙️", "street": "🚶", "animal": "🐾",
            "sports": "⚽", "product": "📦", "flower": "🌸",
            "forest": "🌲", "waterfall": "💧", "snow": "❄️",
        }

    async def _load_model(self):
        """Load the generative text model."""
        if self._model_loaded:
            return
        try:
            from transformers import pipeline
            self.model = pipeline(
                "text-generation",
                model="gpt2",
                max_length=100,
                device=-1,
            )
            self._model_loaded = True
            logger.info("GPT-2 model loaded for content generation")
        except ImportError:
            logger.warning("Transformers not available, using template-based generation")
        except Exception as e:
            logger.warning("Model load failed: %s, using templates", e)

    async def generate(
        self,
        content_type: str,
        image_path: str,
        detected_scenes: Optional[List[str]] = None,
        detected_objects: Optional[List[Dict[str, Any]]] = None,
        style: Optional[str] = None,
        language: str = "en",
    ) -> Dict[str, Any]:
        """Generate content based on the specified type."""
        await self._load_model()

        scenes = detected_scenes or []
        objects = detected_objects or []

        primary_scene = self._get_primary_scene(scenes)
        subject = self._get_main_subject(objects)

        if content_type == "caption":
            return self._generate_caption(primary_scene, subject, style)
        elif content_type == "keywords":
            return self._generate_keywords(primary_scene, subject, objects, scenes)
        elif content_type == "title":
            return self._generate_title(primary_scene, subject)
        elif content_type == "instagram_caption":
            return self._generate_instagram_caption(primary_scene, subject)
        elif content_type == "seo_metadata":
            return self._generate_seo_metadata(primary_scene, subject, scenes)
        elif content_type == "alt_text":
            return self._generate_alt_text(primary_scene, subject, objects)
        elif content_type == "hashtags":
            return self._generate_hashtags(primary_scene, scenes, objects)
        elif content_type == "client_description":
            return self._generate_client_description(primary_scene, subject)
        else:
            return {"content": "", "alternatives": []}

    def _get_primary_scene(self, scenes: List) -> str:
        """Get the primary scene from detected scenes."""
        if not scenes:
            return "default"
        if isinstance(scenes[0], dict):
            return scenes[0].get("scene", "default")
        return scenes[0] if isinstance(scenes[0], str) else "default"

    def _get_main_subject(self, objects: List[Dict[str, Any]]) -> str:
        """Get the main subject from detected objects."""
        if not objects:
            return "the scene"
        if isinstance(objects, list) and len(objects) > 0:
            if isinstance(objects[0], dict):
                return objects[0].get("class", "subject")
            return str(objects[0])
        return "subject"

    def _generate_caption(
        self, scene: str, subject: str, style: Optional[str] = None
    ) -> Dict[str, Any]:
        """Generate a caption for the photo."""
        templates = CAPTION_TEMPLATES.get(scene, CAPTION_TEMPLATES["default"])
        emoji = self.emoji_map.get(scene, "📸")

        main_caption = random.choice(templates).format(
            emoji=emoji, subject=subject
        )

        alternatives = []
        for _ in range(2):
            alt = random.choice(templates).format(emoji=emoji, subject=subject)
            if alt != main_caption:
                alternatives.append(alt)

        return {
            "content": main_caption,
            "alternatives": alternatives[:3],
        }

    def _generate_keywords(
        self, scene: str, subject: str,
        objects: List[Dict[str, Any]], scenes: List
    ) -> Dict[str, Any]:
        """Generate keywords for the photo."""
        keywords = list(KEYWORD_TEMPLATES.get(scene, ["photography"]))

        if objects:
            for obj in objects[:5]:
                if isinstance(obj, dict):
                    obj_class = obj.get("class", "")
                    if obj_class and obj_class not in keywords:
                        keywords.append(obj_class.replace(" ", "_"))

        if scenes:
            for s in scenes[:3]:
                if isinstance(s, dict):
                    scene_name = s.get("scene", "")
                else:
                    scene_name = str(s)
                if scene_name and scene_name not in keywords:
                    keywords.append(scene_name.replace(" ", "_"))

        if "photography" not in keywords:
            keywords.insert(0, "photography")

        return {
            "content": ", ".join(keywords[:15]),
            "alternatives": [", ".join(keywords[:10]), ", ".join(keywords[5:15])],
        }

    def _generate_title(self, scene: str, subject: str) -> Dict[str, Any]:
        """Generate a title for the photo."""
        titles = {
            "sunset": ["Sunset Serenity", "Golden Hour Glory", "Dusk's Embrace"],
            "landscape": ["Nature's Majesty", "Wide Open Wonders", "Earth's Beauty"],
            "portrait": ["Soulful Gaze", "Portrait of Grace", "Expressive Moments"],
            "wedding": ["Eternal Love", "Happily Ever After", "Tied by Love"],
            "food": ["Culinary Delight", "Gastronomic Art", "Flavors Captured"],
            "night": ["Night Lights", "City After Dark", "Stellar Nights"],
            "travel": ["Wanderlust Dreams", "Journey Captured", "Travel Tales"],
        }

        scene_titles = titles.get(scene, ["Captured Moment", "Through the Lens", "Photographic Art"])
        main_title = random.choice(scene_titles)
        alternatives = [t for t in scene_titles if t != main_title]

        return {"content": main_title, "alternatives": alternatives[:2]}

    def _generate_instagram_caption(self, scene: str, subject: str) -> Dict[str, Any]:
        """Generate an Instagram-friendly caption."""
        caption = self._generate_caption(scene, subject)
        emoji = self.emoji_map.get(scene, "📸")

        hashtag_section = self._generate_hashtags(scene, [], [])
        full_caption = f"{caption['content']}\n\n{hashtag_section['content']}"

        return {"content": full_caption, "alternatives": caption.get("alternatives", [])}

    def _generate_seo_metadata(
        self, scene: str, subject: str, scenes: List
    ) -> Dict[str, Any]:
        """Generate SEO metadata for the photo."""
        title = self._generate_title(scene, subject)
        keywords = self._generate_keywords(scene, subject, [], scenes)
        caption = self._generate_caption(scene, subject)

        metadata = {
            "title": title["content"],
            "description": caption["content"],
            "keywords": keywords["content"],
            "alt_text": f"A {scene} photograph of {subject}",
        }

        return {"content": str(metadata), "alternatives": []}

    def _generate_alt_text(
        self, scene: str, subject: str, objects: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Generate alt text for accessibility."""
        objects_list = []
        if objects:
            for obj in objects[:3]:
                if isinstance(obj, dict):
                    objects_list.append(obj.get("class", "object"))
                else:
                    objects_list.append(str(obj))

        alt_text = f"A {scene} photograph"
        if objects_list:
            alt_text += f" featuring {', '.join(objects_list)}"
        alt_text += "."

        return {"content": alt_text, "alternatives": [f"Photo of {subject}", f"{scene} scene"]}

    def _generate_hashtags(
        self, scene: str, scenes: List, objects: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Generate relevant hashtags."""
        primary_tags = ["photography", scene, "photo_of_the_day"]
        secondary_tags = ["instagood", "photooftheday", "capture"]

        if objects:
            for obj in objects[:3]:
                if isinstance(obj, dict):
                    obj_class = obj.get("class", "")
                    if obj_class:
                        secondary_tags.append(obj_class.replace(" ", ""))

        if scenes:
            for s in scenes[:2]:
                if isinstance(s, dict):
                    scene_name = s.get("scene", "")
                else:
                    scene_name = str(s)
                if scene_name:
                    primary_tags.append(scene_name.replace(" ", ""))

        all_hashtags = [f"#{tag}" for tag in primary_tags + secondary_tags]
        hashtag_str = " ".join(all_hashtags[:15])

        return {"content": hashtag_str, "alternatives": [" ".join(all_hashtags[:10])]}

    def _generate_client_description(
        self, scene: str, subject: str
    ) -> Dict[str, Any]:
        """Generate a professional client-facing description."""
        descriptions = {
            "portrait": "A professionally captured portrait emphasizing natural features and expression.",
            "landscape": "A stunning landscape photograph showcasing the natural beauty of the scene.",
            "wedding": "An elegant wedding photograph capturing the love and joy of the special day.",
            "product": "A clean, professional product photograph suitable for commercial use.",
            "food": "An appetizing food photograph styled and lit for maximum visual appeal.",
            "real_estate": "A professional real estate photograph highlighting the property's best features.",
        }

        desc = descriptions.get(
            scene,
            f"A high-quality {scene} photograph suitable for professional use."
        )

        return {"content": desc, "alternatives": [desc]}
