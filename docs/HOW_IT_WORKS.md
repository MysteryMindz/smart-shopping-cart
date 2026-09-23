# How the Smart Shopping Cart Software Works

## 1. End-to-end flow

The software is organized around one transaction pipeline:

```text
IR order / simulator button
          |
          v
Direction validation (A->B ADD, B->A REMOVE)
          |
          v
Multiple product predictions from a JPEG burst
          |
          v
Confidence filtering and majority voting
          |
          v
Catalogue and cart-rule validation
          |
          v
Atomic SQLite update + event log
          |
          v
Updated bill, audit trail, and buzzer response
```

The current browser produces simulated sensor and prediction data. Later, an
ESP32-CAM capture client and laptop inference worker can produce the same JSON,
so the downstream transaction code does not need to change.

## 2. Backend entry point: `app/main.py`

`main.py` creates the FastAPI application. On startup it initializes the SQLite
database and sample catalogue. It also serves the files in `app/static/`.

Important endpoints:

| Method and path | Function |
| --- | --- |
| `GET /api/health` | Confirms that the server and database are available. |
| `GET /api/products` | Returns the seeded product catalogue. |
| `GET /api/cart` | Returns cart lines, item count, and total price. |
| `GET /api/events` | Returns recent accepted and rejected scans. |
| `POST /api/scans` | Processes one complete crossing and its frame predictions. |
| `POST /api/cart/reset` | Clears the demonstration cart and event history. |

Pydantic models validate that sensor values are only `A` or `B`, confidences are
between zero and one, and request arrays are within safe size limits.

## 3. Direction logic: `app/direction.py`

Real IR modules can rapidly toggle while an object crosses the beam. The
`normalize_sequence` function therefore removes consecutive duplicates:

```text
A, A, B, B  ->  A, B  ->  ADD
B, B, A     ->  B, A  ->  REMOVE
```

Any unknown sensor, incomplete crossing, or sequence containing more than one
crossing is rejected. This prevents an ambiguous event from changing the bill.

## 4. Multi-frame voting: `app/voting.py`

One product crossing is expected to produce several JPEG images. Each future
model prediction contains a product identifier and confidence.

The current provisional rules are:

- discard individual frames below `0.40` confidence;
- require at least two winning frames;
- require the winning product in at least 60% of all frames;
- require at least `0.65` average confidence for the winning frames.

These are engineering starting points, not experimentally proven thresholds.
They must be tuned using the real ESP32-CAM dataset.

## 5. Transaction service: `app/service.py`

`process_scan` is the central coordinator:

1. determine ADD or REMOVE from the sensor sequence;
2. choose a product using multi-frame voting;
3. confirm that the product exists in the catalogue;
4. reject REMOVE when its current quantity is zero;
5. update the quantity inside a SQLite transaction;
6. record an accepted or rejected scan event;
7. return the refreshed cart and a future buzzer command.

Accepted results contain `success-single-beep`; rejected results contain
`error-double-beep`. They are labels for future ESP32 buzzer integration and do
not currently produce physical sound.

## 6. Database: `app/database.py`

SQLite stores three types of data:

- `products`: catalogue identifiers, names, prices, categories, and icons;
- `cart_items`: the current quantity for each product;
- `scan_events`: an audit trail including confidence, vote counts, source,
  acceptance status, and rejection reason.

Prices are stored as integer paise instead of floating-point rupees to avoid
rounding errors. The generated database is ignored by Git because it is runtime
state rather than source code.

## 7. Browser interface: `app/static/`

`index.html` defines the product grid, live cart, bill, and event-history areas.
`styles.css` makes the layout responsive. `app.js` fetches API data, renders the
page, and handles ADD, REMOVE, and Reset actions.

For each simulated scan, `app.js` sends the correct sensor order and three
high-confidence predictions. The response immediately updates the cart and
event history without reloading the page.

## 8. Simulator: `tools/simulate_scan.py`

This utility sends the same API request without using the browser:

```powershell
py tools\simulate_scan.py oreo add
py tools\simulate_scan.py oreo remove
```

It is useful for debugging the backend and demonstrates that the interface is
not tightly coupled to the transaction engine.

## 9. Automated tests: `tests/`

The nine tests cover:

- correct ADD and REMOVE directions;
- duplicate sensor bounce removal;
- incomplete crossing rejection;
- majority-product selection;
- confidence and disagreement rejection;
- complete add-then-remove billing;
- rejection when removing a missing item.

Cart tests create temporary databases and delete them afterward, leaving the
demonstration database untouched.

## 10. Hardware integration point

The planned ESP32-CAM path is event-driven rather than continuous video:

1. the two IR sensors detect a crossing order;
2. the ESP32-CAM captures a short JPEG burst;
3. the images are sent over 2.4 GHz Wi-Fi to the laptop;
4. the laptop classifier predicts each frame;
5. the inference worker submits the sequence and predictions to `/api/scans`;
6. the response updates the web UI and tells the ESP32 which buzzer pattern to
   play.

No Raspberry Pi, Jetson, load cell, autonomous drive, recommendation engine, or
continuous camera stream is required by the frozen prototype scope.
