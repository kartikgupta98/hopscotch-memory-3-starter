# Stand-in for Hopscotch's customer and catalogue databases.
# In a client project these are API calls. The memory code does not care either way.

USERS = {
    "asha@example.com": {"user_id": "user_42", "name": "Asha"},
    "ravi@example.com": {"user_id": "user_57", "name": "Ravi"},
    "meera@example.com": {"user_id": "user_63", "name": "Meera"},
}

# Parents for surge.py, which simulates many shoppers at once.
for i in range(1, 21):
    USERS[f"parent{i:02d}@example.com"] = {"user_id": f"user_{100 + i}", "name": f"Parent {i:02d}"}

# Winter sale catalogue. Prices are sale prices in INR.
PRODUCTS = [
    {"sku": "JK-101", "name": "Quilted puffer jacket, mustard", "category": "jacket", "sizes": ["3-4Y", "4-5Y", "5-6Y", "6-7Y"], "price": 1499},
    {"sku": "JK-102", "name": "Fleece-lined hooded jacket, navy", "category": "jacket", "sizes": ["5-6Y", "6-7Y", "7-8Y"], "price": 1299},
    {"sku": "JK-103", "name": "Sherpa zip jacket, pink", "category": "jacket", "sizes": ["2-3Y", "3-4Y", "5-6Y"], "price": 1199},
    {"sku": "JK-104", "name": "Long padded parka, olive", "category": "jacket", "sizes": ["5-6Y", "7-8Y", "9-10Y"], "price": 2199},
    {"sku": "SW-201", "name": "Cable-knit sweater, cream", "category": "sweater", "sizes": ["4-5Y", "5-6Y", "6-7Y"], "price": 899},
    {"sku": "SW-202", "name": "Reindeer jumper, red", "category": "sweater", "sizes": ["3-4Y", "5-6Y", "7-8Y"], "price": 799},
    {"sku": "SW-203", "name": "Merino-blend cardigan, grey", "category": "sweater", "sizes": ["5-6Y", "6-7Y"], "price": 1699},
    {"sku": "TH-301", "name": "Thermal top and bottom set", "category": "thermals", "sizes": ["3-4Y", "4-5Y", "5-6Y", "6-7Y"], "price": 699},
    {"sku": "AC-401", "name": "Knit cap and mittens set", "category": "accessories", "sizes": ["3-6Y", "6-10Y"], "price": 449},
    {"sku": "AC-402", "name": "Fleece neck warmer", "category": "accessories", "sizes": ["3-6Y", "6-10Y"], "price": 349},
    {"sku": "FW-501", "name": "Faux-fur lined ankle boots", "category": "footwear", "sizes": ["UK 9", "UK 10", "UK 11", "UK 12"], "price": 1599},
    {"sku": "FW-502", "name": "Waterproof snow boots", "category": "footwear", "sizes": ["UK 10", "UK 11", "UK 12", "UK 13"], "price": 1899},
]

PRODUCTS_BY_SKU = {p["sku"]: p for p in PRODUCTS}
