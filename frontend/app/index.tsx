import React, { useState, useEffect, useCallback } from 'react';
import {
  View, Text, StyleSheet, TouchableOpacity, TextInput, ScrollView,
  Image, Alert, ActivityIndicator, Modal, Platform, KeyboardAvoidingView,
  Keyboard, RefreshControl, Dimensions,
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
interface OutfitRes { items: ClothingItem[]; layers_count: number; warmth_level: string; outfit_id: string; }
interface ParsedInfo { category_label: string; colors: string[]; primary_color: string; brand?: string; }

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
  base_layer:['tshirt_manches_courtes','tshirt_manches_longues','polo','chemise','debardeur'],
  mid_layer:['pull','sweat','hoodie','cardigan','surchemise'],
  outer_layer:['veste_legere','blazer','bomber','jean_jacket'],
  winter_layer:['doudoune','manteau','parka','trench'],
  bottoms:['jean','pantalon','jogging','short','cargo'],
  shoes:['sneakers','boots','mocassins','derbies','sandales'],
  headwear:['casquette','bonnet','chapeau'],
  accessories:['echarpe','ceinture','sac','montre','lunettes','gants'],
};
const GL: Record<string,string> = {
  base_layer:'Hauts',mid_layer:'Pulls & Sweats',outer_layer:'Vestes',
  winter_layer:'Manteaux',bottoms:'Bas',shoes:'Chaussures',
  headwear:'Coiffes',accessories:'Accessoires',
};

export default function App() {
  const [clothes, setClothes] = useState<ClothingItem[]>([]);
  const [weather, setWeather] = useState<Weather|null>(null);
  const [city, setCity] = useState('Paris');
  const [loading, setLoading] = useState(false);
  const [adjusting, setAdjusting] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [tab, setTab] = useState<'outfit'|'wardrobe'>('outfit');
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

  const fetchData = useCallback(async () => {
    try {
      const [cRes, sRes] = await Promise.all([
        fetch(`${API}/api/clothes`), fetch(`${API}/api/settings`)
      ]);
      if (cRes.ok) setClothes(await cRes.json());
      if (sRes.ok) { const s = await sRes.json(); setCity(s.city); fetchWeather(s.city); }
    } catch(e) { console.error(e); }
  }, []);

  const fetchWeather = async (c: string) => {
    try { const r = await fetch(`${API}/api/weather/${encodeURIComponent(c)}`); if(r.ok) setWeather(await r.json()); } catch(e) {}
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

  const addClothing = async () => {
    if (!newName.trim()) return;
    setLoading(true);
    try {
      const r = await fetch(`${API}/api/clothes`, {
        method:'POST', headers:{'Content-Type':'application/json'},
        body: JSON.stringify({ name: newName.trim(), image: newImage }),
      });
      if (r.ok) { const item = await r.json(); setClothes([...clothes, item]); setNewName(''); setNewImage(null); setParsedInfo(null); setShowAdd(false); }
    } catch(e) { Alert.alert('Erreur', "Impossible d'ajouter"); }
    setLoading(false);
  };

  const deleteClothing = async (id: string) => {
    try { await fetch(`${API}/api/clothes/${id}`, {method:'DELETE'}); setClothes(clothes.filter(c=>c.id!==id)); } catch(e) {}
  };

  const updateCity = async () => {
    if (!newCity.trim()) return;
    setLoading(true);
    try {
      await fetch(`${API}/api/settings`, { method:'PUT', headers:{'Content-Type':'application/json'}, body: JSON.stringify({city:newCity.trim()}) });
      setCity(newCity.trim()); fetchWeather(newCity.trim()); setShowCity(false); setNewCity('');
    } catch(e) {}
    setLoading(false);
  };

  const generateOutfit = async () => {
    if (!weather) return;
    setLoading(true); setReacted(null);
    try {
      const r = await fetch(`${API}/api/generate-outfit`, {
        method:'POST', headers:{'Content-Type':'application/json'},
        body: JSON.stringify({ temperature: weather.temperature }),
      });
      if (r.ok) setOutfit(await r.json());
      else { const e = await r.json(); Alert.alert('', e.detail || 'Erreur'); }
    } catch(e) { Alert.alert('', 'Erreur de connexion'); }
    setLoading(false);
  };

  const reactToOutfit = async (reaction: string) => {
    if (!outfit || reacted) return;
    setReacted(reaction);
    try {
      await fetch(`${API}/api/outfit/react`, {
        method:'POST', headers:{'Content-Type':'application/json'},
        body: JSON.stringify({ outfit_id: outfit.outfit_id, item_ids: outfit.items.map(i=>i.id), reaction }),
      });
    } catch(e) {}
  };

  // DIRECT feedback - no validation needed, triggered on Enter
  const sendFeedback = async () => {
    if (!feedbackText.trim() || !outfit) return;
    Keyboard.dismiss();
    const fb = feedbackText.trim();
    setFeedbackText('');
    setAdjusting(true);
    try {
      const r = await fetch(`${API}/api/outfit/smart-adjust`, {
        method:'POST', headers:{'Content-Type':'application/json'},
        body: JSON.stringify({
          feedback: fb,
          current_items: outfit.items.map(i=>i.id),
          temperature: weather?.temperature || 20
        }),
      });
      if (r.ok) {
        const data = await r.json();
        setOutfit(data);
        setReacted(null);
      } else {
        const err = await r.json();
        Alert.alert('Erreur', err.detail || "Impossible d'ajuster");
      }
    } catch(e) { 
      Alert.alert('Erreur', 'Connexion échouée');
    }
    setAdjusting(false);
  };

  const pickImage = async () => {
    const r = await ImagePicker.launchImageLibraryAsync({ mediaTypes: ImagePicker.MediaTypeOptions.Images, allowsEditing:true, aspect:[1,1], quality:0.5, base64:true });
    if (!r.canceled && r.assets[0].base64) setNewImage(`data:image/jpeg;base64,${r.assets[0].base64}`);
  };

  // Group clothes by category
  const grouped = clothes.reduce((acc, item) => {
    let g = 'accessories';
    for (const [k, cats] of Object.entries(GROUPS)) { if (cats.includes(item.category)) { g = k; break; } }
    if (!acc[g]) acc[g] = {};
    const bk = item.brand || 'Autres';
    if (!acc[g][bk]) acc[g][bk] = [];
    acc[g][bk].push(item);
    return acc;
  }, {} as Record<string, Record<string, ClothingItem[]>>);

  // Group clothes by brand
  const brandGrouped = clothes.reduce((acc, item) => {
    const bk = item.brand || 'Sans marque';
    if (!acc[bk]) acc[bk] = [];
    acc[bk].push(item);
    return acc;
  }, {} as Record<string, ClothingItem[]>);

  const weatherIcon = weather && weather.temperature < 10 ? 'snow' : weather && weather.temperature < 20 ? 'cloud' : 'sunny';

  // Sort outfit items by layer for display (base first, outer last)
  const sortedOutfitItems = outfit ? [...outfit.items].sort((a, b) => a.layer - b.layer) : [];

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
                <>
                  <Ionicons name={weatherIcon as any} size={16} color="#1D1D1F" />
                  <Text style={s.weatherT}>{weather.city} · {Math.round(weather.temperature)}°</Text>
                </>
              ) : <ActivityIndicator size="small" color="#86868B" />}
            </TouchableOpacity>
          </View>

          {/* Tabs */}
          <View style={s.tabBar}>
            <TouchableOpacity testID="tab-outfit" style={[s.tabBtn, tab==='outfit'&&s.tabActive]} onPress={()=>setTab('outfit')}>
              <Text style={[s.tabText, tab==='outfit'&&s.tabTextActive]}>Tenue</Text>
            </TouchableOpacity>
            <TouchableOpacity testID="tab-wardrobe" style={[s.tabBtn, tab==='wardrobe'&&s.tabActive]} onPress={()=>setTab('wardrobe')}>
              <Text style={[s.tabText, tab==='wardrobe'&&s.tabTextActive]}>Garde-robe</Text>
              <View style={s.badge}><Text style={s.badgeT}>{clothes.length}</Text></View>
            </TouchableOpacity>
          </View>

          <ScrollView contentContainerStyle={s.scroll} refreshControl={<RefreshControl refreshing={refreshing} onRefresh={async()=>{setRefreshing(true);await fetchData();setRefreshing(false);}} tintColor="#1D1D1F" />}>
            {tab === 'outfit' ? (
              <>
                {/* Generate */}
                <TouchableOpacity testID="generate-btn" style={s.genBtn} onPress={generateOutfit} disabled={loading}>
                  {loading ? <ActivityIndicator color="#fff" /> : (
                    <>
                      <Ionicons name="sparkles" size={20} color="#fff" style={{marginRight:8}} />
                      <Text style={s.genBtnT}>Générer ma tenue</Text>
                    </>
                  )}
                </TouchableOpacity>

                {/* Outfit Card */}
                {outfit && (
                  <View style={s.outfitCard}>
                    <View style={s.outfitHead}>
                      <Text style={s.outfitTitle}>Ta tenue</Text>
                      <View style={s.outfitPill}>
                        <Text style={s.outfitPillT}>{outfit.layers_count} couche{outfit.layers_count>1?'s':''}</Text>
                      </View>
                    </View>
                    
                    {/* Warmth level indicator */}
                    <View style={s.warmthRow}>
                      <Ionicons name="thermometer-outline" size={16} color="#86868B" />
                      <Text style={s.warmthText}>{outfit.warmth_level}</Text>
                    </View>
                    
                    {/* Outfit items - sorted by layer */}
                    <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={s.outfitScroll}>
                      {sortedOutfitItems.map((item, i) => (
                        <View key={item.id+i} style={s.outfitItem}>
                          <Image source={{uri:item.image||''}} style={s.outfitImg} />
                          <Text style={s.outfitName} numberOfLines={2}>{item.name}</Text>
                          <Text style={s.outfitCat}>{item.category_label}</Text>
                          <View style={s.layerBadge}>
                            <Text style={s.layerBadgeT}>L{item.layer}</Text>
                          </View>
                        </View>
                      ))}
                    </ScrollView>

                    {/* 3-way Reactions */}
                    <View style={s.reactions}>
                      <TouchableOpacity testID="react-dislike" style={[s.reactBtn, s.reactDislike, reacted==='dislike'&&s.reactDislikeActive]} onPress={()=>reactToOutfit('dislike')}>
                        <Ionicons name="close" size={24} color={reacted==='dislike'?'#fff':'#FF3B30'} />
                      </TouchableOpacity>
                      <TouchableOpacity testID="react-neutral" style={[s.reactBtn, s.reactNeutral, reacted==='neutral'&&s.reactNeutralActive]} onPress={()=>reactToOutfit('neutral')}>
                        <Ionicons name="refresh" size={24} color={reacted==='neutral'?'#fff':'#8E8E93'} />
                      </TouchableOpacity>
                      <TouchableOpacity testID="react-like" style={[s.reactBtn, s.reactLike, reacted==='like'&&s.reactLikeActive]} onPress={()=>reactToOutfit('like')}>
                        <Ionicons name="heart" size={24} color={reacted==='like'?'#fff':'#34C759'} />
                      </TouchableOpacity>
                    </View>

                    {/* Feedback Input - DIRECT action on Enter */}
                    <View style={s.feedbackRow}>
                      <TextInput
                        testID="feedback-input"
                        style={s.feedbackInput}
                        placeholder="plus chaud, plus pro, plus streetwear..."
                        placeholderTextColor="#A1A1A6"
                        value={feedbackText}
                        onChangeText={setFeedbackText}
                        returnKeyType="send"
                        blurOnSubmit={true}
                        onSubmitEditing={sendFeedback}
                        editable={!adjusting}
                      />
                      {adjusting ? (
                        <View style={s.feedbackLoading}>
                          <ActivityIndicator size="small" color="#1D1D1F" />
                        </View>
                      ) : (
                        <TouchableOpacity testID="feedback-send" style={s.feedbackSend} onPress={sendFeedback}>
                          <Ionicons name="arrow-up-circle" size={34} color={feedbackText.trim()?'#1D1D1F':'#D1D1D6'} />
                        </TouchableOpacity>
                      )}
                    </View>
                    
                    <Text style={s.feedbackHint}>Appuyez sur Entrée pour ajuster instantanément</Text>
                  </View>
                )}

                {!outfit && !loading && (
                  <View style={s.emptyOutfit}>
                    <Ionicons name="sparkles" size={56} color="#D1D1D6" />
                    <Text style={s.emptyTitle}>Prêt à styliser</Text>
                    <Text style={s.emptyT}>Appuyez sur le bouton pour générer votre tenue du jour basée sur la météo</Text>
                  </View>
                )}
              </>
            ) : (
              <>
                {/* Wardrobe Tabs */}
                <View style={s.wTabBar}>
                  <TouchableOpacity style={[s.wTabBtn, wardrobeTab==='category'&&s.wTabActive]} onPress={()=>setWardrobeTab('category')}>
                    <Text style={[s.wTabText, wardrobeTab==='category'&&s.wTabTextActive]}>Catégories</Text>
                  </TouchableOpacity>
                  <TouchableOpacity style={[s.wTabBtn, wardrobeTab==='brand'&&s.wTabActive]} onPress={()=>setWardrobeTab('brand')}>
                    <Text style={[s.wTabText, wardrobeTab==='brand'&&s.wTabTextActive]}>Marques</Text>
                  </TouchableOpacity>
                </View>

                {clothes.length === 0 ? (
                  <View style={s.emptyOutfit}>
                    <Ionicons name="shirt-outline" size={56} color="#D1D1D6" />
                    <Text style={s.emptyTitle}>Garde-robe vide</Text>
                    <Text style={s.emptyT}>Ajoutez vos vêtements en appuyant sur le bouton +</Text>
                  </View>
                ) : wardrobeTab === 'category' ? (
                  Object.entries(grouped).map(([group, brands]) => {
                    const total = Object.values(brands).reduce((s,a)=>s+a.length,0);
                    return (
                      <View key={group} style={s.wSection}>
                        <Text style={s.wSectionTitle}>{GL[group]||group} <Text style={s.wSectionCount}>{total}</Text></Text>
                        {Object.entries(brands).map(([brand, items]) => (
                          <View key={brand}>
                            {Object.keys(brands).length > 1 && <Text style={s.wBrand}>{brand.charAt(0).toUpperCase()+brand.slice(1)}</Text>}
                            {items.map(item => (
                              <View key={item.id} style={s.wCard}>
                                <Image source={{uri:item.image||''}} style={s.wCardImg} />
                                <View style={s.wCardInfo}>
                                  <Text style={s.wCardName}>{item.name}</Text>
                                  <Text style={s.wCardCat}>{item.category_label}</Text>
                                  <View style={s.wCardColors}>
                                    {item.colors.slice(0,4).map((c,i)=><View key={i} style={[s.colorDot,{backgroundColor:CH[c]||'#ccc'}]} />)}
                                    {item.score > 0 && <Text style={s.wCardScore}>♥ {item.score}</Text>}
                                  </View>
                                </View>
                                <TouchableOpacity style={s.wCardDel} onPress={()=>deleteClothing(item.id)}>
                                  <Ionicons name="trash-outline" size={18} color="#FF3B30" />
                                </TouchableOpacity>
                              </View>
                            ))}
                          </View>
                        ))}
                      </View>
                    );
                  })
                ) : (
                  Object.entries(brandGrouped).sort(([a],[b])=>a==='Sans marque'?1:b==='Sans marque'?-1:a.localeCompare(b)).map(([brand, items]) => (
                    <View key={brand} style={s.wSection}>
                      <Text style={s.wSectionTitle}>{brand.charAt(0).toUpperCase()+brand.slice(1)} <Text style={s.wSectionCount}>{items.length}</Text></Text>
                      {items.map(item => (
                        <View key={item.id} style={s.wCard}>
                          <Image source={{uri:item.image||''}} style={s.wCardImg} />
                          <View style={s.wCardInfo}>
                            <Text style={s.wCardName}>{item.name}</Text>
                            <Text style={s.wCardCat}>{item.category_label}</Text>
                            <View style={s.wCardColors}>
                              {item.colors.slice(0,4).map((c,i)=><View key={i} style={[s.colorDot,{backgroundColor:CH[c]||'#ccc'}]} />)}
                            </View>
                          </View>
                          <TouchableOpacity style={s.wCardDel} onPress={()=>deleteClothing(item.id)}>
                            <Ionicons name="trash-outline" size={18} color="#FF3B30" />
                          </TouchableOpacity>
                        </View>
                      ))}
                    </View>
                  ))
                )}
              </>
            )}
          </ScrollView>

          {/* FAB */}
          <TouchableOpacity testID="add-clothing-button" style={s.fab} onPress={()=>setShowAdd(true)}>
            <Ionicons name="add" size={28} color="#fff" />
          </TouchableOpacity>

          {/* Add Modal */}
          <Modal visible={showAdd} animationType="slide" transparent>
            <View style={s.modalBg}>
              <View style={s.modalSheet}>
                <View style={s.modalHandle} />
                <View style={s.modalHead}>
                  <Text style={s.modalTitle}>Ajouter un vêtement</Text>
                  <TouchableOpacity onPress={()=>{setShowAdd(false);setNewName('');setParsedInfo(null);setNewImage(null);}}>
                    <Ionicons name="close-circle" size={28} color="#D1D1D6" />
                  </TouchableOpacity>
                </View>
                <TextInput testID="add-input" style={s.addInput} placeholder="Ex : Doudoune North Face noire" placeholderTextColor="#A1A1A6" value={newName} onChangeText={setNewName} returnKeyType="done" blurOnSubmit onSubmitEditing={()=>Keyboard.dismiss()} />
                {parsedInfo && (
                  <View style={s.parsedBox}>
                    <Text style={s.parsedLabel}>Détection automatique</Text>
                    <View style={s.parsedRow}><Ionicons name="pricetag" size={14} color="#86868B" /><Text style={s.parsedV}>{parsedInfo.category_label}</Text></View>
                    <View style={s.parsedRow}>
                      <Ionicons name="color-palette" size={14} color="#86868B" />
                      {parsedInfo.colors.slice(0,4).map((c,i)=><View key={i} style={[s.colorDot,{backgroundColor:CH[c]||'#ccc'}]} />)}
                      <Text style={s.parsedColorName}>{parsedInfo.colors[0]}</Text>
                    </View>
                    {parsedInfo.brand && <View style={s.parsedRow}><Ionicons name="star" size={14} color="#86868B" /><Text style={s.parsedV}>{parsedInfo.brand}</Text></View>}
                  </View>
                )}
                <TouchableOpacity style={s.photoBtn} onPress={pickImage}>
                  {newImage ? <Image source={{uri:newImage}} style={s.photoPreview} /> : (
                    <><Ionicons name="camera-outline" size={24} color="#86868B" /><Text style={s.photoBtnT}>Ajouter une photo (optionnel)</Text></>
                  )}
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
                <TextInput style={s.addInput} placeholder="Ex : Paris, Lyon, Marseille..." placeholderTextColor="#A1A1A6" value={newCity} onChangeText={setNewCity} returnKeyType="done" blurOnSubmit onSubmitEditing={()=>{Keyboard.dismiss();updateCity();}} autoFocus />
                <TouchableOpacity style={s.submitBtn} onPress={updateCity} disabled={loading}>
                  {loading ? <ActivityIndicator color="#fff" /> : <Text style={s.submitBtnT}>Mettre à jour</Text>}
                </TouchableOpacity>
              </View>
            </TouchableOpacity>
          </Modal>
        </KeyboardAvoidingView>
      </SafeAreaView>
    </View>
  );
}

const s = StyleSheet.create({
  root: { flex:1, backgroundColor:'#F5F5F7' },
  safe: { flex:1 },
  header: { flexDirection:'row', justifyContent:'space-between', alignItems:'center', paddingHorizontal:20, paddingVertical:14 },
  logo: { fontSize:30, fontWeight:'700', color:'#1D1D1F', letterSpacing:-1 },
  weatherPill: { flexDirection:'row', alignItems:'center', backgroundColor:'#fff', paddingHorizontal:16, paddingVertical:10, borderRadius:22, gap:8, borderWidth:1, borderColor:'rgba(0,0,0,0.05)', shadowColor:'#000', shadowOffset:{width:0,height:2}, shadowOpacity:0.04, shadowRadius:8 },
  weatherT: { fontSize:15, fontWeight:'600', color:'#1D1D1F' },
  tabBar: { flexDirection:'row', marginHorizontal:20, backgroundColor:'#E5E5EA', borderRadius:12, padding:3, marginBottom:12 },
  tabBtn: { flex:1, paddingVertical:11, borderRadius:10, alignItems:'center', flexDirection:'row', justifyContent:'center', gap:6 },
  tabActive: { backgroundColor:'#fff', shadowColor:'#000', shadowOffset:{width:0,height:1}, shadowOpacity:0.06, shadowRadius:4 },
  tabText: { fontSize:15, fontWeight:'600', color:'#8E8E93' },
  tabTextActive: { color:'#1D1D1F' },
  badge: { backgroundColor:'#1D1D1F', borderRadius:10, paddingHorizontal:8, paddingVertical:2 },
  badgeT: { fontSize:12, fontWeight:'700', color:'#fff' },
  scroll: { padding:20, paddingBottom:100 },
  genBtn: { backgroundColor:'#1D1D1F', paddingVertical:18, borderRadius:16, alignItems:'center', marginBottom:20, flexDirection:'row', justifyContent:'center', shadowColor:'#000', shadowOffset:{width:0,height:4}, shadowOpacity:0.15, shadowRadius:12 },
  genBtnT: { fontSize:17, fontWeight:'700', color:'#fff' },
  outfitCard: { backgroundColor:'#fff', borderRadius:28, padding:20, borderWidth:1, borderColor:'rgba(0,0,0,0.05)', marginBottom:20, shadowColor:'#000', shadowOffset:{width:0,height:4}, shadowOpacity:0.06, shadowRadius:16 },
  outfitHead: { flexDirection:'row', justifyContent:'space-between', alignItems:'center', marginBottom:8 },
  outfitTitle: { fontSize:24, fontWeight:'700', color:'#1D1D1F' },
  outfitPill: { backgroundColor:'#F2F2F7', paddingHorizontal:14, paddingVertical:6, borderRadius:14 },
  outfitPillT: { fontSize:13, fontWeight:'600', color:'#86868B' },
  warmthRow: { flexDirection:'row', alignItems:'center', gap:6, marginBottom:16 },
  warmthText: { fontSize:14, color:'#86868B', fontWeight:'500' },
  outfitScroll: { gap:14, paddingBottom:8 },
  outfitItem: { width:110, alignItems:'center' },
  outfitImg: { width:96, height:96, borderRadius:18, backgroundColor:'#F2F2F7' },
  outfitName: { fontSize:12, fontWeight:'600', color:'#1D1D1F', textAlign:'center', marginTop:8, lineHeight:16 },
  outfitCat: { fontSize:11, color:'#86868B', marginTop:2 },
  layerBadge: { position:'absolute', top:4, right:4, backgroundColor:'rgba(0,0,0,0.6)', borderRadius:8, paddingHorizontal:6, paddingVertical:2 },
  layerBadgeT: { fontSize:10, fontWeight:'700', color:'#fff' },
  reactions: { flexDirection:'row', justifyContent:'center', gap:20, marginTop:24, marginBottom:20 },
  reactBtn: { width:60, height:60, borderRadius:30, alignItems:'center', justifyContent:'center' },
  reactDislike: { backgroundColor:'rgba(255,59,48,0.1)' },
  reactDislikeActive: { backgroundColor:'#FF3B30' },
  reactNeutral: { backgroundColor:'rgba(142,142,147,0.1)' },
  reactNeutralActive: { backgroundColor:'#8E8E93' },
  reactLike: { backgroundColor:'rgba(52,199,89,0.1)' },
  reactLikeActive: { backgroundColor:'#34C759' },
  feedbackRow: { flexDirection:'row', alignItems:'center', gap:10 },
  feedbackInput: { flex:1, backgroundColor:'#F2F2F7', borderRadius:22, paddingHorizontal:18, paddingVertical:14, fontSize:15, color:'#1D1D1F' },
  feedbackSend: { padding:2 },
  feedbackLoading: { width:38, height:38, alignItems:'center', justifyContent:'center' },
  feedbackHint: { fontSize:11, color:'#A1A1A6', textAlign:'center', marginTop:10 },
  emptyOutfit: { alignItems:'center', justifyContent:'center', paddingVertical:60, gap:12 },
  emptyTitle: { fontSize:20, fontWeight:'700', color:'#1D1D1F' },
  emptyT: { fontSize:15, color:'#86868B', textAlign:'center', maxWidth:280, lineHeight:22 },
  wTabBar: { flexDirection:'row', backgroundColor:'#E5E5EA', borderRadius:10, padding:3, marginBottom:16 },
  wTabBtn: { flex:1, paddingVertical:9, borderRadius:8, alignItems:'center' },
  wTabActive: { backgroundColor:'#fff' },
  wTabText: { fontSize:14, fontWeight:'600', color:'#8E8E93' },
  wTabTextActive: { color:'#1D1D1F' },
  wSection: { marginBottom:24 },
  wSectionTitle: { fontSize:18, fontWeight:'700', color:'#1D1D1F', marginBottom:12 },
  wSectionCount: { fontSize:15, fontWeight:'500', color:'#86868B' },
  wBrand: { fontSize:13, fontWeight:'600', color:'#86868B', marginBottom:8, marginLeft:4, fontStyle:'italic' },
  wCard: { flexDirection:'row', alignItems:'center', backgroundColor:'#fff', borderRadius:18, padding:14, gap:14, marginBottom:10, borderWidth:1, borderColor:'rgba(0,0,0,0.04)', shadowColor:'#000', shadowOffset:{width:0,height:2}, shadowOpacity:0.03, shadowRadius:8 },
  wCardImg: { width:60, height:60, borderRadius:14, backgroundColor:'#F2F2F7' },
  wCardInfo: { flex:1 },
  wCardName: { fontSize:15, fontWeight:'600', color:'#1D1D1F', marginBottom:3 },
  wCardCat: { fontSize:12, color:'#86868B', marginBottom:5 },
  wCardColors: { flexDirection:'row', alignItems:'center', gap:6 },
  wCardScore: { fontSize:11, color:'#86868B', marginLeft:4 },
  colorDot: { width:16, height:16, borderRadius:8, borderWidth:1, borderColor:'rgba(0,0,0,0.1)' },
  wCardDel: { padding:10 },
  fab: { position:'absolute', right:20, bottom:28, width:60, height:60, borderRadius:30, backgroundColor:'#1D1D1F', alignItems:'center', justifyContent:'center', shadowColor:'#000', shadowOffset:{width:0,height:6}, shadowOpacity:0.2, shadowRadius:12, elevation:8 },
  modalBg: { flex:1, backgroundColor:'rgba(0,0,0,0.5)', justifyContent:'flex-end' },
  modalSheet: { backgroundColor:'#fff', borderTopLeftRadius:28, borderTopRightRadius:28, padding:24, paddingTop:12, maxHeight:'88%' },
  modalHandle: { width:40, height:5, borderRadius:3, backgroundColor:'#D1D1D6', alignSelf:'center', marginBottom:18 },
  modalHead: { flexDirection:'row', justifyContent:'space-between', alignItems:'center', marginBottom:24 },
  modalTitle: { fontSize:24, fontWeight:'700', color:'#1D1D1F' },
  addInput: { backgroundColor:'#F2F2F7', borderRadius:16, paddingHorizontal:18, paddingVertical:16, fontSize:16, color:'#1D1D1F', marginBottom:16 },
  parsedBox: { backgroundColor:'#F2F2F7', borderRadius:16, padding:16, gap:10, marginBottom:16 },
  parsedLabel: { fontSize:12, fontWeight:'600', color:'#86868B', marginBottom:4, textTransform:'uppercase', letterSpacing:0.5 },
  parsedRow: { flexDirection:'row', alignItems:'center', gap:10 },
  parsedV: { fontSize:15, fontWeight:'500', color:'#1D1D1F' },
  parsedColorName: { fontSize:13, color:'#86868B', marginLeft:4 },
  photoBtn: { borderWidth:2, borderColor:'#E5E5EA', borderStyle:'dashed', borderRadius:16, padding:24, alignItems:'center', justifyContent:'center', marginBottom:20, minHeight:90 },
  photoBtnT: { fontSize:14, color:'#86868B', marginTop:6 },
  photoPreview: { width:72, height:72, borderRadius:14 },
  submitBtn: { backgroundColor:'#1D1D1F', paddingVertical:18, borderRadius:16, alignItems:'center' },
  submitBtnT: { fontSize:17, fontWeight:'700', color:'#fff' },
  citySheet: { backgroundColor:'#fff', margin:20, borderRadius:24, padding:24 },
});
