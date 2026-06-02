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

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

WEATHER_API_KEY = "ca40b11de1f1f83ddd83b5643e87ae4f"

app = FastAPI()
api_router = APIRouter(prefix="/api")

# ==================== CATEGORIES ====================
CATEGORIES = {
    "tshirt_manches_courtes": {"label": "T-shirt manches courtes", "layer": 1, "warmth": 1, "keywords": ["t-shirt", "tshirt", "t shirt", "tee", "tee-shirt", "teeshirt", "maillot"], "exclude": ["manche longue", "manches longues", "long sleeve"]},
    "tshirt_manches_longues": {"label": "T-shirt manches longues", "layer": 1, "warmth": 2, "keywords": ["manche longue", "manches longues", "long sleeve", "longsleeve"], "include_with": ["t-shirt", "tshirt", "tee"]},
    "polo": {"label": "Polo", "layer": 1, "warmth": 1, "keywords": ["polo"]},
    "chemise": {"label": "Chemise", "layer": 1, "warmth": 2, "keywords": ["chemise", "chemisette", "shirt"], "exclude": ["t-shirt", "tshirt", "tee"]},
    "debardeur": {"label": "Débardeur", "layer": 1, "warmth": 0, "keywords": ["débardeur", "debardeur", "marcel", "tank top", "sans manche"]},
    "crop_top": {"label": "Crop top", "layer": 1, "warmth": 0, "keywords": ["crop top", "crop-top", "brassière"]},
    "blouse": {"label": "Blouse", "layer": 1, "warmth": 1, "keywords": ["blouse", "tunique"]},
    "pull": {"label": "Pull", "layer": 2, "warmth": 3, "keywords": ["pull", "pullover", "sweater", "tricot"]},
    "sweat": {"label": "Sweat", "layer": 2, "warmth": 3, "keywords": ["sweat", "sweatshirt"], "exclude": ["hoodie", "capuche"]},
    "hoodie": {"label": "Hoodie", "layer": 2, "warmth": 3, "keywords": ["hoodie", "capuche", "sweat à capuche", "sweat capuche"]},
    "cardigan": {"label": "Cardigan", "layer": 2, "warmth": 2, "keywords": ["cardigan", "gilet"]},
    "veste_legere": {"label": "Veste légère", "layer": 3, "warmth": 2, "keywords": ["veste légère", "veste legere", "blouson léger", "jacket"], "exclude": ["doudoune", "manteau", "parka", "hiver"]},
    "blazer": {"label": "Blazer", "layer": 3, "warmth": 2, "keywords": ["blazer", "veste costume", "veste de costume"]},
    "bomber": {"label": "Bomber", "layer": 3, "warmth": 2, "keywords": ["bomber", "teddy"]},
    "jean_jacket": {"label": "Veste en jean", "layer": 3, "warmth": 2, "keywords": ["veste jean", "veste en jean", "veste denim", "jean jacket", "denim jacket"]},
    "surchemise": {"label": "Surchemise", "layer": 2, "warmth": 2, "keywords": ["surchemise", "overshirt", "sur-chemise"]},
    "doudoune": {"label": "Doudoune", "layer": 4, "warmth": 5, "keywords": ["doudoune", "puffer", "down jacket"]},
    "manteau": {"label": "Manteau", "layer": 4, "warmth": 5, "keywords": ["manteau", "coat", "pardessus"]},
    "parka": {"label": "Parka", "layer": 4, "warmth": 5, "keywords": ["parka"]},
    "trench": {"label": "Trench", "layer": 4, "warmth": 3, "keywords": ["trench", "trench-coat", "trenchcoat", "imperméable"]},
    "jean": {"label": "Jean", "layer": 1, "warmth": 2, "keywords": ["jean", "jeans", "denim"], "exclude": ["veste", "jacket"]},
    "pantalon": {"label": "Pantalon", "layer": 1, "warmth": 2, "keywords": ["pantalon", "pants", "chino", "slack"], "exclude": ["jean", "jogging", "short"]},
    "jogging": {"label": "Jogging", "layer": 1, "warmth": 2, "keywords": ["jogging", "jogger", "survêtement", "survetement", "training", "pantalon sport"]},
    "short": {"label": "Short", "layer": 1, "warmth": 0, "keywords": ["short", "bermuda", "shorts"]},
    "cargo": {"label": "Cargo", "layer": 1, "warmth": 2, "keywords": ["cargo", "pantalon cargo"]},
    "jupe": {"label": "Jupe", "layer": 1, "warmth": 1, "keywords": ["jupe", "skirt"]},
    "robe": {"label": "Robe", "layer": 1, "warmth": 1, "keywords": ["robe", "dress"]},
    "sneakers": {"label": "Sneakers", "layer": 1, "warmth": 1, "keywords": ["sneakers", "sneaker", "basket", "baskets", "tennis", "air force", "jordan", "dunk", "nike", "adidas", "new balance", "puma", "vans", "converse", "air max", "yeezy"]},
    "boots": {"label": "Boots", "layer": 1, "warmth": 3, "keywords": ["boots", "boot", "bottines", "bottine", "timberland", "doc martens", "dr martens", "rangers"]},
    "mocassins": {"label": "Mocassins", "layer": 1, "warmth": 1, "keywords": ["mocassins", "mocassin", "loafers", "loafer"]},
    "derbies": {"label": "Derbies", "layer": 1, "warmth": 1, "keywords": ["derbies", "derby", "richelieu", "chaussures de ville", "chaussures habillées"]},
    "sandales": {"label": "Sandales", "layer": 1, "warmth": 0, "keywords": ["sandales", "sandale", "tongs", "claquettes", "mules", "birkenstock"]},
    "talons": {"label": "Talons", "layer": 1, "warmth": 1, "keywords": ["talons", "escarpins", "heels", "stilettos"]},
    "casquette": {"label": "Casquette", "layer": 0, "warmth": 0, "keywords": ["casquette", "cap", "snapback", "fitted"]},
    "bonnet": {"label": "Bonnet", "layer": 0, "warmth": 3, "keywords": ["bonnet", "beanie"]},
    "chapeau": {"label": "Chapeau", "layer": 0, "warmth": 1, "keywords": ["chapeau", "bob", "bucket hat", "fedora", "panama"]},
    "echarpe": {"label": "Écharpe", "layer": 0, "warmth": 3, "keywords": ["écharpe", "echarpe", "scarf", "foulard"]},
    "ceinture": {"label": "Ceinture", "layer": 0, "warmth": 0, "keywords": ["ceinture", "belt"]},
    "sac": {"label": "Sac", "layer": 0, "warmth": 0, "keywords": ["sac", "bag", "sacoche", "banane", "sac à dos", "backpack"]},
    "montre": {"label": "Montre", "layer": 0, "warmth": 0, "keywords": ["montre", "watch"]},
    "lunettes": {"label": "Lunettes", "layer": 0, "warmth": 0, "keywords": ["lunettes", "lunettes de soleil", "sunglasses"]},
    "gants": {"label": "Gants", "layer": 0, "warmth": 3, "keywords": ["gants", "gloves", "moufles"]},
    "bijoux": {"label": "Bijoux", "layer": 0, "warmth": 0, "keywords": ["bijoux", "collier", "bracelet", "bague", "boucles d'oreilles"]}
}

CATEGORY_GROUPS = {
    "base_layer": ["tshirt_manches_courtes", "tshirt_manches_longues", "polo", "chemise", "debardeur", "robe", "crop_top", "blouse"],
    "mid_layer": ["pull", "sweat", "hoodie", "cardigan", "surchemise"],
    "outer_layer": ["veste_legere", "blazer", "bomber", "jean_jacket"],
    "winter_layer": ["doudoune", "manteau", "parka", "trench"],
    "bottoms": ["jean", "pantalon", "jogging", "short", "cargo", "jupe"],
    "shoes": ["sneakers", "boots", "mocassins", "derbies", "sandales", "talons"],
    "headwear": ["casquette", "bonnet", "chapeau"],
    "accessories": ["echarpe", "ceinture", "sac", "montre", "lunettes", "gants", "bijoux"]
}

# ==================== COLORS ====================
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

# ==================== COMPREHENSIVE PROFILE OPTIONS ====================

# Skin tones - extended with undertones
SKIN_TONES = {
    "porcelaine": {"name": "Porcelaine", "hex": "#FFF5E6", "undertone": "froid", "best_colors": ["bleu_marine", "bordeaux", "vert_fonce", "prune", "rose", "argent"], "avoid": ["orange", "jaune", "beige"]},
    "ivoire": {"name": "Ivoire", "hex": "#FFECD4", "undertone": "neutre", "best_colors": ["bleu", "rose", "vert_menthe", "corail", "gris"], "avoid": ["jaune vif", "orange vif"]},
    "peche": {"name": "Pêche", "hex": "#FFE0BD", "undertone": "chaud", "best_colors": ["turquoise", "corail", "vert", "or", "camel"], "avoid": ["rose froid", "gris"]},
    "beige_clair": {"name": "Beige clair", "hex": "#E8D4B8", "undertone": "neutre", "best_colors": ["bleu_ciel", "rose", "vert_menthe", "blanc", "bordeaux"], "avoid": ["beige", "marron clair"]},
    "miel": {"name": "Miel", "hex": "#D4A574", "undertone": "chaud", "best_colors": ["turquoise", "orange", "vert_olive", "or", "blanc"], "avoid": ["noir terne", "gris froid"]},
    "olive": {"name": "Olive", "hex": "#C68642", "undertone": "neutre", "best_colors": ["blanc", "corail", "turquoise", "rouge", "or", "vert_olive"], "avoid": ["jaune moutarde", "vert kaki"]},
    "cannelle": {"name": "Cannelle", "hex": "#A67B5B", "undertone": "chaud", "best_colors": ["blanc", "orange", "turquoise", "or", "rouge", "jaune"], "avoid": ["marron", "beige terne"]},
    "caramel": {"name": "Caramel", "hex": "#8D5524", "undertone": "chaud", "best_colors": ["blanc", "jaune", "orange", "turquoise", "bleu_roi", "or"], "avoid": ["marron foncé", "kaki"]},
    "noisette": {"name": "Noisette", "hex": "#7B4B2A", "undertone": "neutre", "best_colors": ["blanc", "rose", "bleu_ciel", "corail", "or", "violet"], "avoid": ["marron", "noir mat"]},
    "chocolat": {"name": "Chocolat", "hex": "#5C3317", "undertone": "chaud", "best_colors": ["blanc", "jaune", "orange", "rouge", "rose", "turquoise", "or"], "avoid": ["marron", "noir mat"]},
    "cafe": {"name": "Café", "hex": "#4A2C17", "undertone": "neutre", "best_colors": ["blanc", "jaune", "orange", "rose", "bleu_ciel", "argent", "or"], "avoid": ["noir terne", "marron foncé"]},
    "ebene": {"name": "Ébène", "hex": "#3B1F0F", "undertone": "neutre", "best_colors": ["blanc", "jaune", "orange", "rouge", "rose", "turquoise", "or", "argent", "violet"], "avoid": ["marron très foncé"]}
}

# Hair colors
HAIR_COLORS = {
    "noir": {"name": "Noir", "hex": "#1a1a1a"},
    "brun_fonce": {"name": "Brun foncé", "hex": "#3D2314"},
    "brun": {"name": "Brun", "hex": "#5C4033"},
    "chatain": {"name": "Châtain", "hex": "#8B7355"},
    "chatain_clair": {"name": "Châtain clair", "hex": "#A67B5B"},
    "blond_fonce": {"name": "Blond foncé", "hex": "#B89B72"},
    "blond": {"name": "Blond", "hex": "#D4B896"},
    "blond_clair": {"name": "Blond clair", "hex": "#E8D4B8"},
    "blond_platine": {"name": "Blond platine", "hex": "#F5F5DC"},
    "roux": {"name": "Roux", "hex": "#A45A2A"},
    "auburn": {"name": "Auburn", "hex": "#6F3E2A"},
    "gris": {"name": "Gris", "hex": "#9CA3AF"},
    "blanc": {"name": "Blanc", "hex": "#F5F5F5"},
    "colore": {"name": "Coloré/Fantasy", "hex": "#FF69B4"}
}

# Eye colors
EYE_COLORS = {
    "noir": {"name": "Noir", "hex": "#1a1a1a"},
    "marron_fonce": {"name": "Marron foncé", "hex": "#3D2314"},
    "marron": {"name": "Marron", "hex": "#634E34"},
    "noisette": {"name": "Noisette", "hex": "#8B7355"},
    "vert": {"name": "Vert", "hex": "#4A7C59"},
    "vert_gris": {"name": "Vert-gris", "hex": "#6B8E6B"},
    "bleu": {"name": "Bleu", "hex": "#4A90D9"},
    "bleu_clair": {"name": "Bleu clair", "hex": "#87CEEB"},
    "bleu_gris": {"name": "Bleu-gris", "hex": "#6699CC"},
    "gris": {"name": "Gris", "hex": "#708090"},
    "ambre": {"name": "Ambre", "hex": "#FFBF00"}
}

# Body shapes with styling tips
BODY_SHAPES = {
    # Femmes
    "sablier": {"name": "Sablier", "gender": "femme", "icon": "⌛", "tips": "Marquez la taille, robes portefeuille, ceintures", "best_fits": ["ajusté", "ceinturé", "portefeuille"], "avoid": ["oversize", "sans forme"]},
    "poire": {"name": "Poire", "gender": "femme", "icon": "🍐", "tips": "Attirez l'attention sur le haut, tops structurés, pantalons droits", "best_fits": ["épaules structurées", "décolleté", "pantalon droit"], "avoid": ["skinny", "jupes moulantes"]},
    "pomme": {"name": "Pomme", "gender": "femme", "icon": "🍎", "tips": "Allongez la silhouette, décolletés V, tailles empire", "best_fits": ["taille empire", "fluide", "col V"], "avoid": ["ceinture à la taille", "moulant au ventre"]},
    "rectangle": {"name": "Rectangle", "gender": "femme", "icon": "▬", "tips": "Créez des courbes, péplums, volants, ceintures", "best_fits": ["péplum", "volants", "ceinturé"], "avoid": ["droit", "sans forme"]},
    "triangle_inverse": {"name": "Triangle inversé", "gender": "femme", "icon": "▼", "tips": "Équilibrez avec le bas, jupes évasées, pantalons larges", "best_fits": ["pantalon large", "jupe évasée", "haut simple"], "avoid": ["épaulettes", "rayures horizontales haut"]},
    # Hommes
    "trapeze": {"name": "Trapèze / V", "gender": "homme", "icon": "🔺", "tips": "Épaules larges, taille fine - mettez en valeur avec des coupes ajustées", "best_fits": ["ajusté", "cintré", "slim"], "avoid": ["très oversize", "épaulettes"]},
    "rectangle_h": {"name": "Rectangle / H", "gender": "homme", "icon": "▬", "tips": "Silhouette droite - créez du volume avec des superpositions", "best_fits": ["layering", "textures", "motifs"], "avoid": ["trop moulant", "monochrome"]},
    "oval": {"name": "Ovale / O", "gender": "homme", "icon": "⬭", "tips": "Allongez la silhouette, couleurs sombres, coupes droites", "best_fits": ["coupe droite", "col V", "vertical"], "avoid": ["rayures horizontales", "très ajusté"]},
    "triangle_h": {"name": "Triangle / A", "gender": "homme", "icon": "🔻", "tips": "Élargissez les épaules, hauts structurés", "best_fits": ["épaules structurées", "layering haut"], "avoid": ["pantalons moulants", "skinny"]},
    # Non-binaire / Universel
    "androgyne": {"name": "Androgyne", "gender": "tous", "icon": "◇", "tips": "Silhouette fluide, coupes neutres, layering créatif", "best_fits": ["oversize", "layering", "unisexe"], "avoid": []},
    "athletic": {"name": "Athlétique", "gender": "tous", "icon": "💪", "tips": "Corps tonique - mettez en valeur avec des coupes ajustées ou sport", "best_fits": ["ajusté", "sportswear", "stretch"], "avoid": ["très ample", "sans forme"]}
}

# Height ranges
HEIGHT_RANGES = {
    "tres_petit": {"name": "Très petit", "range": "< 155 cm", "tips": "Privilégiez les lignes verticales, tailles hautes, monochrome"},
    "petit": {"name": "Petit", "range": "155-165 cm", "tips": "Tailles hautes, coupes ajustées, évitez les coupes trop longues"},
    "moyen": {"name": "Moyen", "range": "165-175 cm", "tips": "Tout vous va ! Équilibrez les proportions"},
    "grand": {"name": "Grand", "range": "175-185 cm", "tips": "Vous pouvez porter de l'oversize, breaks de couleur OK"},
    "tres_grand": {"name": "Très grand", "range": "> 185 cm", "tips": "Layering, blocs de couleur, n'hésitez pas sur les motifs"}
}

# Countries/Origins for style inspiration
COUNTRIES = {
    "france": {"name": "France", "flag": "🇫🇷", "style_note": "Élégance parisienne, minimalisme chic"},
    "italy": {"name": "Italie", "flag": "🇮🇹", "style_note": "Tailoring impeccable, couleurs terreuses"},
    "usa": {"name": "États-Unis", "flag": "🇺🇸", "style_note": "Casual cool, sportswear, denim"},
    "uk": {"name": "Royaume-Uni", "flag": "🇬🇧", "style_note": "British heritage, punk, streetwear"},
    "japan": {"name": "Japon", "flag": "🇯🇵", "style_note": "Avant-garde, minimalisme, streetwear technique"},
    "korea": {"name": "Corée du Sud", "flag": "🇰🇷", "style_note": "K-fashion, oversized, layering créatif"},
    "brazil": {"name": "Brésil", "flag": "🇧🇷", "style_note": "Couleurs vives, décontracté, fitness"},
    "morocco": {"name": "Maroc", "flag": "🇲🇦", "style_note": "Couleurs chaudes, motifs, artisanat"},
    "senegal": {"name": "Sénégal", "flag": "🇸🇳", "style_note": "Wax, couleurs vibrantes, élégance africaine"},
    "india": {"name": "Inde", "flag": "🇮🇳", "style_note": "Couleurs riches, broderies, fusion"},
    "china": {"name": "Chine", "flag": "🇨🇳", "style_note": "Streetwear moderne, luxe discret"},
    "nigeria": {"name": "Nigeria", "flag": "🇳🇬", "style_note": "Afrobeats style, prints audacieux"},
    "mexico": {"name": "Mexique", "flag": "🇲🇽", "style_note": "Couleurs festives, artisanat, western"},
    "spain": {"name": "Espagne", "flag": "🇪🇸", "style_note": "Passion, flamenco touches, méditerranéen"},
    "germany": {"name": "Allemagne", "flag": "🇩🇪", "style_note": "Fonctionnel, minimaliste, techno"},
    "sweden": {"name": "Suède", "flag": "🇸🇪", "style_note": "Scandinave, épuré, durable"},
    "other": {"name": "Autre", "flag": "🌍", "style_note": "Style international, fusion"}
}

# Styles
STYLES = {
    "casual": {"name": "Casual", "description": "Décontracté du quotidien"},
    "streetwear": {"name": "Streetwear", "description": "Urban, sneakers, hoodies"},
    "chic": {"name": "Chic", "description": "Élégant, raffiné"},
    "boheme": {"name": "Bohème", "description": "Libre, naturel, ethnique"},
    "sport": {"name": "Sportswear", "description": "Athleisure, confort"},
    "minimaliste": {"name": "Minimaliste", "description": "Épuré, basiques"},
    "vintage": {"name": "Vintage", "description": "Rétro, seconde main"},
    "rock": {"name": "Rock", "description": "Cuir, noir, attitude"},
    "preppy": {"name": "Preppy", "description": "BCBG, classique"},
    "avant_garde": {"name": "Avant-garde", "description": "Expérimental, créatif"}
}

CATEGORY_IMAGES = {
    "tshirt_manches_courtes": {"noir": "https://images.unsplash.com/photo-1696086152513-c74dc1d4b135?w=400&h=400&fit=crop", "blanc": "https://images.unsplash.com/photo-1670955100468-ea82f2f89c48?w=400&h=400&fit=crop", "default": "https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?w=400&h=400&fit=crop"},
    "pull": {"default": "https://images.unsplash.com/photo-1576871337622-98d48d1cf531?w=400&h=400&fit=crop"},
    "hoodie": {"default": "https://images.unsplash.com/photo-1622024276133-461ccc49d2c8?w=400&h=400&fit=crop"},
    "doudoune": {"default": "https://images.unsplash.com/photo-1544022613-e87ca75a784a?w=400&h=400&fit=crop"},
    "jean": {"default": "https://images.unsplash.com/photo-1631112213238-b1bafeaecff3?w=400&h=400&fit=crop"},
    "sneakers": {"default": "https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=400&h=400&fit=crop"},
}
DEFAULT_IMAGE = "https://images.unsplash.com/photo-1523381210434-271e8be1f52b?w=400&h=400&fit=crop"

def detect_category(text: str) -> str:
    text_lower = text.lower()
    for cat_id, cat_info in CATEGORIES.items():
        if "include_with" in cat_info:
            has_include = any(kw in text_lower for kw in cat_info.get("include_with", []))
            has_keyword = any(kw in text_lower for kw in cat_info["keywords"])
            if has_include and has_keyword:
                return cat_id
    best_match, best_score = None, 0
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
    text_lower = text.lower()
    detected = []
    for color_id, color_info in COLORS.items():
        if any(kw in text_lower for kw in color_info["keywords"]):
            detected.append(color_id)
    return detected if detected else ["noir"]

def detect_brand(text: str) -> Optional[str]:
    text_lower = text.lower()
    brands = ["stussy", "supreme", "nike", "adidas", "jordan", "carhartt", "the north face", "north face", "ralph lauren", "lacoste", "hugo boss", "gucci", "louis vuitton", "balenciaga", "off-white", "palm angels", "essentials", "fear of god", "yeezy", "new balance", "converse", "vans", "puma", "reebok", "asics", "timberland", "dr martens", "doc martens", "dickies", "levi's", "levis", "wrangler", "uniqlo", "zara", "h&m", "mango", "asos", "cos", "arket", "ami", "apc", "acne studios", "comme des garcons", "cdg"]
    for brand in brands:
        if brand in text_lower:
            return brand
    return None

def find_clothing_image(name: str, category: str, primary_color: str) -> str:
    if category in CATEGORY_IMAGES:
        cat_images = CATEGORY_IMAGES[category]
        if primary_color in cat_images:
            return cat_images[primary_color]
        if "default" in cat_images:
            return cat_images["default"]
    return DEFAULT_IMAGE

def get_category_group(category: str) -> str:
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
    style_tip: Optional[str] = None
    color_advice: Optional[str] = None
    fit_advice: Optional[str] = None

class OutfitReaction(BaseModel):
    outfit_id: str
    item_ids: List[str]
    reaction: str

class SmartAdjustRequest(BaseModel):
    feedback: str
    current_items: List[str]
    temperature: Optional[float] = None

class UserProfile(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    gender: str = "homme"
    country: str = "france"
    skin_tone: str = "miel"
    hair_color: str = "brun"
    eye_color: str = "marron"
    body_shape: str = "rectangle_h"
    height: str = "moyen"
    style_preference: str = "casual"
    city: str = "Paris"
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class UserProfileUpdate(BaseModel):
    gender: Optional[str] = None
    country: Optional[str] = None
    skin_tone: Optional[str] = None
    hair_color: Optional[str] = None
    eye_color: Optional[str] = None
    body_shape: Optional[str] = None
    height: Optional[str] = None
    style_preference: Optional[str] = None
    city: Optional[str] = None

# ==================== ROUTES ====================
@api_router.get("/")
async def root():
    return {"message": "Élan Personal Stylist API v3"}

@api_router.get("/profile-options")
async def get_profile_options():
    """Get all profile customization options"""
    return {
        "skin_tones": {k: {"name": v["name"], "hex": v["hex"], "undertone": v["undertone"]} for k, v in SKIN_TONES.items()},
        "hair_colors": HAIR_COLORS,
        "eye_colors": EYE_COLORS,
        "body_shapes": {k: {"name": v["name"], "gender": v["gender"], "icon": v["icon"], "tips": v["tips"]} for k, v in BODY_SHAPES.items()},
        "heights": HEIGHT_RANGES,
        "countries": COUNTRIES,
        "styles": STYLES
    }

@api_router.get("/parse-clothing")
async def parse_clothing(name: str):
    category = detect_category(name)
    colors = detect_colors(name)
    brand = detect_brand(name)
    return {"name": name, "category": category, "category_label": CATEGORIES[category]["label"], "colors": colors, "primary_color": colors[0] if colors else "noir", "brand": brand}

@api_router.post("/clothes", response_model=ClothingItem)
async def create_clothing(item: ClothingItemCreate):
    category = detect_category(item.name)
    colors = detect_colors(item.name)
    brand = detect_brand(item.name)
    primary_color = colors[0] if colors else "noir"
    cat_info = CATEGORIES[category]
    image = item.image if item.image and item.image.startswith('data:') else find_clothing_image(item.name, category, primary_color)
    clothing = ClothingItem(name=item.name, category=category, category_label=cat_info["label"], colors=colors, primary_color=primary_color, brand=brand, image=image, warmth=cat_info["warmth"], layer=cat_info["layer"])
    await db.clothes.insert_one(clothing.dict())
    return clothing

@api_router.get("/clothes", response_model=List[ClothingItem])
async def get_all_clothes():
    clothes = await db.clothes.find().to_list(1000)
    return [ClothingItem(**c) for c in clothes]

@api_router.delete("/clothes/{item_id}")
async def delete_clothing(item_id: str):
    result = await db.clothes.delete_one({"id": item_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Item not found")
    return {"message": "Item deleted"}

@api_router.get("/profile")
async def get_profile():
    profile = await db.profile.find_one({})
    if not profile:
        default_profile = UserProfile()
        await db.profile.insert_one(default_profile.dict())
        return default_profile
    return UserProfile(**profile)

@api_router.put("/profile")
async def update_profile(update: UserProfileUpdate):
    profile = await db.profile.find_one({})
    if not profile:
        new_profile = UserProfile(**{k: v for k, v in update.dict().items() if v is not None})
        await db.profile.insert_one(new_profile.dict())
        return new_profile
    update_data = {k: v for k, v in update.dict().items() if v is not None}
    update_data["updated_at"] = datetime.utcnow()
    await db.profile.update_one({}, {"$set": update_data})
    updated = await db.profile.find_one({})
    return UserProfile(**updated)

@api_router.get("/style-advice")
async def get_style_advice():
    """Get comprehensive style advice based on full profile"""
    profile = await db.profile.find_one({})
    if not profile:
        return {"message": "Créez d'abord votre profil"}
    
    skin_info = SKIN_TONES.get(profile.get("skin_tone", "miel"), SKIN_TONES["miel"])
    body_info = BODY_SHAPES.get(profile.get("body_shape", "rectangle_h"), BODY_SHAPES["rectangle_h"])
    height_info = HEIGHT_RANGES.get(profile.get("height", "moyen"), HEIGHT_RANGES["moyen"])
    country_info = COUNTRIES.get(profile.get("country", "france"), COUNTRIES["france"])
    hair_info = HAIR_COLORS.get(profile.get("hair_color", "brun"), HAIR_COLORS["brun"])
    eye_info = EYE_COLORS.get(profile.get("eye_color", "marron"), EYE_COLORS["marron"])
    
    return {
        "color_palette": {
            "skin_tone": skin_info["name"],
            "undertone": skin_info["undertone"],
            "best_colors": skin_info["best_colors"],
            "avoid_colors": skin_info.get("avoid", []),
            "hair_color": hair_info["name"],
            "eye_color": eye_info["name"]
        },
        "body_advice": {
            "shape": body_info["name"],
            "tips": body_info["tips"],
            "best_fits": body_info["best_fits"],
            "avoid": body_info.get("avoid", [])
        },
        "height_advice": {
            "range": height_info["range"],
            "tips": height_info["tips"]
        },
        "style_inspiration": {
            "country": country_info["name"],
            "flag": country_info["flag"],
            "style_note": country_info["style_note"]
        }
    }

@api_router.post("/generate-outfit", response_model=OutfitResponse)
async def generate_outfit(request: OutfitRequest):
    clothes = await db.clothes.find().to_list(1000)
    if not clothes:
        raise HTTPException(status_code=400, detail="Ajoutez d'abord des vêtements à votre garde-robe")
    
    profile = await db.profile.find_one({})
    temp = request.temperature or 20
    
    grouped = {}
    for c in clothes:
        item = ClothingItem(**c)
        group = get_category_group(item.category)
        if group not in grouped:
            grouped[group] = []
        grouped[group].append(item)
    
    outfit_items = []
    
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
    
    skin_tone = profile.get("skin_tone", "miel") if profile else "miel"
    best_colors = SKIN_TONES.get(skin_tone, {}).get("best_colors", [])
    
    def pick_weighted(items: List[ClothingItem], prefer_colors: List[str] = None) -> Optional[ClothingItem]:
        if not items:
            return None
        weights = []
        for item in items:
            base_weight = item.score + 1
            if prefer_colors and item.primary_color in prefer_colors:
                base_weight *= 2.5
            weights.append(base_weight)
        total = sum(weights)
        rand = random.random() * total
        cumul = 0
        for i, item in enumerate(items):
            cumul += weights[i]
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
        selected = pick_weighted(candidates, best_colors)
        if selected:
            outfit_items.append(selected)
    
    if not outfit_items:
        raise HTTPException(status_code=400, detail="Impossible de générer une tenue")
    
    # Generate personalized tips
    style_tip = None
    color_advice = None
    fit_advice = None
    
    if profile:
        skin_info = SKIN_TONES.get(skin_tone, {})
        body_shape = profile.get("body_shape", "rectangle_h")
        body_info = BODY_SHAPES.get(body_shape, {})
        
        outfit_colors = [item.primary_color for item in outfit_items]
        good_matches = [c for c in outfit_colors if c in skin_info.get("best_colors", [])]
        if good_matches:
            color_advice = f"✨ {', '.join(good_matches[:2]).replace('_', ' ').title()} sublime votre teint {skin_info.get('name', '')} !"
        
        if body_info:
            fit_advice = f"💡 {body_info.get('tips', '')}"
    
    return OutfitResponse(
        items=outfit_items,
        layers_count=len([i for i in outfit_items if get_category_group(i.category) in ["base_layer", "mid_layer", "outer_layer", "winter_layer"]]),
        warmth_level=warmth_level,
        style_tip=style_tip,
        color_advice=color_advice,
        fit_advice=fit_advice
    )

@api_router.post("/outfit/smart-adjust")
async def smart_adjust_outfit(request: SmartAdjustRequest):
    """AI-powered outfit adjustment with full profile awareness"""
    all_clothes = await db.clothes.find().to_list(1000)
    if not all_clothes:
        raise HTTPException(status_code=400, detail="No clothes")
    
    profile = await db.profile.find_one({})
    items_list = [ClothingItem(**c) for c in all_clothes]
    current_ids = set(request.current_items)
    
    # Get full profile info
    gender = profile.get("gender", "homme") if profile else "homme"
    skin_tone = profile.get("skin_tone", "miel") if profile else "miel"
    hair_color = profile.get("hair_color", "brun") if profile else "brun"
    eye_color = profile.get("eye_color", "marron") if profile else "marron"
    body_shape = profile.get("body_shape", "rectangle_h") if profile else "rectangle_h"
    height = profile.get("height", "moyen") if profile else "moyen"
    style_pref = profile.get("style_preference", "casual") if profile else "casual"
    country = profile.get("country", "france") if profile else "france"
    
    skin_info = SKIN_TONES.get(skin_tone, SKIN_TONES["miel"])
    body_info = BODY_SHAPES.get(body_shape, BODY_SHAPES["rectangle_h"])
    height_info = HEIGHT_RANGES.get(height, HEIGHT_RANGES["moyen"])
    country_info = COUNTRIES.get(country, COUNTRIES["france"])
    hair_info = HAIR_COLORS.get(hair_color, HAIR_COLORS["brun"])
    eye_info = EYE_COLORS.get(eye_color, EYE_COLORS["marron"])
    
    wardrobe_desc = []
    for item in items_list:
        is_good_color = item.primary_color in skin_info["best_colors"]
        wardrobe_desc.append({
            "id": item.id, "name": item.name, "category": item.category,
            "category_label": item.category_label, "colors": item.colors,
            "brand": item.brand, "warmth": item.warmth, "layer": item.layer,
            "group": get_category_group(item.category),
            "in_current_outfit": item.id in current_ids,
            "flattering_color": is_good_color
        })
    
    llm_key = os.environ.get('EMERGENT_LLM_KEY', '')
    if not llm_key:
        raise HTTPException(status_code=500, detail="LLM key not configured")
    
    try:
        gender_text = "un homme" if gender == "homme" else "une femme" if gender == "femme" else "une personne non-binaire"
        
        profile_description = f"""Tu conseilles {gender_text} avec ce profil complet:

🎨 COLORIMÉTRIE:
- Teint: {skin_info['name']} (sous-ton {skin_info['undertone']})
- Cheveux: {hair_info['name']}
- Yeux: {eye_info['name']}
- Couleurs idéales: {', '.join(skin_info['best_colors'])}
- À éviter: {', '.join(skin_info.get('avoid', []))}

👤 MORPHOLOGIE:
- Silhouette: {body_info['name']} {body_info['icon']}
- Conseil: {body_info['tips']}
- Coupes idéales: {', '.join(body_info['best_fits'])}
- À éviter: {', '.join(body_info.get('avoid', []))}

📏 TAILLE: {height_info['range']}
- Conseil: {height_info['tips']}

🌍 INSPIRATION: {country_info['flag']} {country_info['name']}
- Style: {country_info['style_note']}

💫 STYLE PRÉFÉRÉ: {style_pref}"""

        chat = LlmChat(
            api_key=llm_key,
            session_id=f"outfit-{uuid.uuid4()}",
            system_message=f"""Tu es un styliste personnel expert de renommée mondiale. 

{profile_description}

RÈGLES DE LAYERING:
1. TOUJOURS une base (t-shirt, chemise) - layer 1
2. Si "plus chaud": AJOUTER couche intermédiaire (pull, hoodie) - layer 2
3. Si très froid: AJOUTER couche externe (veste, doudoune) - layer 3/4
4. JAMAIS de veste SANS base en dessous!

RÈGLES DE STYLE PERSONNALISÉES:
- PRIVILÉGIER les vêtements avec "flattering_color": true (couleurs qui subliment ce teint)
- Respecter les conseils morpho: {body_info['tips']}
- Adapter à la taille: {height_info['tips']}
- Intégrer le style {style_pref} avec une touche {country_info['style_note']}

RÉPONSE JSON UNIQUEMENT:
{{"item_ids": ["id1", "id2", ...], "explanation": "conseil personnalisé court", "color_tip": "pourquoi ces couleurs te vont", "fit_tip": "conseil coupe/morpho"}}"""
        ).with_model("openai", "gpt-4o-mini")
        
        user_msg = UserMessage(
            text=f"""Feedback: "{request.feedback}"
Température: {request.temperature or 20}°C

Garde-robe disponible:
{json.dumps(wardrobe_desc, ensure_ascii=False, indent=2)}

Crée LA tenue parfaite pour ce profil avec layering logique et couleurs flatteuses."""
        )
        
        response_text = await chat.send_message(user_msg)
        logger.info(f"AI response: {response_text}")
        
        json_match = re.search(r'\{[^{}]*"item_ids"[^{}]*\}', response_text, re.DOTALL)
        if not json_match:
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
        
        if json_match:
            ai_result = json.loads(json_match.group())
            selected_ids = ai_result.get("item_ids", [])
            explanation = ai_result.get("explanation", "Tenue ajustée")
            color_tip = ai_result.get("color_tip", "")
            fit_tip = ai_result.get("fit_tip", "")
        else:
            raise ValueError("No JSON in response")
        
        selected_items = [item for item in items_list if item.id in selected_ids]
        if not selected_items:
            raise ValueError("No valid items")
        
        top_count = len([i for i in selected_items if get_category_group(i.category) in ["base_layer", "mid_layer", "outer_layer", "winter_layer"]])
        
        return {
            "items": [item.dict() for item in selected_items],
            "layers_count": top_count,
            "warmth_level": explanation,
            "outfit_id": str(uuid.uuid4()),
            "color_advice": f"🎨 {color_tip}" if color_tip else None,
            "fit_advice": f"👔 {fit_tip}" if fit_tip else None
        }
        
    except Exception as e:
        logger.error(f"AI adjust error: {e}")
        raise HTTPException(status_code=500, detail=f"Erreur IA: {str(e)}")

@api_router.post("/outfit/react")
async def react_to_outfit(reaction: OutfitReaction):
    score_map = {"like": 2, "neutral": 0, "dislike": -1}
    amount = score_map.get(reaction.reaction, 0)
    if amount != 0:
        for item_id in reaction.item_ids:
            await db.clothes.update_one({"id": item_id}, {"$inc": {"score": amount}})
    await db.reactions.insert_one({"outfit_id": reaction.outfit_id, "item_ids": reaction.item_ids, "reaction": reaction.reaction, "created_at": datetime.utcnow()})
    return {"message": "Reaction saved", "score_change": amount}

@api_router.get("/weather/{city}", response_model=WeatherResponse)
async def get_weather(city: str):
    try:
        async with httpx.AsyncClient() as http_client:
            response = await http_client.get(
                f"https://api.openweathermap.org/data/2.5/weather",
                params={"q": city, "appid": WEATHER_API_KEY, "units": "metric", "lang": "fr"}
            )
            data = response.json()
            if response.status_code != 200:
                raise HTTPException(status_code=400, detail="Ville non trouvée")
            return WeatherResponse(temperature=data["main"]["temp"], feels_like=data["main"].get("feels_like"), description=data["weather"][0]["description"], city=data["name"])
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Weather API error: {e}")
        raise HTTPException(status_code=500, detail="Service météo indisponible")

class ShoppingRequest(BaseModel):
    temperature: Optional[float] = None
    occasion: Optional[str] = None  # casual, work, soiree, sport

STORE_SEARCH_URLS = {
    "zalando": "https://www.zalando.fr/catalogue/?q=",
    "asos": "https://www.asos.com/fr/search/?q=",
    "nike": "https://www.nike.com/fr/w?q=",
    "hm": "https://www2.hm.com/fr_fr/search-results.html?q=",
    "zara": "https://www.zara.com/fr/fr/search?searchTerm=",
    "uniqlo": "https://www.uniqlo.com/fr/fr/search?q=",
}

@api_router.post("/shopping-outfit")
async def generate_shopping_outfit(request: ShoppingRequest):
    """AI generates a full outfit suggestion with real product links to buy"""
    profile = await db.profile.find_one({})
    if not profile:
        profile = UserProfile().dict()
    
    gender = profile.get("gender", "homme")
    skin_tone = profile.get("skin_tone", "miel")
    hair_color = profile.get("hair_color", "brun")
    eye_color = profile.get("eye_color", "marron")
    body_shape = profile.get("body_shape", "rectangle_h")
    height = profile.get("height", "moyen")
    style_pref = profile.get("style_preference", "casual")
    country = profile.get("country", "france")
    
    skin_info = SKIN_TONES.get(skin_tone, SKIN_TONES["miel"])
    body_info = BODY_SHAPES.get(body_shape, BODY_SHAPES["rectangle_h"])
    height_info = HEIGHT_RANGES.get(height, HEIGHT_RANGES["moyen"])
    country_info = COUNTRIES.get(country, COUNTRIES["france"])
    hair_info = HAIR_COLORS.get(hair_color, HAIR_COLORS["brun"])
    eye_info = EYE_COLORS.get(eye_color, EYE_COLORS["marron"])
    
    temp = request.temperature or 20
    occasion = request.occasion or "casual"
    
    llm_key = os.environ.get('EMERGENT_LLM_KEY', '')
    if not llm_key:
        raise HTTPException(status_code=500, detail="LLM key not configured")
    
    try:
        gender_text = "un homme" if gender == "homme" else "une femme" if gender == "femme" else "une personne non-binaire"
        gender_section = "homme" if gender == "homme" else "femme" if gender == "femme" else "unisexe"
        
        chat = LlmChat(
            api_key=llm_key,
            session_id=f"shopping-{uuid.uuid4()}",
            system_message=f"""Tu es un personal shopper expert. Tu recommandes des VRAIS produits à acheter pour {gender_text}.

PROFIL CLIENT:
- Teint: {skin_info['name']} (sous-ton {skin_info['undertone']})
- Cheveux: {hair_info['name']}, Yeux: {eye_info['name']}
- Couleurs idéales: {', '.join(skin_info['best_colors'])}
- Silhouette: {body_info['name']} - {body_info['tips']}
- Taille: {height_info['range']} - {height_info['tips']}
- Style: {style_pref}
- Inspiration: {country_info['flag']} {country_info['style_note']}

RÈGLES:
1. Propose 5-7 articles pour une tenue COMPLÈTE avec layering logique
2. Chaque article doit être un VRAI produit de marque réaliste (Nike, Zara, H&M, Uniqlo, COS, Levi's, Adidas, New Balance, The North Face, etc.)
3. Donne le nom exact du produit, la marque, la couleur, le prix estimé en EUR
4. Choisis des couleurs qui SUBLIMENT ce teint ({skin_info['name']})
5. Adapte les coupes à la morphologie ({body_info['name']})
6. Occasion: {occasion}

RÉPONSE JSON UNIQUEMENT (pas de texte avant/après):
{{
  "items": [
    {{
      "name": "nom produit exact",
      "brand": "marque",
      "color": "couleur",
      "category": "haut/pull/veste/manteau/bas/chaussures/accessoire",
      "price": 49.99,
      "size_tip": "conseil taille pour cette morphologie",
      "search_query": "requête de recherche courte pour trouver ce produit"
    }}
  ],
  "total_price": 250,
  "style_summary": "description courte du look",
  "color_explanation": "pourquoi ces couleurs sont parfaites pour ce teint",
  "fit_explanation": "pourquoi ces coupes sont adaptées à cette morphologie"
}}"""
        ).with_model("openai", "gpt-4o-mini")
        
        user_msg = UserMessage(
            text=f"Température: {temp}°C. Occasion: {occasion}. Genre: {gender_section}. Propose une tenue complète à acheter."
        )
        
        response_text = await chat.send_message(user_msg)
        logger.info(f"Shopping AI response: {response_text}")
        
        # Parse JSON response
        json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
        if not json_match:
            raise ValueError("No JSON in response")
        
        ai_result = json.loads(json_match.group())
        items = ai_result.get("items", [])
        
        # Enrich items with store links and search images
        enriched_items = []
        for item in items:
            query = item.get("search_query", f"{item.get('brand', '')} {item.get('name', '')}")
            query_encoded = query.replace(" ", "+")
            brand_lower = item.get("brand", "").lower()
            
            # Generate store links
            store_links = []
            store_links.append({"store": "Zalando", "url": f"{STORE_SEARCH_URLS['zalando']}{query_encoded}", "icon": "🛒"})
            store_links.append({"store": "ASOS", "url": f"{STORE_SEARCH_URLS['asos']}{query_encoded}", "icon": "🛍️"})
            
            if brand_lower in ["nike", "jordan", "air force", "air max"]:
                store_links.insert(0, {"store": "Nike", "url": f"{STORE_SEARCH_URLS['nike']}{query_encoded}", "icon": "✓"})
            elif brand_lower in ["h&m", "hm"]:
                store_links.insert(0, {"store": "H&M", "url": f"{STORE_SEARCH_URLS['hm']}{query_encoded}", "icon": "🏪"})
            elif brand_lower in ["zara"]:
                store_links.insert(0, {"store": "Zara", "url": f"{STORE_SEARCH_URLS['zara']}{query_encoded}", "icon": "🏬"})
            elif brand_lower in ["uniqlo"]:
                store_links.insert(0, {"store": "Uniqlo", "url": f"{STORE_SEARCH_URLS['uniqlo']}{query_encoded}", "icon": "🇯🇵"})
            
            # Category-based image
            cat = item.get("category", "haut").lower()
            color = item.get("color", "").lower()
            image = DEFAULT_IMAGE
            if "haut" in cat or "t-shirt" in cat:
                image = CATEGORY_IMAGES.get("tshirt_manches_courtes", {}).get("default", DEFAULT_IMAGE)
            elif "pull" in cat or "sweat" in cat:
                image = CATEGORY_IMAGES.get("pull", {}).get("default", DEFAULT_IMAGE)
            elif "hoodie" in cat:
                image = CATEGORY_IMAGES.get("hoodie", {}).get("default", DEFAULT_IMAGE)
            elif "veste" in cat or "blouson" in cat:
                image = CATEGORY_IMAGES.get("doudoune", {}).get("default", DEFAULT_IMAGE)
            elif "manteau" in cat or "doudoune" in cat:
                image = CATEGORY_IMAGES.get("doudoune", {}).get("default", DEFAULT_IMAGE)
            elif "jean" in cat or "pantalon" in cat or "bas" in cat:
                image = CATEGORY_IMAGES.get("jean", {}).get("default", DEFAULT_IMAGE)
            elif "chaussure" in cat or "sneaker" in cat or "boot" in cat:
                image = CATEGORY_IMAGES.get("sneakers", {}).get("default", DEFAULT_IMAGE)
            
            enriched_items.append({
                "name": item.get("name", ""),
                "brand": item.get("brand", ""),
                "color": item.get("color", ""),
                "category": item.get("category", ""),
                "price": item.get("price", 0),
                "size_tip": item.get("size_tip", ""),
                "image": image,
                "store_links": store_links
            })
        
        return {
            "items": enriched_items,
            "total_price": ai_result.get("total_price", sum(i.get("price", 0) for i in items)),
            "style_summary": ai_result.get("style_summary", ""),
            "color_explanation": ai_result.get("color_explanation", ""),
            "fit_explanation": ai_result.get("fit_explanation", ""),
            "outfit_id": str(uuid.uuid4())
        }
        
    except json.JSONDecodeError as e:
        logger.error(f"JSON parse error: {e}, raw: {response_text[:500]}")
        raise HTTPException(status_code=500, detail="Erreur de parsing IA")
    except Exception as e:
        logger.error(f"Shopping AI error: {e}")
        raise HTTPException(status_code=500, detail=f"Erreur IA: {str(e)}")

app.include_router(api_router)
app.add_middleware(CORSMiddleware, allow_credentials=True, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
