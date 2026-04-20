import streamlit as st
from collections import deque
import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt
from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut, GeocoderUnavailable
import math
import uuid
import time

# -----------------------
# PAGE SETTINGS
# -----------------------
st.set_page_config(page_title="Smart Insurance System", layout="wide")
st.title("🚑 Smart Accident Detection & Insurance System")

# -----------------------
# OOP CLASS (ARRAY BASED)
# -----------------------
class AccidentSystem:
    def __init__(self, hospitals):
        self.hospitals = hospitals
        self.claims = []   # ARRAY

    def get_distance(self, lat1, lon1, lat2, lon2):
        R = 6371
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)

        a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))

        return round(R * c, 2)

    def find_nearest(self, lat, lon):
        nearest = None
        min_dist = float('inf')

        for hospital, coords in self.hospitals.items():
            d = self.get_distance(lat, lon, coords[0], coords[1])
            if d < min_dist:
                min_dist = d
                nearest = hospital

        return nearest

    def filter_nearby_hospitals(self, lat, lon, radius_km=500):
        nearby = {}
        for hospital, coords in self.hospitals.items():
            dist = self.get_distance(lat, lon, coords[0], coords[1])
            if dist <= radius_km:
                nearby[hospital] = coords
        return nearby

    def build_dynamic_graph(self, lat, lon):
        nearby = self.filter_nearby_hospitals(lat, lon)
        G = nx.Graph()
        G.add_node("Accident")

        nearest = self.find_nearest(lat, lon)

        G.add_edge("Accident", nearest,
                   weight=self.get_distance(lat, lon, self.hospitals[nearest][0], self.hospitals[nearest][1]))

        for hospital in nearby:
            if hospital != nearest:
                dist = self.get_distance(
                    self.hospitals[nearest][0], self.hospitals[nearest][1],
                    self.hospitals[hospital][0], self.hospitals[hospital][1]
                )
                G.add_edge(nearest, hospital, weight=dist)

        return G, nearest

    # BFS
    def bfs(self, G, start):
        visited = []
        queue = deque([start])
        steps = []

        while queue:
            node = queue.popleft()
            if node not in visited:
                visited.append(node)
                steps.append({"current": node, "visited": list(visited)})

                for neighbor in G.neighbors(node):
                    if neighbor not in visited:
                        queue.append(neighbor)

        return steps

    # DFS
    def dfs(self, G, start):
        visited = []
        stack = [start]
        steps = []

        while stack:
            node = stack.pop()
            if node not in visited:
                visited.append(node)
                steps.append({"current": node, "visited": list(visited)})

                for neighbor in reversed(list(G.neighbors(node))):
                    if neighbor not in visited:
                        stack.append(neighbor)

        return steps


# -----------------------
# GEOCODER
# -----------------------
geolocator = Nominatim(user_agent="insurance_app", timeout=10)

def get_location(city):
    try:
        return geolocator.geocode(city)
    except (GeocoderTimedOut, GeocoderUnavailable):
        return None

# -----------------------
# HOSPITAL DATA
# -----------------------
hospitals = {
    "AIIMS Delhi": (28.5672, 77.2100),
    "Fortis Mumbai": (19.0760, 72.8777),
    "Ruby Hall Pune": (18.5204, 73.8567),
    "KIMS Hyderabad": (17.3850, 78.4867),
    "Apollo Vijayawada": (16.5062, 80.6480),
    "Andhra Hospitals Guntur": (16.3067, 80.4365),
    "Narayana Health Bangalore": (12.9716, 77.5946),
    "Apollo Chennai": (13.0674, 80.2376),
    "CMC Vellore": (12.9165, 79.1325),
    "Amrita Hospital Kochi": (10.8505, 76.2711),
    "Aster Medcity Kochi": (10.0159, 76.3419),
    "AMRI Kolkata": (22.5726, 88.3639),
    "Apollo Gleneagles Kolkata": (22.5383, 88.3910),
    "AIIMS Patna": (25.5941, 85.1376),
    "Paras Hospital Patna": (25.6120, 85.1580),
    "PGIMER Chandigarh": (30.7333, 76.7794),
    "Fortis Mohali": (30.7046, 76.7179)
}

# -----------------------
# INIT SYSTEM
# -----------------------
if "system" not in st.session_state:
    st.session_state.system = AccidentSystem(hospitals)

system = st.session_state.system

# -----------------------
# INPUT
# -----------------------
st.subheader("🚨 Report Accident")

name = st.text_input("Customer Name")
city = st.text_input("Enter City")
policy = st.selectbox("Policy Status", ["Active", "Inactive"])
algo = st.radio("Choose Traversal Algorithm", ["BFS", "DFS"])

lat, lon = None, None

# -----------------------
# LOCATION
# -----------------------
if city:
    location = get_location(city)
    if location:
        lat, lon = location.latitude, location.longitude
        st.success(f"📍 Location detected: {city}")
    else:
        st.error("❌ City not found")

# -----------------------
# DETECT ACCIDENT
# -----------------------
if st.button("🚨 Detect Accident"):

    if policy == "Active" and lat and lon:

        G, nearest = system.build_dynamic_graph(lat, lon)

        if algo == "BFS":
            steps = system.bfs(G, "Accident")
        else:
            steps = system.dfs(G, "Accident")

        st.success("✅ Accident detected")
        st.info(f"🏥 Nearest Hospital: {nearest}")

        # ANIMATION
        st.subheader(f"🌐 {algo} Traversal")

        placeholder = st.empty()
        pos = nx.spring_layout(G)

        for step in steps:
            fig, ax = plt.subplots()

            node_colors = []
            for node in G.nodes():
                if node == "Accident":
                    node_colors.append("red")
                elif node == nearest:
                    node_colors.append("green")
                elif node == step["current"]:
                    node_colors.append("yellow")
                elif node in step["visited"]:
                    node_colors.append("lightblue")
                else:
                    node_colors.append("gray")

            nx.draw(G, pos, with_labels=True, node_color=node_colors, node_size=2500)

            edge_labels = nx.get_edge_attributes(G, 'weight')
            nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels)

            placeholder.pyplot(fig)
            time.sleep(1)

        # SAVE CLAIM (ARRAY)
        claim_id = str(uuid.uuid4())[:8]

        claim_data = {
            "Claim ID": claim_id,
            "Name": name,
            "City": city,
            "Hospital": nearest,
            "Status": "Processing"
        }

        system.claims.append(claim_data)   # ARRAY

    else:
        st.error("❌ Invalid input or inactive policy")

# -----------------------
# APPROVE
# -----------------------
if st.button("Approve All Claims"):
    for c in system.claims:
        c["Status"] = "Approved"
    st.success("💰 All claims approved")

# -----------------------
# DASHBOARD
# -----------------------
st.subheader("📋 Claims Dashboard")
st.dataframe(system.claims)

# -----------------------
# MAP
# -----------------------
st.subheader("📍 Map")

if lat and lon:
    map_data = pd.DataFrame({
        "lat": [lat] + [v[0] for v in hospitals.values()],
        "lon": [lon] + [v[1] for v in hospitals.values()]
    })
    st.map(map_data)