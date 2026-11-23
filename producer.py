
import argparse
import json
import random
import time
import uuid
from collections import deque

from datetime import datetime, timedelta, timezone
from pathlib import Path

CITIES = {
    "Casablanca": (33.5731, -7.5898),
    "Rabat": (34.0209, -6.8416),
    "Marrakech": (31.6295, -7.9811),
    "Fes": (34.0331, -5.0003),
    "Tanger": (35.7595, -5.8340)
}

CATEGORIES = [
    "Pizza",
    "Burger",
    "Moroccan",
    "Asian",
    "Seafood",
    "Fast Food",
    "Healthy"
]

STATUSES = [
    "CREATED",
    "PICKED_UP",
    "DELIVERED",
    "CANCELLED"
]


def generate_restaurants(n=200):
    restaurants = []

    cities = list(CITIES.keys())

    for i in range(1, n + 1):

        # Distribute restaurants evenly across cities
        city = cities[(i - 1) % len(cities)]

        base_lat, base_lon = CITIES[city]

        restaurant = {
            "restaurant_id": f"R-{i:03d}",
            "name": f"{city} Kitchen {i:03d}",
            "city": city,
            "category": random.choice(CATEGORIES),
            "latitude": round(
                base_lat + random.uniform(-0.02, 0.02), 6
            ),
            "longitude": round(
                base_lon + random.uniform(-0.02, 0.02), 6
            )
        }

        restaurants.append(restaurant)

    return restaurants


def generate_event(order_number, restaurants):

    # Select an existing restaurant
    restaurant = random.choice(restaurants)

    event_time = datetime.now(timezone.utc)

    # Simulate approximately 5% late events
    if random.random() < 0.05:
        event_time -= timedelta(
            minutes=random.randint(1, 15)
        )

    return {
        "order_id": f"ORD-{order_number:07d}",
        "restaurant_id": restaurant["restaurant_id"],
        "customer_id": f"C-{random.randint(1, 10000):05d}",
        "city": restaurant["city"],
        "status": random.choice(STATUSES),
        "amount_mad": round(random.uniform(30, 350), 2),
        "items_count": random.randint(1, 8),
        "distance_km": round(random.uniform(0.5, 15), 2),
        "courier_id": f"L-{random.randint(1, 100):03d}",
        "event_time": event_time.isoformat().replace("+00:00", "Z")
    }


def generate_files(n, orders_path, restaurants_path):

    random.seed(42)

    # 1. Generate restaurant reference data
    restaurants = generate_restaurants(200)

    restaurants_output = Path(restaurants_path)
    restaurants_output.parent.mkdir(
        parents=True, exist_ok=True
    )

    with restaurants_output.open("w", encoding="utf-8") as file:
        json.dump(
            restaurants,
            file,
            ensure_ascii=False,
            indent=2
        )

    # 2. Generate historical orders
    events = []

    for i in range(1, n + 1):

        # Simulate approximately 2% duplicate events
        if events and random.random() < 0.02:
            event = random.choice(events).copy()

        else:
            event = generate_event(i, restaurants)

        events.append(event)

    orders_output = Path(orders_path)
    orders_output.parent.mkdir(
        parents=True, exist_ok=True
    )

    with orders_output.open("w", encoding="utf-8") as file:
        for event in events:
            file.write(
                json.dumps(event, ensure_ascii=False) + "\n"
            )

    print("Dataset generation completed!")
    print(f"Restaurants: {len(restaurants)}")
    print(f"Orders: {len(events)}")
    print(f"Restaurants file: {restaurants_output.resolve()}")
    print(f"Orders file: {orders_output.resolve()}")


def publish_kafka(args):
    from kafka import KafkaProducer
    restaurants = json.loads(Path(args.restaurants).read_text(encoding="utf-8"))
    if not restaurants:
        raise ValueError("Restaurant reference is empty")
    random.seed(args.seed)
    producer = KafkaProducer(
        bootstrap_servers=args.bootstrap_servers, acks="all", retries=5,
        key_serializer=lambda key: key.encode(),
        value_serializer=lambda value: json.dumps(value).encode(),
    )
    recent = deque(maxlen=1000)
    run_id = args.run_id or uuid.uuid4().hex[:12]
    started = time.monotonic()
    sent = duplicates = 0
    delivery_errors = {"count": 0, "last": None}

    def failed_delivery(error):
        delivery_errors["count"] += 1
        delivery_errors["last"] = str(error)
    try:
        while args.duration is None or time.monotonic() - started < args.duration:
            if recent and random.random() < 0.02:
                event = random.choice(recent).copy()
                duplicates += 1
            else:
                event = generate_event(sent + 1, restaurants)
                event["order_id"] = f"{run_id}-{event['order_id']}"
                recent.append(event)
            producer.send(args.topic, key=event["order_id"], value=event).add_errback(failed_delivery)
            sent += 1
            # Pace against a monotonic deadline so serialization time does not accumulate.
            time.sleep(max(0, started + sent / args.rate - time.monotonic()))
    except KeyboardInterrupt:
        pass
    finally:
        producer.flush(timeout=60)
        producer.close(timeout=60)
    elapsed = time.monotonic() - started
    if delivery_errors["count"]:
        raise RuntimeError(f"Kafka delivery failures: {delivery_errors}")
    print(json.dumps({"run_id": run_id, "sent": sent, "duplicates_sent": duplicates,
                      "elapsed_seconds": elapsed, "events_per_second": sent / elapsed}))


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--mode",
        choices=["file", "kafka"],
        required=True
    )

    parser.add_argument("--n", type=int, default=50000)
    parser.add_argument("--rate", type=float, default=20)
    parser.add_argument("--duration", type=float)
    parser.add_argument("--bootstrap-servers", default="localhost:9092")
    parser.add_argument("--topic", default="orders")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--run-id")

    parser.add_argument(
        "--output",
        default="data/orders_history.jsonl"
    )

    parser.add_argument(
        "--restaurants",
        default="data/restaurants.json"
    )

    args = parser.parse_args()

    if args.n <= 0:
        parser.error("--n must be greater than zero")
    if args.rate <= 0 or (args.duration is not None and args.duration <= 0):
        parser.error("--rate and --duration must be positive")

    if args.mode == "kafka":
        publish_kafka(args)
    else:
        generate_files(args.n, args.output, args.restaurants)
