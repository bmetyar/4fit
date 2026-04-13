from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
import re
import json
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime
import httpx
from emergentintegrations.llm.chat import LlmChat, UserMessage

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# OpenWeatherMap API key
WEATHER_API_KEY = "ca40b11de1f1f83ddd83b5643e87ae4f"

# Create the main app
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# ==================== COMPREHENSIVE CATEGORIES ====================
CATEGORIES = {
    # Hauts légers
    "tshirt_manches_courtes": {
        "label": "T-shirt manches courtes",
        "layer": 1,
        "warmth": 1,
        "keywords": ["t-shirt", "tshirt", "t shirt", "tee", "tee-shirt", "teeshirt", "maillot"],
        "exclude": ["manche longue", "manches longues", "long sleeve"]
    },
    "tshirt_manches_longues": {
        "label": "T-shirt manches longues",
        "layer": 1,
        "warmth": 2,
        "keywords": ["manche longue", "manches longues", "long sleeve", "longsleeve"],
        "include_with": ["t-shirt", "tshirt", "tee"]
    },
    "polo": {
        "label": "Polo",
        "layer": 1,
        "warmth": 1,
        "keywords": ["polo"]
    },
    "chemise": {
        "label": "Chemise",
        "layer": 1,
        "warmth": 2,
        "keywords": ["chemise", "chemisette", "shirt"],
        "exclude": ["t-shirt", "tshirt", "tee"]
    },
    "debardeur": {
        "label": "Débardeur",
        "layer": 1,
        "warmth": 0,
        "keywords": ["débardeur", "debardeur", "marcel", "tank top", "sans manche"]
    },
    
    # Hauts chauds
    "pull": {
        "label": "Pull",
        "layer": 2,
        "warmth": 3,
        "keywords": ["pull", "pullover", "sweater", "tricot"]
    },
    "sweat": {
        "label": "Sweat",
        "layer": 2,
        "warmth": 3,
        "keywords": ["sweat", "sweatshirt"],
        "exclude": ["hoodie", "capuche"]
    },
    "hoodie": {
        "label": "Hoodie",
        "layer": 2,
        "warmth": 3,
        "keywords": ["hoodie", "capuche", "sweat à capuche", "sweat capuche"]
    },
    "cardigan": {
        "label": "Cardigan",
        "layer": 2,
        "warmth": 2,
        "keywords": ["cardigan", "gilet"]
    },
    
    # Vestes légères
    "veste_legere": {
        "label": "Veste légère",
        "layer": 3,
        "warmth": 2,
        "keywords": ["veste légère", "veste legere", "blouson léger", "jacket"],
        "exclude": ["doudoune", "manteau", "parka", "hiver"]
    },
    "blazer": {
        "label": "Blazer",
        "layer": 3,
        "warmth": 2,
        "keywords": ["blazer", "veste costume", "veste de costume"]
    },
    "bomber": {
        "label": "Bomber",
        "layer": 3,
        "warmth": 2,
        "keywords": ["bomber", "teddy"]
    },
    "jean_jacket": {
        "label": "Veste en jean",
        "layer": 3,
        "warmth": 2,
        "keywords": ["veste jean", "veste en jean", "veste denim", "jean jacket", "denim jacket"]
    },
    "surchemise": {
        "label": "Surchemise",
        "layer": 2,
        "warmth": 2,
        "keywords": ["surchemise", "overshirt", "sur-chemise"]
    },
    
    # Vestes chaudes
    "doudoune": {
        "label": "Doudoune",
        "layer": 4,
        "warmth": 5,
        "keywords": ["doudoune", "puffer", "down jacket"]
    },
    "manteau": {
        "label": "Manteau",
        "layer": 4,
        "warmth": 5,
        "keywords": ["manteau", "coat", "pardessus"]
    },
    "parka": {
        "label": "Parka",
        "layer": 4,
        "warmth": 5,
        "keywords": ["parka"]
    },
    "trench": {
        "label": "Trench",
        "layer": 4,
        "warmth": 3,
        "keywords": ["trench", "trench-coat", "trenchcoat", "imperméable"]
    },
    
    # Bas
    "jean": {
        "label": "Jean",
        "layer": 1,
        "warmth": 2,
        "keywords": ["jean", "jeans", "denim"],
        "exclude": ["veste", "jacket"]
    },
    "pantalon": {
        "label": "Pantalon",
        "layer": 1,
        "warmth": 2,
        "keywords": ["pantalon", "pants", "chino", "slack"],
        "exclude": ["jean", "jogging", "short"]
    },
    "jogging": {
        "label": "Jogging",
        "layer": 1,
        "warmth": 2,
        "keywords": ["jogging", "jogger", "survêtement", "survetement", "training", "pantalon sport"]
    },
    "short": {
        "label": "Short",
        "layer": 1,
        "warmth": 0,
        "keywords": ["short", "bermuda", "shorts"]
    },
    "cargo": {
        "label": "Cargo",
        "layer": 1,
        "warmth": 2,
        "keywords": ["cargo", "pantalon cargo"]
    },
    
    # Chaussures
    "sneakers": {
        "label": "Sneakers",
        "layer": 1,
        "warmth": 1,
        "keywords": ["sneakers", "sneaker", "basket", "baskets", "tennis", "air force", "jordan", "dunk", "nike", "adidas", "new balance", "puma", "vans", "converse", "air max", "yeezy"]
    },
    "boots": {
        "label": "Boots",
        "layer": 1,
        "warmth": 3,
        "keywords": ["boots", "boot", "bottines", "bottine", "timberland", "doc martens", "dr martens", "rangers"]
    },
    "mocassins": {
        "label": "Mocassins",
        "layer": 1,
        "warmth": 1,
        "keywords": ["mocassins", "mocassin", "loafers", "loafer"]
    },
    "derbies": {
        "label": "Derbies",
        "layer": 1,
        "warmth": 1,
        "keywords": ["derbies", "derby", "richelieu", "chaussures de ville", "chaussures habillées"]
    },
    "sandales": {
        "label": "Sandales",
        "layer": 1,
        "warmth": 0,
        "keywords": ["sandales", "sandale", "tongs", "claquettes", "mules", "birkenstock"]
    },
    
    # Accessoires
    "casquette": {
        "label": "Casquette",
        "layer": 0,
        "warmth": 0,
        "keywords": ["casquette", "cap", "snapback", "fitted"]
    },
    "bonnet": {
        "label": "Bonnet",
        "layer": 0,
        "warmth": 3,
        "keywords": ["bonnet", "beanie"]
    },
    "chapeau": {
        "label": "Chapeau",
        "layer": 0,
        "warmth": 1,
        "keywords": ["chapeau", "bob", "bucket hat", "fedora", "panama"]
    },
    "echarpe": {
        "label": "Écharpe",
        "layer": 0,
        "warmth": 3,
        "keywords": ["écharpe", "echarpe", "scarf", "foulard"]
    },
    "ceinture": {
        "label": "Ceinture",
        "layer": 0,
        "warmth": 0,
        "keywords": ["ceinture", "belt"]
    },
    "sac": {
        "label": "Sac",
        "layer": 0,
        "warmth": 0,
        "keywords": ["sac", "bag", "sacoche", "banane", "sac à dos", "backpack"]
    },
    "montre": {
        "label": "Montre",
        "layer": 0,
        "warmth": 0,
        "keywords": ["montre", "watch"]
    },
    "lunettes": {
        "label": "Lunettes",
        "layer": 0,
        "warmth": 0,
        "keywords": ["lunettes", "lunettes de soleil", "sunglasses"]
    },
    "gants": {
        "label": "Gants",
        "layer": 0,
        "warmth": 3,
        "keywords": ["gants", "gloves", "moufles"]
    }
}

# Category groups for outfit generation
CATEGORY_GROUPS = {
    "base_layer": ["tshirt_manches_courtes", "tshirt_manches_longues", "polo", "chemise", "debardeur"],
    "mid_layer": ["pull", "sweat", "hoodie", "cardigan", "surchemise"],
    "outer_layer": ["veste_legere", "blazer", "bomber", "jean_jacket"],
    "winter_layer": ["doudoune", "manteau", "parka", "trench"],
    "bottoms": ["jean", "pantalon", "jogging", "short", "cargo"],
    "shoes": ["sneakers", "boots", "mocassins", "derbies", "sandales"],
    "headwear": ["casquette", "bonnet", "chapeau"],
    "accessories": ["echarpe", "ceinture", "sac", "montre", "lunettes", "gants"]
}

# ==================== COMPREHENSIVE COLORS ====================
COLORS = {
    "noir": {"hex": "#1a1a1a", "keywords": ["noir", "noire", "noirs", "noires", "black"]},
    "blanc": {"hex": "#ffffff", "keywords": ["blanc", "blanche", "blancs", "blanches", "white", "écru", "ecru", "ivoire", "crème", "creme"]},
    "gris": {"hex": "#6b7280", "keywords": ["gris", "grise", "grey", "gray", "anthracite", "charbon"]},
    "gris_clair": {"hex": "#d1d5db", "keywords": ["gris clair", "gris claire", "light grey", "light gray"]},
    "gris_fonce": {"hex": "#374151", "keywords": ["gris foncé", "gris fonce", "dark grey", "dark gray"]},
    "bleu": {"hex": "#3b82f6", "keywords": ["bleu", "bleue", "bleus", "bleues", "blue"]},
    "bleu_marine": {"hex": "#1e3a5f", "keywords": ["bleu marine", "marine", "navy", "navy blue"]},
    "bleu_ciel": {"hex": "#7dd3fc", "keywords": ["bleu ciel", "bleu clair", "light blue", "sky blue", "azur"]},
    "bleu_roi": {"hex": "#1d4ed8", "keywords": ["bleu roi", "royal blue", "bleu royal"]},
    "turquoise": {"hex": "#14b8a6", "keywords": ["turquoise", "cyan", "teal"]},
    "rouge": {"hex": "#ef4444", "keywords": ["rouge", "rouges", "red"]},
    "bordeaux": {"hex": "#7f1d1d", "keywords": ["bordeaux", "burgundy", "lie de vin", "vin"]},
    "rose": {"hex": "#ec4899", "keywords": ["rose", "roses", "pink"]},
    "corail": {"hex": "#f97316", "keywords": ["corail", "coral"]},
    "saumon": {"hex": "#fda4af", "keywords": ["saumon", "salmon"]},
    "vert": {"hex": "#22c55e", "keywords": ["vert", "verte", "verts", "vertes", "green"]},
    "vert_fonce": {"hex": "#166534", "keywords": ["vert foncé", "vert fonce", "vert sapin", "dark green", "forest green"]},
    "vert_olive": {"hex": "#65a30d", "keywords": ["olive", "vert olive", "kaki foncé"]},
    "vert_menthe": {"hex": "#86efac", "keywords": ["vert menthe", "mint", "menthe"]},
    "jaune": {"hex": "#eab308", "keywords": ["jaune", "jaunes", "yellow"]},
    "orange": {"hex": "#f97316", "keywords": ["orange", "orangé", "orange"]},
    "moutarde": {"hex": "#ca8a04", "keywords": ["moutarde", "mustard"]},
    "or": {"hex": "#fbbf24", "keywords": ["doré", "dore", "gold", "golden", "couleur or"]},
    "beige": {"hex": "#d4a574", "keywords": ["beige", "beiges", "sable", "sand"]},
    "marron": {"hex": "#78350f", "keywords": ["marron", "marrons", "brown", "brun", "brune"]},
    "camel": {"hex": "#b45309", "keywords": ["camel", "caramel", "cognac", "fauve"]},
    "taupe": {"hex": "#78716c", "keywords": ["taupe"]},
    "chocolat": {"hex": "#451a03", "keywords": ["chocolat", "chocolate"]},
    "kaki": {"hex": "#4d7c0f", "keywords": ["kaki", "khaki"]},
    "violet": {"hex": "#8b5cf6", "keywords": ["violet", "violette", "violets", "purple"]},
    "mauve": {"hex": "#a855f7", "keywords": ["mauve", "lavande", "lavender"]},
    "prune": {"hex": "#581c87", "keywords": ["prune", "plum"]},
    "argent": {"hex": "#c0c0c0", "keywords": ["argent", "argenté", "argente", "silver"]},
    "multicolore": {"hex": "#ff00ff", "keywords": ["multicolore", "multicolor", "arc-en-ciel", "rainbow", "tie-dye", "tie dye"]}
}

# Fallback images by category
CATEGORY_IMAGES = {
    "tshirt_manches_courtes": {
        "noir": "https://images.unsplash.com/photo-1696086152513-c74dc1d4b135?w=400&h=400&fit=crop",
        "blanc": "https://images.unsplash.com/photo-1670955100468-ea82f2f89c48?w=400&h=400&fit=crop",
        "bleu": "https://images.unsplash.com/photo-1583743814966-8936f5b7be1a?w=400&h=400&fit=crop",
        "rouge": "https://images.unsplash.com/photo-1529374255404-311a2a4f1fd9?w=400&h=400&fit=crop",
        "gris": "https://images.unsplash.com/photo-1775226236498-969b38fe7032?w=400&h=400&fit=crop",
        "default": "https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?w=400&h=400&fit=crop",
    },
    "tshirt_manches_longues": {
        "noir": "https://images.unsplash.com/photo-1618354691373-d851c5c3a990?w=400&h=400&fit=crop",
        "blanc": "https://images.unsplash.com/photo-1671438118257-cefa6c86fd50?w=400&h=400&fit=crop",
        "default": "https://images.unsplash.com/photo-1618354691373-d851c5c3a990?w=400&h=400&fit=crop",
    },
    "polo": {
        "default": "https://images.unsplash.com/photo-1626497764746-6dc36546b388?w=400&h=400&fit=crop",
    },
    "chemise": {
        "blanc": "https://images.unsplash.com/photo-1598033129183-c4f50c736f10?w=400&h=400&fit=crop",
        "bleu": "https://images.unsplash.com/photo-1596755094514-f87e34085b2c?w=400&h=400&fit=crop",
        "default": "https://images.unsplash.com/photo-1598033129183-c4f50c736f10?w=400&h=400&fit=crop",
    },
    "pull": {
        "noir": "https://images.unsplash.com/photo-1620799140408-edc6dcb6d633?w=400&h=400&fit=crop",
        "gris": "https://images.unsplash.com/photo-1576871337622-98d48d1cf531?w=400&h=400&fit=crop",
        "default": "https://images.unsplash.com/photo-1576871337622-98d48d1cf531?w=400&h=400&fit=crop",
    },
    "sweat": {
        "default": "https://images.unsplash.com/photo-1556821840-3a63f95609a7?w=400&h=400&fit=crop",
    },
    "hoodie": {
        "noir": "https://images.unsplash.com/photo-1556821840-3a63f95609a7?w=400&h=400&fit=crop",
        "gris": "https://images.unsplash.com/flagged/photo-1555539837-6f6e0ff8b396?w=400&h=400&fit=crop",
        "default": "https://images.unsplash.com/photo-1622024276133-461ccc49d2c8?w=400&h=400&fit=crop",
    },
    "veste_legere": {
        "default": "https://images.unsplash.com/photo-1551028719-00167b16eac5?w=400&h=400&fit=crop",
    },
    "bomber": {
        "default": "https://images.unsplash.com/photo-1551028719-00167b16eac5?w=400&h=400&fit=crop",
    },
    "jean_jacket": {
        "default": "https://images.unsplash.com/photo-1576995853123-5a10305d93c0?w=400&h=400&fit=crop",
    },
    "doudoune": {
        "noir": "https://images.unsplash.com/photo-1544022613-e87ca75a784a?w=400&h=400&fit=crop",
        "default": "https://images.unsplash.com/photo-1544022613-e87ca75a784a?w=400&h=400&fit=crop",
    },
    "manteau": {
        "noir": "https://images.unsplash.com/photo-1544022613-e87ca75a784a?w=400&h=400&fit=crop",
        "default": "https://images.unsplash.com/photo-1544022613-e87ca75a784a?w=400&h=400&fit=crop",
    },
    "jean": {
        "bleu": "https://images.unsplash.com/photo-1631112213238-b1bafeaecff3?w=400&h=400&fit=crop",
        "noir": "https://images.unsplash.com/photo-1541099649105-f69ad21f3246?w=400&h=400&fit=crop",
        "default": "https://images.unsplash.com/photo-1631112213238-b1bafeaecff3?w=400&h=400&fit=crop",
    },
    "pantalon": {
        "noir": "https://images.unsplash.com/photo-1624378439575-d8705ad7ae80?w=400&h=400&fit=crop",
        "beige": "https://images.unsplash.com/photo-1473966968600-fa801b869a1a?w=400&h=400&fit=crop",
        "default": "https://images.unsplash.com/photo-1624378439575-d8705ad7ae80?w=400&h=400&fit=crop",
    },
    "jogging": {
        "gris": "https://images.unsplash.com/photo-1552902875-9ac1f9fe0c08?w=400&h=400&fit=crop",
        "noir": "https://images.unsplash.com/photo-1552902875-9ac1f9fe0c08?w=400&h=400&fit=crop",
        "default": "https://images.unsplash.com/photo-1552902875-9ac1f9fe0c08?w=400&h=400&fit=crop",
    },
    "short": {
        "default": "https://images.unsplash.com/photo-1591195853828-11db59a44f6b?w=400&h=400&fit=crop",
    },
    "cargo": {
        "default": "https://images.unsplash.com/photo-1624378439575-d8705ad7ae80?w=400&h=400&fit=crop",
    },
    "sneakers": {
        "blanc": "https://images.unsplash.com/photo-1600269452121-4f2416e55c28?w=400&h=400&fit=crop",
        "noir": "https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=400&h=400&fit=crop",
        "default": "https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=400&h=400&fit=crop",
    },
    "boots": {
        "default": "https://images.unsplash.com/photo-1608256246200-53e635b5b65f?w=400&h=400&fit=crop",
    },
    "mocassins": {
        "default": "https://images.unsplash.com/photo-1533867617858-e7b97e060509?w=400&h=400&fit=crop",
    },
    "casquette": {
        "default": "https://images.unsplash.com/photo-1588850561407-ed78c282e89b?w=400&h=400&fit=crop",
    },
    "bonnet": {
        "default": "https://images.unsplash.com/photo-1576871337622-98d48d1cf531?w=400&h=400&fit=crop",
    },
}

DEFAULT_IMAGE = "https://images.unsplash.com/photo-1523381210434-271e8be1f52b?w=400&h=400&fit=crop"

# ==================== SMART PARSING ====================
def detect_category(text: str) -> str:
    """Detect clothing category from text"""
    text_lower = text.lower()
    
    for cat_id, cat_info in CATEGORIES.items():
        if "include_with" in cat_info:
            has_include = any(kw in text_lower for kw in cat_info.get("include_with", []))
            has_keyword = any(kw in text_lower for kw in cat_info["keywords"])
            if has_include and has_keyword:
                return cat_id
    
    best_match = None
    best_score = 0
    
    for cat_id, cat_info in CATEGORIES.items():
        if "include_with" in cat_info:
            continue
        if any(ex in text_lower for ex in cat_info.get("exclude", [])):
            continue
        score = sum(1 for kw in cat_info["keywords"] if kw in text_lower)
        if score > best_score:
            best_score = score
            best_match = cat_id
    
    return best_match or "tshirt_manches_courtes"

def detect_colors(text: str) -> List[str]:
    """Detect all colors from text"""
    text_lower = text.lower()
    detected = []
    for color_id, color_info in COLORS.items():
        if any(kw in text_lower for kw in color_info["keywords"]):
            detected.append(color_id)
    return detected if detected else ["noir"]

def detect_brand(text: str) -> Optional[str]:
    """Detect brand from text"""
    text_lower = text.lower()
    brands = ["stussy", "supreme", "nike", "adidas", "jordan", "carhartt", "the north face", "north face",
              "ralph lauren", "lacoste", "hugo boss", "gucci", "louis vuitton", "balenciaga",
              "off-white", "palm angels", "essentials", "fear of god", "yeezy", "new balance",
              "converse", "vans", "puma", "reebok", "asics", "timberland", "dr martens",
              "doc martens", "dickies", "levi's", "levis", "wrangler", "uniqlo", "zara", "h&m"]
    for brand in brands:
        if brand in text_lower:
            return brand
    return None

def find_clothing_image(name: str, category: str, primary_color: str) -> str:
    """Find best matching image"""
    if category in CATEGORY_IMAGES:
        cat_images = CATEGORY_IMAGES[category]
        if primary_color in cat_images:
            return cat_images[primary_color]
        if "default" in cat_images:
            return cat_images["default"]
    return DEFAULT_IMAGE

def get_category_group(category: str) -> str:
    """Get the group a category belongs to"""
    for group, categories in CATEGORY_GROUPS.items():
        if category in categories:
            return group
    return "accessories"

# ==================== MODELS ====================
class ClothingItem(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    category: str
    category_label: str
    colors: List[str]
    primary_color: str
    brand: Optional[str] = None
    image: Optional[str] = None
    score: int = 0
    warmth: int = 0
    layer: int = 0
    created_at: datetime = Field(default_factory=datetime.utcnow)

class ClothingItemCreate(BaseModel):
    name: str
    image: Optional[str] = None

class WeatherResponse(BaseModel):
    temperature: float
    description: str
    city: str
    feels_like: Optional[float] = None

class OutfitRequest(BaseModel):
    temperature: Optional[float] = None

class OutfitResponse(BaseModel):
    items: List[ClothingItem]
    layers_count: int
    warmth_level: str
    outfit_id: str = Field(default_factory=lambda: str(uuid.uuid4()))

class OutfitReaction(BaseModel):
    outfit_id: str
    item_ids: List[str]
    reaction: str

class SmartAdjustRequest(BaseModel):
    feedback: str
    current_items: List[str]
    temperature: Optional[float] = None

class UserSettings(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    city: str = "Paris"
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class UserSettingsUpdate(BaseModel):
    city: str

# ==================== ROUTES ====================
@api_router.get("/")
async def root():
    return {"message": "Élan Outfit App API"}

@api_router.get("/parse-clothing")
async def parse_clothing(name: str):
    """Parse clothing name and return detected info"""
    category = detect_category(name)
    colors = detect_colors(name)
    brand = detect_brand(name)
    return {
        "name": name,
        "category": category,
        "category_label": CATEGORIES[category]["label"],
        "colors": colors,
        "primary_color": colors[0] if colors else "noir",
        "brand": brand,
    }

@api_router.post("/clothes", response_model=ClothingItem)
async def create_clothing(item: ClothingItemCreate):
    """Create clothing item with smart parsing"""
    category = detect_category(item.name)
    colors = detect_colors(item.name)
    brand = detect_brand(item.name)
    primary_color = colors[0] if colors else "noir"
    cat_info = CATEGORIES[category]
    
    image = item.image
    if not image or not image.startswith('data:'):
        image = find_clothing_image(item.name, category, primary_color)
    
    clothing = ClothingItem(
        name=item.name,
        category=category,
        category_label=cat_info["label"],
        colors=colors,
        primary_color=primary_color,
        brand=brand,
        image=image,
        warmth=cat_info["warmth"],
        layer=cat_info["layer"]
    )
    
    await db.clothes.insert_one(clothing.dict())
    return clothing

@api_router.get("/clothes", response_model=List[ClothingItem])
async def get_all_clothes():
    """Get all clothing items"""
    clothes = await db.clothes.find().to_list(1000)
    return [ClothingItem(**c) for c in clothes]

@api_router.delete("/clothes/{item_id}")
async def delete_clothing(item_id: str):
    """Delete clothing item"""
    result = await db.clothes.delete_one({"id": item_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Item not found")
    return {"message": "Item deleted"}

@api_router.post("/generate-outfit", response_model=OutfitResponse)
async def generate_outfit(request: OutfitRequest):
    """Generate outfit based on temperature with smart layering"""
    clothes = await db.clothes.find().to_list(1000)
    if not clothes:
        raise HTTPException(status_code=400, detail="Ajoutez d'abord des vêtements à votre garde-robe")
    
    temp = request.temperature or 20
    
    grouped = {}
    for c in clothes:
        item = ClothingItem(**c)
        group = get_category_group(item.category)
        if group not in grouped:
            grouped[group] = []
        grouped[group].append(item)
    
    outfit_items = []
    
    # Smart layering based on temperature
    if temp < 0:
        layers_needed = ["base_layer", "mid_layer", "winter_layer"]
        warmth_level = "Très chaud"
    elif temp < 10:
        layers_needed = ["base_layer", "mid_layer", "outer_layer"]
        warmth_level = "Chaud"
    elif temp < 18:
        layers_needed = ["base_layer", "outer_layer"]
        warmth_level = "Tempéré"
    elif temp < 25:
        layers_needed = ["base_layer"]
        warmth_level = "Léger"
    else:
        layers_needed = ["base_layer"]
        warmth_level = "Très léger"
    
    layers_needed.extend(["bottoms", "shoes"])
    
    import random
    
    def pick_weighted(items: List[ClothingItem]) -> Optional[ClothingItem]:
        if not items:
            return None
        total = sum(item.score + 1 for item in items)
        rand = random.random() * total
        cumul = 0
        for item in items:
            cumul += item.score + 1
            if rand <= cumul:
                return item
        return items[-1]
    
    for layer in layers_needed:
        if layer not in grouped or not grouped[layer]:
            continue
        candidates = grouped[layer]
        if temp >= 25 and layer == "base_layer":
            light_items = [c for c in candidates if c.warmth <= 1]
            if light_items:
                candidates = light_items
        selected = pick_weighted(candidates)
        if selected:
            outfit_items.append(selected)
    
    if not outfit_items:
        raise HTTPException(status_code=400, detail="Impossible de générer une tenue")
    
    return OutfitResponse(
        items=outfit_items,
        layers_count=len([i for i in outfit_items if get_category_group(i.category) in ["base_layer", "mid_layer", "outer_layer", "winter_layer"]]),
        warmth_level=warmth_level
    )

@api_router.post("/outfit/smart-adjust")
async def smart_adjust_outfit(request: SmartAdjustRequest):
    """Use AI to understand feedback and adjust the outfit with proper layering"""
    all_clothes = await db.clothes.find().to_list(1000)
    if not all_clothes:
        raise HTTPException(status_code=400, detail="No clothes")
    
    items_list = [ClothingItem(**c) for c in all_clothes]
    current_ids = set(request.current_items)
    
    # Build wardrobe description for AI
    wardrobe_desc = []
    for item in items_list:
        wardrobe_desc.append({
            "id": item.id,
            "name": item.name,
            "category": item.category,
            "category_label": item.category_label,
            "colors": item.colors,
            "brand": item.brand,
            "warmth": item.warmth,
            "layer": item.layer,
            "group": get_category_group(item.category),
            "in_current_outfit": item.id in current_ids
        })
    
    llm_key = os.environ.get('EMERGENT_LLM_KEY', '')
    if not llm_key:
        raise HTTPException(status_code=500, detail="LLM key not configured")
    
    try:
        chat = LlmChat(
            api_key=llm_key,
            session_id=f"outfit-{uuid.uuid4()}",
            system_message="""Tu es un styliste expert en mode masculine. L'utilisateur donne un feedback pour ajuster sa tenue.
Tu dois créer une tenue avec un LAYERING CORRECT et LOGIQUE.

RÈGLES ABSOLUES DE LAYERING:
1. TOUJOURS commencer par une base (t-shirt, chemise, polo) - layer 1
2. Si "plus chaud" ou froid: AJOUTER une couche intermédiaire (pull, hoodie, sweat) - layer 2
3. Si très froid: AJOUTER en plus une couche externe (veste, doudoune, manteau) - layer 3/4
4. JAMAIS une veste/doudoune SANS t-shirt ou pull en dessous!
5. L'ordre des couches doit être logique: base → mid → outer

EXEMPLES DE LAYERING CORRECT:
- Chaud: t-shirt + pull + doudoune + jean + sneakers (3 couches haut)
- Tempéré: t-shirt + hoodie + jean + sneakers (2 couches haut)
- Léger: t-shirt + jean + sneakers (1 couche haut)

INTERPRÉTATION DU FEEDBACK:
- "plus chaud": Ajouter des couches (pull, hoodie, veste, doudoune)
- "plus pro/formel": chemise, pantalon chino, blazer, derbies
- "plus décontracté/casual": t-shirt, jean, hoodie, sneakers
- "plus streetwear": hoodie, jean, sneakers, casquette

RÉPONSE JSON UNIQUEMENT:
{"item_ids": ["id1", "id2", ...], "explanation": "courte explication"}

IMPORTANT: Assure-toi d'avoir AU MINIMUM:
- 1 haut de base (t-shirt/chemise/polo)
- 1 bas (jean/pantalon)
- 1 paire de chaussures
- Si feedback demande plus chaud: AJOUTER pull/hoodie ET/OU veste"""
        ).with_model("openai", "gpt-4o-mini")
        
        user_msg = UserMessage(
            text=f"""Feedback: "{request.feedback}"
Température: {request.temperature or 20}°C

Garde-robe disponible:
{json.dumps(wardrobe_desc, ensure_ascii=False, indent=2)}

Crée une tenue ajustée avec un layering LOGIQUE et CORRECT."""
        )
        
        response_text = await chat.send_message(user_msg)
        logger.info(f"AI response: {response_text}")
        
        # Parse AI response
        json_match = re.search(r'\{[^{}]*"item_ids"[^{}]*\}', response_text, re.DOTALL)
        if not json_match:
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
        
        if json_match:
            ai_result = json.loads(json_match.group())
            selected_ids = ai_result.get("item_ids", [])
            explanation = ai_result.get("explanation", "Tenue ajustée")
        else:
            raise ValueError("No JSON in response")
        
        selected_items = [item for item in items_list if item.id in selected_ids]
        
        if not selected_items:
            raise ValueError("No valid items selected")
        
        top_count = len([i for i in selected_items if get_category_group(i.category) in ["base_layer", "mid_layer", "outer_layer", "winter_layer"]])
        
        return {
            "items": [item.dict() for item in selected_items],
            "layers_count": top_count,
            "warmth_level": explanation,
            "outfit_id": str(uuid.uuid4())
        }
        
    except Exception as e:
        logger.error(f"AI adjust error: {e}")
        raise HTTPException(status_code=500, detail=f"Erreur IA: {str(e)}")

@api_router.post("/outfit/react")
async def react_to_outfit(reaction: OutfitReaction):
    """React to an outfit: like (+2), neutral (0), dislike (-1)"""
    score_map = {"like": 2, "neutral": 0, "dislike": -1}
    amount = score_map.get(reaction.reaction, 0)
    
    if amount != 0:
        for item_id in reaction.item_ids:
            await db.clothes.update_one({"id": item_id}, {"$inc": {"score": amount}})
    
    await db.reactions.insert_one({
        "outfit_id": reaction.outfit_id,
        "item_ids": reaction.item_ids,
        "reaction": reaction.reaction,
        "created_at": datetime.utcnow()
    })
    
    return {"message": "Reaction saved", "score_change": amount}

@api_router.get("/weather/{city}", response_model=WeatherResponse)
async def get_weather(city: str):
    """Get weather for city"""
    try:
        async with httpx.AsyncClient() as http_client:
            response = await http_client.get(
                f"https://api.openweathermap.org/data/2.5/weather",
                params={
                    "q": city,
                    "appid": WEATHER_API_KEY,
                    "units": "metric",
                    "lang": "fr"
                }
            )
            data = response.json()
            if response.status_code != 200:
                raise HTTPException(status_code=400, detail="Ville non trouvée")
            return WeatherResponse(
                temperature=data["main"]["temp"],
                feels_like=data["main"].get("feels_like"),
                description=data["weather"][0]["description"],
                city=data["name"]
            )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Weather API error: {e}")
        raise HTTPException(status_code=500, detail="Service météo indisponible")

@api_router.get("/settings")
async def get_settings():
    """Get user settings"""
    settings = await db.settings.find_one({})
    if not settings:
        default_settings = UserSettings()
        await db.settings.insert_one(default_settings.dict())
        return default_settings
    return UserSettings(**settings)

@api_router.put("/settings")
async def update_settings(update: UserSettingsUpdate):
    """Update user settings"""
    settings = await db.settings.find_one({})
    if not settings:
        new_settings = UserSettings(city=update.city)
        await db.settings.insert_one(new_settings.dict())
        return new_settings
    await db.settings.update_one({}, {"$set": {"city": update.city, "updated_at": datetime.utcnow()}})
    updated = await db.settings.find_one({})
    return UserSettings(**updated)

# Include router
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
