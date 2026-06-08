from app.core.security import hash_password
from app.db.database import SessionLocal
from app.db.models import (
    User,
    Worker,
    Zone,
    RFIDReader,
    ZoneAccessControl,
    WorkerZoneAssignment,
)


def seed_data():
    db = SessionLocal()

    try:
        # ---------------- USERS ----------------
        users = [
            User(
                full_name="Safety Director",
                email="director@safety.com",
                password_hash=hash_password("password123"),
                role="safety_director",
            ),
            User(
                full_name="Shift Supervisor",
                email="supervisor@safety.com",
                password_hash=hash_password("password123"),
                role="shift_supervisor",
            ),
            User(
                full_name="IT Admin",
                email="itadmin@safety.com",
                password_hash=hash_password("password123"),
                role="it_admin",
            ),
            User(
                full_name="Auditor",
                email="auditor@safety.com",
                password_hash=hash_password("password123"),
                role="auditor",
            ),
        ]

        for user in users:
            existing = db.query(User).filter(User.email == user.email).first()
            if not existing:
                db.add(user)

        db.commit()

        # ---------------- ZONES ----------------
        zones = [
            Zone(zone_code="ZONE_A", zone_name="Control Room", zone_type="safe", description="Main monitoring area"),
            Zone(zone_code="ZONE_B", zone_name="Excavation Area", zone_type="safe", description="Regular work area"),
            Zone(zone_code="ZONE_C", zone_name="Blasting Zone", zone_type="danger", description="High-risk blasting area"),
            Zone(zone_code="ZONE_D", zone_name="Tunnel Risk Area", zone_type="danger", description="Tunnel risk section"),
            Zone(zone_code="ZONE_E", zone_name="Electrical Control Room", zone_type="restricted", description="Restricted electrical room"),
            Zone(zone_code="ZONE_F", zone_name="Emergency Muster Point", zone_type="muster", description="Emergency assembly point"),
        ]

        for zone in zones:
            existing = db.query(Zone).filter(Zone.zone_code == zone.zone_code).first()
            if not existing:
                db.add(zone)

        db.commit()

        # ---------------- WORKERS ----------------
        workers = [
            Worker(employee_code="EMP001", full_name="Ravi", tag_id="TAG001", department="Mining Operations", shift_name="Morning", status="offline"),
            Worker(employee_code="EMP002", full_name="Kumar", tag_id="TAG002", department="Safety Team", shift_name="Morning", status="offline"),
            Worker(employee_code="EMP003", full_name="Suresh", tag_id="TAG003", department="Maintenance", shift_name="Morning", status="offline"),
            Worker(employee_code="EMP004", full_name="Arun", tag_id="TAG004", department="Electrical Team", shift_name="Morning", status="offline"),
            Worker(employee_code="EMP005", full_name="Meena", tag_id="TAG005", department="Shift Supervision", shift_name="Morning", status="offline"),
            Worker(employee_code="EMP006", full_name="Arjun", tag_id="TAG006", department="Rescue Operations", shift_name="Morning", status="offline"),
        ]

        for worker in workers:
            existing = db.query(Worker).filter(Worker.employee_code == worker.employee_code).first()
            if not existing:
                db.add(worker)

        db.commit()

        # ---------------- RFID READERS ----------------
        reader_data = [
            ("READER_A", "Reader A - Control Room", "ZONE_A", "Control Room entrance"),
            ("READER_B", "Reader B - Excavation Area", "ZONE_B", "Excavation entry point"),
            ("READER_C", "Reader C - Blasting Zone", "ZONE_C", "Blasting zone gate"),
            ("READER_D", "Reader D - Tunnel Risk Area", "ZONE_D", "Tunnel entry point"),
            ("READER_E", "Reader E - Electrical Control Room", "ZONE_E", "Electrical room entrance"),
            ("READER_F", "Reader F - Muster Point", "ZONE_F", "Emergency muster point"),
        ]

        for reader_code, reader_name, zone_code, location_description in reader_data:
            zone = db.query(Zone).filter(Zone.zone_code == zone_code).first()
            existing = db.query(RFIDReader).filter(RFIDReader.reader_code == reader_code).first()

            if zone and not existing:
                db.add(
                    RFIDReader(
                        reader_code=reader_code,
                        reader_name=reader_name,
                        zone_id=zone.id,
                        location_description=location_description,
                    )
                )

        db.commit()

        # ---------------- ZONE ACCESS CONTROLS ----------------
        access_rules = [
            ("ZONE_A", "Safety Team"),
            ("ZONE_A", "Shift Supervision"),
            ("ZONE_A", "Mining Operations"),
            ("ZONE_B", "Mining Operations"),
            ("ZONE_B", "Safety Team"),
            ("ZONE_B", "Maintenance"),
            ("ZONE_C", "Safety Team"),
            ("ZONE_C", "Rescue Operations"),
            ("ZONE_D", "Mining Operations"),
            ("ZONE_D", "Safety Team"),
            ("ZONE_D", "Rescue Operations"),
            ("ZONE_E", "Electrical Team"),
            ("ZONE_E", "Safety Team"),
            ("ZONE_F", "All"),
        ]

        for zone_code, allowed_department in access_rules:
            zone = db.query(Zone).filter(Zone.zone_code == zone_code).first()

            if zone:
                existing = (
                    db.query(ZoneAccessControl)
                    .filter(
                        ZoneAccessControl.zone_id == zone.id,
                        ZoneAccessControl.allowed_department == allowed_department,
                    )
                    .first()
                )

                if not existing:
                    db.add(
                        ZoneAccessControl(
                            zone_id=zone.id,
                            allowed_department=allowed_department,
                        )
                    )

        db.commit()

        # ---------------- WORKER ZONE ASSIGNMENTS ----------------
        assignments = [
            ("EMP001", "ZONE_B", "Morning"),
            ("EMP002", "ZONE_A", "Morning"),
            ("EMP003", "ZONE_B", "Morning"),
            ("EMP004", "ZONE_E", "Morning"),
            ("EMP005", "ZONE_A", "Morning"),
            ("EMP006", "ZONE_F", "Morning"),
        ]

        for employee_code, zone_code, shift_name in assignments:
            worker = db.query(Worker).filter(Worker.employee_code == employee_code).first()
            zone = db.query(Zone).filter(Zone.zone_code == zone_code).first()

            if worker and zone:
                existing = (
                    db.query(WorkerZoneAssignment)
                    .filter(
                        WorkerZoneAssignment.worker_id == worker.id,
                        WorkerZoneAssignment.zone_id == zone.id,
                        WorkerZoneAssignment.shift_name == shift_name,
                    )
                    .first()
                )

                if not existing:
                    db.add(
                        WorkerZoneAssignment(
                            worker_id=worker.id,
                            zone_id=zone.id,
                            shift_name=shift_name,
                        )
                    )

        db.commit()

        print("Seed data inserted successfully.")

    except Exception as e:
        db.rollback()
        print("Seed data failed:", e)

    finally:
        db.close()


if __name__ == "__main__":
    seed_data()