"""
admin_service.py  –  Admin account management + reporting / statistics.
"""
from models import Admin, hash_password
from storage import DataStore
from auth import Session, log_action
import ui


def create_admin(ds: DataStore, session: Session):
    ui.clear_screen(); ui.header("CREATE ADMIN ACCOUNT", ui.THEME_ADMIN)
    if session.current_role != "superadmin":
        ui.error("Only super admins can create admin accounts."); ui.pause(); return
    username = ui.prompt("Username")
    if not username: ui.error("Username cannot be empty."); ui.pause(); return
    if any(a.username == username for a in ds.admins.values()):
        ui.error("Username already exists."); ui.pause(); return
    fullname = ui.prompt("Full Name")
    email    = ui.prompt("Email")
    password = ui.masked_input("Password").strip()
    if len(password) < 6: ui.error("Password must be at least 6 characters."); ui.pause(); return
    ui.subheader("Available Roles", ui.THEME_ADMIN_ACCENT)
    role_map = {1: "superadmin", 2: "electionofficer", 3: "stationmanager", 4: "auditor"}
    for num, role in role_map.items():
        print(f"  {ui.THEME_ADMIN}{num}.{ui.RESET} {role}")
    try:
        choice = int(ui.prompt("Role (1-4)"))
        if choice not in role_map: raise ValueError
        role = role_map[choice]
    except ValueError:
        ui.error("Invalid role."); ui.pause(); return
    aid = ds.admin_id_counter
    ds.admins[aid] = Admin(id=aid, username=username,
                           password=hash_password(password),
                           fullname=fullname, email=email, role=role)
    ds.admin_id_counter += 1
    ds.save()
    log_action(ds, "CREATE_ADMIN", session.current_user.username,
               f"Created admin {username} Role {role}")
    ui.success(f"Admin '{username}' created with role '{role}'"); ui.pause()


def view_admins(ds: DataStore):
    ui.clear_screen(); ui.header("ALL ADMIN ACCOUNTS", ui.THEME_ADMIN)
    ui.table_header(f"{'ID':<5} {'Username':<20} {'Full Name':<25} {'Role':<20} {'Active':<8}", ui.THEME_ADMIN)
    ui.table_divider(78, ui.THEME_ADMIN)
    for a in ds.admins.values():
        badge = ui.status_badge("Yes", True) if a.is_active else ui.status_badge("No", False)
        print(f"  {a.id:<5} {a.username:<20} {a.fullname:<25} {a.role:<20} {badge}")
    print(f"  {ui.DIM}Total Admins: {len(ds.admins)}{ui.RESET}"); ui.pause()


def deactivate_admin(ds: DataStore, session: Session):
    ui.clear_screen(); ui.header("DEACTIVATE ADMIN", ui.THEME_ADMIN)
    if session.current_role != "superadmin":
        ui.error("Only super admins can deactivate admins."); ui.pause(); return
    for aid, a in ds.admins.items():
        badge = ui.status_badge("Active", True) if a.is_active else ui.status_badge("Inactive", False)
        print(f"  {ui.THEME_ADMIN}{aid}.{ui.RESET} {a.username} {ui.DIM}{a.role}{ui.RESET} {badge}")
    try:
        aid = int(ui.prompt("Admin ID to deactivate"))
    except ValueError:
        ui.error("Invalid input."); ui.pause(); return
    if aid not in ds.admins: ui.error("Admin not found."); ui.pause(); return
    if aid == session.current_user.id:
        ui.error("Cannot deactivate your own account."); ui.pause(); return
    if ui.prompt(f"Deactivate '{ds.admins[aid].username}'? (yes/no)").lower() == "yes":
        ds.admins[aid].is_active = False
        ds.save()
        log_action(ds, "DEACTIVATE_ADMIN", session.current_user.username,
                   f"Deactivated admin {ds.admins[aid].username}")
        ui.success("Admin deactivated.")
    ui.pause()


# ─── Reports ─────────────────────────────────────────────────────────────────

def view_poll_results(ds: DataStore):
    ui.clear_screen(); ui.header("POLL RESULTS", ui.THEME_ADMIN)
    if not ds.polls: ui.info("No polls found."); ui.pause(); return
    for pid, poll in ds.polls.items():
        sc = ui.GREEN if poll.status == "open" else ui.YELLOW if poll.status == "draft" else ui.RED
        print(f"  {ui.THEME_ADMIN}{pid}.{ui.RESET} {poll.title} {sc}{poll.status}{ui.RESET}")
    try:
        pid = int(ui.prompt("Poll ID"))
    except ValueError:
        ui.error("Invalid input."); ui.pause(); return
    if pid not in ds.polls: ui.error("Poll not found."); ui.pause(); return
    poll = ds.polls[pid]
    ui.header(f"RESULTS: {poll.title}", ui.THEME_ADMIN)
    sc = ui.GREEN if poll.status == "open" else ui.RED
    eligible = sum(1 for v in ds.voters.values()
                   if v.is_verified and v.is_active and v.station_id in poll.station_ids)
    turnout  = poll.total_votes_cast / eligible * 100 if eligible else 0
    tc = ui.GREEN if turnout >= 50 else ui.YELLOW if turnout >= 25 else ui.RED
    print(f"  {ui.DIM}Status:{ui.RESET} {sc}{ui.BOLD}{poll.status.upper()}{ui.RESET}  {ui.DIM}Votes:{ui.RESET} {ui.BOLD}{poll.total_votes_cast}{ui.RESET}")
    print(f"  {ui.DIM}Eligible:{ui.RESET} {eligible}  {ui.DIM}Turnout:{ui.RESET} {tc}{ui.BOLD}{turnout:.1f}%{ui.RESET}")
    for pos in poll.positions:
        ui.subheader(f"{pos['positiontitle']}  (Seats: {pos['maxwinners']})", ui.THEME_ADMIN_ACCENT)
        vote_counts = {}; abstain = 0; total_pos = 0
        for v in ds.votes:
            if v.poll_id == pid and v.position_id == pos["positionid"]:
                total_pos += 1
                if v.abstained: abstain += 1
                else: vote_counts[v.candidate_id] = vote_counts.get(v.candidate_id, 0) + 1
        for rank, (cid, count) in enumerate(sorted(vote_counts.items(), key=lambda x: x[1], reverse=True), 1):
            cand = ds.candidates.get(cid)
            pct  = count / total_pos * 100 if total_pos else 0
            bar  = f"{ui.THEME_ADMIN}{'█' * int(pct / 2)}{ui.GRAY}{'░' * (50 - int(pct / 2))}{ui.RESET}"
            winner = f" {ui.BG_GREEN}{ui.BLACK}{ui.BOLD} WINNER {ui.RESET}" if rank <= pos["maxwinners"] else ""
            print(f"  {ui.BOLD}{rank}. {cand.fullname if cand else '?'}{ui.RESET} {ui.DIM}{cand.party if cand else '?'}{ui.RESET}")
            print(f"  {bar} {ui.BOLD}{count}{ui.RESET} {pct:.1f}%{winner}")
        if abstain:
            pct = abstain / total_pos * 100 if total_pos else 0
            print(f"  {ui.GRAY}Abstained: {abstain} ({pct:.1f}%){ui.RESET}")
        if not vote_counts:
            ui.info("No votes recorded for this position.")
    ui.pause()


def view_detailed_statistics(ds: DataStore):
    ui.clear_screen(); ui.header("DETAILED STATISTICS", ui.THEME_ADMIN)
    tc = len(ds.candidates); ac = sum(1 for c in ds.candidates.values() if c.is_active)
    tv = len(ds.voters);     vv = sum(1 for v in ds.voters.values() if v.is_verified)
    av = sum(1 for v in ds.voters.values() if v.is_active)
    ts = len(ds.stations);   ast= sum(1 for s in ds.stations.values() if s.is_active)
    tp = len(ds.polls); op = sum(1 for p in ds.polls.values() if p.status == "open")
    cp = sum(1 for p in ds.polls.values() if p.status == "closed")
    dp = sum(1 for p in ds.polls.values() if p.status == "draft")
    ui.subheader("SYSTEM OVERVIEW", ui.THEME_ADMIN_ACCENT)
    print(f"  {ui.THEME_ADMIN}Candidates:{ui.RESET} {tc} {ui.DIM}Active: {ac}{ui.RESET}")
    print(f"  {ui.THEME_ADMIN}Voters:{ui.RESET}     {tv} {ui.DIM}Verified: {vv}, Active: {av}{ui.RESET}")
    print(f"  {ui.THEME_ADMIN}Stations:{ui.RESET}   {ts} {ui.DIM}Active: {ast}{ui.RESET}")
    print(f"  {ui.THEME_ADMIN}Polls:{ui.RESET}      {tp} {ui.DIM}{ui.GREEN}Open: {op}{ui.RESET}{ui.DIM}, {ui.RED}Closed: {cp}{ui.RESET}{ui.DIM}, {ui.YELLOW}Draft: {dp}{ui.RESET}")
    print(f"  {ui.THEME_ADMIN}Total Votes:{ui.RESET} {len(ds.votes)}")
    ui.subheader("VOTER DEMOGRAPHICS", ui.THEME_ADMIN_ACCENT)
    gender_counts = {}
    age_groups = {"18-25": 0, "26-35": 0, "36-45": 0, "46-55": 0, "56-65": 0, "65+": 0}
    for v in ds.voters.values():
        gender_counts[v.gender] = gender_counts.get(v.gender, 0) + 1
        a = v.age
        if a <= 25: age_groups["18-25"] += 1
        elif a <= 35: age_groups["26-35"] += 1
        elif a <= 45: age_groups["36-45"] += 1
        elif a <= 55: age_groups["46-55"] += 1
        elif a <= 65: age_groups["56-65"] += 1
        else: age_groups["65+"] += 1
    for g, count in gender_counts.items():
        pct = count / tv * 100 if tv else 0
        print(f"  {g}: {count} ({pct:.1f}%)")
    ui.subheader("Age Distribution", ui.THEME_ADMIN_ACCENT)
    for grp, count in age_groups.items():
        pct = count / tv * 100 if tv else 0
        bar = f"{ui.THEME_ADMIN}{'█' * int(pct / 2)}{ui.RESET}"
        print(f"  {grp:<8} {count:<4} {pct:>5.1f}% {bar}")
    ui.subheader("STATION LOAD", ui.THEME_ADMIN_ACCENT)
    for sid, s in ds.stations.items():
        vc = sum(1 for v in ds.voters.values() if v.station_id == sid)
        lp = vc / s.capacity * 100 if s.capacity else 0
        lc = ui.RED if lp > 100 else ui.YELLOW if lp > 75 else ui.GREEN
        st = f"{ui.RED}{ui.BOLD}OVERLOADED{ui.RESET}" if lp > 100 else f"{ui.GREEN}OK{ui.RESET}"
        print(f"  {s.name}: {vc}/{s.capacity} {lc}{lp:.0f}%{ui.RESET} {st}")
    ui.subheader("CANDIDATE PARTY DISTRIBUTION", ui.THEME_ADMIN_ACCENT)
    party_counts = {}
    for c in ds.candidates.values():
        if c.is_active:
            party_counts[c.party] = party_counts.get(c.party, 0) + 1
    for party, count in sorted(party_counts.items(), key=lambda x: x[1], reverse=True):
        print(f"  {party}: {ui.BOLD}{count}{ui.RESET} candidates")
    ui.pause()


def view_audit_log(ds: DataStore):
    ui.clear_screen(); ui.header("AUDIT LOG", ui.THEME_ADMIN)
    if not ds.audit_log: ui.info("No audit records."); ui.pause(); return
    print(f"  {ui.DIM}Total Records: {len(ds.audit_log)}{ui.RESET}")
    ui.menu_item(1, "Last 20 entries", ui.THEME_ADMIN)
    ui.menu_item(2, "All entries", ui.THEME_ADMIN)
    ui.menu_item(3, "Filter by action type", ui.THEME_ADMIN)
    ui.menu_item(4, "Filter by user", ui.THEME_ADMIN)
    choice = ui.prompt("")
    entries = ds.audit_log
    if choice == "1":
        entries = ds.audit_log[-20:]
    elif choice == "3":
        action_types = list(set(e["action"] for e in ds.audit_log))
        for i, at in enumerate(action_types, 1):
            print(f"  {ui.THEME_ADMIN}{i}.{ui.RESET} {at}")
        try:
            ac = int(ui.prompt("Select action type"))
            entries = [e for e in ds.audit_log if e["action"] == action_types[ac - 1]]
        except (ValueError, IndexError):
            ui.error("Invalid choice."); ui.pause(); return
    elif choice == "4":
        uf = ui.prompt("Enter username/card number")
        entries = [e for e in ds.audit_log if uf.lower() in e["user"].lower()]
    ui.table_header(f"{'Timestamp':<22} {'Action':<25} {'User':<20} {'Details'}", ui.THEME_ADMIN)
    ui.table_divider(100, ui.THEME_ADMIN)
    for entry in entries:
        ac = ui.GREEN if "CREATE" in entry["action"] or entry["action"] == "LOGIN" else              ui.RED if "DELETE" in entry["action"] or "DEACTIVATE" in entry["action"] else              ui.YELLOW if "UPDATE" in entry["action"] else ui.RESET
        print(f"  {ui.DIM}{entry['timestamp'][:19]}{ui.RESET} {ac}{entry['action']:<25}{ui.RESET} {entry['user']:<20} {ui.DIM}{entry['details'][:50]}{ui.RESET}")
    ui.pause()


def station_wise_results(ds: DataStore):
    ui.clear_screen(); ui.header("STATION-WISE RESULTS", ui.THEME_ADMIN)
    if not ds.polls: ui.info("No polls found."); ui.pause(); return
    for pid, poll in ds.polls.items():
        sc = ui.GREEN if poll.status == "open" else ui.YELLOW if poll.status == "draft" else ui.RED
        print(f"  {ui.THEME_ADMIN}{pid}.{ui.RESET} {poll.title} {sc}{poll.status}{ui.RESET}")
    try:
        pid = int(ui.prompt("Poll ID"))
    except ValueError:
        ui.error("Invalid input."); ui.pause(); return
    if pid not in ds.polls: ui.error("Poll not found."); ui.pause(); return
    poll = ds.polls[pid]
    ui.header(f"STATION RESULTS: {poll.title}", ui.THEME_ADMIN)
    for sid in poll.station_ids:
        if sid not in ds.stations: continue
        station = ds.stations[sid]
        ui.subheader(f"{station.name} - {station.location}", ui.BRIGHT_WHITE)
        station_votes = [v for v in ds.votes if v.poll_id == pid and v.station_id == sid]
        svc  = len(set(v.voter_id for v in station_votes))
        ras  = sum(1 for v in ds.voters.values() if v.station_id == sid and v.is_verified and v.is_active)
        st   = svc / ras * 100 if ras else 0
        tc   = ui.GREEN if st >= 50 else ui.YELLOW if st >= 25 else ui.RED
        print(f"  {ui.DIM}Registered:{ui.RESET} {ras}  {ui.DIM}Voted:{ui.RESET} {svc}  {ui.DIM}Turnout:{ui.RESET} {tc}{ui.BOLD}{st:.1f}%{ui.RESET}")
        for pos in poll.positions:
            print(f"  {ui.THEME_ADMIN_ACCENT}▸{ui.RESET} {pos['positiontitle']}")
            pv = [v for v in station_votes if v.position_id == pos["positionid"]]
            vc_map = {}; ac = 0
            for v in pv:
                if v.abstained: ac += 1
                else: vc_map[v.candidate_id] = vc_map.get(v.candidate_id, 0) + 1
            total = sum(vc_map.values()) + ac
            for rank, (cid, count) in enumerate(sorted(vc_map.items(), key=lambda x: x[1], reverse=True), 1):
                cand = ds.candidates.get(cid)
                pct  = count / total * 100 if total else 0
                bar  = f"{ui.THEME_ADMIN}{'█' * int(pct / 2)}{ui.GRAY}{'░' * (50 - int(pct / 2))}{ui.RESET}"
                winner = f" {ui.BG_GREEN}{ui.BLACK}{ui.BOLD} WINNER {ui.RESET}" if rank <= pos["maxwinners"] else ""
                print(f"    {ui.BOLD}{rank}. {cand.fullname if cand else '?'}{ui.RESET} {bar} {ui.BOLD}{count}{ui.RESET} {pct:.1f}%{winner}")
            if ac:
                pct = ac / total * 100 if total else 0
                print(f"    {ui.GRAY}Abstained: {ac} ({pct:.1f}%){ui.RESET}")
    ui.pause()
