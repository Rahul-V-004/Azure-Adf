"""
Data Fetcher — Fetches product and user data from the DummyJSON API,
generates realistic e-commerce orders, saves as CSV, and uploads to
Azure Blob Storage.

Data Source: https://dummyjson.com — free, open, no authentication needed.

Usage:
    # Upload to Azure Blob Storage
    python fetch_data.py --connection-string "<azure-storage-conn-string>" --container raw-data

    # Save locally only (no Azure needed)
    python fetch_data.py --local-only

    # Custom order count
    python fetch_data.py --local-only --orders 1000
"""

import argparse
import csv
import os
import random
import uuid
from datetime import datetime, timedelta, timezone

import requests

DUMMYJSON_API = "https://dummyjson.com"

REGIONS = ["East US", "West Europe", "Southeast Asia", "Central India", "Australia East"]
PAYMENT_METHODS = ["credit_card", "debit_card", "paypal", "gift_card", "buy_now_pay_later"]
ORDER_STATUSES = ["completed", "completed", "completed", "completed", "returned", "cancelled"]

CATEGORY_RETURN_RATES = {
    "smartphones": 0.08, "laptops": 0.06, "fragrances": 0.12, "skincare": 0.10,
    "groceries": 0.02, "home-decoration": 0.07, "furniture": 0.09, "tops": 0.14,
    "womens-dresses": 0.15, "womens-shoes": 0.13, "mens-shirts": 0.12,
    "mens-shoes": 0.11, "mens-watches": 0.06, "womens-watches": 0.06,
    "womens-bags": 0.08, "womens-jewellery": 0.07, "sunglasses": 0.05,
    "automotive": 0.04, "motorcycle": 0.03, "lighting": 0.06, "beauty": 0.10,
}


def fetch_products() -> list[dict]:
    """Fetch products from DummyJSON API."""
    print("Fetching products from DummyJSON API...")
    response = requests.get(f"{DUMMYJSON_API}/products?limit=50", timeout=30)
    response.raise_for_status()
    products = response.json().get("products", [])
    print(f"  Fetched {len(products)} products")
    return products


def fetch_users() -> list[dict]:
    """Fetch users from DummyJSON API."""
    print("Fetching users from DummyJSON API...")
    response = requests.get(
        f"{DUMMYJSON_API}/users?limit=30&select=id,firstName,lastName,address",
        timeout=30,
    )
    response.raise_for_status()
    users = response.json().get("users", [])
    print(f"  Fetched {len(users)} users")
    return users


def generate_orders(products, users, num_orders=500, days=30) -> list[dict]:
    """Generate realistic e-commerce orders."""
    print(f"Generating {num_orders} orders over {days} days...")

    now = datetime.now(timezone.utc)
    start_date = now - timedelta(days=days)

    customer_ids = [f"CUST-{u['id']:04d}" for u in users]
    customer_names = {f"CUST-{u['id']:04d}": f"{u['firstName']} {u['lastName']}" for u in users}
    customer_cities = {
        f"CUST-{u['id']:04d}": u.get("address", {}).get("city", "Unknown") for u in users
    }

    orders = []
    for _ in range(num_orders):
        product = random.choice(products)
        unit_price = round(product["price"] * random.uniform(0.85, 1.15), 2)
        quantity = random.choices([1, 2, 3, 4, 5], weights=[50, 25, 15, 7, 3])[0]
        subtotal = round(unit_price * quantity, 2)

        discount_pct = random.choice([0, 0, 0, 0, 0, 0, 0, 5, 10, 15, 20, 25])
        discount_amount = round(subtotal * discount_pct / 100, 2)
        total = round(subtotal - discount_amount, 2)

        category = product["category"]
        return_rate = CATEGORY_RETURN_RATES.get(category, 0.05)
        status = random.choice(ORDER_STATUSES)
        if status == "returned" and random.random() > return_rate * 5:
            status = "completed"

        customer_id = random.choice(customer_ids)
        order_time = start_date + timedelta(
            seconds=random.randint(0, int((now - start_date).total_seconds()))
        )

        orders.append({
            "order_id": str(uuid.uuid4()),
            "customer_id": customer_id,
            "customer_name": customer_names.get(customer_id, "Unknown"),
            "customer_city": customer_cities.get(customer_id, "Unknown"),
            "order_date": order_time.strftime("%Y-%m-%d"),
            "order_timestamp": order_time.isoformat(),
            "product_id": product["id"],
            "product_name": product["title"],
            "brand": product.get("brand", "Unknown"),
            "category": category,
            "unit_price": unit_price,
            "quantity": quantity,
            "subtotal": subtotal,
            "discount_pct": discount_pct,
            "discount_amount": discount_amount,
            "total_amount": total,
            "payment_method": random.choice(PAYMENT_METHODS),
            "region": random.choice(REGIONS),
            "order_status": status,
            "product_rating": product.get("rating", 0),
        })

    print(f"  Generated {len(orders)} orders")
    return orders


def save_to_csv(orders: list[dict], filepath: str):
    """Save orders to a CSV file."""
    os.makedirs(os.path.dirname(filepath) if os.path.dirname(filepath) else ".", exist_ok=True)
    fieldnames = list(orders[0].keys())

    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(orders)

    size_kb = os.path.getsize(filepath) / 1024
    print(f"  Saved {len(orders)} orders to {filepath} ({size_kb:.1f} KB)")


def upload_to_blob(filepath: str, connection_string: str, container_name: str, blob_name: str):
    """Upload a file to Azure Blob Storage."""
    from azure.storage.blob import BlobServiceClient

    print(f"Uploading to Azure Blob: {container_name}/{blob_name}")
    blob_service = BlobServiceClient.from_connection_string(connection_string)

    # Create container if it doesn't exist
    container_client = blob_service.get_container_client(container_name)
    try:
        container_client.create_container()
        print(f"  Created container: {container_name}")
    except Exception:
        pass  # Container already exists

    blob_client = blob_service.get_blob_client(container=container_name, blob=blob_name)
    with open(filepath, "rb") as data:
        blob_client.upload_blob(data, overwrite=True)

    print(f"  Uploaded: {blob_name}")


def main():
    parser = argparse.ArgumentParser(description="Fetch DummyJSON data and upload to Azure Blob")
    parser.add_argument("--connection-string", type=str,
                        default=os.environ.get("AZURE_STORAGE_CONNECTION_STRING", ""),
                        help="Azure Storage connection string")
    parser.add_argument("--container", type=str, default="raw-data",
                        help="Blob container name (default: raw-data)")
    parser.add_argument("--orders", type=int, default=500,
                        help="Number of orders to generate (default: 500)")
    parser.add_argument("--days", type=int, default=30,
                        help="Date range in days (default: 30)")
    parser.add_argument("--local-only", action="store_true",
                        help="Save locally only, skip Azure upload")
    args = parser.parse_args()

    # Fetch data
    products = fetch_products()
    users = fetch_users()

    # Generate orders
    orders = generate_orders(products, users, args.orders, args.days)

    # Save to CSV
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"orders_{timestamp}.csv"
    local_path = f"data/{filename}"
    save_to_csv(orders, local_path)

    # Upload to Azure Blob Storage
    if not args.local_only:
        if not args.connection_string:
            print("ERROR: --connection-string required (or set AZURE_STORAGE_CONNECTION_STRING)")
            return
        upload_to_blob(local_path, args.connection_string, args.container, f"orders/{filename}")
        print(f"\nData available at: {args.container}/orders/{filename}")
    else:
        print(f"\nLocal only mode. Data saved to: {local_path}")

    print("Done!")


if __name__ == "__main__":
    main()
