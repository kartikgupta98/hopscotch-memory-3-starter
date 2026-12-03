from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool

from assistant.config import CART_TTL_SECONDS, redis_client
from assistant.data import PRODUCTS, PRODUCTS_BY_SKU

# The tools never take a user ID from the model. They read it from the config,
# which the API fills from the token. The model cannot touch someone else's cart.


def cart_key(user_id: str) -> str:
    return f"hopscotch:cart:{user_id}"


@tool
def search_products(category: str = "", size: str = "", max_price: int = 0) -> list:
    """Search the winter sale catalogue.
    category: one of jacket, sweater, thermals, accessories, footwear (empty for all).
    size: a size such as '5-6Y' or 'UK 11' to keep only products available in it (empty for any).
    max_price: highest price in INR (0 for no limit)."""
    results = []
    for p in PRODUCTS:
        if category and p["category"] != category.lower():
            continue
        if size and size not in p["sizes"]:
            continue
        if max_price and p["price"] > max_price:
            continue
        results.append(p)
    return results


@tool
def add_to_cart(sku: str, size: str, config: RunnableConfig, quantity: int = 1) -> dict:
    """Add a product to the signed-in parent's cart, in one size. Use the sku from search_products."""
    user_id = config["configurable"]["user_id"]
    product = PRODUCTS_BY_SKU.get(sku.upper())
    if product is None:
        return {"error": f"no product with sku {sku}"}
    if size not in product["sizes"]:
        return {"error": f"{product['name']} is not available in {size}", "sizes": product["sizes"]}

    # The cart lives in Redis, so every copy sees the same cart: one hash per user, one field per item.
    key = cart_key(user_id)
    redis_client.hincrby(key, f"{product['sku']}|{size}", quantity)
    redis_client.expire(key, CART_TTL_SECONDS)
    return {"added": product["name"], "size": size, "quantity": quantity}


@tool
def view_cart(config: RunnableConfig) -> dict:
    """Show the signed-in parent's cart with each item, size, quantity and the total in INR."""
    user_id = config["configurable"]["user_id"]
    items, total = [], 0
    for field, quantity in redis_client.hgetall(cart_key(user_id)).items():
        sku, size = field.split("|")
        product = PRODUCTS_BY_SKU[sku]
        items.append({"sku": sku, "name": product["name"], "size": size, "quantity": int(quantity)})
        total += product["price"] * int(quantity)
    return {"items": items, "total": total}


TOOLS = [search_products, add_to_cart, view_cart]


if __name__ == "__main__":
    redis_client.delete(cart_key("user_test"))  # start clean each run
    config = {"configurable": {"user_id": "user_test"}}
    print(search_products.invoke({"category": "jacket", "size": "5-6Y", "max_price": 1500}))
    print(add_to_cart.invoke({"sku": "JK-102", "size": "5-6Y"}, config=config))
    print(add_to_cart.invoke({"sku": "JK-102", "size": "9-10Y"}, config=config))
    print(view_cart.invoke({}, config=config))
