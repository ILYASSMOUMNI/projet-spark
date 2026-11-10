
import argparse
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

CITIES = ["Casablanca", "Rabat", "Marrakech", "Fes", "Tanger"]
STATUSES = ["CREATED", "PICKED_UP", "DELIVERED", "CANCELLED"]

random.seed(42)


def generate_event(order_number):
    city = random.choice(CITIES)
    status = random.choice(STATUSES)

    event_time = datetime.now(timezone.utc)

    # Simulate 5% of events arriving up to 15 minutes late
    if random.random() < 0.05:
        event_time -= timedelta(minutes=random.randint(1, 15))

    return {
        "order_id": f"ORD-{order_number:07d}",
        "restaurant_id": f"R-{random.randint(1, 200):03d}",
        "customer_id": f"C-{random.randint(1, 10000):05d}",
        "city": city,
        "status": status,
        "amount_mad": round(random.uniform(30, 350), 2),
        "items_count": random.randint(1, 8),
        "distance_km": round(random.uniform(0.5, 15), 2),
        "courier_id": f"L-{random.randint(1, 100):03d}",
        "event_time": event_time.isoformat().replace("+00:00", "Z")
    }


def generate_file(n, output_path):
    events = []

    for i in range(1, n + 1):
        # Simulate approximately 2% duplicate events
        if events and random.random() < 0.02:
            event = random.choice(events).copy()
        else:
            event = generate_event(i)

        events.append(event)

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    with output.open("w", encoding="utf-8") as file:
        for event in events:
            file.write(json.dumps(event, ensure_ascii=False) + "\n")

    print(f"Generated {len(events)} events")
    print(f"Saved to: {output.resolve()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="SaaS orders producer")

    parser.add_argument(
        "--mode",
        choices=["file"],
        required=True
    )

    parser.add_argument(
        "--n",
        type=int,
        default=50000
    )

    parser.add_argument(
        "--output",
        default="data/orders_history.jsonl"
    )

    args = parser.parse_args()

    if args.n <= 0:
        parser.error("--n must be greater than zero")

    if args.mode == "file":
        generate_file(args.n, args.output)
