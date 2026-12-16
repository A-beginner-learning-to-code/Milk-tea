from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
import httpx
import os
import urllib.parse

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# 把你的高德 Key 填在这里
AMAP_KEY = os.getenv("AMAP_KEY", "0afd6490ac7f4ab989a96d250299f8ed")


# 首页直接返回同目录下的 index.html
@app.get("/")
async def index():
    return FileResponse("index.html")


@app.get("/api/store")
async def find_store(address: str = Query(...), brand: str = Query(...)):
    async with httpx.AsyncClient(timeout=10) as client:
        geo_resp = await client.get(
            "https://restapi.amap.com/v3/geocode/geo",
            params={"key": AMAP_KEY, "address": address},
        )
        geo_data = geo_resp.json()
        if geo_data.get("status") != "1" or not geo_data.get("geocodes"):
            return {"error": "地址解析失败"}

        location = geo_data["geocodes"][0]["location"]

        poi_resp = await client.get(
            "https://restapi.amap.com/v3/place/text",
            params={
                "key": AMAP_KEY,
                "keywords": brand,
                "location": location,
                "radius": 5000,
                "offset": 10,
                "extensions": "base",
            },
        )
        poi_data = poi_resp.json()

        stores = []
        if poi_data.get("status") == "1":
            for p in poi_data.get("pois", []):
                stores.append({
                    "name": p.get("name", ""),
                    "address": p.get("address", ""),
                    "distance": p.get("distance", ""),
                })
        return {"location": location, "stores": stores}


@app.get("/api/platform_url")
async def platform_url(platform: str, brand: str, store_name: str = ""):
    keyword = f"{brand} {store_name}".strip() if store_name else brand
    kw = urllib.parse.quote(keyword)
    if platform == "meituan":
        url = f"https://h5.waimai.meituan.com/waimai/mindex/search?keyword={kw}"
    elif platform == "eleme":
        url = f"https://h5.ele.me/search/?keyword={kw}"
    else:
        return {"error": "未知平台"}
    return {"url": url, "keyword": keyword}


if __name__ == "__main__":
    import uvicorn
    import os
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)