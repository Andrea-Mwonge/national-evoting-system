"""
poll_service.py  –  Business logic for positions, polls, and voting.
"""
import datetime, hashlib
from models import Position, Poll, Vote, Candidate
from storage import DataStore
from auth import Session, log_action
import ui


# ─── Positions ───────────────────────────────────────────────────────────────

def create_position(ds: DataStore, session: Session):
    ui.clear_screen(); ui.header("CREATE POSITION", ui.THEME_ADMIN)
    title = ui.prompt("Position Title (e.g. President, Governor)")
    if not title: ui.error("Title cannot be empty."); ui.pause(); return
    description = ui.prompt("Description")
    level = ui.prompt("Level (National/Regional/Local)")
    if level.lower() not in ("national", "regional", "local"):
        ui.error("Invalid level."); ui.pause(); return
    try:
        seats = int(ui.prompt("Number of winners/seats"))
        if seats < 1: raise ValueError
    except ValueError:
        ui.error("Invalid number."); ui.pause(); return
    min_age_str = ui.prompt(f"Minimum candidate age [{Candidate.MIN_AGE}]")
    min_age = int(min_age_str) if min_age_str.isdigit() else Candidate.MIN_AGE

    pid = ds.position_id_counter
    p = Position(id=pid, title=title, description=description,
                 level=level.capitalize(), max_winners=seats,
                 min_candidate_age=min_age,
                 created_by=session.current_user.username)
    ds.positions[pid] = p
    ds.position_id_counter += 1
    ds.save()
    log_action(ds, "CREATE_POSITION", session.current_user.username, f"Created position {title} ID {pid}")
    ui.success(f"Position '{title}' created! ID {pid}"); ui.pause()


def view_positions(ds: DataStore):
    ui.clear_screen(); ui.header("ALL POSITIONS", ui.THEME_ADMIN)
    if not ds.positions: ui.info("No positions found."); ui.pause(); return
    ui.table_header(f"{'ID':<5} {'Title':<25} {'Level':<12} {'Seats':<8} {'Min Age':<10} {'Status':<10}", ui.THEME_ADMIN)
    ui.table_divider(70, ui.THEME_ADMIN)
    for p in ds.positions.values():
        badge = ui.status_badge("Active", True) if p.is_active else ui.status_badge("Inactive", False)
        print(f"  {p.id:<5} {p.title:<25} {p.level:<12} {p.max_winners:<8} {p.min_candidate_age:<10} {badge}")
    ui.pause()


def update_position(ds: DataStore, session: Session):
    ui.clear_screen(); ui.header("UPDATE POSITION", ui.THEME_ADMIN)
    if not ds.positions: ui.info("No positions found."); ui.pause(); return
    for pid, p in ds.positions.items():
        print(f"  {ui.THEME_ADMIN}{pid}.{ui.RESET} {p.title} {ui.DIM}{p.level}{ui.RESET}")
    try:
        pid = int(ui.prompt("Position ID to update"))
    except ValueError:
        ui.error("Invalid input."); ui.pause(); return
    if pid not in ds.positions: ui.error("Position not found."); ui.pause(); return
    p = ds.positions[pid]
    v = ui.prompt(f"Title [{p.title}]");           p.title = v or p.title
    v = ui.prompt(f"Description [{p.description[:50]}]"); p.description = v or p.description
    v = ui.prompt(f"Level [{p.level}]")
    if v and v.lower() in ("national", "regional", "local"): p.level = v.capitalize()
    v = ui.prompt(f"Seats [{p.max_winners}]")
    if v:
        try: p.max_winners = int(v)
        except ValueError: ui.warning("Keeping old value.")
    ds.save()
    log_action(ds, "UPDATE_POSITION", session.current_user.username, f"Updated position {p.title}")
    ui.success("Position updated!"); ui.pause()


def delete_position(ds: DataStore, session: Session):
    ui.clear_screen(); ui.header("DELETE POSITION", ui.THEME_ADMIN)
    if not ds.positions: ui.info("No positions found."); ui.pause(); return
    for pid, p in ds.positions.items():
        print(f"  {ui.THEME_ADMIN}{pid}.{ui.RESET} {p.title} {ui.DIM}{p.level}{ui.RESET}")
    try:
        pid = int(ui.prompt("Position ID to delete"))
    except ValueError:
        ui.error("Invalid input."); ui.pause(); return
    if pid not in ds.positions: ui.error("Position not found."); ui.pause(); return
    for poll in ds.polls.values():
        for pp in poll.positions:
            if pp["positionid"] == pid and poll.status == "open":
                ui.error(f"Cannot delete - in active poll {poll.title}"); ui.pause(); return
    if ui.prompt(f"Confirm deactivation of '{ds.positions[pid].title}'? (yes/no)").lower() == "yes":
        ds.positions[pid].is_active = False
        ds.save()
        log_action(ds, "DELETE_POSITION", session.current_user.username,
                   f"Deactivated position {ds.positions[pid].title}")
        ui.success("Position deactivated.")
    ui.pause()


# ─── Polls ───────────────────────────────────────────────────────────────────

def create_poll(ds: DataStore, session: Session):
    ui.clear_screen(); ui.header("CREATE POLL / ELECTION", ui.THEME_ADMIN)
    title = ui.prompt("Poll/Election Title")
    if not title: ui.error("Title cannot be empty."); ui.pause(); return
    description   = ui.prompt("Description")
    election_type = ui.prompt("Election Type (General/Primary/By-election/Referendum)")
    start_date    = ui.prompt("Start Date (YYYY-MM-DD)")
    end_date      = ui.prompt("End Date (YYYY-MM-DD)")
    try:
        sd = datetime.datetime.strptime(start_date, "%Y-%m-%d")
        ed = datetime.datetime.strptime(end_date,   "%Y-%m-%d")
        if ed <= sd: ui.error("End date must be after start date."); ui.pause(); return
    except ValueError:
        ui.error("Invalid date format."); ui.pause(); return

    active_pos = {pid: p for pid, p in ds.positions.items() if p.is_active}
    if not active_pos: ui.error("No active positions."); ui.pause(); return
    ui.subheader("Available Positions", ui.THEME_ADMIN_ACCENT)
    for pid, p in active_pos.items():
        print(f"  {ui.THEME_ADMIN}{pid}.{ui.RESET} {p.title} {ui.DIM}{p.level} - {p.max_winners} seats{ui.RESET}")
    try:
        sel_pos_ids = [int(x.strip()) for x in ui.prompt("Position IDs (comma-separated)").split(",")]
    except ValueError:
        ui.error("Invalid input."); ui.pause(); return

    poll_positions = []
    for spid in sel_pos_ids:
        if spid not in active_pos:
            ui.warning(f"Position ID {spid} not found or inactive. Skipping."); continue
        poll_positions.append({
            "positionid": spid,
            "positiontitle": ds.positions[spid].title,
            "candidateids": [],
            "maxwinners": ds.positions[spid].max_winners,
        })
    if not poll_positions: ui.error("No valid positions selected."); ui.pause(); return

    active_stations = {sid: s for sid, s in ds.stations.items() if s.is_active}
    if not active_stations: ui.error("No voting stations. Create stations first."); ui.pause(); return
    ui.subheader("Available Voting Stations", ui.THEME_ADMIN_ACCENT)
    for sid, s in active_stations.items():
        print(f"  {ui.THEME_ADMIN}{sid}.{ui.RESET} {s.name} {ui.DIM}{s.location}{ui.RESET}")
    if ui.prompt("Use all active stations? (yes/no)").lower() == "yes":
        sel_station_ids = list(active_stations.keys())
    else:
        try:
            sel_station_ids = [int(x.strip()) for x in ui.prompt("Station IDs (comma-separated)").split(",")]
        except ValueError:
            ui.error("Invalid input."); ui.pause(); return

    pid = ds.poll_id_counter
    poll = Poll(id=pid, title=title, description=description,
                election_type=election_type, start_date=start_date,
                end_date=end_date, created_by=session.current_user.username)
    poll.positions   = poll_positions
    poll.station_ids = sel_station_ids
    ds.polls[pid] = poll
    ds.poll_id_counter += 1
    ds.save()
    log_action(ds, "CREATE_POLL", session.current_user.username, f"Created poll {title} ID {pid}")
    ui.success(f"Poll '{title}' created! ID {pid}")
    ui.warning("Status: DRAFT - Assign candidates and then open the poll.")
    ui.pause()


def view_all_polls(ds: DataStore):
    ui.clear_screen(); ui.header("ALL POLLS / ELECTIONS", ui.THEME_ADMIN)
    if not ds.polls: ui.info("No polls found."); ui.pause(); return
    for pid, poll in ds.polls.items():
        sc = ui.GREEN if poll.status == "open" else ui.YELLOW if poll.status == "draft" else ui.RED
        print(f"  {ui.BOLD}{ui.THEME_ADMIN}Poll {poll.id}: {poll.title}{ui.RESET}")
        print(f"  {ui.DIM}Type:{ui.RESET} {poll.election_type}  {ui.DIM}Status:{ui.RESET} {sc}{ui.BOLD}{poll.status.upper()}{ui.RESET}")
        print(f"  {ui.DIM}Period:{ui.RESET} {poll.start_date} to {poll.end_date}  {ui.DIM}Votes:{ui.RESET} {poll.total_votes_cast}")
        for pos in poll.positions:
            names = ", ".join(ds.candidates[cid].fullname for cid in pos["candidateids"] if cid in ds.candidates)
            display = names if names else f"{ui.DIM}None assigned{ui.RESET}"
            print(f"    {ui.THEME_ADMIN_ACCENT}▸{ui.RESET} {pos['positiontitle']}: {display}")
        print()
    ui.pause()


def update_poll(ds: DataStore, session: Session):
    ui.clear_screen(); ui.header("UPDATE POLL", ui.THEME_ADMIN)
    if not ds.polls: ui.info("No polls found."); ui.pause(); return
    for pid, poll in ds.polls.items():
        sc = ui.GREEN if poll.status == "open" else ui.YELLOW if poll.status == "draft" else ui.RED
        print(f"  {ui.THEME_ADMIN}{pid}.{ui.RESET} {poll.title} {sc}{poll.status}{ui.RESET}")
    try:
        pid = int(ui.prompt("Poll ID to update"))
    except ValueError:
        ui.error("Invalid input."); ui.pause(); return
    if pid not in ds.polls: ui.error("Poll not found."); ui.pause(); return
    poll = ds.polls[pid]
    if poll.status == "open":
        ui.error("Cannot update an open poll. Close it first."); ui.pause(); return
    if poll.status == "closed" and poll.total_votes_cast > 0:
        ui.error("Cannot update a poll with votes."); ui.pause(); return
    v = ui.prompt(f"Title [{poll.title}]");             poll.title = v or poll.title
    v = ui.prompt(f"Description [{poll.description[:50]}]"); poll.description = v or poll.description
    v = ui.prompt(f"Election Type [{poll.election_type}]"); poll.election_type = v or poll.election_type
    v = ui.prompt(f"Start Date [{poll.start_date}]")
    if v:
        try: datetime.datetime.strptime(v, "%Y-%m-%d"); poll.start_date = v
        except ValueError: ui.warning("Invalid date, keeping old value.")
    v = ui.prompt(f"End Date [{poll.end_date}]")
    if v:
        try: datetime.datetime.strptime(v, "%Y-%m-%d"); poll.end_date = v
        except ValueError: ui.warning("Invalid date, keeping old value.")
    ds.save()
    log_action(ds, "UPDATE_POLL", session.current_user.username, f"Updated poll {poll.title}")
    ui.success("Poll updated!"); ui.pause()


def delete_poll(ds: DataStore, session: Session):
    ui.clear_screen(); ui.header("DELETE POLL", ui.THEME_ADMIN)
    if not ds.polls: ui.info("No polls found."); ui.pause(); return
    for pid, poll in ds.polls.items():
        print(f"  {ui.THEME_ADMIN}{pid}.{ui.RESET} {poll.title} {ui.DIM}{poll.status}{ui.RESET}")
    try:
        pid = int(ui.prompt("Poll ID to delete"))
    except ValueError:
        ui.error("Invalid input."); ui.pause(); return
    if pid not in ds.polls: ui.error("Poll not found."); ui.pause(); return
    if ds.polls[pid].status == "open":
        ui.error("Cannot delete an open poll. Close it first."); ui.pause(); return
    if ds.polls[pid].total_votes_cast > 0:
        ui.warning(f"This poll has {ds.polls[pid].total_votes_cast} votes recorded.")
    if ui.prompt(f"Confirm deletion of '{ds.polls[pid].title}'? (yes/no)").lower() == "yes":
        title = ds.polls[pid].title
        del ds.polls[pid]
        ds.votes = [v for v in ds.votes if v.poll_id != pid]
        ds.save()
        log_action(ds, "DELETE_POLL", session.current_user.username, f"Deleted poll {title}")
        ui.success(f"Poll '{title}' deleted.")
    ui.pause()


def open_close_poll(ds: DataStore, session: Session):
    ui.clear_screen(); ui.header("OPEN / CLOSE POLL", ui.THEME_ADMIN)
    if not ds.polls: ui.info("No polls found."); ui.pause(); return
    for pid, poll in ds.polls.items():
        sc = ui.GREEN if poll.status == "open" else ui.YELLOW if poll.status == "draft" else ui.RED
        print(f"  {ui.THEME_ADMIN}{pid}.{ui.RESET} {poll.title} {sc}{ui.BOLD}{poll.status.upper()}{ui.RESET}")
    try:
        pid = int(ui.prompt("Poll ID"))
    except ValueError:
        ui.error("Invalid input."); ui.pause(); return
    if pid not in ds.polls: ui.error("Poll not found."); ui.pause(); return
    poll = ds.polls[pid]
    if poll.status == "draft":
        if not any(pos["candidateids"] for pos in poll.positions):
            ui.error("Cannot open - no candidates assigned."); ui.pause(); return
        if ui.prompt(f"Open poll '{poll.title}'? Voting will begin. (yes/no)").lower() == "yes":
            poll.status = "open"
            log_action(ds, "OPEN_POLL", session.current_user.username, f"Opened poll {poll.title}")
            ds.save(); ui.success(f"Poll '{poll.title}' is now OPEN for voting!")
    elif poll.status == "open":
        if ui.prompt(f"Close poll '{poll.title}'? No more votes accepted. (yes/no)").lower() == "yes":
            poll.status = "closed"
            log_action(ds, "CLOSE_POLL", session.current_user.username, f"Closed poll {poll.title}")
            ds.save(); ui.success(f"Poll '{poll.title}' is now CLOSED.")
    else:
        ui.info("This poll is already closed.")
        if ui.prompt("Reopen it? (yes/no)").lower() == "yes":
            poll.status = "open"
            log_action(ds, "REOPEN_POLL", session.current_user.username, f"Reopened poll {poll.title}")
            ds.save(); ui.success("Poll reopened!")
    ui.pause()


def assign_candidates(ds: DataStore, session: Session):
    ui.clear_screen(); ui.header("ASSIGN CANDIDATES TO POLL", ui.THEME_ADMIN)
    if not ds.polls: ui.info("No polls found."); ui.pause(); return
    if not ds.candidates: ui.info("No candidates found."); ui.pause(); return
    for pid, poll in ds.polls.items():
        print(f"  {ui.THEME_ADMIN}{pid}.{ui.RESET} {poll.title} {ui.DIM}{poll.status}{ui.RESET}")
    try:
        pid = int(ui.prompt("Poll ID"))
    except ValueError:
        ui.error("Invalid input."); ui.pause(); return
    if pid not in ds.polls: ui.error("Poll not found."); ui.pause(); return
    poll = ds.polls[pid]
    if poll.status == "open":
        ui.error("Cannot modify candidates of an open poll."); ui.pause(); return

    for pos in poll.positions:
        ui.subheader(f"Position: {pos['positiontitle']}", ui.THEME_ADMIN_ACCENT)
        current = [ds.candidates[cid].fullname for cid in pos["candidateids"] if cid in ds.candidates]
        print(f"  {ui.DIM}Current:{ui.RESET} {', '.join(current) if current else 'None assigned'}")
        pos_data  = ds.positions.get(pos["positionid"])
        min_age   = pos_data.min_candidate_age if pos_data else Candidate.MIN_AGE
        eligible  = {cid: c for cid, c in ds.candidates.items()
                     if c.is_active and c.is_approved and c.age >= min_age}
        if not eligible: ui.info("No eligible candidates."); continue
        ui.subheader("Available Candidates", ui.THEME_ADMIN)
        for cid, c in eligible.items():
            marker = f" {ui.GREEN}[ASSIGNED]{ui.RESET}" if cid in pos["candidateids"] else ""
            print(f"  {ui.THEME_ADMIN}{cid}.{ui.RESET} {c.fullname} {ui.DIM}{c.party} - Age {c.age}{ui.RESET}{marker}")
        if ui.prompt(f"Assign candidates for {pos['positiontitle']}? (yes/no)").lower() == "yes":
            try:
                new_ids = [int(x.strip()) for x in ui.prompt("Enter Candidate IDs (comma-separated)").split(",")]
                valid   = []
                for ncid in new_ids:
                    if ncid in eligible: valid.append(ncid)
                    else: ui.warning(f"Candidate {ncid} not eligible. Skipping.")
                pos["candidateids"] = valid
                ui.success(f"{len(valid)} candidates assigned.")
            except ValueError:
                ui.error("Invalid input. Skipping this position.")
    ds.save()
    log_action(ds, "ASSIGN_CANDIDATES", session.current_user.username,
               f"Updated candidates for poll {poll.title}")
    ui.pause()
