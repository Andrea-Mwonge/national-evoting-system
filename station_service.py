"""
station_service.py  –  Business logic for voting-station management.
"""
from models import VotingStation
from storage import DataStore
from auth import Session, log_action
import ui


def create_station(ds: DataStore, session: Session):
    ui.clear_screen()
    ui.header("CREATE VOTING STATION", ui.THEME_ADMIN)
    name = ui.prompt("Station Name")
    if not name:
        ui.error("Name cannot be empty."); ui.pause(); return
    location = ui.prompt("Location/Address")
    if not location:
        ui.error("Location cannot be empty."); ui.pause(); return
    region = ui.prompt("Region/District")
    try:
        capacity = int(ui.prompt("Voter Capacity"))
        if capacity <= 0: raise ValueError
    except ValueError:
        ui.error("Invalid capacity."); ui.pause(); return
    supervisor   = ui.prompt("Station Supervisor Name")
    contact      = ui.prompt("Contact Phone")
    opening_time = ui.prompt("Opening Time (e.g. 0800)")
    closing_time = ui.prompt("Closing Time (e.g. 1700)")

    sid = ds.station_id_counter
    s = VotingStation(id=sid, name=name, location=location, region=region,
                      capacity=capacity, supervisor=supervisor, contact=contact,
                      opening_time=opening_time, closing_time=closing_time,
                      created_by=session.current_user.username)
    ds.stations[sid] = s
    ds.station_id_counter += 1
    ds.save()
    log_action(ds, "CREATE_STATION", session.current_user.username,
               f"Created station {name} ID {sid}")
    ui.success(f"Voting Station '{name}' created! ID {sid}")
    ui.pause()


def view_all_stations(ds: DataStore):
    ui.clear_screen()
    ui.header("ALL VOTING STATIONS", ui.THEME_ADMIN)
    if not ds.stations:
        ui.info("No voting stations found."); ui.pause(); return
    ui.table_header(
        f"{'ID':<5} {'Name':<25} {'Location':<25} {'Region':<15} {'Cap.':<8} {'Reg.':<8} {'Status':<10}",
        ui.THEME_ADMIN)
    ui.table_divider(96, ui.THEME_ADMIN)
    for sid, s in ds.stations.items():
        reg = sum(1 for v in ds.voters.values() if v.station_id == sid)
        badge = ui.status_badge("Active", True) if s.is_active else ui.status_badge("Inactive", False)
        print(f"  {sid:<5} {s.name:<25} {s.location:<25} {s.region:<15} {s.capacity:<8} {reg:<8} {badge}")
    print(f"  {ui.DIM}Total Stations: {len(ds.stations)}{ui.RESET}")
    ui.pause()


def update_station(ds: DataStore, session: Session):
    ui.clear_screen()
    ui.header("UPDATE VOTING STATION", ui.THEME_ADMIN)
    if not ds.stations:
        ui.info("No stations found."); ui.pause(); return
    for sid, s in ds.stations.items():
        print(f"  {ui.THEME_ADMIN}{sid}.{ui.RESET} {s.name} {ui.DIM}- {s.location}{ui.RESET}")
    try:
        sid = int(ui.prompt("Station ID to update"))
    except ValueError:
        ui.error("Invalid input."); ui.pause(); return
    if sid not in ds.stations:
        ui.error("Station not found."); ui.pause(); return
    s = ds.stations[sid]
    ui.info("Press Enter to keep current value")
    v = ui.prompt(f"Name [{s.name}]");         s.name = v or s.name
    v = ui.prompt(f"Location [{s.location}]"); s.location = v or s.location
    v = ui.prompt(f"Region [{s.region}]");     s.region = v or s.region
    v = ui.prompt(f"Capacity [{s.capacity}]")
    if v:
        try: s.capacity = int(v)
        except ValueError: ui.warning("Invalid number, keeping old value.")
    v = ui.prompt(f"Supervisor [{s.supervisor}]"); s.supervisor = v or s.supervisor
    v = ui.prompt(f"Contact [{s.contact}]");       s.contact = v or s.contact
    ds.save()
    log_action(ds, "UPDATE_STATION", session.current_user.username,
               f"Updated station {s.name} ID {sid}")
    ui.success(f"Station '{s.name}' updated successfully!")
    ui.pause()


def delete_station(ds: DataStore, session: Session):
    ui.clear_screen()
    ui.header("DELETE VOTING STATION", ui.THEME_ADMIN)
    if not ds.stations:
        ui.info("No stations found."); ui.pause(); return
    for sid, s in ds.stations.items():
        badge = ui.status_badge("Active", True) if s.is_active else ui.status_badge("Inactive", False)
        print(f"  {ui.THEME_ADMIN}{sid}.{ui.RESET} {s.name} {ui.DIM}{s.location}{ui.RESET} {badge}")
    try:
        sid = int(ui.prompt("Station ID to delete"))
    except ValueError:
        ui.error("Invalid input."); ui.pause(); return
    if sid not in ds.stations:
        ui.error("Station not found."); ui.pause(); return
    vc = sum(1 for v in ds.voters.values() if v.station_id == sid)
    if vc:
        ui.warning(f"{vc} voters are registered at this station.")
        if ui.prompt("Proceed with deactivation? (yes/no)").lower() != "yes":
            ui.info("Cancelled."); ui.pause(); return
    if ui.prompt(f"Confirm deactivation of '{ds.stations[sid].name}'? (yes/no)").lower() == "yes":
        ds.stations[sid].is_active = False
        ds.save()
        log_action(ds, "DELETE_STATION", session.current_user.username,
                   f"Deactivated station {ds.stations[sid].name}")
        ui.success(f"Station '{ds.stations[sid].name}' deactivated.")
    else:
        ui.info("Cancelled.")
    ui.pause()
