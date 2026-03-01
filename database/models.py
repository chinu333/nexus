"""
NEXUS — Database Models (SQLAlchemy + SQLite)
"""

from datetime import datetime
from sqlalchemy import (
    create_engine, Column, String, Float, Integer, Text, Boolean,
    DateTime, ForeignKey
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker
from config import config

Base = declarative_base()
engine = create_engine(f"sqlite:///{config.DB_PATH}", echo=False)
Session = sessionmaker(bind=engine)


# ── Drivers ──────────────────────────────────────────────────────────────────

class Driver(Base):
    __tablename__ = "drivers"

    id = Column(String(20), primary_key=True)
    name = Column(String(100), nullable=False)
    phone = Column(String(20))
    email = Column(String(100))
    license_number = Column(String(30))
    status = Column(String(20), default="available")       # available | driving | off_duty | on_break
    current_lat = Column(Float)
    current_lng = Column(Float)
    rating = Column(Float, default=4.5)
    total_trips = Column(Integer, default=0)
    avatar_color = Column(String(7), default="#00b4d8")
    created_at = Column(DateTime, default=datetime.utcnow)

    shipments = relationship("Shipment", back_populates="driver")

    def to_dict(self):
        return {
            "id": self.id, "name": self.name, "phone": self.phone,
            "email": self.email, "license_number": self.license_number,
            "status": self.status, "current_lat": self.current_lat,
            "current_lng": self.current_lng, "rating": self.rating,
            "total_trips": self.total_trips, "avatar_color": self.avatar_color,
        }


# ── Vehicles ─────────────────────────────────────────────────────────────────

class Vehicle(Base):
    __tablename__ = "vehicles"

    id = Column(String(20), primary_key=True)
    plate_number = Column(String(15))
    type = Column(String(30))          # semi_truck | box_truck | flatbed | refrigerated
    make = Column(String(30))
    model = Column(String(30))
    year = Column(Integer)
    status = Column(String(20), default="active")
    eld_device_id = Column(String(30))
    fuel_type = Column(String(15), default="diesel")
    capacity_tons = Column(Float, default=20.0)

    shipments = relationship("Shipment", back_populates="vehicle")

    def to_dict(self):
        return {
            "id": self.id, "plate_number": self.plate_number,
            "type": self.type, "make": self.make, "model": self.model,
            "year": self.year, "status": self.status,
            "eld_device_id": self.eld_device_id, "fuel_type": self.fuel_type,
            "capacity_tons": self.capacity_tons,
        }


# ── Shipments ────────────────────────────────────────────────────────────────

class Shipment(Base):
    __tablename__ = "shipments"

    id = Column(String(20), primary_key=True)
    tracking_id = Column(String(20), unique=True, nullable=False)
    driver_id = Column(String(20), ForeignKey("drivers.id"))
    vehicle_id = Column(String(20), ForeignKey("vehicles.id"))
    status = Column(String(20), default="scheduled")       # scheduled | picked_up | in_transit | delayed | delivered | exception
    priority = Column(String(10), default="medium")         # low | medium | high | critical

    # Origin
    origin_city = Column(String(60))
    origin_state = Column(String(5))
    origin_lat = Column(Float)
    origin_lng = Column(Float)
    origin_address = Column(String(200))

    # Destination
    dest_city = Column(String(60))
    dest_state = Column(String(5))
    dest_lat = Column(Float)
    dest_lng = Column(Float)
    dest_address = Column(String(200))

    # Current location
    current_lat = Column(Float)
    current_lng = Column(Float)
    heading = Column(Float, default=0)
    speed_mph = Column(Float, default=0)

    # Parties
    shipper_name = Column(String(100))
    receiver_name = Column(String(100))
    shipper_contact = Column(String(100))
    receiver_contact = Column(String(100))

    # Cargo
    cargo_type = Column(String(60))
    cargo_description = Column(Text)
    cargo_weight_lbs = Column(Float)
    pallet_count = Column(Integer, default=0)
    is_hazmat = Column(Boolean, default=False)
    temperature_required = Column(Float)         # nullable = ambient
    temperature_current = Column(Float)

    # Schedule
    scheduled_pickup = Column(DateTime)
    actual_pickup = Column(DateTime)
    estimated_delivery = Column(DateTime)
    actual_delivery = Column(DateTime)

    # Metrics
    distance_miles = Column(Float, default=0)
    distance_remaining = Column(Float, default=0)
    progress_pct = Column(Float, default=0)
    fuel_consumed_gal = Column(Float, default=0)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    driver = relationship("Driver", back_populates="shipments")
    vehicle = relationship("Vehicle", back_populates="shipments")
    checkpoints = relationship("Checkpoint", back_populates="shipment", order_by="Checkpoint.seq")
    events = relationship("TrackingEvent", back_populates="shipment", order_by="TrackingEvent.timestamp.desc()")
    notifications = relationship("Notification", back_populates="shipment")

    def to_dict(self, include_related=False):
        d = {
            "id": self.id, "tracking_id": self.tracking_id,
            "driver_id": self.driver_id, "vehicle_id": self.vehicle_id,
            "status": self.status, "priority": self.priority,
            "origin_city": self.origin_city, "origin_state": self.origin_state,
            "origin_lat": self.origin_lat, "origin_lng": self.origin_lng,
            "origin_address": self.origin_address,
            "dest_city": self.dest_city, "dest_state": self.dest_state,
            "dest_lat": self.dest_lat, "dest_lng": self.dest_lng,
            "dest_address": self.dest_address,
            "current_lat": self.current_lat, "current_lng": self.current_lng,
            "heading": self.heading, "speed_mph": self.speed_mph,
            "shipper_name": self.shipper_name, "receiver_name": self.receiver_name,
            "cargo_type": self.cargo_type, "cargo_description": self.cargo_description,
            "cargo_weight_lbs": self.cargo_weight_lbs, "pallet_count": self.pallet_count,
            "is_hazmat": self.is_hazmat,
            "temperature_required": self.temperature_required,
            "temperature_current": self.temperature_current,
            "scheduled_pickup": self.scheduled_pickup.isoformat() if self.scheduled_pickup else None,
            "actual_pickup": self.actual_pickup.isoformat() if self.actual_pickup else None,
            "estimated_delivery": self.estimated_delivery.isoformat() if self.estimated_delivery else None,
            "actual_delivery": self.actual_delivery.isoformat() if self.actual_delivery else None,
            "distance_miles": self.distance_miles,
            "distance_remaining": self.distance_remaining,
            "progress_pct": self.progress_pct,
            "fuel_consumed_gal": self.fuel_consumed_gal,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_related:
            d["driver"] = self.driver.to_dict() if self.driver else None
            d["vehicle"] = self.vehicle.to_dict() if self.vehicle else None
            d["checkpoints"] = [c.to_dict() for c in self.checkpoints]
            d["events"] = [e.to_dict() for e in self.events[:25]]
        return d


# ── Checkpoints ──────────────────────────────────────────────────────────────

class Checkpoint(Base):
    __tablename__ = "checkpoints"

    id = Column(Integer, primary_key=True, autoincrement=True)
    shipment_id = Column(String(20), ForeignKey("shipments.id"))
    name = Column(String(100))
    city = Column(String(60))
    state = Column(String(5))
    lat = Column(Float)
    lng = Column(Float)
    status = Column(String(20), default="pending")    # pending | arrived | departed | skipped
    planned_arrival = Column(DateTime)
    actual_arrival = Column(DateTime)
    actual_departure = Column(DateTime)
    notes = Column(Text)
    seq = Column(Integer, default=0)

    shipment = relationship("Shipment", back_populates="checkpoints")

    def to_dict(self):
        return {
            "id": self.id, "shipment_id": self.shipment_id,
            "name": self.name, "city": self.city, "state": self.state,
            "lat": self.lat, "lng": self.lng, "status": self.status,
            "planned_arrival": self.planned_arrival.isoformat() if self.planned_arrival else None,
            "actual_arrival": self.actual_arrival.isoformat() if self.actual_arrival else None,
            "actual_departure": self.actual_departure.isoformat() if self.actual_departure else None,
            "notes": self.notes, "seq": self.seq,
        }


# ── Tracking Events ─────────────────────────────────────────────────────────

class TrackingEvent(Base):
    __tablename__ = "tracking_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    shipment_id = Column(String(20), ForeignKey("shipments.id"))
    event_type = Column(String(30))   # location_update | status_change | delay | exception | checkpoint | weather | system
    title = Column(String(100))
    description = Column(Text)
    lat = Column(Float)
    lng = Column(Float)
    timestamp = Column(DateTime, default=datetime.utcnow)
    metadata_json = Column(Text)       # JSON blob

    shipment = relationship("Shipment", back_populates="events")

    def to_dict(self):
        return {
            "id": self.id, "shipment_id": self.shipment_id,
            "event_type": self.event_type, "title": self.title,
            "description": self.description,
            "lat": self.lat, "lng": self.lng,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "metadata_json": self.metadata_json,
        }


# ── Notifications ────────────────────────────────────────────────────────────

class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, autoincrement=True)
    shipment_id = Column(String(20), ForeignKey("shipments.id"), nullable=True)
    type = Column(String(30))          # delay | exception | arrival | departure | weather | traffic | system
    severity = Column(String(10))      # info | warning | critical
    title = Column(String(150))
    message = Column(Text)
    recipient = Column(String(60))     # dispatcher | shipper | receiver | driver | all
    acknowledged = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    acknowledged_at = Column(DateTime)

    shipment = relationship("Shipment", back_populates="notifications")

    def to_dict(self):
        return {
            "id": self.id, "shipment_id": self.shipment_id,
            "type": self.type, "severity": self.severity,
            "title": self.title, "message": self.message,
            "recipient": self.recipient, "acknowledged": self.acknowledged,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "acknowledged_at": self.acknowledged_at.isoformat() if self.acknowledged_at else None,
        }


# ── Agent Messages ───────────────────────────────────────────────────────────

class AgentMessage(Base):
    __tablename__ = "agent_messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    from_agent = Column(String(50))
    to_agent = Column(String(50))
    message_type = Column(String(30))
    payload_json = Column(Text)
    timestamp = Column(DateTime, default=datetime.utcnow)
    processed = Column(Boolean, default=False)

    def to_dict(self):
        return {
            "id": self.id, "from_agent": self.from_agent,
            "to_agent": self.to_agent, "message_type": self.message_type,
            "payload_json": self.payload_json,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "processed": self.processed,
        }


def init_db():
    """Create all tables."""
    Base.metadata.create_all(engine)
    return engine
