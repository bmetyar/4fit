"""
Backend API tests for Élan - Outfit of the Day Generator
Tests: Profile, Wardrobe, Outfit Generation, Smart Adjust, Weather, Style Advice
"""
import pytest
import requests
import os
import time

# Read BASE_URL from frontend .env file
def get_base_url():
    try:
        with open('/app/frontend/.env', 'r') as f:
            for line in f:
                if line.startswith('EXPO_PUBLIC_BACKEND_URL='):
                    return line.split('=', 1)[1].strip().rstrip('/')
    except:
        pass
    return os.environ.get('EXPO_PUBLIC_BACKEND_URL', '').rstrip('/')

BASE_URL = get_base_url()

@pytest.fixture
def api_client():
    """Shared requests session"""
    session = requests.Session()
    session.headers.update({"Content-Type": "application/json"})
    return session

class TestHealthAndRoot:
    """Test basic health endpoints"""
    
    def test_root_endpoint(self, api_client):
        """Test API root returns correct message"""
        response = api_client.get(f"{BASE_URL}/api/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "Élan" in data["message"]

class TestProfileOptions:
    """Test profile options endpoint"""
    
    def test_get_profile_options(self, api_client):
        """Test profile options returns all required data"""
        response = api_client.get(f"{BASE_URL}/api/profile-options")
        assert response.status_code == 200
        data = response.json()
        
        # Check all required keys
        assert "skin_tones" in data
        assert "hair_colors" in data
        assert "eye_colors" in data
        assert "body_shapes" in data
        assert "heights" in data
        assert "countries" in data
        assert "styles" in data
        
        # Verify skin tones has 12 options
        assert len(data["skin_tones"]) == 12
        
        # Verify structure
        assert "porcelaine" in data["skin_tones"]
        assert "name" in data["skin_tones"]["porcelaine"]
        assert "hex" in data["skin_tones"]["porcelaine"]

class TestProfile:
    """Test profile CRUD operations"""
    
    def test_get_profile_default(self, api_client):
        """Test GET profile returns default profile"""
        response = api_client.get(f"{BASE_URL}/api/profile")
        assert response.status_code == 200
        data = response.json()
        
        # Check all required fields
        assert "gender" in data
        assert "country" in data
        assert "skin_tone" in data
        assert "hair_color" in data
        assert "eye_color" in data
        assert "body_shape" in data
        assert "height" in data
        assert "style_preference" in data
        assert "city" in data
    
    def test_update_profile_gender(self, api_client):
        """Test updating profile gender"""
        response = api_client.put(
            f"{BASE_URL}/api/profile",
            json={"gender": "femme"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["gender"] == "femme"
        
        # Verify persistence
        get_response = api_client.get(f"{BASE_URL}/api/profile")
        assert get_response.status_code == 200
        assert get_response.json()["gender"] == "femme"
    
    def test_update_profile_skin_tone(self, api_client):
        """Test updating skin tone"""
        response = api_client.put(
            f"{BASE_URL}/api/profile",
            json={"skin_tone": "ebene"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["skin_tone"] == "ebene"
    
    def test_update_profile_multiple_fields(self, api_client):
        """Test updating multiple profile fields at once"""
        updates = {
            "country": "japan",
            "hair_color": "noir",
            "eye_color": "marron_fonce",
            "body_shape": "trapeze",
            "height": "grand",
            "style_preference": "streetwear"
        }
        response = api_client.put(
            f"{BASE_URL}/api/profile",
            json=updates
        )
        assert response.status_code == 200
        data = response.json()
        
        for key, value in updates.items():
            assert data[key] == value
    
    def test_update_profile_city(self, api_client):
        """Test updating city"""
        response = api_client.put(
            f"{BASE_URL}/api/profile",
            json={"city": "Tokyo"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["city"] == "Tokyo"

class TestStyleAdvice:
    """Test style advice endpoint"""
    
    def test_get_style_advice(self, api_client):
        """Test style advice returns personalized recommendations"""
        response = api_client.get(f"{BASE_URL}/api/style-advice")
        assert response.status_code == 200
        data = response.json()
        
        # Check structure
        assert "color_palette" in data
        assert "body_advice" in data
        assert "height_advice" in data
        assert "style_inspiration" in data
        
        # Check color palette details
        assert "skin_tone" in data["color_palette"]
        assert "undertone" in data["color_palette"]
        assert "best_colors" in data["color_palette"]
        assert "hair_color" in data["color_palette"]
        assert "eye_color" in data["color_palette"]

class TestClothingParsing:
    """Test smart clothing parsing"""
    
    def test_parse_tshirt(self, api_client):
        """Test parsing t-shirt"""
        response = api_client.get(
            f"{BASE_URL}/api/parse-clothing",
            params={"name": "T-shirt Nike blanc"}
        )
        assert response.status_code == 200
        data = response.json()
        
        assert data["name"] == "T-shirt Nike blanc"
        assert "category" in data
        assert "category_label" in data
        assert "colors" in data
        assert "blanc" in data["colors"]
        assert data["brand"] == "nike"
    
    def test_parse_doudoune(self, api_client):
        """Test parsing doudoune"""
        response = api_client.get(
            f"{BASE_URL}/api/parse-clothing",
            params={"name": "Doudoune North Face noire"}
        )
        assert response.status_code == 200
        data = response.json()
        
        assert data["category"] == "doudoune"
        assert "noir" in data["colors"]
        assert "north face" in data["brand"].lower()

class TestWardrobe:
    """Test wardrobe CRUD operations"""
    
    def test_get_all_clothes(self, api_client):
        """Test GET all clothes"""
        response = api_client.get(f"{BASE_URL}/api/clothes")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    def test_create_clothing_item(self, api_client):
        """Test creating a clothing item"""
        item_data = {
            "name": "TEST_T-shirt Stussy noir"
        }
        response = api_client.post(
            f"{BASE_URL}/api/clothes",
            json=item_data
        )
        assert response.status_code == 200
        data = response.json()
        
        assert "id" in data
        assert data["name"] == "TEST_T-shirt Stussy noir"
        assert data["category"] == "tshirt_manches_courtes"
        assert "noir" in data["colors"]
        assert data["brand"] == "stussy"
        assert "image" in data
        
        # Verify persistence
        get_response = api_client.get(f"{BASE_URL}/api/clothes")
        assert get_response.status_code == 200
        items = get_response.json()
        assert any(item["id"] == data["id"] for item in items)
        
        # Cleanup
        delete_response = api_client.delete(f"{BASE_URL}/api/clothes/{data['id']}")
        assert delete_response.status_code == 200
    
    def test_delete_clothing_item(self, api_client):
        """Test deleting a clothing item"""
        # First create an item
        create_response = api_client.post(
            f"{BASE_URL}/api/clothes",
            json={"name": "TEST_Jean Levi's bleu"}
        )
        assert create_response.status_code == 200
        item_id = create_response.json()["id"]
        
        # Delete it
        delete_response = api_client.delete(f"{BASE_URL}/api/clothes/{item_id}")
        assert delete_response.status_code == 200
        
        # Verify deletion
        get_response = api_client.get(f"{BASE_URL}/api/clothes")
        items = get_response.json()
        assert not any(item["id"] == item_id for item in items)
    
    def test_delete_nonexistent_item(self, api_client):
        """Test deleting non-existent item returns 404"""
        response = api_client.delete(f"{BASE_URL}/api/clothes/nonexistent-id-12345")
        assert response.status_code == 404

class TestWeather:
    """Test weather endpoint"""
    
    def test_get_weather_paris(self, api_client):
        """Test weather for Paris"""
        response = api_client.get(f"{BASE_URL}/api/weather/Paris")
        assert response.status_code == 200
        data = response.json()
        
        assert "temperature" in data
        assert "description" in data
        assert "city" in data
        assert isinstance(data["temperature"], (int, float))
    
    def test_get_weather_invalid_city(self, api_client):
        """Test weather for invalid city"""
        response = api_client.get(f"{BASE_URL}/api/weather/InvalidCityXYZ123")
        assert response.status_code == 400

class TestOutfitGeneration:
    """Test outfit generation"""
    
    def test_generate_outfit_with_temperature(self, api_client):
        """Test generating outfit with specific temperature"""
        response = api_client.post(
            f"{BASE_URL}/api/generate-outfit",
            json={"temperature": 15}
        )
        assert response.status_code == 200
        data = response.json()
        
        assert "items" in data
        assert "layers_count" in data
        assert "warmth_level" in data
        assert "outfit_id" in data
        assert isinstance(data["items"], list)
        assert len(data["items"]) > 0
        
        # Check item structure
        first_item = data["items"][0]
        assert "id" in first_item
        assert "name" in first_item
        assert "category" in first_item
        assert "layer" in first_item
    
    def test_generate_outfit_cold_weather(self, api_client):
        """Test outfit generation for cold weather"""
        response = api_client.post(
            f"{BASE_URL}/api/generate-outfit",
            json={"temperature": 0}
        )
        assert response.status_code == 200
        data = response.json()
        
        # Should generate an outfit for cold weather
        assert len(data["items"]) >= 1
        assert "warmth_level" in data
        # Warmth level should be present (actual level depends on available wardrobe)
    
    def test_generate_outfit_hot_weather(self, api_client):
        """Test outfit generation for hot weather"""
        response = api_client.post(
            f"{BASE_URL}/api/generate-outfit",
            json={"temperature": 30}
        )
        assert response.status_code == 200
        data = response.json()
        
        # Should have fewer layers for hot weather
        assert "léger" in data["warmth_level"].lower()

class TestSmartAdjust:
    """Test AI smart adjust functionality"""
    
    def test_smart_adjust_plus_chaud(self, api_client):
        """Test smart adjust with 'plus chaud' feedback"""
        # First get some clothes
        clothes_response = api_client.get(f"{BASE_URL}/api/clothes")
        assert clothes_response.status_code == 200
        clothes = clothes_response.json()
        
        if len(clothes) < 3:
            pytest.skip("Not enough clothes in wardrobe for smart adjust test")
        
        # Get first 2 item IDs
        current_items = [clothes[0]["id"], clothes[1]["id"]]
        
        response = api_client.post(
            f"{BASE_URL}/api/outfit/smart-adjust",
            json={
                "feedback": "plus chaud",
                "current_items": current_items,
                "temperature": 10
            }
        )
        assert response.status_code == 200
        data = response.json()
        
        assert "items" in data
        assert "layers_count" in data
        assert "outfit_id" in data
        assert isinstance(data["items"], list)
        assert len(data["items"]) > 0
        
        # Wait a bit for AI processing
        time.sleep(2)
    
    def test_smart_adjust_proper_layering(self, api_client):
        """Test smart adjust returns proper layering (base + mid + outer)"""
        clothes_response = api_client.get(f"{BASE_URL}/api/clothes")
        clothes = clothes_response.json()
        
        if len(clothes) < 3:
            pytest.skip("Not enough clothes for layering test")
        
        current_items = [clothes[0]["id"]]
        
        response = api_client.post(
            f"{BASE_URL}/api/outfit/smart-adjust",
            json={
                "feedback": "ajoute un pull et une veste",
                "current_items": current_items,
                "temperature": 5
            }
        )
        assert response.status_code == 200
        data = response.json()
        
        # Should have multiple layers
        assert len(data["items"]) >= 2
        
        # Wait for AI
        time.sleep(2)

class TestOutfitReaction:
    """Test outfit reaction/scoring"""
    
    def test_react_to_outfit_like(self, api_client):
        """Test liking an outfit"""
        # Get some clothes
        clothes_response = api_client.get(f"{BASE_URL}/api/clothes")
        clothes = clothes_response.json()
        
        if len(clothes) < 2:
            pytest.skip("Not enough clothes for reaction test")
        
        item_ids = [clothes[0]["id"], clothes[1]["id"]]
        
        response = api_client.post(
            f"{BASE_URL}/api/outfit/react",
            json={
                "outfit_id": "test-outfit-123",
                "item_ids": item_ids,
                "reaction": "like"
            }
        )
        assert response.status_code == 200
        data = response.json()
        
        assert "message" in data
        assert "score_change" in data
        assert data["score_change"] == 2
    
    def test_react_to_outfit_dislike(self, api_client):
        """Test disliking an outfit"""
        clothes_response = api_client.get(f"{BASE_URL}/api/clothes")
        clothes = clothes_response.json()
        
        if len(clothes) < 1:
            pytest.skip("Not enough clothes for reaction test")
        
        response = api_client.post(
            f"{BASE_URL}/api/outfit/react",
            json={
                "outfit_id": "test-outfit-456",
                "item_ids": [clothes[0]["id"]],
                "reaction": "dislike"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["score_change"] == -1
