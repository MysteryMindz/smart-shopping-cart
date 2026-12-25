# Smart Shopping Cart

A simulated scan changes the bill only after the software checks the direction of movement and votes across three image predictions.

[Demo instructions](#demonstrate-the-transaction-flow) · [Architecture](docs/HOW_IT_WORKS.md) · [Run the tests](#run-the-tests)

> **Project status:** Software-only demonstration; ESP32-CAM, physical sensors and trained recognition model are not integrated.

**Try removing the same item twice**  
Add an Oreo pack, remove it, then remove it again. The second removal should be rejected. Compare the unchanged bill with the event history to see how the system handles invalid scans.

![Illustrative Smart Shopping Cart workflow: Scan: A/B direction → Vote: Frame predictions → Update: FastAPI + SQLite → Display: Cart & audit trail](docs/portfolio-flow.svg)

<sub>Animated workflow illustration; not a recording or performance result.</sub>

The planned physical system pairs an ESP32-CAM and two IR sensors with a laptop and a phone-based cart display.

## Current status

This repository currently contains the hardware-independent software prototype:

- simulated sensor direction detection: `A -> B` means **ADD**, `B -> A` means
  **REMOVE**;
- multi-frame product voting with confidence thresholds;
- a FastAPI backend and SQLite catalogue/cart database;
- a responsive customer web interface;
- accepted and rejected event history;
- nine automated tests covering direction, voting, cart updates, and errors.

The ESP32-CAM image transfer, physical IR sensors, buzzer, dataset, and trained
recognition model are not yet integrated. The web buttons deliberately simulate
those inputs so the transaction pipeline can be developed and demonstrated
before the hardware is ready.

## Start the laptop demo

Python 3.11 or newer is recommended.

```powershell
cd "path\to\smart-shopping-cart"
py -m venv .venv
.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
.\run.ps1
```

Open <http://127.0.0.1:8000>. Keep the PowerShell window open while presenting;
press `Ctrl+C` there to stop the server.

If PowerShell blocks local scripts:

```powershell
powershell -ExecutionPolicy Bypass -File .\run.ps1
```

### Open it on a phone

Stop the laptop-only server and restart it with:

```powershell
.\run.ps1 -Phone
```

Connect the phone and laptop to the same Wi-Fi, run `ipconfig`, find the laptop's
Wi-Fi IPv4 address, and open `http://LAPTOP_IP:8000` on the phone. If Windows asks,
allow Python through the private-network firewall.

## Demonstrate the transaction flow

1. Click **Reset**.
2. Click **A -> B Add** for Oreo and then Lay's.
3. Click **B -> A Remove** for Oreo.
4. Try to remove a product that was never added to demonstrate rejection.
5. Point out the live bill and audit trail after each action.

The browser creates a sensor sequence and three simulated frame predictions. The
backend validates direction, votes across the frames, applies the cart update in
SQLite, records an event, and returns the refreshed cart to the browser.

## Run the tests

```powershell
py -m unittest discover -s tests -v
```

Expected result: `Ran 9 tests` followed by `OK`.

## Repository map

| Path | Purpose |
| --- | --- |
| `app/main.py` | Defines the FastAPI application, API routes, request validation, health check, and static-page serving. |
| `app/direction.py` | Cleans sensor events, ignores consecutive bounce duplicates, and maps `A -> B` to ADD or `B -> A` to REMOVE. |
| `app/voting.py` | Groups frame predictions and accepts a product only when enough frames agree with sufficient confidence. |
| `app/service.py` | Coordinates direction, voting, catalogue checks, atomic cart updates, event logging, and buzzer-response labels. |
| `app/database.py` | Creates the SQLite tables and seeds five sample products with prices in paise. |
| `app/static/index.html` | Contains the customer-interface page structure. |
| `app/static/app.js` | Calls the API, simulates scans, and refreshes products, cart totals, messages, and event history. |
| `app/static/styles.css` | Provides the responsive visual styling for laptop and phone screens. |
| `tools/simulate_scan.py` | Sends an ADD or REMOVE scan to the API from the command line. |
| `tests/test_direction.py` | Tests direction recognition, switch-bounce handling, and incomplete crossings. |
| `tests/test_voting.py` | Tests majority voting, low-confidence rejection, and disagreement rejection. |
| `tests/test_cart_service.py` | Tests complete add/remove billing and invalid removal behavior using temporary databases. |
| `run.ps1` | Starts the server in reliable presentation mode; `-Phone` enables access from the local network. |
| `requirements.txt` | Lists the Python web-server dependencies. |
| `.gitignore` | Prevents virtual environments, generated databases, caches, and secrets from entering Git. |
| `docs/HOW_IT_WORKS.md` | Gives a detailed walkthrough of the architecture, API, algorithms, and extension points. |
| `docs/review-ii/` | Contains the editable Review II presentation and team-preparation document. |

## API contract

The future ESP32-CAM/inference worker can submit to `POST /api/scans`:

```json
{
  "sensor_sequence": ["A", "B"],
  "frames": [
    {"product_id": "oreo", "confidence": 0.94},
    {"product_id": "oreo", "confidence": 0.91},
    {"product_id": "lays", "confidence": 0.42}
  ],
  "source": "esp32-camera-gate"
}
```

The API contract allows the current simulator to be replaced by real
event-triggered JPEG inference without rewriting the cart and billing logic.

## Next milestones

1. Prove 20 consecutive useful ESP32-CAM JPEG captures over Wi-Fi.
2. Capture and label varied images for three to five packaged products.
3. Train a MobileNetV3 baseline and compare it with a small YOLO classifier.
4. Connect real IR events, JPEG bursts, inference predictions, and buzzer output
   to the existing scan API.
5. Evaluate recognition accuracy, transaction accuracy, latency, and failure
   handling under different lighting, orientation, distance, and placement.
