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
from ddgs import DDGS
import asyncio
from concurrent.futures import ThreadPoolExecutor

_executor = ThreadPoolExecutor(max_workers=3)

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

# Official brand store URLs
BRAND_STORES = {
    "nike": {"name": "Nike.com", "url": "https://www.nike.com/fr/w?q=", "icon": "✓"},
    "adidas": {"name": "Adidas.com", "url": "https://www.adidas.fr/search?q=", "icon": "⫽"},
    "zara": {"name": "Zara.com", "url": "https://www.zara.com/fr/fr/search?searchTerm=", "icon": "🏬"},
    "h&m": {"name": "H&M.com", "url": "https://www2.hm.com/fr_fr/search-results.html?q=", "icon": "🏪"},
    "hm": {"name": "H&M.com", "url": "https://www2.hm.com/fr_fr/search-results.html?q=", "icon": "🏪"},
    "uniqlo": {"name": "Uniqlo.com", "url": "https://www.uniqlo.com/fr/fr/search?q=", "icon": "🇯🇵"},
    "levi's": {"name": "Levi's.com", "url": "https://www.levi.com/FR/fr_FR/search?q=", "icon": "®"},
    "levis": {"name": "Levi's.com", "url": "https://www.levi.com/FR/fr_FR/search?q=", "icon": "®"},
    "the north face": {"name": "NorthFace.com", "url": "https://www.thenorthface.fr/search?q=", "icon": "🏔"},
    "north face": {"name": "NorthFace.com", "url": "https://www.thenorthface.fr/search?q=", "icon": "🏔"},
    "new balance": {"name": "NewBalance.com", "url": "https://www.newbalance.fr/search?q=", "icon": "NB"},
    "converse": {"name": "Converse.com", "url": "https://www.converse.com/fr/search?q=", "icon": "★"},
    "vans": {"name": "Vans.com", "url": "https://www.vans.fr/search?q=", "icon": "◇"},
    "puma": {"name": "Puma.com", "url": "https://fr.puma.com/fr/fr/search?q=", "icon": "🐆"},
    "cos": {"name": "COS.com", "url": "https://www.cos.com/fr-fr/search?q=", "icon": "○"},
    "lacoste": {"name": "Lacoste.com", "url": "https://www.lacoste.com/fr/search?q=", "icon": "🐊"},
    "ralph lauren": {"name": "RalphLauren.com", "url": "https://www.ralphlauren.fr/fr/search?q=", "icon": "🐴"},
    "timberland": {"name": "Timberland.com", "url": "https://www.timberland.fr/search?q=", "icon": "🌲"},
    "carhartt": {"name": "Carhartt.com", "url": "https://www.carhartt-wip.com/fr/search?q=", "icon": "C"},
    "dr martens": {"name": "DrMartens.com", "url": "https://www.drmartens.com/fr/fr/search?q=", "icon": "🥾"},
    "doc martens": {"name": "DrMartens.com", "url": "https://www.drmartens.com/fr/fr/search?q=", "icon": "🥾"},
    "tommy hilfiger": {"name": "Tommy.com", "url": "https://fr.tommy.com/search?q=", "icon": "🏁"},
    "calvin klein": {"name": "CalvinKlein.com", "url": "https://www.calvinklein.fr/search?q=", "icon": "CK"},
    "mango": {"name": "Mango.com", "url": "https://shop.mango.com/fr/recherche?q=", "icon": "🥭"},
    "pull&bear": {"name": "Pull&Bear.com", "url": "https://www.pullandbear.com/fr/recherche?q=", "icon": "🐻"},
    "bershka": {"name": "Bershka.com", "url": "https://www.bershka.com/fr/recherche?q=", "icon": "B"},
    "massimo dutti": {"name": "MassimoDutti.com", "url": "https://www.massimodutti.com/fr/recherche?q=", "icon": "MD"},
    "arket": {"name": "Arket.com", "url": "https://www.arket.com/fr-fr/search?q=", "icon": "A"},
    "stussy": {"name": "Stussy.com", "url": "https://www.stussy.com/search?q=", "icon": "S"},
}

# Product-specific image bank
PRODUCT_IMAGES = {
    # T-shirts
    "tshirt_white": "https://images.unsplash.com/photo-1620799139507-2a76f79a2f4d?w=400&h=400&fit=crop",
    "tshirt_black": "https://images.unsplash.com/photo-1583743814966-8936f5b7be1a?w=400&h=400&fit=crop",
    "tshirt_color": "https://images.unsplash.com/photo-1529374255404-311a2a4f1fd9?w=400&h=400&fit=crop",
    "tshirt_default": "https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?w=400&h=400&fit=crop",
    # Chemises
    "chemise_white": "https://images.unsplash.com/photo-1598033129183-c4f50c736f10?w=400&h=400&fit=crop",
    "chemise_blue": "https://images.unsplash.com/photo-1596755094514-f87e34085b2c?w=400&h=400&fit=crop",
    "chemise_default": "https://images.unsplash.com/photo-1598033129183-c4f50c736f10?w=400&h=400&fit=crop",
    # Pulls & Sweats
    "pull_default": "https://images.unsplash.com/photo-1576871337622-98d48d1cf531?w=400&h=400&fit=crop",
    "sweat_default": "https://images.unsplash.com/photo-1556821840-3a63f95609a7?w=400&h=400&fit=crop",
    "hoodie_black": "https://images.unsplash.com/photo-1680292783974-a9a336c10366?w=400&h=400&fit=crop",
    "hoodie_default": "https://images.unsplash.com/photo-1614214191247-5b2d3a734f1b?w=400&h=400&fit=crop",
    # Vestes
    "bomber_default": "https://images.unsplash.com/photo-1551028719-00167b16eac5?w=400&h=400&fit=crop",
    "blazer_default": "https://images.unsplash.com/photo-1507679799987-c73779587ccf?w=400&h=400&fit=crop",
    "doudoune_black": "https://images.unsplash.com/photo-1614031679232-0dae776a72ee?w=400&h=400&fit=crop",
    "doudoune_default": "https://images.unsplash.com/photo-1557418669-db3f781a58c0?w=400&h=400&fit=crop",
    "veste_jean": "https://images.unsplash.com/photo-1576995853123-5a10305d93c0?w=400&h=400&fit=crop",
    "manteau_default": "https://images.unsplash.com/photo-1544022613-e87ca75a784a?w=400&h=400&fit=crop",
    "parka_default": "https://images.unsplash.com/photo-1557418669-db3f781a58c0?w=400&h=400&fit=crop",
    # Bas
    "jean_blue": "https://images.unsplash.com/photo-1602293589930-45aad59ba3ab?w=400&h=400&fit=crop",
    "jean_black": "https://images.unsplash.com/photo-1541099649105-f69ad21f3246?w=400&h=400&fit=crop",
    "jean_default": "https://images.unsplash.com/photo-1602293589930-45aad59ba3ab?w=400&h=400&fit=crop",
    "chino_beige": "https://images.unsplash.com/photo-1473966968600-fa801b869a1a?w=400&h=400&fit=crop",
    "pantalon_black": "https://images.unsplash.com/photo-1624378439575-d8705ad7ae80?w=400&h=400&fit=crop",
    "pantalon_default": "https://images.unsplash.com/photo-1664565797569-107cfbe6682f?w=400&h=400&fit=crop",
    "cargo_default": "https://images.unsplash.com/photo-1624378439575-d8705ad7ae80?w=400&h=400&fit=crop",
    "jogging_default": "https://images.unsplash.com/photo-1552902875-9ac1f9fe0c08?w=400&h=400&fit=crop",
    "short_default": "https://images.unsplash.com/photo-1591195853828-11db59a44f6b?w=400&h=400&fit=crop",
    # Chaussures
    "sneakers_white": "https://images.unsplash.com/photo-1656164753657-8ff832063a71?w=400&h=400&fit=crop",
    "sneakers_black": "https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=400&h=400&fit=crop",
    "sneakers_nike": "https://images.pexels.com/photos/9853347/pexels-photo-9853347.jpeg?auto=compress&cs=tinysrgb&w=400&h=400&fit=crop",
    "sneakers_default": "https://images.pexels.com/photos/12611637/pexels-photo-12611637.jpeg?auto=compress&cs=tinysrgb&w=400&h=400&fit=crop",
    "boots_default": "https://images.unsplash.com/photo-1608256246200-53e635b5b65f?w=400&h=400&fit=crop",
    "mocassins_default": "https://images.unsplash.com/photo-1533867617858-e7b97e060509?w=400&h=400&fit=crop",
    "derbies_default": "https://images.unsplash.com/photo-1614252235316-8c857d38b5f4?w=400&h=400&fit=crop",
    # Accessoires
    "casquette_default": "https://images.unsplash.com/photo-1588850561407-ed78c282e89b?w=400&h=400&fit=crop",
    "bonnet_default": "https://images.unsplash.com/photo-1576871337622-98d48d1cf531?w=400&h=400&fit=crop",
    "sac_default": "https://images.unsplash.com/photo-1548036328-c9fa89d128fa?w=400&h=400&fit=crop",
    "montre_default": "https://images.unsplash.com/photo-1524805444758-089113d48a6d?w=400&h=400&fit=crop",
    "lunettes_default": "https://images.unsplash.com/photo-1572635196237-14b3f281503f?w=400&h=400&fit=crop",
    "echarpe_default": "https://images.unsplash.com/photo-1520903920243-00d872a2d1c9?w=400&h=400&fit=crop",
    "ceinture_default": "https://images.unsplash.com/photo-1553062407-98eeb64c6a62?w=400&h=400&fit=crop",
}

def search_product_image(query: str) -> str:
    """Find product image from curated bank based on keywords"""
    q = query.lower()
    
    # Map keywords to curated high-quality images
    IMG_MAP = {
        # T-shirts
        ("t-shirt", "tee", "tshirt"): {
            "white": "https://images.unsplash.com/photo-1581655353564-df123a1eb820?w=400&h=400&fit=crop",
            "black": "https://images.unsplash.com/photo-1583743814966-8936f5b7be1a?w=400&h=400&fit=crop",
            "_default": "https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?w=400&h=400&fit=crop",
        },
        # Polo
        ("polo",): {
            "_default": "https://images.pexels.com/photos/6840337/pexels-photo-6840337.jpeg?auto=compress&cs=tinysrgb&w=400&h=400&fit=crop",
        },
        # Chemise / Shirt
        ("chemise", "shirt", "button"): {
            "white": "https://images.unsplash.com/photo-1580981440054-9dbd7d830a6b?w=400&h=400&fit=crop",
            "_default": "https://images.pexels.com/photos/13094187/pexels-photo-13094187.jpeg?auto=compress&cs=tinysrgb&w=400&h=400&fit=crop",
        },
        # Pull / Sweater
        ("pull", "sweater", "tricot", "knit"): {
            "_default": "https://images.unsplash.com/photo-1576871337622-98d48d1cf531?w=400&h=400&fit=crop",
        },
        # Sweat / Sweatshirt
        ("sweat", "crewneck"): {
            "_default": "https://images.unsplash.com/photo-1556821840-3a63f95609a7?w=400&h=400&fit=crop",
        },
        # Hoodie
        ("hoodie", "capuche", "hooded"): {
            "_default": "https://images.pexels.com/photos/29996244/pexels-photo-29996244.jpeg?auto=compress&cs=tinysrgb&w=400&h=400&fit=crop",
        },
        # Doudoune / Puffer
        ("doudoune", "puffer", "down jacket", "parka"): {
            "_default": "https://images.pexels.com/photos/16430970/pexels-photo-16430970.jpeg?auto=compress&cs=tinysrgb&w=400&h=400&fit=crop",
        },
        # Manteau / Coat / Trench
        ("manteau", "coat", "trench"): {
            "_default": "https://images.unsplash.com/photo-1544022613-e87ca75a784a?w=400&h=400&fit=crop",
        },
        # Veste en jean / Denim jacket
        ("denim jacket", "veste jean", "jean jacket"): {
            "_default": "https://images.unsplash.com/photo-1611312449408-fcece27cdbb7?w=400&h=400&fit=crop",
        },
        # Bomber / Jacket / Veste
        ("bomber", "jacket", "veste", "blouson"): {
            "_default": "https://images.unsplash.com/photo-1551028719-00167b16eac5?w=400&h=400&fit=crop",
        },
        # Blazer
        ("blazer",): {
            "_default": "https://images.unsplash.com/photo-1717730798531-6a62ed43b871?w=400&h=400&fit=crop",
        },
        # Jean
        ("jean", "denim"): {
            "black": "https://images.unsplash.com/photo-1718252540511-e958742e4165?w=400&h=400&fit=crop",
            "_default": "https://images.unsplash.com/photo-1602293589930-45aad59ba3ab?w=400&h=400&fit=crop",
        },
        # Chino
        ("chino",): {
            "_default": "https://images.unsplash.com/photo-1473966968600-fa801b869a1a?w=400&h=400&fit=crop",
        },
        # Cargo
        ("cargo",): {
            "_default": "https://images.pexels.com/photos/11716436/pexels-photo-11716436.jpeg?auto=compress&cs=tinysrgb&w=400&h=400&fit=crop",
        },
        # Pantalon / Pants
        ("pantalon", "pants", "trouser"): {
            "_default": "https://images.unsplash.com/photo-1624378439575-d8705ad7ae80?w=400&h=400&fit=crop",
        },
        # Jogging
        ("jogging", "jogger", "sweatpant", "track"): {
            "_default": "https://images.unsplash.com/photo-1552902875-9ac1f9fe0c08?w=400&h=400&fit=crop",
        },
        # Short
        ("short", "bermuda"): {
            "_default": "https://images.unsplash.com/photo-1621496503717-095a410e1566?w=400&h=400&fit=crop",
        },
        # Sneakers
        ("sneaker", "basket", "air force", "air max", "ultraboost", "new balance"): {
            "white": "https://images.unsplash.com/photo-1626379616459-b2ce1d9decbc?w=400&h=400&fit=crop",
            "black": "https://images.unsplash.com/photo-1491553895911-0055eca6402d?w=400&h=400&fit=crop",
            "_default": "https://images.pexels.com/photos/12611637/pexels-photo-12611637.jpeg?auto=compress&cs=tinysrgb&w=400&h=400&fit=crop",
        },
        # Boots
        ("boot", "bottine", "timberland", "dr martens", "ranger"): {
            "_default": "https://images.unsplash.com/photo-1608256246200-53e635b5b65f?w=400&h=400&fit=crop",
        },
        # Sandales
        ("sandale", "tong", "claquette", "flip flop", "mule"): {
            "_default": "https://images.unsplash.com/photo-1692536631218-ce4264088abe?w=400&h=400&fit=crop",
        },
        # Lunettes
        ("lunette", "sunglasses", "ray-ban", "ray ban"): {
            "_default": "https://images.unsplash.com/photo-1572635196237-14b3f281503f?w=400&h=400&fit=crop",
        },
        # Bonnet
        ("bonnet", "beanie"): {
            "_default": "https://images.unsplash.com/photo-1576871337632-b9aef4c17ab9?w=400&h=400&fit=crop",
        },
        # Écharpe
        ("écharpe", "echarpe", "scarf", "foulard"): {
            "_default": "https://images.pexels.com/photos/6630873/pexels-photo-6630873.jpeg?auto=compress&cs=tinysrgb&w=400&h=400&fit=crop",
        },
        # Sac
        ("sac", "bag", "tote", "sacoche", "backpack"): {
            "_default": "https://images.unsplash.com/photo-1605733513597-a8f8341084e6?w=400&h=400&fit=crop",
        },
        # Casquette / Cap
        ("casquette", "cap", "snapback"): {
            "_default": "https://images.unsplash.com/photo-1588850561407-ed78c282e89b?w=400&h=400&fit=crop",
        },
        # Montre
        ("montre", "watch"): {
            "_default": "https://images.unsplash.com/photo-1524805444758-089113d48a6d?w=400&h=400&fit=crop",
        },
        # Ceinture
        ("ceinture", "belt"): {
            "_default": "https://images.unsplash.com/photo-1553062407-98eeb64c6a62?w=400&h=400&fit=crop",
        },
    }
    
    for keywords, color_map in IMG_MAP.items():
        if any(kw in q for kw in keywords):
            # Try color-specific
            for color_key, url in color_map.items():
                if color_key != "_default" and color_key in q:
                    return url
            return color_map["_default"]
    
    return DEFAULT_IMAGE

def search_images_batch(queries: list) -> list:
    """Search multiple product images"""
    results = []
    for q in queries:
        results.append(search_product_image(q))
    return results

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

MÉTÉO - C'EST CRITIQUE, ADAPTE LA TENUE:
- Température actuelle: {temp}°C
- Si < 5°C: Doudoune/manteau + pull + sous-couche + bonnet/écharpe. PAS de t-shirt seul!
- Si 5-12°C: Veste chaude + pull ou hoodie + base. Layering 3 couches minimum.
- Si 12-18°C: Veste légère + t-shirt ou chemise. 2 couches.
- Si 18-25°C: T-shirt ou chemise légère. Pas de veste. Matières légères.
- Si > 25°C: Short/t-shirt léger. Sandales possibles. Pas de couches superflues.

RÈGLES:
1. Propose 5-7 articles pour une tenue COMPLÈTE adaptée à {temp}°C
2. Chaque article = VRAI produit de marque (Nike, Zara, H&M, Uniqlo, COS, Levi's, Adidas, New Balance, The North Face, etc.)
3. Nom exact du produit, marque, couleur, prix estimé en EUR
4. Couleurs qui SUBLIMENT ce teint ({skin_info['name']})
5. Coupes adaptées à la morphologie ({body_info['name']})
6. search_query = "marque + nom produit + couleur" (pour trouver le vrai produit en image)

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
      "search_query": "marque nom-produit couleur"
    }}
  ],
  "total_price": 250,
  "style_summary": "description courte du look adaptée à {temp}°C",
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
        
        # Enrich items with store links and product images
        enriched_items = []
        for item in items:
            query = item.get("search_query", f"{item.get('brand', '')} {item.get('name', '')}")
            query_encoded = query.replace(" ", "+")
            brand_lower = item.get("brand", "").lower()
            item_name = item.get("name", "")
            item_color = item.get("color", "")
            item_cat = item.get("category", "")
            
            # Find best matching product image from curated bank
            search_query = item.get("search_query", f"{item.get('brand', '')} {item.get('name', '')}")
            image = search_product_image(f"{search_query} {item.get('color', '')} {item.get('category', '')}")
            
            # Build store links - official store FIRST, then marketplaces
            store_links = []
            
            # Check for official brand store
            official_store = None
            for brand_key, store_info in BRAND_STORES.items():
                if brand_key in brand_lower:
                    official_store = store_info
                    break
            
            if official_store:
                store_links.append({
                    "store": official_store["name"],
                    "url": f"{official_store['url']}{query_encoded}",
                    "icon": official_store["icon"],
                    "official": True
                })
            
            # Add marketplaces
            store_links.append({"store": "Zalando", "url": f"https://www.zalando.fr/catalogue/?q={query_encoded}", "icon": "🛒", "official": False})
            store_links.append({"store": "ASOS", "url": f"https://www.asos.com/fr/search/?q={query_encoded}", "icon": "🛍️", "official": False})
            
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

class WishlistItem(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    brand: str
    color: str
    category: str
    price: float
    size_tip: str = ""
    image: str
    store_links: list = []
    created_at: datetime = Field(default_factory=datetime.utcnow)

class WishlistItemCreate(BaseModel):
    name: str
    brand: str
    color: str
    category: str
    price: float
    size_tip: str = ""
    image: str
    store_links: list = []

@api_router.get("/wishlist")
async def get_wishlist():
    """Get all wishlist items"""
    items = await db.wishlist.find({}, {"_id": 0}).to_list(1000)
    return items

@api_router.post("/wishlist")
async def add_to_wishlist(item: WishlistItemCreate):
    """Add item to wishlist"""
    wl_item = WishlistItem(**item.dict())
    await db.wishlist.insert_one(wl_item.dict())
    return wl_item.dict()

@api_router.delete("/wishlist/{item_id}")
async def remove_from_wishlist(item_id: str):
    """Remove item from wishlist"""
    result = await db.wishlist.delete_one({"id": item_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Item not found")
    return {"message": "Removed from wishlist"}

app.include_router(api_router)
app.add_middleware(CORSMiddleware, allow_credentials=True, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
