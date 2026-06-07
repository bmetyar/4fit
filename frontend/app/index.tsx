import React, { useState, useEffect, useCallback, useRef } from 'react';
import {
  View, Text, StyleSheet, TouchableOpacity, TextInput, ScrollView,
  Image, Alert, ActivityIndicator, Modal, Platform, KeyboardAvoidingView,
  Keyboard, RefreshControl, Dimensions, Linking,
} from 'react-native';
import { StatusBar } from 'expo-status-bar';
import { Ionicons } from '@expo/vector-icons';
import * as ImagePicker from 'expo-image-picker';
import { SafeAreaView } from 'react-native-safe-area-context';

const API = process.env.EXPO_PUBLIC_BACKEND_URL || '';
const W = Dimensions.get('window').width;

interface ClothingItem {
  id: string; name: string; category: string; category_label: string;
  colors: string[]; primary_color: string; brand?: string;
  image: string | null; score: number; warmth: number; layer: number;
}
interface Weather { temperature: number; description: string; city: string; feels_like?: number; }
interface OutfitRes { items: ClothingItem[]; layers_count: number; warmth_level: string; outfit_id: string; style_tip?: string; color_advice?: string; fit_advice?: string; }
interface ParsedInfo { category_label: string; colors: string[]; primary_color: string; brand?: string; }
interface Profile {
  gender: string; country: string; skin_tone: string; hair_color: string;
  eye_color: string; body_shape: string; height: string; style_preference: string; city: string;
}
interface ShopItem {
  name: string; brand: string; color: string; category: string;
  price: number; size_tip: string; image: string;
  store_links: { store: string; url: string; icon: string }[];
}
interface ShopOutfit {
  items: ShopItem[]; total_price: number; style_summary: string;
  color_explanation: string; fit_explanation: string; outfit_id: string;
}

const CH: Record<string, string> = {
  noir:'#1a1a1a',blanc:'#fff',gris:'#6b7280',gris_clair:'#d1d5db',gris_fonce:'#374151',
  bleu:'#3b82f6',bleu_marine:'#1e3a5f',bleu_ciel:'#7dd3fc',bleu_roi:'#1d4ed8',
  turquoise:'#14b8a6',rouge:'#ef4444',bordeaux:'#7f1d1d',rose:'#ec4899',corail:'#f97316',
  saumon:'#fda4af',vert:'#22c55e',vert_fonce:'#166534',vert_olive:'#65a30d',
  vert_menthe:'#86efac',jaune:'#eab308',orange:'#f97316',moutarde:'#ca8a04',
  or:'#fbbf24',beige:'#d4a574',marron:'#78350f',camel:'#b45309',taupe:'#78716c',
  chocolat:'#451a03',kaki:'#4d7c0f',violet:'#8b5cf6',mauve:'#a855f7',prune:'#581c87',
  argent:'#c0c0c0',multicolore:'#ff00ff',
};

const GROUPS: Record<string, string[]> = {
  base_layer:['tshirt_manches_courtes','tshirt_manches_longues','polo','chemise','debardeur','robe','crop_top','blouse'],
  mid_layer:['pull','sweat','hoodie','cardigan','surchemise'],
  outer_layer:['veste_legere','blazer','bomber','jean_jacket'],
  winter_layer:['doudoune','manteau','parka','trench'],
  bottoms:['jean','pantalon','jogging','short','cargo','jupe'],
  shoes:['sneakers','boots','mocassins','derbies','sandales','talons'],
  headwear:['casquette','bonnet','chapeau'],
  accessories:['echarpe','ceinture','sac','montre','lunettes','gants','bijoux'],
};
const GL: Record<string,string> = {
  base_layer:'Hauts',mid_layer:'Pulls & Sweats',outer_layer:'Vestes',
  winter_layer:'Manteaux',bottoms:'Bas',shoes:'Chaussures',
  headwear:'Coiffes',accessories:'Accessoires',
};

// =============== PROFILE OPTIONS ===============
const SKIN_TONES = [
  { id: 'porcelaine', name: 'Porcelaine', hex: '#FFF5E6' },
  { id: 'ivoire', name: 'Ivoire', hex: '#FFECD4' },
  { id: 'peche', name: 'Pêche', hex: '#FFE0BD' },
  { id: 'beige_clair', name: 'Beige clair', hex: '#E8D4B8' },
  { id: 'miel', name: 'Miel', hex: '#D4A574' },
  { id: 'olive', name: 'Olive', hex: '#C68642' },
  { id: 'cannelle', name: 'Cannelle', hex: '#A67B5B' },
  { id: 'caramel', name: 'Caramel', hex: '#8D5524' },
  { id: 'noisette', name: 'Noisette', hex: '#7B4B2A' },
  { id: 'chocolat', name: 'Chocolat', hex: '#5C3317' },
  { id: 'cafe', name: 'Café', hex: '#4A2C17' },
  { id: 'ebene', name: 'Ébène', hex: '#3B1F0F' },
];

const HAIR_COLORS = [
  { id: 'noir', name: 'Noir', hex: '#1a1a1a' },
  { id: 'brun_fonce', name: 'Brun foncé', hex: '#3D2314' },
  { id: 'brun', name: 'Brun', hex: '#5C4033' },
  { id: 'chatain', name: 'Châtain', hex: '#8B7355' },
  { id: 'chatain_clair', name: 'Châtain clair', hex: '#A67B5B' },
  { id: 'blond_fonce', name: 'Blond foncé', hex: '#B89B72' },
  { id: 'blond', name: 'Blond', hex: '#D4B896' },
  { id: 'blond_clair', name: 'Blond clair', hex: '#E8D4B8' },
  { id: 'blond_platine', name: 'Platine', hex: '#F5F5DC' },
  { id: 'roux', name: 'Roux', hex: '#A45A2A' },
  { id: 'auburn', name: 'Auburn', hex: '#6F3E2A' },
  { id: 'gris', name: 'Gris', hex: '#9CA3AF' },
  { id: 'blanc', name: 'Blanc', hex: '#F5F5F5' },
  { id: 'colore', name: 'Coloré', hex: '#FF69B4' },
];

const EYE_COLORS = [
  { id: 'noir', name: 'Noir', hex: '#1a1a1a' },
  { id: 'marron_fonce', name: 'Marron foncé', hex: '#3D2314' },
  { id: 'marron', name: 'Marron', hex: '#634E34' },
  { id: 'noisette', name: 'Noisette', hex: '#8B7355' },
  { id: 'vert', name: 'Vert', hex: '#4A7C59' },
  { id: 'vert_gris', name: 'Vert-gris', hex: '#6B8E6B' },
  { id: 'bleu', name: 'Bleu', hex: '#4A90D9' },
  { id: 'bleu_clair', name: 'Bleu clair', hex: '#87CEEB' },
  { id: 'bleu_gris', name: 'Bleu-gris', hex: '#6699CC' },
  { id: 'gris', name: 'Gris', hex: '#708090' },
  { id: 'ambre', name: 'Ambre', hex: '#FFBF00' },
];

const BODY_SHAPES_F = [
  { id: 'sablier', name: 'Sablier', icon: '⌛', image: 'https://static.prod-images.emergentagent.com/jobs/add4836d-874c-4e1f-bcea-e22b2df29723/images/9fb9e083a2cea4f2ad60515ce088c4a8e1255178acdf3f4cd58f5afd12b3bbbd.png' },
  { id: 'poire', name: 'Poire', icon: '🍐', image: 'https://static.prod-images.emergentagent.com/jobs/add4836d-874c-4e1f-bcea-e22b2df29723/images/e927b377163afbffd7b3889fa634c7c01bea146888b695e3c30472836356998b.png' },
  { id: 'pomme', name: 'Pomme', icon: '🍎', image: 'https://static.prod-images.emergentagent.com/jobs/add4836d-874c-4e1f-bcea-e22b2df29723/images/19a885a76bca2ff4cefd9b061cd0fa8d36f9d6d98d863262f8de96461c382cee.png' },
  { id: 'rectangle', name: 'Rectangle', icon: '▬', image: 'https://static.prod-images.emergentagent.com/jobs/add4836d-874c-4e1f-bcea-e22b2df29723/images/6b3b1654f6f4f292e39564d272c011cc79decccc3d1ad32a66947011f70c58b1.png' },
  { id: 'triangle_inverse', name: 'Triangle inversé', icon: '▼', image: 'https://static.prod-images.emergentagent.com/jobs/add4836d-874c-4e1f-bcea-e22b2df29723/images/fb82dd10faefb62c256bbec1c1034b92f76fc9d57d306c909a83e42ff1f1a145.png' },
];

const BODY_SHAPES_M = [
  { id: 'trapeze', name: 'Trapèze / V', icon: '🔺', image: 'https://static.prod-images.emergentagent.com/jobs/add4836d-874c-4e1f-bcea-e22b2df29723/images/1f0604485d2419dab604c349ea36dc698bdb424290c81bb9110706d165735305.png' },
  { id: 'rectangle_h', name: 'Rectangle / H', icon: '▬', image: 'https://static.prod-images.emergentagent.com/jobs/add4836d-874c-4e1f-bcea-e22b2df29723/images/c9bab231c804033ffa1d58ca945faf95658d25f05b7052fb36072b88b22eae02.png' },
  { id: 'oval', name: 'Ovale / O', icon: '⬭', image: 'https://static.prod-images.emergentagent.com/jobs/add4836d-874c-4e1f-bcea-e22b2df29723/images/c42d2b5e6a611957dc7e905c9539bf37f22369c7a7921d9d8d4b85ad8c4835a0.png' },
  { id: 'triangle_h', name: 'Triangle / A', icon: '🔻', image: 'https://static.prod-images.emergentagent.com/jobs/add4836d-874c-4e1f-bcea-e22b2df29723/images/e57df3f0c35ebfb48b71eb08309b1e8b87b4221f06f1bb858a6644e277aa7bc4.png' },
];

const BODY_SHAPES_ALL = [
  { id: 'androgyne', name: 'Androgyne', icon: '◇', image: 'https://static.prod-images.emergentagent.com/jobs/add4836d-874c-4e1f-bcea-e22b2df29723/images/c9bab231c804033ffa1d58ca945faf95658d25f05b7052fb36072b88b22eae02.png' },
  { id: 'athletic', name: 'Athlétique', icon: '💪', image: 'https://static.prod-images.emergentagent.com/jobs/add4836d-874c-4e1f-bcea-e22b2df29723/images/da134d559d6886b9563392f308e4829e70741311343dba8a4597b996c4be04e6.png' },
];

const HEIGHTS = [
  { id: 'tres_petit', name: '< 155cm', label: 'Très petit' },
  { id: 'petit', name: '155-165', label: 'Petit' },
  { id: 'moyen', name: '165-175', label: 'Moyen' },
  { id: 'grand', name: '175-185', label: 'Grand' },
  { id: 'tres_grand', name: '> 185cm', label: 'Très grand' },
];

const COUNTRIES = [
  { id: 'france', flag: '🇫🇷', name: 'France' },
  { id: 'italy', flag: '🇮🇹', name: 'Italie' },
  { id: 'usa', flag: '🇺🇸', name: 'USA' },
  { id: 'uk', flag: '🇬🇧', name: 'UK' },
  { id: 'japan', flag: '🇯🇵', name: 'Japon' },
  { id: 'korea', flag: '🇰🇷', name: 'Corée' },
  { id: 'morocco', flag: '🇲🇦', name: 'Maroc' },
  { id: 'senegal', flag: '🇸🇳', name: 'Sénégal' },
  { id: 'nigeria', flag: '🇳🇬', name: 'Nigeria' },
  { id: 'brazil', flag: '🇧🇷', name: 'Brésil' },
  { id: 'india', flag: '🇮🇳', name: 'Inde' },
  { id: 'china', flag: '🇨🇳', name: 'Chine' },
  { id: 'mexico', flag: '🇲🇽', name: 'Mexique' },
  { id: 'spain', flag: '🇪🇸', name: 'Espagne' },
  { id: 'germany', flag: '🇩🇪', name: 'Allemagne' },
  { id: 'sweden', flag: '🇸🇪', name: 'Suède' },
  { id: 'other', flag: '🌍', name: 'Autre' },
];

const STYLES = [
  { id: 'casual', name: 'Casual', icon: 'shirt-outline' },
  { id: 'streetwear', name: 'Streetwear', icon: 'flame-outline' },
  { id: 'chic', name: 'Chic', icon: 'diamond-outline' },
  { id: 'boheme', name: 'Bohème', icon: 'leaf-outline' },
  { id: 'sport', name: 'Sport', icon: 'fitness-outline' },
  { id: 'minimaliste', name: 'Minimal', icon: 'remove-outline' },
  { id: 'vintage', name: 'Vintage', icon: 'time-outline' },
  { id: 'rock', name: 'Rock', icon: 'skull-outline' },
  { id: 'preppy', name: 'Preppy', icon: 'school-outline' },
  { id: 'avant_garde', name: 'Avant-garde', icon: 'color-wand-outline' },
];

const GENDERS = [
  { id: 'homme', name: 'Homme', icon: 'man' },
  { id: 'femme', name: 'Femme', icon: 'woman' },
  { id: 'non_binaire', name: 'Non-binaire', icon: 'person' },
];

// =============== SECTION COMPONENT ===============
function ProfileSectionTitle({ title, subtitle }: { title: string; subtitle?: string }) {
  return (
    <View style={ps.sectionHead}>
      <Text style={ps.sectionTitle}>{title}</Text>
      {subtitle && <Text style={ps.sectionSub}>{subtitle}</Text>}
    </View>
  );
}

// =============== MAIN APP ===============
export default function App() {
  const [clothes, setClothes] = useState<ClothingItem[]>([]);
  const [weather, setWeather] = useState<Weather|null>(null);
  const [loading, setLoading] = useState(false);
  const [adjusting, setAdjusting] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [tab, setTab] = useState<'outfit'|'wardrobe'|'profile'>('outfit');
  const [showAdd, setShowAdd] = useState(false);
  const [showCity, setShowCity] = useState(false);
  const [outfit, setOutfit] = useState<OutfitRes|null>(null);
  const [reacted, setReacted] = useState<string|null>(null);
  const [feedbackText, setFeedbackText] = useState('');
  const [newName, setNewName] = useState('');
  const [newImage, setNewImage] = useState<string|null>(null);
  const [newCity, setNewCity] = useState('');
  const [parsedInfo, setParsedInfo] = useState<ParsedInfo|null>(null);
  const [wardrobeTab, setWardrobeTab] = useState<'category'|'brand'>('category');
  const [outfitMode, setOutfitMode] = useState<'wardrobe'|'shopping'>('wardrobe');
  const [shopOutfit, setShopOutfit] = useState<ShopOutfit|null>(null);
  const [shopLoading, setShopLoading] = useState(false);
  const [profile, setProfile] = useState<Profile>({
    gender:'homme', country:'france', skin_tone:'miel', hair_color:'brun',
    eye_color:'marron', body_shape:'rectangle_h', height:'moyen',
    style_preference:'casual', city:'Paris'
  });
  const [styleAdvice, setStyleAdvice] = useState<any>(null);
  const [wishlist, setWishlist] = useState<ShopItem[]>([]);
  const [wishlistIds, setWishlistIds] = useState<Set<string>>(new Set());

  const fetchData = useCallback(async () => {
    try {
      const [cRes, pRes] = await Promise.all([fetch(`${API}/api/clothes`), fetch(`${API}/api/profile`)]);
      if (cRes.ok) setClothes(await cRes.json());
      if (pRes.ok) {
        const p = await pRes.json();
        setProfile(p);
        fetchWeather(p.city);
        fetchStyleAdvice();
        fetchWishlist();
      }
    } catch(e) { console.error(e); }
  }, []);

  const fetchWeather = async (c: string) => {
    try { const r = await fetch(`${API}/api/weather/${encodeURIComponent(c)}`); if(r.ok) setWeather(await r.json()); } catch(e) {}
  };

  const fetchStyleAdvice = async () => {
    try { const r = await fetch(`${API}/api/style-advice`); if(r.ok) setStyleAdvice(await r.json()); } catch(e) {}
  };

  const fetchWishlist = async () => {
    try {
      const r = await fetch(`${API}/api/wishlist`);
      if (r.ok) {
        const items = await r.json();
        setWishlist(items);
        setWishlistIds(new Set(items.map((i: any) => `${i.brand}-${i.name}`)));
      }
    } catch(e) {}
  };

  const toggleWishlist = async (item: ShopItem) => {
    const key = `${item.brand}-${item.name}`;
    if (wishlistIds.has(key)) {
      // Remove
      const wlItem = wishlist.find(w => `${w.brand}-${w.name}` === key);
      if (wlItem && (wlItem as any).id) {
        try { await fetch(`${API}/api/wishlist/${(wlItem as any).id}`, {method:'DELETE'}); } catch(e) {}
      }
      setWishlistIds(prev => { const n = new Set(prev); n.delete(key); return n; });
      setWishlist(prev => prev.filter(w => `${w.brand}-${w.name}` !== key));
    } else {
      // Add
      try {
        const r = await fetch(`${API}/api/wishlist`, {
          method:'POST', headers:{'Content-Type':'application/json'},
          body: JSON.stringify(item)
        });
        if (r.ok) {
          const saved = await r.json();
          setWishlist(prev => [...prev, saved]);
          setWishlistIds(prev => new Set(prev).add(key));
        }
      } catch(e) {}
    }
  };

  useEffect(() => { fetchData(); }, [fetchData]);

  useEffect(() => {
    const t = setTimeout(() => {
      if (newName.length >= 3) {
        fetch(`${API}/api/parse-clothing?name=${encodeURIComponent(newName)}`)
          .then(r => r.ok ? r.json() : null).then(d => d && setParsedInfo(d)).catch(() => {});
      } else setParsedInfo(null);
    }, 500);
    return () => clearTimeout(t);
  }, [newName]);

  const updateProfile = async (updates: Partial<Profile>) => {
    const newProfile = { ...profile, ...updates };
    setProfile(newProfile);
    try {
      await fetch(`${API}/api/profile`, { method:'PUT', headers:{'Content-Type':'application/json'}, body: JSON.stringify(updates) });
      if (updates.city) fetchWeather(updates.city);
      fetchStyleAdvice();
    } catch(e) {}
  };

  const addClothing = async () => {
    if (!newName.trim()) return;
    setLoading(true);
    try {
      const r = await fetch(`${API}/api/clothes`, { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({ name: newName.trim(), image: newImage }) });
      if (r.ok) { setClothes([...clothes, await r.json()]); setNewName(''); setNewImage(null); setParsedInfo(null); setShowAdd(false); }
    } catch(e) { Alert.alert('Erreur', "Impossible d'ajouter"); }
    setLoading(false);
  };

  const deleteClothing = async (id: string) => {
    try { await fetch(`${API}/api/clothes/${id}`, {method:'DELETE'}); setClothes(clothes.filter(c=>c.id!==id)); } catch(e) {}
  };

  const generateOutfit = async () => {
    if (!weather) return;
    setLoading(true); setReacted(null);
    try {
      const r = await fetch(`${API}/api/generate-outfit`, { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({ temperature: weather.temperature }) });
      if (r.ok) setOutfit(await r.json());
      else { const e = await r.json(); Alert.alert('', e.detail || 'Erreur'); }
    } catch(e) { Alert.alert('', 'Erreur de connexion'); }
    setLoading(false);
  };

  const reactToOutfit = async (reaction: string) => {
    if (!outfit || reacted) return;
    setReacted(reaction);
    try { await fetch(`${API}/api/outfit/react`, { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({ outfit_id: outfit.outfit_id, item_ids: outfit.items.map(i=>i.id), reaction }) }); } catch(e) {}
  };

  const sendFeedback = async () => {
    if (!feedbackText.trim() || !outfit) return;
    Keyboard.dismiss();
    const fb = feedbackText.trim();
    setFeedbackText('');
    setAdjusting(true);
    try {
      const r = await fetch(`${API}/api/outfit/smart-adjust`, { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({ feedback: fb, current_items: outfit.items.map(i=>i.id), temperature: weather?.temperature || 20 }) });
      if (r.ok) { setOutfit(await r.json()); setReacted(null); }
      else { const err = await r.json(); Alert.alert('Erreur', err.detail || "Impossible d'ajuster"); }
    } catch(e) { Alert.alert('Erreur', 'Connexion échouée'); }
    setAdjusting(false);
  };

  const pickImage = async () => {
    const r = await ImagePicker.launchImageLibraryAsync({ mediaTypes: ImagePicker.MediaTypeOptions.Images, allowsEditing:true, aspect:[1,1], quality:0.5, base64:true });
    if (!r.canceled && r.assets[0].base64) setNewImage(`data:image/jpeg;base64,${r.assets[0].base64}`);
  };

  const generateShoppingOutfit = async () => {
    setShopLoading(true); setShopOutfit(null);
    try {
      const r = await fetch(`${API}/api/shopping-outfit`, {
        method:'POST', headers:{'Content-Type':'application/json'},
        body: JSON.stringify({ temperature: weather?.temperature || 20 })
      });
      if (r.ok) setShopOutfit(await r.json());
      else { const e = await r.json(); Alert.alert('', e.detail || 'Erreur'); }
    } catch(e) { Alert.alert('', 'Erreur de connexion'); }
    setShopLoading(false);
  };

  const openLink = (url: string) => { Linking.openURL(url).catch(() => {}); };

  const grouped = clothes.reduce((acc, item) => {
    let g = 'accessories';
    for (const [k, cats] of Object.entries(GROUPS)) { if (cats.includes(item.category)) { g = k; break; } }
    if (!acc[g]) acc[g] = {};
    const bk = item.brand || 'Autres';
    if (!acc[g][bk]) acc[g][bk] = [];
    acc[g][bk].push(item);
    return acc;
  }, {} as Record<string, Record<string, ClothingItem[]>>);

  const brandGrouped = clothes.reduce((acc, item) => {
    const bk = item.brand || 'Sans marque';
    if (!acc[bk]) acc[bk] = [];
    acc[bk].push(item);
    return acc;
  }, {} as Record<string, ClothingItem[]>);

  const weatherIcon = weather && weather.temperature < 10 ? 'snow' : weather && weather.temperature < 20 ? 'cloud' : 'sunny';
  const sortedOutfitItems = outfit ? [...outfit.items].sort((a, b) => a.layer - b.layer) : [];

  const bodyShapes = profile.gender === 'femme' ? [...BODY_SHAPES_F, ...BODY_SHAPES_ALL]
    : profile.gender === 'homme' ? [...BODY_SHAPES_M, ...BODY_SHAPES_ALL]
    : [...BODY_SHAPES_ALL, ...BODY_SHAPES_F, ...BODY_SHAPES_M];

  return (
    <View style={s.root}>
      <StatusBar style="dark" />
      <SafeAreaView style={s.safe}>
        <KeyboardAvoidingView behavior={Platform.OS==='ios'?'padding':'height'} style={{flex:1}}>
          {/* Header */}
          <View style={s.header}>
            <Text style={s.logo}>Élan</Text>
            <TouchableOpacity testID="city-btn" style={s.weatherPill} onPress={()=>setShowCity(true)}>
              {weather ? (
                <><Ionicons name={weatherIcon as any} size={16} color="#1D1D1F" /><Text style={s.weatherT}>{weather.city} · {Math.round(weather.temperature)}°</Text></>
              ) : <ActivityIndicator size="small" color="#86868B" />}
            </TouchableOpacity>
          </View>

          {/* Tabs */}
          <View style={s.tabBar}>
            {[{id:'outfit' as const,icon:'sparkles',label:'Tenue'},{id:'wardrobe' as const,icon:'shirt-outline',label:'Garde-robe'},{id:'profile' as const,icon:'person-outline',label:'Profil'}].map(t=>(
              <TouchableOpacity key={t.id} testID={`tab-${t.id}`} style={[s.tabBtn, tab===t.id&&s.tabActive]} onPress={()=>setTab(t.id)}>
                <Ionicons name={t.icon as any} size={16} color={tab===t.id?'#1D1D1F':'#8E8E93'} />
                <Text style={[s.tabText, tab===t.id&&s.tabTextActive]}>{t.label}</Text>
                {t.id==='wardrobe' && <View style={s.badge}><Text style={s.badgeT}>{clothes.length}</Text></View>}
              </TouchableOpacity>
            ))}
          </View>

          <ScrollView contentContainerStyle={s.scroll} refreshControl={<RefreshControl refreshing={refreshing} onRefresh={async()=>{setRefreshing(true);await fetchData();setRefreshing(false);}} tintColor="#1D1D1F" />} keyboardShouldPersistTaps="handled">
            {/* ============ OUTFIT TAB ============ */}
            {tab === 'outfit' && (
              <>
                {/* Mode Toggle */}
                <View style={s.modeToggle}>
                  <TouchableOpacity testID="mode-wardrobe" style={[s.modeBtn, outfitMode==='wardrobe'&&s.modeBtnActive]} onPress={()=>setOutfitMode('wardrobe')}>
                    <Ionicons name="shirt-outline" size={16} color={outfitMode==='wardrobe'?'#fff':'#1D1D1F'} />
                    <Text style={[s.modeBtnT, outfitMode==='wardrobe'&&s.modeBtnTActive]}>Ma garde-robe</Text>
                  </TouchableOpacity>
                  <TouchableOpacity testID="mode-shopping" style={[s.modeBtn, outfitMode==='shopping'&&s.modeBtnActive]} onPress={()=>setOutfitMode('shopping')}>
                    <Ionicons name="bag-outline" size={16} color={outfitMode==='shopping'?'#fff':'#1D1D1F'} />
                    <Text style={[s.modeBtnT, outfitMode==='shopping'&&s.modeBtnTActive]}>Shopping</Text>
                  </TouchableOpacity>
                </View>

                {outfitMode === 'wardrobe' ? (
                  <>
                    <TouchableOpacity testID="generate-btn" style={s.genBtn} onPress={generateOutfit} disabled={loading}>
                      {loading ? <ActivityIndicator color="#fff" /> : (<><Ionicons name="sparkles" size={20} color="#fff" style={{marginRight:8}} /><Text style={s.genBtnT}>Générer ma tenue</Text></>)}
                    </TouchableOpacity>

                    {outfit && (
                      <View style={s.outfitCard}>
                        <View style={s.outfitHead}>
                          <Text style={s.outfitTitle}>Ta tenue</Text>
                          <View style={s.outfitPill}><Text style={s.outfitPillT}>{outfit.layers_count} couche{outfit.layers_count>1?'s':''}</Text></View>
                        </View>
                        <View style={s.warmthRow}><Ionicons name="thermometer-outline" size={16} color="#86868B" /><Text style={s.warmthText}>{outfit.warmth_level}</Text></View>
                        {outfit.color_advice && <View style={[s.tipBox, {backgroundColor:'#FFF3E0'}]}><Text style={[s.tipText, {color:'#E65100'}]}>{outfit.color_advice}</Text></View>}
                        {outfit.fit_advice && <View style={[s.tipBox, {backgroundColor:'#E8F5E9'}]}><Text style={[s.tipText, {color:'#2E7D32'}]}>{outfit.fit_advice}</Text></View>}

                        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={s.outfitScroll}>
                          {sortedOutfitItems.map((item, i) => (
                            <View key={item.id+i} style={s.outfitItem}>
                              <Image source={{uri:item.image||''}} style={s.outfitImg} />
                              <Text style={s.outfitName} numberOfLines={2}>{item.name}</Text>
                              <Text style={s.outfitCat}>{item.category_label}</Text>
                              <View style={s.layerBadge}><Text style={s.layerBadgeT}>L{item.layer}</Text></View>
                            </View>
                          ))}
                        </ScrollView>

                        <View style={s.reactions}>
                          <TouchableOpacity testID="react-dislike" style={[s.reactBtn, s.reactDislike, reacted==='dislike'&&s.reactDislikeActive]} onPress={()=>reactToOutfit('dislike')}><Ionicons name="close" size={24} color={reacted==='dislike'?'#fff':'#FF3B30'} /></TouchableOpacity>
                          <TouchableOpacity testID="react-neutral" style={[s.reactBtn, s.reactNeutral, reacted==='neutral'&&s.reactNeutralActive]} onPress={()=>reactToOutfit('neutral')}><Ionicons name="refresh" size={24} color={reacted==='neutral'?'#fff':'#8E8E93'} /></TouchableOpacity>
                          <TouchableOpacity testID="react-like" style={[s.reactBtn, s.reactLike, reacted==='like'&&s.reactLikeActive]} onPress={()=>reactToOutfit('like')}><Ionicons name="heart" size={24} color={reacted==='like'?'#fff':'#34C759'} /></TouchableOpacity>
                        </View>

                        <View style={s.feedbackRow}>
                          <TextInput testID="feedback-input" style={s.feedbackInput} placeholder="plus chaud, plus pro, plus streetwear..." placeholderTextColor="#A1A1A6" value={feedbackText} onChangeText={setFeedbackText} returnKeyType="send" blurOnSubmit onSubmitEditing={sendFeedback} editable={!adjusting} />
                          {adjusting ? <View style={s.feedbackLoading}><ActivityIndicator size="small" color="#1D1D1F" /></View>
                            : <TouchableOpacity testID="feedback-send" style={s.feedbackSend} onPress={sendFeedback}><Ionicons name="arrow-up-circle" size={34} color={feedbackText.trim()?'#1D1D1F':'#D1D1D6'} /></TouchableOpacity>}
                        </View>
                        <Text style={s.feedbackHint}>Appuyez sur Entrée pour ajuster instantanément</Text>
                      </View>
                    )}

                    {!outfit && !loading && (
                      <View style={s.emptyOutfit}>
                        <Ionicons name="sparkles" size={56} color="#D1D1D6" />
                        <Text style={s.emptyTitle}>Prêt à styliser</Text>
                        <Text style={s.emptyT}>Votre tenue parfaite basée sur la météo, votre teint, morphologie et style</Text>
                      </View>
                    )}
                  </>
                ) : (
                  /* ===== SHOPPING MODE ===== */
                  <>
                    <TouchableOpacity testID="shop-generate-btn" style={s.shopBtn} onPress={generateShoppingOutfit} disabled={shopLoading}>
                      {shopLoading ? <ActivityIndicator color="#fff" /> : (<><Ionicons name="bag-handle" size={20} color="#fff" style={{marginRight:8}} /><Text style={s.genBtnT}>Trouver ma tenue</Text></>)}
                    </TouchableOpacity>

                    {shopOutfit && (
                      <View style={s.outfitCard}>
                        <View style={s.outfitHead}>
                          <Text style={s.outfitTitle}>Shopping</Text>
                          <View style={s.pricePill}><Text style={s.pricePillT}>~{shopOutfit.total_price}€</Text></View>
                        </View>
                        
                        <Text style={s.shopSummary}>{shopOutfit.style_summary}</Text>
                        
                        {shopOutfit.color_explanation && <View style={[s.tipBox, {backgroundColor:'#FFF3E0'}]}><Text style={[s.tipText, {color:'#E65100'}]}>🎨 {shopOutfit.color_explanation}</Text></View>}
                        {shopOutfit.fit_explanation && <View style={[s.tipBox, {backgroundColor:'#E8F5E9'}]}><Text style={[s.tipText, {color:'#2E7D32'}]}>👔 {shopOutfit.fit_explanation}</Text></View>}
                        
                        {shopOutfit.items.map((item, i) => (
                          <View key={i} style={s.shopCard}>
                            <Image source={{uri: item.image}} style={s.shopImg} />
                            <View style={s.shopInfo}>
                              <View style={s.shopTopRow}>
                                <View style={{flex:1}}>
                                  <Text style={s.shopBrand}>{item.brand}</Text>
                                  <Text style={s.shopName}>{item.name}</Text>
                                </View>
                                <TouchableOpacity testID={`wishlist-${i}`} style={s.wishBtn} onPress={()=>toggleWishlist(item)}>
                                  <Ionicons name={wishlistIds.has(`${item.brand}-${item.name}`) ? 'heart' : 'heart-outline'} size={22} color={wishlistIds.has(`${item.brand}-${item.name}`) ? '#FF3B30' : '#C7C7CC'} />
                                </TouchableOpacity>
                              </View>
                              <Text style={s.shopColor}>{item.color} · {item.category}</Text>
                              <Text style={s.shopPrice}>{item.price}€</Text>
                              {item.size_tip ? <Text style={s.shopSizeTip}>{item.size_tip}</Text> : null}
                              <ScrollView horizontal showsHorizontalScrollIndicator={false} style={s.shopLinks}>
                                {item.store_links.map((link: any, j: number) => (
                                  <TouchableOpacity key={j} testID={`shop-link-${i}-${j}`} style={[s.shopLinkBtn, link.official && s.shopLinkBtnOfficial]} onPress={()=>openLink(link.url)}>
                                    <Text style={s.shopLinkIcon}>{link.icon}</Text>
                                    <Text style={s.shopLinkText}>{link.store}</Text>
                                    <Ionicons name="open-outline" size={12} color="#fff" />
                                  </TouchableOpacity>
                                ))}
                              </ScrollView>
                            </View>
                          </View>
                        ))}
                      </View>
                    )}

                    {!shopOutfit && !shopLoading && (
                      <View style={s.emptyOutfit}>
                        <Ionicons name="bag-outline" size={56} color="#D1D1D6" />
                        <Text style={s.emptyTitle}>Mode Shopping</Text>
                        <Text style={s.emptyT}>L'IA vous propose des tenues complètes avec des liens directs vers Zalando, Nike, ASOS et plus</Text>
                      </View>
                    )}
                  </>
                )}
              </>
            )}

            {/* ============ WARDROBE TAB ============ */}
            {tab === 'wardrobe' && (
              <>
                {/* Wishlist Section */}
                {wishlist.length > 0 && (
                  <View style={s.wSection}>
                    <View style={s.wishHeader}>
                      <Text style={s.wSectionTitle}>♥ Wishlist <Text style={s.wSectionCount}>{wishlist.length}</Text></Text>
                    </View>
                    {wishlist.map((item: any, i: number) => (
                      <View key={item.id || i} style={s.wCard}>
                        <Image source={{uri: item.image || ''}} style={s.wCardImg} />
                        <View style={s.wCardInfo}>
                          <Text style={s.wCardName}>{item.brand} - {item.name}</Text>
                          <Text style={s.wCardCat}>{item.color} · {item.price}€</Text>
                        </View>
                        <TouchableOpacity style={s.wCardDel} onPress={async ()=>{
                          if (item.id) { try { await fetch(`${API}/api/wishlist/${item.id}`, {method:'DELETE'}); } catch(e) {} }
                          setWishlist(prev => prev.filter(w => (w as any).id !== item.id));
                          setWishlistIds(prev => { const n = new Set(prev); n.delete(`${item.brand}-${item.name}`); return n; });
                        }}>
                          <Ionicons name="heart-dislike-outline" size={18} color="#FF3B30" />
                        </TouchableOpacity>
                      </View>
                    ))}
                  </View>
                )}

                <View style={s.wTabBar}>
                  <TouchableOpacity style={[s.wTabBtn, wardrobeTab==='category'&&s.wTabActive]} onPress={()=>setWardrobeTab('category')}><Text style={[s.wTabText, wardrobeTab==='category'&&s.wTabTextActive]}>Catégories</Text></TouchableOpacity>
                  <TouchableOpacity style={[s.wTabBtn, wardrobeTab==='brand'&&s.wTabActive]} onPress={()=>setWardrobeTab('brand')}><Text style={[s.wTabText, wardrobeTab==='brand'&&s.wTabTextActive]}>Marques</Text></TouchableOpacity>
                </View>
                {clothes.length === 0 ? (
                  <View style={s.emptyOutfit}><Ionicons name="shirt-outline" size={56} color="#D1D1D6" /><Text style={s.emptyTitle}>Garde-robe vide</Text><Text style={s.emptyT}>Ajoutez vos vêtements avec le bouton +</Text></View>
                ) : wardrobeTab === 'category' ? (
                  Object.entries(grouped).map(([group, brands]) => {
                    const total = Object.values(brands).reduce((s,a)=>s+a.length,0);
                    return (<View key={group} style={s.wSection}><Text style={s.wSectionTitle}>{GL[group]||group} <Text style={s.wSectionCount}>{total}</Text></Text>
                      {Object.values(brands).flat().map(item => (
                        <View key={item.id} style={s.wCard}>
                          <Image source={{uri:item.image||''}} style={s.wCardImg} />
                          <View style={s.wCardInfo}><Text style={s.wCardName}>{item.name}</Text><Text style={s.wCardCat}>{item.category_label}{item.brand ? ` · ${item.brand}` : ''}</Text>
                            <View style={s.wCardColors}>{item.colors.slice(0,4).map((c,i)=><View key={i} style={[s.colorDot,{backgroundColor:CH[c]||'#ccc'}]} />)}{item.score > 0 && <Text style={s.wCardScore}>♥ {item.score}</Text>}</View>
                          </View>
                          <TouchableOpacity style={s.wCardDel} onPress={()=>deleteClothing(item.id)}><Ionicons name="trash-outline" size={18} color="#FF3B30" /></TouchableOpacity>
                        </View>
                      ))}
                    </View>);
                  })
                ) : (
                  Object.entries(brandGrouped).sort(([a],[b])=>a==='Sans marque'?1:b==='Sans marque'?-1:a.localeCompare(b)).map(([brand, items]) => (
                    <View key={brand} style={s.wSection}><Text style={s.wSectionTitle}>{brand.charAt(0).toUpperCase()+brand.slice(1)} <Text style={s.wSectionCount}>{items.length}</Text></Text>
                      {items.map(item => (<View key={item.id} style={s.wCard}><Image source={{uri:item.image||''}} style={s.wCardImg} /><View style={s.wCardInfo}><Text style={s.wCardName}>{item.name}</Text><Text style={s.wCardCat}>{item.category_label}</Text></View><TouchableOpacity style={s.wCardDel} onPress={()=>deleteClothing(item.id)}><Ionicons name="trash-outline" size={18} color="#FF3B30" /></TouchableOpacity></View>))}
                    </View>
                  ))
                )}
              </>
            )}

            {/* ============ PROFILE TAB ============ */}
            {tab === 'profile' && (
              <>
                <View style={ps.profileHeader}>
                  <View style={[ps.avatarRing, {borderColor: SKIN_TONES.find(t=>t.id===profile.skin_tone)?.hex || '#D4A574'}]}>
                    <View style={[ps.avatarInner, {backgroundColor: SKIN_TONES.find(t=>t.id===profile.skin_tone)?.hex || '#D4A574'}]}>
                      <Ionicons name={profile.gender==='femme'?'woman':profile.gender==='homme'?'man':'person'} size={36} color="#fff" />
                    </View>
                  </View>
                  <Text style={ps.profileTitle}>Mon Profil Style</Text>
                  <Text style={ps.profileSub}>L'IA utilise toutes ces infos pour des tenues parfaites</Text>
                </View>

                {/* GENRE */}
                <ProfileSectionTitle title="Genre" />
                <View style={ps.chipRow}>
                  {GENDERS.map(g => (
                    <TouchableOpacity key={g.id} testID={`gender-${g.id}`} style={[ps.chip, profile.gender===g.id&&ps.chipActive]} onPress={()=>updateProfile({gender:g.id})}>
                      <Ionicons name={g.icon as any} size={18} color={profile.gender===g.id?'#fff':'#1D1D1F'} />
                      <Text style={[ps.chipText, profile.gender===g.id&&ps.chipTextActive]}>{g.name}</Text>
                    </TouchableOpacity>
                  ))}
                </View>

                {/* PAYS D'ORIGINE */}
                <ProfileSectionTitle title="Pays d'origine" subtitle="Inspiration culturelle pour ton style" />
                <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={ps.hScroll}>
                  {COUNTRIES.map(c => (
                    <TouchableOpacity key={c.id} testID={`country-${c.id}`} style={[ps.countryBtn, profile.country===c.id&&ps.countryBtnActive]} onPress={()=>updateProfile({country:c.id})}>
                      <Text style={ps.countryFlag}>{c.flag}</Text>
                      <Text style={[ps.countryName, profile.country===c.id&&ps.countryNameActive]}>{c.name}</Text>
                    </TouchableOpacity>
                  ))}
                </ScrollView>

                {/* COULEUR DE PEAU */}
                <ProfileSectionTitle title="Couleur de peau" subtitle="12 teintes pour des couleurs parfaitement adaptées" />
                <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={ps.hScroll}>
                  {SKIN_TONES.map(tone => (
                    <TouchableOpacity key={tone.id} testID={`skin-${tone.id}`} style={[ps.skinBtn, profile.skin_tone===tone.id&&ps.skinBtnActive]} onPress={()=>updateProfile({skin_tone:tone.id})}>
                      <View style={[ps.skinCircle, {backgroundColor: tone.hex}, profile.skin_tone===tone.id&&{borderColor:'#1D1D1F', borderWidth:3}]} />
                      <Text style={[ps.skinName, profile.skin_tone===tone.id&&ps.skinNameActive]}>{tone.name}</Text>
                    </TouchableOpacity>
                  ))}
                </ScrollView>

                {/* COULEUR DES CHEVEUX */}
                <ProfileSectionTitle title="Couleur des cheveux" />
                <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={ps.hScroll}>
                  {HAIR_COLORS.map(h => (
                    <TouchableOpacity key={h.id} testID={`hair-${h.id}`} style={[ps.hairBtn, profile.hair_color===h.id&&ps.hairBtnActive]} onPress={()=>updateProfile({hair_color:h.id})}>
                      <View style={[ps.hairCircle, {backgroundColor: h.hex}, h.hex==='#F5F5F5'&&{borderWidth:1,borderColor:'#ddd'}]} />
                      <Text style={[ps.hairName, profile.hair_color===h.id&&ps.hairNameActive]}>{h.name}</Text>
                    </TouchableOpacity>
                  ))}
                </ScrollView>

                {/* COULEUR DES YEUX */}
                <ProfileSectionTitle title="Couleur des yeux" />
                <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={ps.hScroll}>
                  {EYE_COLORS.map(e => (
                    <TouchableOpacity key={e.id} testID={`eye-${e.id}`} style={[ps.eyeBtn, profile.eye_color===e.id&&ps.eyeBtnActive]} onPress={()=>updateProfile({eye_color:e.id})}>
                      <View style={ps.eyeOuter}>
                        <View style={[ps.eyeIris, {backgroundColor: e.hex}]} />
                        <View style={ps.eyePupil} />
                      </View>
                      <Text style={[ps.eyeName, profile.eye_color===e.id&&ps.eyeNameActive]}>{e.name}</Text>
                    </TouchableOpacity>
                  ))}
                </ScrollView>

                {/* MORPHOLOGIE */}
                <ProfileSectionTitle title="Forme du corps" subtitle="Sélectionnez votre silhouette" />
                <View style={ps.bodyGrid}>
                  {bodyShapes.map(shape => (
                    <TouchableOpacity key={shape.id} testID={`body-${shape.id}`} style={[ps.bodyCard, profile.body_shape===shape.id&&ps.bodyCardActive]} onPress={()=>updateProfile({body_shape:shape.id})}>
                      <Image source={{uri: shape.image}} style={ps.bodyImg} resizeMode="contain" />
                      <Text style={[ps.bodyName, profile.body_shape===shape.id&&ps.bodyNameActive]}>{shape.name}</Text>
                    </TouchableOpacity>
                  ))}
                </View>

                {/* TAILLE */}
                <ProfileSectionTitle title="Taille" />
                <View style={ps.heightRow}>
                  {HEIGHTS.map(h => (
                    <TouchableOpacity key={h.id} testID={`height-${h.id}`} style={[ps.heightBtn, profile.height===h.id&&ps.heightBtnActive]} onPress={()=>updateProfile({height:h.id})}>
                      <View style={[ps.heightBar, {height: h.id==='tres_petit'?20:h.id==='petit'?28:h.id==='moyen'?36:h.id==='grand'?44:52}, profile.height===h.id&&{backgroundColor:'#1D1D1F'}]} />
                      <Text style={[ps.heightLabel, profile.height===h.id&&ps.heightLabelActive]}>{h.label}</Text>
                      <Text style={ps.heightRange}>{h.name}</Text>
                    </TouchableOpacity>
                  ))}
                </View>

                {/* STYLE PRÉFÉRÉ */}
                <ProfileSectionTitle title="Style préféré" />
                <View style={ps.styleGrid}>
                  {STYLES.map(st => (
                    <TouchableOpacity key={st.id} testID={`style-${st.id}`} style={[ps.styleBtn, profile.style_preference===st.id&&ps.styleBtnActive]} onPress={()=>updateProfile({style_preference:st.id})}>
                      <Ionicons name={st.icon as any} size={22} color={profile.style_preference===st.id?'#fff':'#1D1D1F'} />
                      <Text style={[ps.styleText, profile.style_preference===st.id&&ps.styleTextActive]}>{st.name}</Text>
                    </TouchableOpacity>
                  ))}
                </View>

                {/* STYLE ADVICE CARD */}
                {styleAdvice && (
                  <View style={ps.adviceCard}>
                    <View style={ps.adviceHead}><Ionicons name="sparkles" size={20} color="#1D1D1F" /><Text style={ps.adviceTitle}>Conseils personnalisés</Text></View>
                    
                    {styleAdvice.color_palette && (
                      <View style={ps.adviceSection}>
                        <Text style={ps.adviceSectionTitle}>🎨 Vos couleurs idéales</Text>
                        <Text style={ps.adviceDetail}>Teint {styleAdvice.color_palette.skin_tone} · Sous-ton {styleAdvice.color_palette.undertone}</Text>
                        <Text style={ps.adviceDetail}>Cheveux {styleAdvice.color_palette.hair_color} · Yeux {styleAdvice.color_palette.eye_color}</Text>
                        <View style={ps.adviceColorRow}>
                          {styleAdvice.color_palette.best_colors?.slice(0, 6).map((c: string, i: number) => (
                            <View key={i} style={ps.adviceColorChip}>
                              <View style={[ps.adviceColorDot, {backgroundColor: CH[c] || '#ccc'}]} />
                              <Text style={ps.adviceColorName}>{c.replace(/_/g, ' ')}</Text>
                            </View>
                          ))}
                        </View>
                      </View>
                    )}

                    {styleAdvice.body_advice && (
                      <View style={ps.adviceSection}>
                        <Text style={ps.adviceSectionTitle}>👔 Silhouette {styleAdvice.body_advice.shape}</Text>
                        <Text style={ps.adviceDetail}>{styleAdvice.body_advice.tips}</Text>
                      </View>
                    )}

                    {styleAdvice.height_advice && (
                      <View style={ps.adviceSection}>
                        <Text style={ps.adviceSectionTitle}>📏 Taille {styleAdvice.height_advice.range}</Text>
                        <Text style={ps.adviceDetail}>{styleAdvice.height_advice.tips}</Text>
                      </View>
                    )}

                    {styleAdvice.style_inspiration && (
                      <View style={ps.adviceSection}>
                        <Text style={ps.adviceSectionTitle}>{styleAdvice.style_inspiration.flag} Inspiration {styleAdvice.style_inspiration.country}</Text>
                        <Text style={ps.adviceDetail}>{styleAdvice.style_inspiration.style_note}</Text>
                      </View>
                    )}
                  </View>
                )}

                {/* VILLE */}
                <ProfileSectionTitle title="Ville" />
                <TouchableOpacity style={ps.cityBtn} onPress={()=>setShowCity(true)}>
                  <Ionicons name="location-outline" size={20} color="#1D1D1F" />
                  <Text style={ps.cityText}>{profile.city}</Text>
                  <Ionicons name="chevron-forward" size={20} color="#86868B" />
                </TouchableOpacity>
                <View style={{height: 40}} />
              </>
            )}
          </ScrollView>

          {/* FAB */}
          {tab === 'wardrobe' && (
            <TouchableOpacity testID="add-clothing-button" style={s.fab} onPress={()=>setShowAdd(true)}><Ionicons name="add" size={28} color="#fff" /></TouchableOpacity>
          )}

          {/* Add Modal */}
          <Modal visible={showAdd} animationType="slide" transparent>
            <View style={s.modalBg}>
              <View style={s.modalSheet}>
                <View style={s.modalHandle} />
                <View style={s.modalHead}><Text style={s.modalTitle}>Ajouter un vêtement</Text><TouchableOpacity onPress={()=>{setShowAdd(false);setNewName('');setParsedInfo(null);setNewImage(null);}}><Ionicons name="close-circle" size={28} color="#D1D1D6" /></TouchableOpacity></View>
                <TextInput testID="add-input" style={s.addInput} placeholder="Ex : Doudoune North Face noire" placeholderTextColor="#A1A1A6" value={newName} onChangeText={setNewName} returnKeyType="done" blurOnSubmit onSubmitEditing={()=>Keyboard.dismiss()} />
                {parsedInfo && (
                  <View style={s.parsedBox}>
                    <Text style={s.parsedLabel}>Détection automatique</Text>
                    <View style={s.parsedRow}><Ionicons name="pricetag" size={14} color="#86868B" /><Text style={s.parsedV}>{parsedInfo.category_label}</Text></View>
                    <View style={s.parsedRow}><Ionicons name="color-palette" size={14} color="#86868B" />{parsedInfo.colors.slice(0,4).map((c,i)=><View key={i} style={[s.colorDot,{backgroundColor:CH[c]||'#ccc'}]} />)}</View>
                    {parsedInfo.brand && <View style={s.parsedRow}><Ionicons name="star" size={14} color="#86868B" /><Text style={s.parsedV}>{parsedInfo.brand}</Text></View>}
                  </View>
                )}
                <TouchableOpacity style={s.photoBtn} onPress={pickImage}>
                  {newImage ? <Image source={{uri:newImage}} style={s.photoPreview} /> : (<><Ionicons name="camera-outline" size={24} color="#86868B" /><Text style={s.photoBtnT}>Ajouter une photo (optionnel)</Text></>)}
                </TouchableOpacity>
                <TouchableOpacity testID="add-submit" style={[s.submitBtn, !newName.trim()&&{opacity:0.4}]} onPress={addClothing} disabled={loading||!newName.trim()}>
                  {loading ? <ActivityIndicator color="#fff" /> : <Text style={s.submitBtnT}>Ajouter à ma garde-robe</Text>}
                </TouchableOpacity>
              </View>
            </View>
          </Modal>

          {/* City Modal */}
          <Modal visible={showCity} animationType="fade" transparent>
            <TouchableOpacity style={s.modalBg} activeOpacity={1} onPress={()=>setShowCity(false)}>
              <View style={s.citySheet}>
                <Text style={s.modalTitle}>Changer de ville</Text>
                <TextInput style={s.addInput} placeholder="Ex : Paris, Lyon, Marseille..." placeholderTextColor="#A1A1A6" value={newCity} onChangeText={setNewCity} returnKeyType="done" blurOnSubmit onSubmitEditing={()=>{Keyboard.dismiss();if(newCity.trim()){updateProfile({city:newCity.trim()});setNewCity('');setShowCity(false);}}} autoFocus />
                <TouchableOpacity style={s.submitBtn} onPress={()=>{if(newCity.trim()){updateProfile({city:newCity.trim()});setNewCity('');setShowCity(false);}}}>
                  <Text style={s.submitBtnT}>Mettre à jour</Text>
                </TouchableOpacity>
              </View>
            </TouchableOpacity>
          </Modal>
        </KeyboardAvoidingView>
      </SafeAreaView>
    </View>
  );
}

// =============== MAIN STYLES ===============
const s = StyleSheet.create({
  root:{flex:1,backgroundColor:'#F5F5F7'},safe:{flex:1},
  header:{flexDirection:'row',justifyContent:'space-between',alignItems:'center',paddingHorizontal:20,paddingVertical:14},
  logo:{fontSize:30,fontWeight:'700',color:'#1D1D1F',letterSpacing:-1},
  weatherPill:{flexDirection:'row',alignItems:'center',backgroundColor:'#fff',paddingHorizontal:16,paddingVertical:10,borderRadius:22,gap:8,borderWidth:1,borderColor:'rgba(0,0,0,0.05)'},
  weatherT:{fontSize:15,fontWeight:'600',color:'#1D1D1F'},
  tabBar:{flexDirection:'row',marginHorizontal:20,backgroundColor:'#E5E5EA',borderRadius:12,padding:3,marginBottom:12},
  tabBtn:{flex:1,paddingVertical:10,borderRadius:10,alignItems:'center',flexDirection:'row',justifyContent:'center',gap:4},
  tabActive:{backgroundColor:'#fff'},
  tabText:{fontSize:13,fontWeight:'600',color:'#8E8E93'},
  tabTextActive:{color:'#1D1D1F'},
  badge:{backgroundColor:'#1D1D1F',borderRadius:10,paddingHorizontal:7,paddingVertical:2},
  badgeT:{fontSize:11,fontWeight:'700',color:'#fff'},
  scroll:{padding:20,paddingBottom:100},
  genBtn:{backgroundColor:'#1D1D1F',paddingVertical:18,borderRadius:16,alignItems:'center',marginBottom:20,flexDirection:'row',justifyContent:'center'},
  genBtnT:{fontSize:17,fontWeight:'700',color:'#fff'},
  modeToggle:{flexDirection:'row',backgroundColor:'#E5E5EA',borderRadius:12,padding:3,marginBottom:16},
  modeBtn:{flex:1,flexDirection:'row',alignItems:'center',justifyContent:'center',gap:6,paddingVertical:11,borderRadius:10},
  modeBtnActive:{backgroundColor:'#1D1D1F'},
  modeBtnT:{fontSize:14,fontWeight:'600',color:'#1D1D1F'},
  modeBtnTActive:{color:'#fff'},
  shopBtn:{backgroundColor:'#4A90D9',paddingVertical:18,borderRadius:16,alignItems:'center',marginBottom:20,flexDirection:'row',justifyContent:'center'},
  pricePill:{backgroundColor:'#E8F5E9',paddingHorizontal:14,paddingVertical:6,borderRadius:14},
  pricePillT:{fontSize:14,fontWeight:'700',color:'#2E7D32'},
  shopSummary:{fontSize:15,color:'#666',lineHeight:22,marginBottom:12},
  shopCard:{flexDirection:'row',backgroundColor:'#F8F8FA',borderRadius:18,padding:14,gap:14,marginBottom:12},
  shopImg:{width:80,height:80,borderRadius:14,backgroundColor:'#F2F2F7'},
  shopInfo:{flex:1},
  shopBrand:{fontSize:11,fontWeight:'800',color:'#86868B',textTransform:'uppercase',letterSpacing:1,marginBottom:2},
  shopName:{fontSize:15,fontWeight:'600',color:'#1D1D1F',marginBottom:2},
  shopColor:{fontSize:12,color:'#86868B',marginBottom:2},
  shopPrice:{fontSize:16,fontWeight:'800',color:'#1D1D1F',marginBottom:4},
  shopSizeTip:{fontSize:11,color:'#8E8E93',fontStyle:'italic',marginBottom:6},
  shopTopRow:{flexDirection:'row',alignItems:'flex-start'},
  wishBtn:{padding:6},
  wishHeader:{flexDirection:'row',alignItems:'center',justifyContent:'space-between'},
  shopLinks:{flexDirection:'row',marginTop:2},
  shopLinkBtn:{flexDirection:'row',alignItems:'center',gap:4,backgroundColor:'#1D1D1F',paddingHorizontal:10,paddingVertical:6,borderRadius:12,marginRight:8},
  shopLinkBtnOfficial:{backgroundColor:'#2563EB'},
  shopLinkIcon:{fontSize:12},
  shopLinkText:{fontSize:11,fontWeight:'600',color:'#fff'},
  outfitCard:{backgroundColor:'#fff',borderRadius:28,padding:20,borderWidth:1,borderColor:'rgba(0,0,0,0.05)',marginBottom:20},
  outfitHead:{flexDirection:'row',justifyContent:'space-between',alignItems:'center',marginBottom:8},
  outfitTitle:{fontSize:24,fontWeight:'700',color:'#1D1D1F'},
  outfitPill:{backgroundColor:'#F2F2F7',paddingHorizontal:14,paddingVertical:6,borderRadius:14},
  outfitPillT:{fontSize:13,fontWeight:'600',color:'#86868B'},
  warmthRow:{flexDirection:'row',alignItems:'center',gap:6,marginBottom:12},
  warmthText:{fontSize:14,color:'#86868B',fontWeight:'500',flex:1},
  tipBox:{borderRadius:12,padding:12,marginBottom:10},
  tipText:{fontSize:13,fontWeight:'500',lineHeight:18},
  outfitScroll:{gap:14,paddingBottom:8},
  outfitItem:{width:110,alignItems:'center'},
  outfitImg:{width:96,height:96,borderRadius:18,backgroundColor:'#F2F2F7'},
  outfitName:{fontSize:12,fontWeight:'600',color:'#1D1D1F',textAlign:'center',marginTop:8,lineHeight:16},
  outfitCat:{fontSize:11,color:'#86868B',marginTop:2},
  layerBadge:{position:'absolute',top:4,right:4,backgroundColor:'rgba(0,0,0,0.6)',borderRadius:8,paddingHorizontal:6,paddingVertical:2},
  layerBadgeT:{fontSize:10,fontWeight:'700',color:'#fff'},
  reactions:{flexDirection:'row',justifyContent:'center',gap:20,marginTop:24,marginBottom:20},
  reactBtn:{width:60,height:60,borderRadius:30,alignItems:'center',justifyContent:'center'},
  reactDislike:{backgroundColor:'rgba(255,59,48,0.1)'},reactDislikeActive:{backgroundColor:'#FF3B30'},
  reactNeutral:{backgroundColor:'rgba(142,142,147,0.1)'},reactNeutralActive:{backgroundColor:'#8E8E93'},
  reactLike:{backgroundColor:'rgba(52,199,89,0.1)'},reactLikeActive:{backgroundColor:'#34C759'},
  feedbackRow:{flexDirection:'row',alignItems:'center',gap:10},
  feedbackInput:{flex:1,backgroundColor:'#F2F2F7',borderRadius:22,paddingHorizontal:18,paddingVertical:14,fontSize:15,color:'#1D1D1F'},
  feedbackSend:{padding:2},feedbackLoading:{width:38,height:38,alignItems:'center',justifyContent:'center'},
  feedbackHint:{fontSize:11,color:'#A1A1A6',textAlign:'center',marginTop:10},
  emptyOutfit:{alignItems:'center',justifyContent:'center',paddingVertical:60,gap:12},
  emptyTitle:{fontSize:20,fontWeight:'700',color:'#1D1D1F'},
  emptyT:{fontSize:15,color:'#86868B',textAlign:'center',maxWidth:280,lineHeight:22},
  wTabBar:{flexDirection:'row',backgroundColor:'#E5E5EA',borderRadius:10,padding:3,marginBottom:16},
  wTabBtn:{flex:1,paddingVertical:9,borderRadius:8,alignItems:'center'},
  wTabActive:{backgroundColor:'#fff'},
  wTabText:{fontSize:14,fontWeight:'600',color:'#8E8E93'},wTabTextActive:{color:'#1D1D1F'},
  wSection:{marginBottom:24},
  wSectionTitle:{fontSize:18,fontWeight:'700',color:'#1D1D1F',marginBottom:12},
  wSectionCount:{fontSize:15,fontWeight:'500',color:'#86868B'},
  wCard:{flexDirection:'row',alignItems:'center',backgroundColor:'#fff',borderRadius:18,padding:14,gap:14,marginBottom:10,borderWidth:1,borderColor:'rgba(0,0,0,0.04)'},
  wCardImg:{width:60,height:60,borderRadius:14,backgroundColor:'#F2F2F7'},
  wCardInfo:{flex:1},wCardName:{fontSize:15,fontWeight:'600',color:'#1D1D1F',marginBottom:3},
  wCardCat:{fontSize:12,color:'#86868B',marginBottom:5},
  wCardColors:{flexDirection:'row',alignItems:'center',gap:6},
  wCardScore:{fontSize:11,color:'#86868B',marginLeft:4},
  colorDot:{width:16,height:16,borderRadius:8,borderWidth:1,borderColor:'rgba(0,0,0,0.1)'},
  wCardDel:{padding:10},
  fab:{position:'absolute',right:20,bottom:28,width:60,height:60,borderRadius:30,backgroundColor:'#1D1D1F',alignItems:'center',justifyContent:'center',elevation:8},
  modalBg:{flex:1,backgroundColor:'rgba(0,0,0,0.5)',justifyContent:'flex-end'},
  modalSheet:{backgroundColor:'#fff',borderTopLeftRadius:28,borderTopRightRadius:28,padding:24,paddingTop:12,maxHeight:'88%'},
  modalHandle:{width:40,height:5,borderRadius:3,backgroundColor:'#D1D1D6',alignSelf:'center',marginBottom:18},
  modalHead:{flexDirection:'row',justifyContent:'space-between',alignItems:'center',marginBottom:24},
  modalTitle:{fontSize:24,fontWeight:'700',color:'#1D1D1F'},
  addInput:{backgroundColor:'#F2F2F7',borderRadius:16,paddingHorizontal:18,paddingVertical:16,fontSize:16,color:'#1D1D1F',marginBottom:16},
  parsedBox:{backgroundColor:'#F2F2F7',borderRadius:16,padding:16,gap:10,marginBottom:16},
  parsedLabel:{fontSize:12,fontWeight:'600',color:'#86868B',marginBottom:4,textTransform:'uppercase',letterSpacing:0.5},
  parsedRow:{flexDirection:'row',alignItems:'center',gap:10},parsedV:{fontSize:15,fontWeight:'500',color:'#1D1D1F'},
  photoBtn:{borderWidth:2,borderColor:'#E5E5EA',borderStyle:'dashed',borderRadius:16,padding:24,alignItems:'center',justifyContent:'center',marginBottom:20,minHeight:90},
  photoBtnT:{fontSize:14,color:'#86868B',marginTop:6},
  photoPreview:{width:72,height:72,borderRadius:14},
  submitBtn:{backgroundColor:'#1D1D1F',paddingVertical:18,borderRadius:16,alignItems:'center'},
  submitBtnT:{fontSize:17,fontWeight:'700',color:'#fff'},
  citySheet:{backgroundColor:'#fff',margin:20,borderRadius:24,padding:24},
});

// =============== PROFILE STYLES ===============
const ps = StyleSheet.create({
  profileHeader:{alignItems:'center',paddingVertical:20,marginBottom:8},
  avatarRing:{width:88,height:88,borderRadius:44,borderWidth:4,alignItems:'center',justifyContent:'center',marginBottom:12},
  avatarInner:{width:76,height:76,borderRadius:38,alignItems:'center',justifyContent:'center'},
  profileTitle:{fontSize:24,fontWeight:'700',color:'#1D1D1F'},
  profileSub:{fontSize:13,color:'#86868B',marginTop:4,textAlign:'center',maxWidth:280},
  sectionHead:{marginBottom:12,marginTop:8},
  sectionTitle:{fontSize:17,fontWeight:'700',color:'#1D1D1F'},
  sectionSub:{fontSize:12,color:'#86868B',marginTop:3},
  chipRow:{flexDirection:'row',gap:10,marginBottom:20},
  chip:{flex:1,flexDirection:'row',alignItems:'center',justifyContent:'center',gap:6,backgroundColor:'#F2F2F7',borderRadius:14,paddingVertical:14},
  chipActive:{backgroundColor:'#1D1D1F'},
  chipText:{fontSize:14,fontWeight:'600',color:'#1D1D1F'},
  chipTextActive:{color:'#fff'},
  hScroll:{gap:10,paddingBottom:20},
  countryBtn:{alignItems:'center',width:64,paddingVertical:10,borderRadius:14,backgroundColor:'#F2F2F7'},
  countryBtnActive:{backgroundColor:'#1D1D1F'},
  countryFlag:{fontSize:28},
  countryName:{fontSize:10,fontWeight:'600',color:'#1D1D1F',marginTop:4,textAlign:'center'},
  countryNameActive:{color:'#fff'},
  skinBtn:{alignItems:'center',width:62},
  skinBtnActive:{},
  skinCircle:{width:44,height:44,borderRadius:22,borderWidth:2,borderColor:'transparent'},
  skinName:{fontSize:10,fontWeight:'500',color:'#86868B',marginTop:4,textAlign:'center'},
  skinNameActive:{color:'#1D1D1F',fontWeight:'700'},
  hairBtn:{alignItems:'center',width:58},
  hairBtnActive:{},
  hairCircle:{width:40,height:40,borderRadius:20},
  hairName:{fontSize:10,fontWeight:'500',color:'#86868B',marginTop:4,textAlign:'center'},
  hairNameActive:{color:'#1D1D1F',fontWeight:'700'},
  eyeBtn:{alignItems:'center',width:62},
  eyeBtnActive:{},
  eyeOuter:{width:40,height:28,borderRadius:14,backgroundColor:'#fff',borderWidth:2,borderColor:'#ddd',alignItems:'center',justifyContent:'center',overflow:'hidden'},
  eyeIris:{width:18,height:18,borderRadius:9},
  eyePupil:{position:'absolute',width:8,height:8,borderRadius:4,backgroundColor:'#1a1a1a'},
  eyeName:{fontSize:10,fontWeight:'500',color:'#86868B',marginTop:4,textAlign:'center'},
  eyeNameActive:{color:'#1D1D1F',fontWeight:'700'},
  bodyGrid:{flexDirection:'row',flexWrap:'wrap',gap:10,marginBottom:20},
  bodyCard:{width:(W-50)/2-5,backgroundColor:'#F2F2F7',borderRadius:16,alignItems:'center',paddingVertical:14,paddingHorizontal:4,borderWidth:2,borderColor:'transparent'},
  bodyCardActive:{borderColor:'#1D1D1F',backgroundColor:'#fff'},
  bodyImg:{width:60,height:90,marginBottom:8},
  bodyName:{fontSize:12,fontWeight:'600',color:'#1D1D1F',textAlign:'center'},
  bodyNameActive:{fontWeight:'700'},
  heightRow:{flexDirection:'row',gap:8,marginBottom:20},
  heightBtn:{flex:1,alignItems:'center',backgroundColor:'#F2F2F7',borderRadius:14,paddingVertical:12,paddingHorizontal:4},
  heightBtnActive:{backgroundColor:'#1D1D1F'},
  heightBar:{width:4,borderRadius:2,backgroundColor:'#C7C7CC',marginBottom:6},
  heightLabel:{fontSize:11,fontWeight:'600',color:'#1D1D1F'},
  heightLabelActive:{color:'#fff'},
  heightRange:{fontSize:9,color:'#86868B',marginTop:2},
  styleGrid:{flexDirection:'row',flexWrap:'wrap',gap:10,marginBottom:20},
  styleBtn:{width:(W-60)/5-8,backgroundColor:'#F2F2F7',borderRadius:14,paddingVertical:14,alignItems:'center',gap:4},
  styleBtnActive:{backgroundColor:'#1D1D1F'},
  styleText:{fontSize:10,fontWeight:'600',color:'#1D1D1F'},
  styleTextActive:{color:'#fff'},
  adviceCard:{backgroundColor:'#fff',borderRadius:24,padding:20,marginBottom:24,borderWidth:1,borderColor:'rgba(0,0,0,0.05)'},
  adviceHead:{flexDirection:'row',alignItems:'center',gap:10,marginBottom:16},
  adviceTitle:{fontSize:18,fontWeight:'700',color:'#1D1D1F'},
  adviceSection:{marginBottom:14},
  adviceSectionTitle:{fontSize:15,fontWeight:'700',color:'#1D1D1F',marginBottom:6},
  adviceDetail:{fontSize:13,color:'#666',lineHeight:18,marginBottom:6},
  adviceColorRow:{flexDirection:'row',flexWrap:'wrap',gap:8,marginTop:4},
  adviceColorChip:{flexDirection:'row',alignItems:'center',gap:5,backgroundColor:'#F5F5F7',paddingHorizontal:10,paddingVertical:6,borderRadius:16},
  adviceColorDot:{width:16,height:16,borderRadius:8,borderWidth:1,borderColor:'rgba(0,0,0,0.1)'},
  adviceColorName:{fontSize:11,fontWeight:'500',color:'#1D1D1F',textTransform:'capitalize'},
  cityBtn:{flexDirection:'row',alignItems:'center',backgroundColor:'#F2F2F7',borderRadius:14,paddingHorizontal:16,paddingVertical:14,gap:10,marginBottom:20},
  cityText:{flex:1,fontSize:16,fontWeight:'500',color:'#1D1D1F'},
});
