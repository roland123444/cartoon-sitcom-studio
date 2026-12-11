#!/usr/bin/env python3
"""Fetch ONLY the CC0 Poly Haven assets sets.py needs, from Poly Haven's public API.
Poly Haven assets are CC0 (https://polyhaven.com/license). No other assets.
Layout produced: assets/<texture>/Diffuse.jpg, assets/<model>/<model>_1k.gltf (+includes),
assets/dl_ph_models/<model>/..., assets/dl_hdri/<name>_4k.hdr"""
import json, os, sys, urllib.request
ROOT=os.path.dirname(os.path.abspath(__file__)); OUT=os.path.join(ROOT,"assets")
UA={"User-Agent":"cartoon-sitcom-studio-submarine/1.0"}
TEXTURES=["castle_brick_01","dirt_floor","forest_ground_04","lacquered_cherry_wood","leafy_grass",
 "park_dirt","reed_roof_04","rough_linen","rough_wood","rusty_metal_04","sparse_grass",
 "weathered_plank_siding","weathered_planks","white_plaster_rough_01"]
MODELS=["grass_medium_01","grass_bermuda_01","wooden_crate_01","barrel_03","Lantern_01",
 "painted_wooden_stool","ceramic_vase_02","boulder_01","rock_07","stone_01","island_tree_02"]
MODELS_SUB=["street_lamp_01","watering_can_metal_01","wooden_barrels_01"]  # under dl_ph_models/
HDRIS=["kloofendal_48d_partly_cloudy_puresky","kloppenheim_07_puresky"]
def get(url):
    return urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=120).read()
def files(a): return json.loads(get(f"https://api.polyhaven.com/files/{a}"))
def save(url,path):
    if os.path.exists(path) and os.path.getsize(path)>0: return
    os.makedirs(os.path.dirname(path),exist_ok=True)
    open(path,"wb").write(get(url)); print("fetched",os.path.relpath(path,OUT),os.path.getsize(path),flush=True)
for a in TEXTURES:
    d=files(a); save(d["Diffuse"]["1k"]["jpg"]["url"],os.path.join(OUT,a,"Diffuse.jpg"))
for a,sub in [(m,"") for m in MODELS]+[(m,"dl_ph_models") for m in MODELS_SUB]:
    g=files(a)["gltf"]["1k"]["gltf"]; base=os.path.join(OUT,sub,a)
    save(g["url"],os.path.join(base,os.path.basename(g["url"])))
    for rel,info in g.get("include",{}).items(): save(info["url"],os.path.join(base,rel))
for a in HDRIS:
    d=files(a); save(d["hdri"]["2k"]["hdr"]["url"],os.path.join(OUT,"dl_hdri",f"{a}_4k.hdr"))  # 2k file, name sets.py expects
print("ASSETS_DONE")
