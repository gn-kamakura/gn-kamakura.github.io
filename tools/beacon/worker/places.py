"""Google Places API (New) クライアント。取得データは保存せず、メモリ上でレポート生成にのみ使う。"""
import os, requests

BASE = "https://places.googleapis.com/v1"
KEY = lambda: os.environ["GOOGLE_PLACES_API_KEY"]
FIELDS = ("id,displayName,formattedAddress,location,primaryType,types,rating,userRatingCount,"
          "regularOpeningHours,priceLevel,priceRange,nationalPhoneNumber,websiteUri,paymentOptions,"
          "accessibilityOptions,googleMapsUri")

def _h(mask): return {"X-Goog-Api-Key": KEY(), "X-Goog-FieldMask": mask, "Content-Type": "application/json"}

def find(query):
    r = requests.post(f"{BASE}/places:searchText", headers=_h("places." + FIELDS.replace(",", ",places.")),
                      json={"textQuery": query, "languageCode": "ja", "regionCode": "JP", "pageSize": 1}, timeout=30)
    r.raise_for_status()
    ps = r.json().get("places", [])
    return ps[0] if ps else None

def nearby(center, types, radius=500, exclude_ids=(), limit=5):
    r = requests.post(f"{BASE}/places:searchNearby", headers=_h("places." + FIELDS.replace(",", ",places.")),
                      json={"includedTypes": types, "maxResultCount": 20, "rankPreference": "POPULARITY", "languageCode": "ja",
                            "locationRestriction": {"circle": {"center": {"latitude": center["latitude"], "longitude": center["longitude"]}, "radius": radius}}},
                      timeout=30)
    r.raise_for_status()
    out = [p for p in r.json().get("places", []) if p["id"] not in set(exclude_ids)]
    return out[:limit]
