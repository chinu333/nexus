"""
NEXUS — Seed Database with Realistic Mock Data
Run:  python -m database.seed_data
"""

import random, json, math, sys, os
from datetime import datetime, timedelta

# Ensure project root is on the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.models import (
    init_db, Session, Driver, Vehicle, Shipment,
    Checkpoint, TrackingEvent, Notification
)

random.seed(42)

# ── Reference Data ───────────────────────────────────────────────────────────

CITIES = [
    ("New York", "NY", 40.7128, -74.0060),
    ("Los Angeles", "CA", 34.0522, -118.2437),
    ("Chicago", "IL", 41.8781, -87.6298),
    ("Houston", "TX", 29.7604, -95.3698),
    ("Phoenix", "AZ", 33.4484, -112.0740),
    ("Philadelphia", "PA", 39.9526, -75.1652),
    ("San Antonio", "TX", 29.4241, -98.4936),
    ("Dallas", "TX", 32.7767, -96.7970),
    ("San Francisco", "CA", 37.7749, -122.4194),
    ("Seattle", "WA", 47.6062, -122.3321),
    ("Denver", "CO", 39.7392, -104.9903),
    ("Boston", "MA", 42.3601, -71.0589),
    ("Atlanta", "GA", 33.7490, -84.3880),
    ("Miami", "FL", 25.7617, -80.1918),
    ("Minneapolis", "MN", 44.9778, -93.2650),
    ("Nashville", "TN", 36.1627, -86.7816),
    ("Detroit", "MI", 42.3314, -83.0458),
    ("Portland", "OR", 45.5152, -122.6784),
    ("Las Vegas", "NV", 36.1699, -115.1398),
    ("Charlotte", "NC", 35.2271, -80.8431),
    ("Indianapolis", "IN", 39.7684, -86.1581),
    ("Columbus", "OH", 39.9612, -82.9988),
    ("Kansas City", "MO", 39.0997, -94.5786),
    ("Memphis", "TN", 35.1495, -90.0490),
    ("Salt Lake City", "UT", 40.7608, -111.8910),
    ("St. Louis", "MO", 38.6270, -90.1994),
    ("Tampa", "FL", 27.9506, -82.4572),
    ("Pittsburgh", "PA", 40.4406, -79.9959),
    ("Cincinnati", "OH", 39.1031, -84.5120),
    ("Orlando", "FL", 28.5383, -81.3792),
]

DRIVER_NAMES = [
    "Marcus Johnson", "Sarah Williams", "James Rodriguez", "Emily Chen",
    "Robert Taylor", "Maria Garcia", "David Kim", "Jessica Brown",
    "Michael Davis", "Amanda Wilson", "Christopher Lee", "Ashley Martinez",
    "Daniel Thompson", "Stephanie Anderson", "Kevin White", "Rachel Jackson",
    "Brian Harris", "Nicole Clark", "Jason Lewis", "Megan Robinson",
    "Ryan Hall", "Samantha Young", "Tyler King", "Lauren Wright",
    "Justin Scott", "Kayla Adams", "Brandon Nelson", "Amber Hill",
    "Patrick Green", "Tiffany Baker",
]

COMPANIES = [
    "Apex Logistics", "BlueWave Freight", "CargoStream Inc", "Delta Transco",
    "Eagle Express", "FrostLine Cold Chain", "GlobalShip Co", "Harbor Freight LLC",
    "Ion Supply Group", "JetRoute Carriers", "KeyStone Hauling", "Lynx Parcel Co",
    "MountainPass Transport", "NorthStar Shipping", "OmniCargo", "PrimePath Logistics",
    "QuickHaul Express", "RedLine Freight", "SilverTrail Carriers", "TrueNorth Logistics",
]

CARGO_TYPES = [
    "Electronics", "Automotive Parts", "Pharmaceuticals", "Consumer Goods",
    "Fresh Produce", "Frozen Foods", "Industrial Equipment", "Textiles",
    "Furniture", "Building Materials", "Chemicals", "Beverages",
    "Medical Supplies", "Machinery", "Paper Products", "Retail Goods",
]

TRUCK_TYPES = [
    ("semi_truck", "Freightliner", "Cascadia", 44000),
    ("semi_truck", "Kenworth", "T680", 42000),
    ("semi_truck", "Peterbilt", "579", 43000),
    ("refrigerated", "Volvo", "VNL 860", 38000),
    ("refrigerated", "Mack", "Anthem", 36000),
    ("box_truck", "International", "MV Series", 22000),
    ("flatbed", "Western Star", "4900", 48000),
]

STATUSES = ["in_transit", "in_transit", "in_transit", "in_transit",
            "delivered", "delivered", "delivered",
            "delayed", "delayed",
            "scheduled", "scheduled",
            "picked_up", "exception"]

PRIORITIES = ["low", "medium", "medium", "medium", "high", "high", "critical"]


def _lerp(a, b, t):
    return a + (b - a) * t


def _jitter(val, amount=0.3):
    return val + random.uniform(-amount, amount)


def _random_phone():
    return f"+1-{random.randint(200,999)}-{random.randint(100,999)}-{random.randint(1000,9999)}"


def _intermediate_points(lat1, lng1, lat2, lng2, n=3):
    """Generate n intermediate points along a rough route."""
    pts = []
    for i in range(1, n + 1):
        t = i / (n + 1)
        pts.append((_jitter(_lerp(lat1, lat2, t), 0.5),
                     _jitter(_lerp(lng1, lng2, t), 0.5)))
    return pts


# ── Seed Functions ───────────────────────────────────────────────────────────

def seed_drivers(session):
    drivers = []
    for i, name in enumerate(DRIVER_NAMES):
        city = random.choice(CITIES)
        driver = Driver(
            id=f"DRV-{i+1:03d}",
            name=name,
            phone=_random_phone(),
            email=f"{name.lower().replace(' ', '.')}@nexusfleet.com",
            license_number=f"CDL-{random.randint(100000, 999999)}",
            status=random.choice(["available", "driving", "driving", "driving", "on_break", "off_duty"]),
            current_lat=_jitter(city[2], 0.1),
            current_lng=_jitter(city[3], 0.1),
            rating=round(random.uniform(3.8, 5.0), 1),
            total_trips=random.randint(50, 1200),
            avatar_color=random.choice(["#00b4d8", "#7b2ff7", "#00e676", "#ff6d00", "#e91e63"]),
        )
        drivers.append(driver)
    session.add_all(drivers)
    session.flush()
    return drivers


def seed_vehicles(session):
    vehicles = []
    for i in range(20):
        tt = random.choice(TRUCK_TYPES)
        vehicle = Vehicle(
            id=f"VHC-{i+1:03d}",
            plate_number=f"{random.choice('ABCDEFGHJKLMNPRSTUVWXYZ')}{random.choice('ABCDEFGHJKLMNPRSTUVWXYZ')}-{random.randint(1000,9999)}",
            type=tt[0],
            make=tt[1],
            model=tt[2],
            year=random.randint(2019, 2026),
            status="active",
            eld_device_id=f"ELD-{random.randint(10000, 99999)}",
            fuel_type="diesel",
            capacity_tons=round(tt[3] / 2000, 1),
        )
        vehicles.append(vehicle)
    session.add_all(vehicles)
    session.flush()
    return vehicles


def seed_shipments(session, drivers, vehicles, count=50):
    now = datetime(2026, 2, 27, 14, 0, 0)   # current demo time
    shipments = []

    for i in range(count):
        origin = random.choice(CITIES)
        dest = random.choice([c for c in CITIES if c[0] != origin[0]])
        status = random.choice(STATUSES)
        priority = random.choice(PRIORITIES)
        driver = random.choice(drivers)
        vehicle = random.choice(vehicles)

        dlat = dest[2] - origin[2]
        dlng = dest[3] - origin[3]
        dist = math.sqrt(dlat**2 + dlng**2) * 54.6  # rough miles
        distance_miles = round(dist * random.uniform(1.1, 1.4), 1)

        hours_total = distance_miles / random.uniform(45, 60)
        sched_pickup = now - timedelta(hours=random.uniform(2, 72))
        est_delivery = sched_pickup + timedelta(hours=hours_total)

        if status == "delivered":
            progress = 100.0
            actual_pickup = sched_pickup + timedelta(minutes=random.randint(0, 30))
            actual_delivery = est_delivery + timedelta(minutes=random.randint(-30, 60))
            current_lat, current_lng = dest[2], dest[3]
            remaining = 0
            speed = 0
        elif status == "scheduled":
            progress = 0.0
            actual_pickup = None
            actual_delivery = None
            sched_pickup = now + timedelta(hours=random.uniform(2, 48))
            est_delivery = sched_pickup + timedelta(hours=hours_total)
            current_lat, current_lng = origin[2], origin[3]
            remaining = distance_miles
            speed = 0
        elif status == "picked_up":
            progress = round(random.uniform(1, 8), 1)
            actual_pickup = sched_pickup + timedelta(minutes=random.randint(0, 20))
            actual_delivery = None
            t = progress / 100
            current_lat = _lerp(origin[2], dest[2], t)
            current_lng = _lerp(origin[3], dest[3], t)
            remaining = round(distance_miles * (1 - t), 1)
            speed = round(random.uniform(15, 35), 1)
        else:  # in_transit, delayed, exception
            progress = round(random.uniform(15, 92), 1)
            actual_pickup = sched_pickup + timedelta(minutes=random.randint(0, 30))
            actual_delivery = None
            t = progress / 100
            current_lat = _jitter(_lerp(origin[2], dest[2], t), 0.15)
            current_lng = _jitter(_lerp(origin[3], dest[3], t), 0.15)
            remaining = round(distance_miles * (1 - t), 1)
            speed = round(random.uniform(40, 72), 1) if status != "exception" else 0
            if status == "delayed":
                est_delivery = est_delivery + timedelta(hours=random.uniform(1, 6))

        needs_temp = random.random() < 0.25
        temp_req = round(random.uniform(32, 45), 1) if needs_temp else None
        temp_cur = round(temp_req + random.uniform(-2, 2), 1) if temp_req else None

        shipment = Shipment(
            id=f"SHP-{i+1:04d}",
            tracking_id=f"NXS-2026-{i+1:04d}",
            driver_id=driver.id,
            vehicle_id=vehicle.id,
            status=status,
            priority=priority,
            origin_city=origin[0], origin_state=origin[1],
            origin_lat=origin[2], origin_lng=origin[3],
            origin_address=f"{random.randint(100,9999)} {random.choice(['Main','Oak','Elm','Commerce','Industrial'])} {random.choice(['St','Ave','Blvd','Dr','Way'])}",
            dest_city=dest[0], dest_state=dest[1],
            dest_lat=dest[2], dest_lng=dest[3],
            dest_address=f"{random.randint(100,9999)} {random.choice(['Park','Cedar','Maple','Harbor','Trade'])} {random.choice(['St','Ave','Blvd','Dr','Pkwy'])}",
            current_lat=current_lat, current_lng=current_lng,
            heading=round(random.uniform(0, 360), 1),
            speed_mph=speed,
            shipper_name=random.choice(COMPANIES),
            receiver_name=random.choice(COMPANIES),
            shipper_contact=_random_phone(),
            receiver_contact=_random_phone(),
            cargo_type=random.choice(CARGO_TYPES),
            cargo_description=f"Standard {random.choice(CARGO_TYPES).lower()} shipment — {random.randint(1,30)} pallets",
            cargo_weight_lbs=round(random.uniform(5000, 44000), 0),
            pallet_count=random.randint(1, 30),
            is_hazmat=random.random() < 0.08,
            temperature_required=temp_req,
            temperature_current=temp_cur,
            scheduled_pickup=sched_pickup,
            actual_pickup=actual_pickup,
            estimated_delivery=est_delivery,
            actual_delivery=actual_delivery if status == "delivered" else None,
            distance_miles=distance_miles,
            distance_remaining=remaining,
            progress_pct=progress,
            fuel_consumed_gal=round(distance_miles * (progress / 100) / random.uniform(5.5, 7.5), 1),
            created_at=sched_pickup - timedelta(hours=random.randint(12, 72)),
            updated_at=now - timedelta(minutes=random.randint(0, 60)),
        )
        shipments.append(shipment)

    session.add_all(shipments)
    session.flush()
    return shipments


def seed_checkpoints(session, shipments):
    checkpoint_names = [
        "Distribution Center", "Truck Stop", "Weigh Station",
        "Rest Area", "Transfer Hub", "Fuel Station", "Inspection Point"
    ]
    all_cp = []
    for shp in shipments:
        pts = _intermediate_points(shp.origin_lat, shp.origin_lng,
                                   shp.dest_lat, shp.dest_lng,
                                   n=random.randint(2, 5))
        for idx, (lat, lng) in enumerate(pts):
            near_city = min(CITIES, key=lambda c: abs(c[2]-lat) + abs(c[3]-lng))
            pct_along = (idx + 1) / (len(pts) + 1)
            hours_to = (shp.estimated_delivery - (shp.actual_pickup or shp.scheduled_pickup)).total_seconds() / 3600 * pct_along
            planned = (shp.actual_pickup or shp.scheduled_pickup) + timedelta(hours=hours_to)

            if shp.progress_pct >= pct_along * 100:
                cp_status = "departed"
                actual_arr = planned + timedelta(minutes=random.randint(-15, 30))
                actual_dep = actual_arr + timedelta(minutes=random.randint(15, 60))
            elif shp.progress_pct >= (pct_along - 0.05) * 100:
                cp_status = "arrived"
                actual_arr = planned + timedelta(minutes=random.randint(-10, 20))
                actual_dep = None
            else:
                cp_status = "pending"
                actual_arr = None
                actual_dep = None

            cp = Checkpoint(
                shipment_id=shp.id,
                name=f"{random.choice(checkpoint_names)} #{idx+1}",
                city=near_city[0], state=near_city[1],
                lat=lat, lng=lng,
                status=cp_status,
                planned_arrival=planned,
                actual_arrival=actual_arr,
                actual_departure=actual_dep,
                notes="" if cp_status == "pending" else "Checkpoint cleared",
                seq=idx + 1,
            )
            all_cp.append(cp)
    session.add_all(all_cp)
    session.flush()


def seed_events(session, shipments):
    event_types = ["location_update", "status_change", "checkpoint",
                   "delay", "weather", "system"]
    all_events = []
    for shp in shipments:
        base_time = shp.actual_pickup or shp.scheduled_pickup
        n_events = random.randint(5, 20) if shp.status in ("in_transit", "delayed", "delivered") else random.randint(1, 4)
        for j in range(n_events):
            t = j / max(n_events - 1, 1)
            evt_time = base_time + timedelta(hours=t * max(
                ((shp.actual_delivery or shp.estimated_delivery) - base_time).total_seconds() / 3600, 1))
            etype = random.choice(event_types)
            lat = _lerp(shp.origin_lat, shp.dest_lat, t) + random.uniform(-0.1, 0.1)
            lng = _lerp(shp.origin_lng, shp.dest_lng, t) + random.uniform(-0.1, 0.1)

            titles = {
                "location_update": "Position Updated",
                "status_change": f"Status → {shp.status.replace('_', ' ').title()}",
                "checkpoint": "Checkpoint Reached",
                "delay": "Delay Detected",
                "weather": "Weather Alert",
                "system": "System Check OK",
            }
            descriptions = {
                "location_update": f"Vehicle at ({lat:.4f}, {lng:.4f}) — Speed: {random.randint(35,70)} mph",
                "status_change": f"Shipment status changed to {shp.status}",
                "checkpoint": "Driver confirmed arrival at checkpoint",
                "delay": f"Estimated delay of {random.randint(15,120)} minutes due to {random.choice(['traffic', 'weather', 'road work', 'accident ahead'])}",
                "weather": f"{random.choice(['Heavy rain', 'Snow advisory', 'Fog warning', 'High winds'])} in area",
                "system": "ELD heartbeat — all systems nominal",
            }

            evt = TrackingEvent(
                shipment_id=shp.id,
                event_type=etype,
                title=titles[etype],
                description=descriptions[etype],
                lat=lat, lng=lng,
                timestamp=evt_time,
                metadata_json=json.dumps({"speed_mph": random.randint(0, 72), "heading": random.randint(0, 360)}),
            )
            all_events.append(evt)
    session.add_all(all_events)
    session.flush()


def seed_notifications(session, shipments):
    all_notifs = []
    now = datetime(2026, 2, 27, 14, 0, 0)
    for shp in shipments:
        if shp.status == "delayed":
            all_notifs.append(Notification(
                shipment_id=shp.id, type="delay", severity="warning",
                title=f"Delay Alert — {shp.tracking_id}",
                message=f"Shipment {shp.tracking_id} from {shp.origin_city} to {shp.dest_city} is experiencing delays. "
                        f"New ETA: {shp.estimated_delivery.strftime('%b %d, %I:%M %p') if shp.estimated_delivery else 'TBD'}",
                recipient="dispatcher",
                created_at=now - timedelta(minutes=random.randint(5, 120)),
            ))
        elif shp.status == "exception":
            all_notifs.append(Notification(
                shipment_id=shp.id, type="exception", severity="critical",
                title=f"Exception — {shp.tracking_id}",
                message=f"Shipment {shp.tracking_id} has encountered an exception: "
                        f"{random.choice(['Mechanical issue reported', 'Temperature deviation detected', 'Route blocked', 'Driver rest required'])}",
                recipient="all",
                created_at=now - timedelta(minutes=random.randint(5, 60)),
            ))
        elif shp.status == "delivered":
            all_notifs.append(Notification(
                shipment_id=shp.id, type="arrival", severity="info",
                title=f"Delivered — {shp.tracking_id}",
                message=f"Shipment {shp.tracking_id} delivered at {shp.dest_city}, {shp.dest_state}.",
                recipient="shipper", acknowledged=True,
                created_at=shp.actual_delivery or now,
                acknowledged_at=shp.actual_delivery or now,
            ))

    # Add some weather / traffic system notifications
    for _ in range(6):
        shp = random.choice(shipments)
        ntype = random.choice(["weather", "traffic"])
        all_notifs.append(Notification(
            shipment_id=shp.id, type=ntype,
            severity=random.choice(["info", "warning"]),
            title=f"{'Weather' if ntype == 'weather' else 'Traffic'} Advisory",
            message=f"{'Severe weather' if ntype == 'weather' else 'Heavy traffic'} reported near "
                    f"{random.choice(CITIES)[0]}. Multiple shipments may be affected.",
            recipient="dispatcher",
            created_at=now - timedelta(minutes=random.randint(10, 180)),
        ))

    session.add_all(all_notifs)
    session.flush()


# ── Main ─────────────────────────────────────────────────────────────────────

def seed_all():
    print("🔧 NEXUS — Initialising database …")
    init_db()
    session = Session()

    try:
        # Clear existing data
        for tbl in [Notification, TrackingEvent, Checkpoint, Shipment, Vehicle, Driver]:
            session.query(tbl).delete()
        session.commit()

        print("  → Seeding drivers …")
        drivers = seed_drivers(session)
        print(f"    ✓ {len(drivers)} drivers")

        print("  → Seeding vehicles …")
        vehicles = seed_vehicles(session)
        print(f"    ✓ {len(vehicles)} vehicles")

        print("  → Seeding shipments …")
        shipments = seed_shipments(session, drivers, vehicles, count=50)
        print(f"    ✓ {len(shipments)} shipments")

        print("  → Seeding checkpoints …")
        seed_checkpoints(session, shipments)
        print("    ✓ checkpoints")

        print("  → Seeding tracking events …")
        seed_events(session, shipments)
        print("    ✓ tracking events")

        print("  → Seeding notifications …")
        seed_notifications(session, shipments)
        print("    ✓ notifications")

        session.commit()
        print("\n✅ Database seeded successfully!")
        print(f"   Database: {os.path.abspath(str(session.bind.url).replace('sqlite:///', ''))}")

    except Exception as e:
        session.rollback()
        print(f"\n❌ Seeding failed: {e}")
        raise
    finally:
        session.close()


if __name__ == "__main__":
    seed_all()
