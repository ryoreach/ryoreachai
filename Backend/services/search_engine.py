"""Natural language search engine for photo discovery."""

import re
from typing import Dict, Any, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_, cast, String

from Backend.database.models import Photo
from Backend.schemas.photo import PhotoResponse
from Backend.utils.logger import get_logger

logger = get_logger(__name__)


class SearchEngine:
    """Engine for natural language search across photo collections."""

    SCENE_KEYWORDS = {
        "sunset": ["sunset", "dusk", "twilight", "evening"],
        "sunrise": ["sunrise", "dawn", "morning"],
        "beach": ["beach", "sand", "coast", "shore", "ocean", "sea", "waves"],
        "mountain": ["mountain", "hill", "peak", "alpine", "summit"],
        "city": ["city", "urban", "downtown", "skyline"],
        "street": ["street", "road", "alley", "sidewalk"],
        "portrait": ["portrait", "person", "people", "face", "headshot"],
        "landscape": ["landscape", "scenery", "vista", "panorama"],
        "night": ["night", "dark", "nocturnal"],
        "food": ["food", "meal", "dish", "cuisine", "restaurant"],
        "animal": ["animal", "wildlife", "bird", "pet", "dog", "cat"],
        "flower": ["flower", "bloom", "blossom", "garden", "floral"],
        "waterfall": ["waterfall", "cascade"],
        "forest": ["forest", "woods", "jungle", "trees"],
        "snow": ["snow", "winter", "snowy", "frost"],
        "rain": ["rain", "rainy", "storm", "rainbow"],
        "building": ["building", "architecture", "house", "structure"],
        "car": ["car", "vehicle", "automotive", "truck"],
        "product": ["product", "commercial", "advertisement"],
        "wedding": ["wedding", "bride", "groom", "marriage"],
        "sports": ["sports", "game", "match", "athlete", "action"],
        "party": ["party", "celebration", "event", "festival"],
    }

    RATING_KEYWORDS = {
        "best": 5, "amazing": 5, "excellent": 5, "top": 5,
        "great": 4, "good": 3, "decent": 2, "okay": 1,
    }

    async def search(
        self, query: str, user_id: str,
        page: int = 1, page_size: int = 50
    ) -> Dict[str, Any]:
        """Perform a natural language search."""
        from Backend.database.session import get_session_factory

        parsed = await self.parse_natural_query(query)

        factory = get_session_factory()
        async with factory() as session:
            db_query = select(Photo).where(Photo.user_id == user_id)

            conditions = []

            if parsed.get("scenes"):
                for scene in parsed["scenes"]:
                    conditions.append(
                        cast(Photo.detected_scenes, String).ilike(f"%{scene}%")
                    )

            if parsed.get("keywords"):
                for keyword in parsed["keywords"]:
                    kw = f"%{keyword}%"
                    conditions.append(
                        or_(
                            Photo.caption.ilike(kw),
                            Photo.title.ilike(kw),
                            cast(Photo.keywords, String).ilike(kw),
                            Photo.filename.ilike(kw),
                        )
                    )

            if parsed.get("min_rating") is not None:
                conditions.append(Photo.rating >= parsed["min_rating"])

            if parsed.get("is_flagged"):
                conditions.append(Photo.is_flagged == True)

            if parsed.get("is_rejected") is not None:
                if parsed["is_rejected"]:
                    conditions.append(Photo.is_rejected == True)
                else:
                    conditions.append(Photo.is_rejected == False)

            if parsed.get("has_people"):
                conditions.append(
                    cast(Photo.detected_objects, String).contains("person")
                )

            if conditions:
                db_query = db_query.where(or_(*conditions))

            count_query = select(__import__("sqlalchemy").func.count()).select_from(
                db_query.subquery()
            )
            total_result = await session.execute(count_query)
            total = total_result.scalar() or 0

            db_query = db_query.order_by(Photo.created_at.desc())
            db_query = db_query.offset((page - 1) * page_size).limit(page_size)
            result = await session.execute(db_query)
            photos = result.scalars().all()

            return {
                "results": [PhotoResponse.model_validate(p) for p in photos],
                "total": total,
                "page": page,
                "page_size": page_size,
                "parsed_query": parsed,
            }

    async def parse_natural_query(self, query: str) -> Dict[str, Any]:
        """Parse a natural language query into search parameters."""
        query_lower = query.lower().strip()
        parsed = {
            "original": query,
            "scenes": [],
            "keywords": [],
            "min_rating": None,
            "is_flagged": None,
            "is_rejected": False,
            "has_people": None,
            "time_of_day": None,
            "location": None,
            "people": None,
        }

        for scene, keywords in self.SCENE_KEYWORDS.items():
            for keyword in keywords:
                if keyword in query_lower:
                    if scene not in parsed["scenes"]:
                        parsed["scenes"].append(scene)
                    break

        if "show me" in query_lower:
            query_lower = query_lower.replace("show me", "").strip()

        if "photos" in query_lower:
            query_lower = query_lower.replace("photos", "").strip()
        if "pictures" in query_lower:
            query_lower = query_lower.replace("pictures", "").strip()
        if "images" in query_lower:
            query_lower = query_lower.replace("images", "").strip()
        if "taken" in query_lower:
            query_lower = query_lower.replace("taken", "").strip()
        if re.search(r'\bin\b', query_lower):
            match = re.search(r'\bin\b', query_lower)
            if match:
                parsed["location"] = query_lower[match.end():].strip()
                query_lower = query_lower[:match.start()].strip()
        if re.search(r'\bat\b', query_lower):
            match = re.search(r'\bat\b', query_lower)
            if match and not parsed["location"]:
                parsed["location"] = query_lower[match.end():].strip()
                query_lower = query_lower[:match.start()].strip()

        for rating_word, rating_value in self.RATING_KEYWORDS.items():
            if re.search(r'\b' + re.escape(rating_word) + r'\b', query_lower):
                parsed["min_rating"] = rating_value
                break

        if "flagged" in query_lower or "good" in query_lower:
            parsed["is_flagged"] = True
        if "rejected" in query_lower or "bad" in query_lower:
            parsed["is_rejected"] = True

        if re.search(r'\b(people|person|portrait)\b', query_lower):
            parsed["has_people"] = True
            if re.search(r'\b(two|couple)\b', query_lower):
                parsed["people"] = "couple"
            elif re.search(r'\b(single|one)\b', query_lower):
                parsed["people"] = "single"
            else:
                parsed["people"] = "multiple"

        if "sunset" in query_lower or "dusk" in query_lower:
            parsed["time_of_day"] = "sunset"
        elif "sunrise" in query_lower or "dawn" in query_lower:
            parsed["time_of_day"] = "sunrise"
        elif "night" in query_lower or "evening" in query_lower:
            parsed["time_of_day"] = "night"
        elif "morning" in query_lower:
            parsed["time_of_day"] = "morning"

        remaining = query_lower.strip()
        if remaining and not parsed["scenes"] and not parsed["location"]:
            for word in remaining.split():
                if len(word) > 2 and word not in [
                    "show", "me", "all", "the", "with", "and", "that",
                    "were", "was", "from", "this", "have",
                ]:
                    parsed["keywords"].append(word)

        return parsed

    async def get_suggestions(self, partial: str, user_id: str) -> List[str]:
        """Get search suggestions based on partial input."""
        suggestions = []
        partial_lower = partial.lower()

        for scene, keywords in self.SCENE_KEYWORDS.items():
            for keyword in keywords:
                if keyword.startswith(partial_lower):
                    suggestions.append(f"Show me all {keyword} photos")

        if "good" in partial_lower:
            suggestions.append("Show me all good photos")
        if "best" in partial_lower:
            suggestions.append("Show me all best photos")
        if "people" in partial_lower or "person" in partial_lower:
            suggestions.append("Show me photos with people")
        if "show" in partial_lower:
            suggestions.extend([
                "Show me all sunset photos",
                "Show me all portrait photos",
                "Show me all landscape photos",
                "Show me photos taken in ",
            ])

        return suggestions[:8]
