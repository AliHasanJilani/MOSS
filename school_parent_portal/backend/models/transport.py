"""Transport fleet, routes, assignments, and GPS-ready events."""

from __future__ import annotations

import uuid
from datetime import datetime, time
from decimal import Decimal
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Time,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.models.base import (
    Base,
    RequiredTenantMixin,
    SoftDeleteMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)
from backend.models.enums import TransportStatus

if TYPE_CHECKING:
    from backend.models.user import StudentProfile, User


class Driver(
    UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, RequiredTenantMixin, Base
):
    """Bus / van driver."""

    __tablename__ = "drivers"
    __table_args__ = (
        UniqueConstraint("school_id", "license_number", name="uq_drivers_license"),
    )

    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
    )
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    phone: Mapped[str] = mapped_column(String(30), nullable=False)
    license_number: Mapped[str] = mapped_column(String(50), nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )

    user: Mapped[Optional["User"]] = relationship()


class Vehicle(
    UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, RequiredTenantMixin, Base
):
    """School bus / vehicle."""

    __tablename__ = "vehicles"
    __table_args__ = (
        UniqueConstraint("school_id", "bus_number", name="uq_vehicles_bus_number"),
        UniqueConstraint(
            "school_id", "registration_number", name="uq_vehicles_registration"
        ),
        Index("ix_vehicles_status", "school_id", "current_status"),
    )

    bus_number: Mapped[str] = mapped_column(String(30), nullable=False)
    registration_number: Mapped[str] = mapped_column(String(40), nullable=False)
    capacity: Mapped[Optional[int]] = mapped_column(Integer)
    driver_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("drivers.id", ondelete="SET NULL"),
        index=True,
    )
    current_status: Mapped[TransportStatus] = mapped_column(
        Enum(TransportStatus, name="transport_status", native_enum=False),
        nullable=False,
        default=TransportStatus.IDLE,
        server_default=TransportStatus.IDLE.value,
    )
    gps_device_id: Mapped[Optional[str]] = mapped_column(String(100))

    driver: Mapped[Optional[Driver]] = relationship()
    routes: Mapped[List["Route"]] = relationship(back_populates="vehicle")


class Route(
    UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, RequiredTenantMixin, Base
):
    """Named transport route."""

    __tablename__ = "routes"
    __table_args__ = (UniqueConstraint("school_id", "code", name="uq_routes_code"),)

    name: Mapped[str] = mapped_column(String(150), nullable=False)
    code: Mapped[str] = mapped_column(String(30), nullable=False)
    vehicle_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("vehicles.id", ondelete="SET NULL"),
        index=True,
    )
    morning_start_time: Mapped[Optional[time]] = mapped_column(Time)
    evening_start_time: Mapped[Optional[time]] = mapped_column(Time)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )

    vehicle: Mapped[Optional[Vehicle]] = relationship(back_populates="routes")
    stops: Mapped[List["RouteStop"]] = relationship(
        back_populates="route",
        cascade="all, delete-orphan",
        order_by="RouteStop.stop_order",
    )
    assignments: Mapped[List["StudentTransportAssignment"]] = relationship(
        back_populates="route"
    )


class RouteStop(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    """Ordered stop on a route."""

    __tablename__ = "route_stops"
    __table_args__ = (
        UniqueConstraint("route_id", "stop_order", name="uq_route_stops_order"),
        UniqueConstraint("route_id", "name", name="uq_route_stops_name"),
    )

    route_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("routes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    stop_order: Mapped[int] = mapped_column(Integer, nullable=False)
    landmark: Mapped[Optional[str]] = mapped_column(String(255))
    latitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 7))
    longitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 7))
    estimated_arrival_time: Mapped[Optional[time]] = mapped_column(Time)

    route: Mapped[Route] = relationship(back_populates="stops")


class StudentTransportAssignment(
    UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, RequiredTenantMixin, Base
):
    """Student assigned to a route / stop."""

    __tablename__ = "student_transport_assignments"
    __table_args__ = (
        UniqueConstraint("student_id", name="uq_student_transport_assignments_student"),
    )

    student_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("student_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    route_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("routes.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    pickup_stop_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("route_stops.id", ondelete="SET NULL"),
        index=True,
    )
    drop_stop_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("route_stops.id", ondelete="SET NULL"),
        index=True,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )

    student: Mapped["StudentProfile"] = relationship()
    route: Mapped[Route] = relationship(back_populates="assignments")
    pickup_stop: Mapped[Optional[RouteStop]] = relationship(
        foreign_keys=[pickup_stop_id]
    )
    drop_stop: Mapped[Optional[RouteStop]] = relationship(foreign_keys=[drop_stop_id])


class BusLocationEvent(UUIDPrimaryKeyMixin, TimestampMixin, RequiredTenantMixin, Base):
    """GPS-ready location ping. Append-only event stream."""

    __tablename__ = "bus_location_events"
    __table_args__ = (
        Index("ix_bus_location_events_vehicle_recorded", "vehicle_id", "recorded_at"),
        Index("ix_bus_location_events_school", "school_id", "recorded_at"),
    )

    vehicle_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("vehicles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    route_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("routes.id", ondelete="SET NULL"),
        index=True,
    )
    latitude: Mapped[Decimal] = mapped_column(Numeric(10, 7), nullable=False)
    longitude: Mapped[Decimal] = mapped_column(Numeric(10, 7), nullable=False)
    speed_kmh: Mapped[Optional[Decimal]] = mapped_column(Numeric(6, 2))
    heading_degrees: Mapped[Optional[Decimal]] = mapped_column(Numeric(6, 2))
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    estimated_arrival_minutes: Mapped[Optional[int]] = mapped_column(Integer)
    status: Mapped[TransportStatus] = mapped_column(
        Enum(TransportStatus, name="bus_location_status", native_enum=False),
        nullable=False,
        default=TransportStatus.ON_ROUTE,
        server_default=TransportStatus.ON_ROUTE.value,
    )

    vehicle: Mapped[Vehicle] = relationship()
    route: Mapped[Optional[Route]] = relationship()
