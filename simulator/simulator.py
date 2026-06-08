import random
import time
from datetime import datetime

import requests


BASE_URL = "http://127.0.0.1:8000"

LOGIN_URL = f"{BASE_URL}/auth/login"
TRACKING_URL = f"{BASE_URL}/tracking/events"


LOGIN_PAYLOAD = {
    "email": "director@safety.com",
    "password": "password123",
}


WORKER_TAGS = [
    "TAG001",
    "TAG002",
    "TAG003",
    "TAG004",
    "TAG005",
    "TAG006",
]


READER_CODES = [
    "READER_A",
    "READER_B",
    "READER_C",
    "READER_D",
    "READER_E",
    "READER_F",
]


def get_access_token():
    response = requests.post(LOGIN_URL, json=LOGIN_PAYLOAD, timeout=10)

    if response.status_code != 200:
        raise Exception(
            f"Login failed: {response.status_code} - {response.text}"
        )

    return response.json()["access_token"]


def generate_event(tag_id: str | None = None, reader_code: str | None = None):
    return {
        "tag_id": tag_id or random.choice(WORKER_TAGS),
        "reader_code": reader_code or random.choice(READER_CODES),
        "rssi": random.randint(-80, -35),
    }


def send_tracking_event(token: str, event: dict):
    headers = {
        "Authorization": f"Bearer {token}",
    }

    return requests.post(
        TRACKING_URL,
        json=event,
        headers=headers,
        timeout=10,
    )


def print_success(event: dict, data: dict, latency_ms: float):
    print(
        f"[OK] {datetime.now().strftime('%H:%M:%S')} | "
        f"{event['tag_id']} -> {event['reader_code']} | "
        f"Zone={data.get('zone_name')} | "
        f"Status={data.get('worker_status')} | "
        f"Alert={data.get('alert_type')} | "
        f"Latency={latency_ms:.2f} ms"
    )


def run_live_simulation(interval_seconds: float = 3):
    print("Starting RFID live simulator...")
    print(f"Generating one RFID event every {interval_seconds} seconds.")
    print("Press CTRL + C to stop.\n")

    token = get_access_token()

    while True:
        event = generate_event()

        start_time = time.perf_counter()
        response = send_tracking_event(token, event)
        latency_ms = (time.perf_counter() - start_time) * 1000

        if response.status_code == 201:
            print_success(event, response.json(), latency_ms)

        elif response.status_code == 401:
            print("[AUTH] Token expired. Logging in again...")
            token = get_access_token()

        else:
            print(
                f"[ERROR] {response.status_code} | "
                f"Event={event} | Response={response.text}"
            )

        time.sleep(interval_seconds)


def run_burst_test(total_events: int = 100, interval_seconds: float = 0.1):
    print("Starting RFID burst test...")
    print(f"Total events: {total_events}")
    print(f"Interval: {interval_seconds} seconds\n")

    token = get_access_token()

    success_count = 0
    failed_count = 0
    latencies = []

    for index in range(1, total_events + 1):
        event = generate_event()

        start_time = time.perf_counter()
        response = send_tracking_event(token, event)
        latency_ms = (time.perf_counter() - start_time) * 1000

        if response.status_code == 201:
            success_count += 1
            latencies.append(latency_ms)

            data = response.json()

            print(
                f"[{index}/{total_events}] OK | "
                f"{event['tag_id']} -> {event['reader_code']} | "
                f"Status={data.get('worker_status')} | "
                f"{latency_ms:.2f} ms"
            )

        elif response.status_code == 401:
            token = get_access_token()
            failed_count += 1
            print(f"[{index}/{total_events}] AUTH RETRY")

        else:
            failed_count += 1
            print(
                f"[{index}/{total_events}] ERROR {response.status_code} | "
                f"{response.text}"
            )

        time.sleep(interval_seconds)

    avg_latency = sum(latencies) / len(latencies) if latencies else 0
    max_latency = max(latencies) if latencies else 0
    min_latency = min(latencies) if latencies else 0

    print("\nBurst Test Summary")
    print("-" * 40)
    print(f"Total Events: {total_events}")
    print(f"Success: {success_count}")
    print(f"Failed: {failed_count}")
    print(f"Average Latency: {avg_latency:.2f} ms")
    print(f"Min Latency: {min_latency:.2f} ms")
    print(f"Max Latency: {max_latency:.2f} ms")


def run_specific_scenario():
    print("Running specific alert scenario...\n")

    token = get_access_token()

    scenario_events = [
        {
            "label": "Worker enters safe zone",
            "event": generate_event("TAG001", "READER_A"),
        },
        {
            "label": "Worker enters danger zone",
            "event": generate_event("TAG002", "READER_B"),
        },
        {
            "label": "Worker enters restricted zone",
            "event": generate_event("TAG003", "READER_C"),
        },
        {
            "label": "Worker moves to muster zone",
            "event": generate_event("TAG004", "READER_F"),
        },
    ]

    for item in scenario_events:
        print(f"Scenario: {item['label']}")

        start_time = time.perf_counter()
        response = send_tracking_event(token, item["event"])
        latency_ms = (time.perf_counter() - start_time) * 1000

        if response.status_code == 201:
            print_success(item["event"], response.json(), latency_ms)
        else:
            print(f"[ERROR] {response.status_code} | {response.text}")

        print("-" * 60)
        time.sleep(2)


def main():
    print("RFID Safety Dashboard Simulator")
    print("-" * 40)
    print("1. Live simulation")
    print("2. Burst test")
    print("3. Specific scenario")
    print("-" * 40)

    choice = input("Choose option 1, 2, or 3: ").strip()

    if choice == "1":
        interval_seconds = float(
        input("Enter interval seconds, example 10: ").strip()
    )

        run_live_simulation(interval_seconds=interval_seconds)

    elif choice == "2":
        total_events = int(input("Enter total events, example 100: ").strip())
        interval_seconds = float(
            input("Enter interval seconds, example 0.1: ").strip()
        )
        run_burst_test(
            total_events=total_events,
            interval_seconds=interval_seconds,
        )

    elif choice == "3":
        run_specific_scenario()

    else:
        print("Invalid choice.")


if __name__ == "__main__":
    main()