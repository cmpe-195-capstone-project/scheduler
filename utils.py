from datetime import datetime
from sqlalchemy.orm import Session
from database import FireData
from sqlalchemy.exc import SQLAlchemyError
# list of valid formats for santa clara county
valid_county = ["Santa Clara", "Santa Clara County", "County of Santa Clara", "SCC", "SCL"]

# function to parse datetime strings from the API.
def parse_datetime(date_string: str | None) -> datetime | None:
    if not date_string:
        return None

    # handle the 'Z' for UTC timezone 
    if date_string.endswith('Z'):
        date_string = date_string[:-1] + '+00:00'
    return datetime.fromisoformat(date_string)


def proceess_fire_data(fire: dict, db: Session):
    try:
        # make sure to only look at data from Santa Clara County
        if fire.get("County").lower() not in map(str.lower, valid_county):
            return

        # db.merge() function handles either creating a new record or updating an existing one based on the primary key (id).
        fire_instance = FireData(
            id=fire.get("UniqueId"),
            name=fire.get("Name", "N/A"),
            location=fire.get("Location", "N/A"),
            county=fire.get("County", "N/A"),
            is_active=fire.get("IsActive", False),
            final=fire.get("Final", False),
            updated_datetime=parse_datetime(fire.get("Updated")),
            start_datetime=parse_datetime(fire.get("Started")),
            extinguished_datetime=parse_datetime(fire.get("ExtinguishedDate")),
            start_date=parse_datetime(fire.get("StartedDateOnly")),
            acres_burned=float(fire.get("AcresBurned", 0.0)),
            percent_contained=float(fire.get("PercentContained", 0.0)),
            latitude=float(fire.get("Latitude", 0.0)),
            longitude=float(fire.get("Longitude", 0.0)),
            fire_type=fire.get("Type", "Unknown"),
            control_statement=fire.get("ControlStatement"),
            url=fire.get("Url"),
        )

        db.merge(fire_instance)


    except (ValueError, TypeError, AttributeError) as e:
        print(f"Data conversion failed for ID: {fire.get('UniqueId')}")
        raise
    
    except SQLAlchemyError as e:
        print(f"Database error during merge for ID: {fire.get('UniqueId')}")
        raise 

import json
from database import EvacZoneData

VALID_SCC = ["Santa Clara", "Santa Clara County", "County of Santa Clara", "SCC", "SCL"]

def process_evac_zone(feature: dict, db: Session):
    """
    Process a single feature from the California Evacuation Aggregation GeoJSON.
    """
    props = feature.get("properties", {})
    geom  = feature.get("geometry")

    county = props.get("COUNTY")
    if not county or county.lower() not in map(str.lower, VALID_SCC):
        return

    zone_id   = props.get("ZONE_ID") or str(props.get("OBJECTID"))
    zone_name = props.get("ZONE_NAME") or zone_id
    status    = props.get("STATUS")
    notes     = props.get("NOTES")

    updated_raw = props.get("EditDate") or props.get("STATEWIDE_LAST_UPDATED")

    geom_json = json.dumps(geom) if geom else None

    try:
        zone = EvacZoneData(
            id=zone_id,
            name=zone_name,
            county=county,
            status=status,
            notes=notes,
            geometry_geojson=geom_json,
            is_active=True,
            updated_at=updated_raw,
        )
        db.merge(zone)

    except SQLAlchemyError:
        print(f"Database error during evac zone merge for zone {zone_id}")
        raise
    except Exception:
        print(f"Failed to parse evac zone feature: {feature}")
        raise
